from __future__ import annotations
import concurrent.futures
import hashlib
import json
import os
import shutil
import tempfile
from dataclasses import dataclass, field

from pipeline.character.domain.sprite_framing import EMOTION_VIEW, figure_height
from pipeline.draw.constants import VIEWS, WEIGHT_CLASSES
from pipeline.draw.compositor import line_width_for
from pipeline.draw.engine import build_paths
from pipeline.draw.face import EMOTIONS
from pipeline.draw.landmarks import RESTING_EMOTION
from pipeline.draw.palette import build_palette
from pipeline.draw.schema import load_schema
from pipeline.qa.measure.measure import compute, load_inputs
from pipeline.qa.measure.plugins import load_metrics
from pipeline.qa.measure.reach import get_key, numeric_keys, reached_files, set_key
from pipeline.qa.measure.stages import header, read_result, write_result

STAGE = "sensitivity"
CHARACTERS = "characters/"
# the vocabulary is the measuring instrument, not a character parameter the fitter can tune
INSTRUMENT = "measurement/"
_SCHEMAS = {"characters": "character", "anatomy": "anatomy", "wardrobe": "wardrobe",
            "bodyparts": "bodypart", "features": "feature"}


def step_for(value: float | int) -> float:
    if isinstance(value, int):
        return 1
    return max(abs(value) * 0.05, 0.01)


def _load(registry_dir: str, rel: str) -> dict:
    with open(os.path.join(registry_dir, rel), encoding="utf-8") as f:
        return json.load(f)


def _digest(value) -> str:
    return hashlib.sha256(repr(value).encode("utf-8")).hexdigest()


def _line_widths(cfg: dict, registry_dir: str) -> list:
    height = figure_height(cfg, registry_dir)
    return [line_width_for(weight, cfg["style"], height) for weight in WEIGHT_CLASSES]


# the golden serialisation rounds to 6 dp, which would read a sub-micro change as dead,
# so the signature hashes every Path field at full precision
def _parts(cfg: dict, registry_dir: str) -> list:
    first = next(iter(cfg["looks"]))
    parts = [("palette", lambda: build_palette(cfg["palette"], cfg["style"])),
             ("line_widths", lambda: _line_widths(cfg, registry_dir))]
    for look in cfg["looks"]:
        parts += [(f"body/{look}/{view}", lambda look=look, view=view: build_paths(cfg, look, view, registry_dir))
                  for view in VIEWS]
    if "emotions" in cfg:
        parts += [(f"face/{view}", lambda view=view: build_paths(cfg, first, view, registry_dir,
                                                                 emotion=RESTING_EMOTION))
                  for view in VIEWS]
        parts += [(f"emotion/{e}", lambda e=e: build_paths(cfg, first, EMOTION_VIEW, registry_dir, emotion=e))
                  for e in EMOTIONS]
    return parts


def build_signature(cfg: dict, name: str, registry_dir: str = "registry") -> str:
    return _digest([(label, _digest(build())) for label, build in _parts(cfg, registry_dir)])


def _ordered(parts: list, key_path: str) -> list:
    # a key that names a look or an emotion is tried against that build first
    tokens = set(key_path.replace(":", "/").split("/"))
    return sorted(parts, key=lambda p: not tokens & set(p[0].split("/")[1:]))


def _signature_changed(cfg: dict, registry_dir: str, baseline: dict, key_path: str) -> bool:
    return any(_digest(build()) != baseline[label] for label, build in _ordered(_parts(cfg, registry_dir), key_path))


def row_id(row: dict) -> str:
    return "|".join((row["metric"], row["unit"], row["view"], row["emotion"] or "", row["key"], row["group"]))


def _values(doc: dict) -> dict:
    return {row_id(r): r["value"] for r in doc["rows"]}


def _diff(before: dict, after: dict) -> tuple:
    deltas, states = {}, {}
    for rid in sorted(before.keys() | after.keys()):
        if rid not in after:
            states[rid] = "removed"
        elif rid not in before:
            states[rid] = "added"
        elif before[rid] is None and after[rid] is None:
            continue
        elif before[rid] is None or after[rid] is None:
            # a missing row is missing, never zero, so its change is a change of state
            states[rid] = "missing" if after[rid] is None else "measured"
        elif after[rid] != before[rid]:
            deltas[rid] = after[rid] - before[rid]
    return deltas, states


@dataclass
class _Copy:
    registry: str
    validators: dict = field(default_factory=dict)
    baselines: dict = field(default_factory=dict)


_COPIES: dict = {}


def _copy(registry_dir: str, work_dir: str) -> _Copy:
    key = (os.path.abspath(registry_dir), os.path.abspath(work_dir))
    if key not in _COPIES:
        dest = os.path.join(work_dir, "registry")
        if os.path.exists(dest):
            shutil.rmtree(dest)
        shutil.copytree(registry_dir, dest)
        _COPIES[key] = _Copy(dest)
    return _COPIES[key]


def _validate(copy: _Copy, rel: str) -> None:
    import jsonschema

    name = _SCHEMAS.get(rel.split("/", 1)[0])
    if name is None:
        return
    if name not in copy.validators:
        copy.validators[name] = jsonschema.Draft202012Validator(load_schema(name, copy.registry))
    error = next(copy.validators[name].iter_errors(_load(copy.registry, rel)), None)
    if error is not None:
        raise ValueError(f"{rel} fails the {name} schema: {error.message}")


def _baseline(copy: _Copy, name: str, characters_dir: str, metrics: bool) -> dict:
    base = copy.baselines.setdefault(name, {})
    cfg = _load(copy.registry, f"{CHARACTERS}{name}.json")
    if "parts" not in base:
        base["parts"] = {label: _digest(build()) for label, build in _parts(cfg, copy.registry)}
    if metrics and "values" not in base:
        base["inputs"] = load_inputs(name, characters_dir, copy.registry)
        base["values"] = _values(compute(name, cfg, base["inputs"], copy.registry))
    return base


def _evaluate(copy: _Copy, name: str, key_path: str, base: dict, metrics: bool) -> tuple:
    _validate(copy, key_path.partition(":")[0])
    cfg = _load(copy.registry, f"{CHARACTERS}{name}.json")
    changed = _signature_changed(cfg, copy.registry, base["parts"], key_path)
    if not (changed and metrics):
        return changed, {}, {}
    return (changed, *_diff(base["values"], _values(compute(name, cfg, base["inputs"], copy.registry))))


def perturb(name: str, key_path: str, registry_dir: str, work_dir: str,
            characters_dir: str = "characters", metrics: bool = True) -> dict:
    copy = _copy(registry_dir, work_dir)
    base = _baseline(copy, name, characters_dir, metrics)
    path = os.path.join(copy.registry, key_path.partition(":")[0])
    with open(path, "rb") as f:
        original = f.read()
    value = get_key(copy.registry, key_path)
    step = step_for(value)
    errors = []
    for signed in (step, -step):
        try:
            set_key(copy.registry, key_path, value + signed)
            changed, deltas, states = _evaluate(copy, name, key_path, base, metrics)
        except Exception as err:
            errors.append(f"{signed:+g}: {type(err).__name__}: {err}")
            continue
        finally:
            with open(path, "wb") as f:
                f.write(original)
        return {"key": key_path, "step": signed, "status": "ok" if changed else "dead",
                "signature_changed": changed, "deltas": deltas, "state_changes": states}
    return {"key": key_path, "step": step, "status": "invalid_step", "signature_changed": False,
            "deltas": {}, "state_changes": {}, "errors": errors}


def parameter_files(cfg: dict, name: str, registry_dir: str = "registry") -> list:
    return [rel for rel in reached_files(cfg, name, registry_dir) if not rel.startswith(INSTRUMENT)]


def key_paths(registry_dir: str, rel: str) -> list:
    return [f"{rel}:{pointer}" for pointer in numeric_keys(_load(registry_dir, rel))]


def _job(args: tuple) -> dict:
    name, key_path, registry_dir, work_root, characters_dir, metrics = args
    work_dir = os.path.join(work_root, str(os.getpid()))
    return {"name": name, **perturb(name, key_path, registry_dir, work_dir, characters_dir, metrics)}


def perturb_all(jobs: list, registry_dir: str = "registry", workers: int | None = os.cpu_count(),
                characters_dir: str = "characters", metrics: bool = True, progress=None) -> list:
    work_root = tempfile.mkdtemp(prefix="sensitivity-")
    tasks = [(name, key, os.path.abspath(registry_dir), work_root, characters_dir, metrics) for name, key in jobs]
    out = []
    try:
        if not workers or workers <= 1:
            results = map(_job, tasks)
            for result in results:
                out.append(result)
                if progress:
                    progress(len(out), len(tasks))
        else:
            with concurrent.futures.ProcessPoolExecutor(workers) as pool:
                for result in pool.map(_job, tasks, chunksize=1 if metrics else 16):
                    out.append(result)
                    if progress:
                        progress(len(out), len(tasks))
    finally:
        _COPIES.pop((os.path.abspath(registry_dir), os.path.abspath(work_root)), None)
        shutil.rmtree(work_root, ignore_errors=True)
    return out


def _header(cfg: dict, name: str, registry_dir: str, characters_dir: str) -> dict:
    hashes = load_inputs(name, characters_dir, registry_dir)[4]
    plugins = {m.SPEC.name: m.SPEC.version for m in load_metrics(registry_dir)}
    return header(STAGE, cfg, name, registry_dir, hashes, plugins)


def sensitivity_map(name: str, registry_dir: str = "registry", workers: int | None = os.cpu_count(),
                    characters_dir: str = "characters", out_root: str = "renders/measure",
                    progress=None) -> dict:
    cfg = _load(registry_dir, f"{CHARACTERS}{name}.json")
    expected = _header(cfg, name, registry_dir, characters_dir)
    cached = read_result(STAGE, name, out_root, expected)
    if cached is not None:
        return cached
    jobs = [(name, key) for rel in parameter_files(cfg, name, registry_dir) for key in key_paths(registry_dir, rel)]
    results = perturb_all(jobs, registry_dir, workers, characters_dir, progress=progress)
    doc = {"header": expected,
           "keys": sorted(({k: v for k, v in r.items() if k != "name"} for r in results), key=lambda r: r["key"])}
    write_result(STAGE, name, doc, out_root, registry_dir)
    return doc


def keys_moving(sensitivity: dict, row: str, top: int = 5) -> list:
    moving = [(entry["key"], entry["deltas"][row] / entry["step"])
              for entry in sensitivity["keys"] if row in entry["deltas"]]
    return sorted(moving, key=lambda kv: -abs(kv[1]))[:top]


def metric_insensitive(sensitivity: dict) -> list:
    return [e["key"] for e in sensitivity["keys"]
            if e["signature_changed"] and not e["deltas"] and not e["state_changes"]]


def shared_key_report(registry_dir: str = "registry") -> dict:
    out: dict = {}
    folder = os.path.join(registry_dir, "characters")
    for name in sorted(os.path.splitext(f)[0] for f in os.listdir(folder) if f.endswith(".json")):
        cfg = _load(registry_dir, f"{CHARACTERS}{name}.json")
        for rel in parameter_files(cfg, name, registry_dir):
            if rel.startswith(CHARACTERS):
                continue
            for key in key_paths(registry_dir, rel):
                out.setdefault(key, []).append(name)
    return out
