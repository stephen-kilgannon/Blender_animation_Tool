from __future__ import annotations
import concurrent.futures
import hashlib
import json
import os
import pickle
import shutil
import tempfile
from dataclasses import dataclass, field

from pipeline.character.domain.sprite_framing import EMOTION_VIEW, figure_height
from pipeline.draw.anatomy import bodypart_path, load_anatomy, resolve_anatomy
from pipeline.draw.constants import VIEWS, WEIGHT_CLASSES
from pipeline.draw.compositor import line_width_for
from pipeline.draw.engine import bodypart_style, build_paths, emotion_cfg
from pipeline.draw.face import (EMOTIONS, apply_emotion, face_anchors, feature_file, feature_scale,
                                feature_style, resolve_emotion)
from pipeline.draw.head_shape import head_targets
from pipeline.draw.palette import build_palette, glow_hex
from pipeline.draw.projection import project
from pipeline.draw.schema import load_schema
from pipeline.draw.skeleton import solve_skeleton
from pipeline.qa.measure.measure import compute, load_inputs
from pipeline.qa.measure.plugins import load_metrics
from pipeline.qa.measure.reach import get_key, numeric_keys, reached_files, set_key
from pipeline.qa.measure.stages import header, read_result, write_result
from pipeline.qa.measure.vocabulary import vocabulary_for

STAGE = "sensitivity"
# bump when step_for, the fallbacks or the quantised retry change, so a cached map is not reused
STEP_RULE = "2"
CHARACTERS = "characters/"
# the vocabulary is the measuring instrument, not a character parameter the fitter can tune
INSTRUMENT = "measurement/"
_SCHEMAS = {"characters": "character", "anatomy": "anatomy", "wardrobe": "wardrobe",
            "bodyparts": "bodypart", "features": "feature"}


def step_for(value: float | int) -> float:
    if isinstance(value, int):
        return 1
    return _float_step(value)


def _float_step(value: float) -> float:
    return max(abs(value) * 0.05, 0.01)


# a rounded output (a line width) can hide a live key at the normal step
def _quantised_step(step: float | int, value: float | int) -> float | int:
    if isinstance(step, int):
        return max(2, round(abs(value) * 0.5))
    return max(abs(value) * 0.5, 0.05)


def _load(registry_dir: str, rel: str) -> dict:
    with open(os.path.join(registry_dir, rel), encoding="utf-8") as f:
        return json.load(f)


# pickle is exact for floats and several times faster than repr on Path lists; the digests only
# ever compare within one code version, so its encoding need not be stable across releases
def _digest(value) -> str:
    return hashlib.sha256(pickle.dumps(value, protocol=5)).hexdigest()


def _line_widths(cfg: dict, registry_dir: str) -> list:
    height = figure_height(cfg, registry_dir)
    return [line_width_for(weight, cfg["style"], height) for weight in WEIGHT_CLASSES]


def _skeleton(cfg: dict, registry_dir: str):
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], registry_dir), cfg.get("anatomy", {}))
    return solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})


_VOCABULARIES: dict = {}


# the vocabulary is never perturbed (INSTRUMENT), so one load serves every perturbation
def _vocabulary(cfg: dict, registry_dir: str):
    key = (os.path.abspath(registry_dir), cfg.get("archetype", "humanoid"), "face" in cfg)
    if key not in _VOCABULARIES:
        _VOCABULARIES[key] = vocabulary_for(cfg, registry_dir)
    return _VOCABULARIES[key]


def _derivations(vocab, view: str) -> list:
    out = []
    for entry in vocab.landmarks.values():
        if view in entry["views"]:
            out.append(entry["derive_by_view"].get(view) if "derive_by_view" in entry else entry.get("derive"))
    return [d for d in out if d]


# build_landmarks reads joints and face anchors straight from the skeleton, beside the paths;
# hashing those inputs (and figure height, which scales ink edges) covers every landmark
def _joints(cfg: dict, registry_dir: str) -> dict:
    skeleton, vocab = _skeleton(cfg, registry_dir), _vocabulary(cfg, registry_dir)
    out = {"figure_height": figure_height(cfg, registry_dir)}
    for view in VIEWS:
        out[view] = sorted((d["joint"], project(skeleton[d["joint"]].pos, view)[:2])
                           for d in _derivations(vocab, view) if "joint" in d)
    return out


def _anchors(cfg: dict, registry_dir: str, emotion: str) -> dict:
    skeleton, face = _skeleton(cfg, registry_dir), cfg["face"]
    resolved = resolve_emotion(face, cfg["emotions"], emotion)
    return apply_emotion(face_anchors(skeleton, face), resolved, feature_scale(skeleton, face))


def _file_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


# everything build_face_paths reads (face.py:401-430): the skeleton, the face and emotion blocks,
# the head style's skull outline and its head-shape targets, the humanoid feature list, the feature files, and the primitive
# defaults of the primitives those files name (emit_part reads only its own, primitives/__init__.py:90)
def _face_inputs(cfg: dict, registry_dir: str) -> str:
    humanoid = load_anatomy("humanoid", registry_dir)
    head = bodypart_style(cfg, "head")
    features = [_file_bytes(os.path.join(registry_dir, *feature_file(f, feature_style(cfg["face"], f)).split("/")))
                for f in humanoid["features"]]
    prims = sorted({part["prim"] for doc in features for part in json.loads(doc)["parts"]})
    defaults = {prim: humanoid["primitive_defaults"].get(prim) for prim in prims}
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], registry_dir), cfg.get("anatomy", {}))
    return _digest((repr(_skeleton(cfg, registry_dir)), cfg["face"], cfg["emotions"], head, humanoid["features"],
                    head_targets(cfg["face"], anatomy),
                    defaults, _file_bytes(bodypart_path("head", registry_dir, head)), features))


def _gate(cfg: dict, path: str):
    cur = cfg
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            return None
        cur = cur[key]
    return cur


def _gates(node) -> list:
    if isinstance(node, dict):
        own = [node["enabled_by"]] if isinstance(node.get("enabled_by"), str) else []
        return own + [g for value in node.values() for g in _gates(value)]
    if isinstance(node, list):
        return [g for value in node for g in _gates(value)]
    return []


# everything the body branch of build_paths reads (engine.py:171-218): the skeleton, the resolved
# primitive defaults and bodypart list, the looks, hands, hair and head blocks, every number an
# `enabled_by` gate names (engine.py:51), and the bodypart and wardrobe files
def _body_inputs(cfg: dict, registry_dir: str, files: list) -> str:
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], registry_dir), cfg.get("anatomy", {}))
    docs = [_file_bytes(os.path.join(registry_dir, rel)) for rel in files]
    gates = sorted({g for doc in docs for g in _gates(json.loads(doc))})
    return _digest((repr(_skeleton(cfg, registry_dir)), anatomy["primitive_defaults"], anatomy["bodyparts"],
                    cfg.get("looks"), cfg.get("hands"), cfg.get("hair"), cfg.get("head"),
                    head_targets(cfg.get("face"), anatomy),
                    [(g, _gate(cfg, g)) for g in gates], docs))


_BODY_DIGESTS: dict = {}


def _body_digest(cfg: dict, registry_dir: str, inputs: str, look: str, view: str) -> str:
    key = (inputs, look, view)
    if key not in _BODY_DIGESTS:
        _BODY_DIGESTS[key] = _digest(build_paths(cfg, look, view, registry_dir))
    return _BODY_DIGESTS[key]


_FACE_DIGESTS: dict = {}


# the face is a pure function of its inputs, so a perturbation that leaves them unchanged
# reuses the digest of the face built from the same inputs before
def _face_digest(cfg: dict, registry_dir: str, first: str, inputs: str, emotion: str, view: str) -> str:
    key = (inputs, emotion, view)
    if key not in _FACE_DIGESTS:
        _FACE_DIGESTS[key] = _digest(build_paths(cfg, first, view, registry_dir, emotion=emotion))
    return _FACE_DIGESTS[key]


# the golden serialisation rounds to 6 dp, which would read a sub-micro change as dead,
# so the signature hashes every Path field at full precision
def _parts(cfg: dict, registry_dir: str, files: list | None = None) -> list:
    first = next(iter(cfg["looks"]))
    parts = [("palette", lambda: build_palette(cfg["palette"], cfg["style"])),
             ("line_widths", lambda: _line_widths(cfg, registry_dir))]
    if files is None:
        for look in cfg["looks"]:
            parts += [(f"body/{look}/{view}", lambda look=look, view=view: build_paths(cfg, look, view,
                                                                                       registry_dir))
                      for view in VIEWS]
    else:
        body = []

        def body_part(look, view):
            if not body:
                body.append(_body_inputs(cfg, registry_dir, files))
            return _body_digest(cfg, registry_dir, body[0], look, view)

        parts += [(f"body/{look}/{view}", lambda look=look, view=view: body_part(look, view))
                  for look in cfg["looks"] for view in VIEWS]
    parts.append(("joints", lambda: _joints(cfg, registry_dir)))
    if "face" in cfg:
        parts += [(f"anchors/{e}", lambda e=e: _anchors(cfg, registry_dir, e)) for e in EMOTIONS]
        inputs = []

        def face(e, view):
            if not inputs:
                inputs.append(_face_inputs(cfg, registry_dir))
            return _face_digest(cfg, registry_dir, first, inputs[0], e, view)

        parts += [(f"emotion/{e}/{view}", lambda e=e, view=view: face(e, view))
                  for view in VIEWS for e in EMOTIONS]
    # an emotion's pose moves the body its frame draws, which no other part builds
    parts += [(f"emotion_body/{e}/{EMOTION_VIEW}",
               lambda e=e: build_paths(emotion_cfg(cfg, e), first, EMOTION_VIEW, registry_dir))
              for e in EMOTIONS if "pose" in cfg.get("emotions", {}).get(e, {})]
    # an emotion's glow keys the glow material on its frame (assemble_characters)
    if any("glow" in v for v in cfg.get("emotions", {}).values()):
        parts.append(("emotion_glow", lambda: [
            glow_hex(build_palette(cfg["palette"], cfg["style"])["glow"], cfg["emotions"][e].get("glow", 1.0))
            for e in EMOTIONS]))
    return parts


def build_signature(cfg: dict, name: str, registry_dir: str = "registry") -> str:
    return _digest([(label, _digest(build())) for label, build in _parts(cfg, registry_dir)])


def _ordered(parts: list, key_path: str) -> list:
    # a key that names a look or an emotion is tried against that build first
    tokens = set(key_path.replace(":", "/").split("/"))
    return sorted(parts, key=lambda p: not tokens & set(p[0].split("/")[1:]))


def _signature_changed(cfg: dict, registry_dir: str, baseline: dict, key_path: str, files: list) -> bool:
    return any(_digest(build()) != baseline[label]
               for label, build in _ordered(_parts(cfg, registry_dir, files), key_path))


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


# the signature reads only these: the character file, its resolved anatomy (engine.py:175,
# landmarks.py:67, sprite_framing.py:85), the raw humanoid fields face.py:404-412 reads, the part files
# and the vocabulary, which is never perturbed; a perturbation that leaves them equal cannot change it
def _build_inputs(cfg: dict, registry_dir: str, files: list) -> str:
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], registry_dir), cfg.get("anatomy", {}))
    humanoid = load_anatomy("humanoid", registry_dir) if "face" in cfg else {}
    return _digest((cfg, anatomy, humanoid.get("features"), humanoid.get("primitive_defaults"),
                    [_file_bytes(os.path.join(registry_dir, rel)) for rel in files]))


def _baseline(copy: _Copy, name: str, characters_dir: str, metrics: bool) -> dict:
    base = copy.baselines.setdefault(name, {})
    cfg = _load(copy.registry, f"{CHARACTERS}{name}.json")
    if "parts" not in base:
        # only numbers are perturbed, and a number never changes which files a character reaches
        base["files"] = [rel for rel in reached_files(cfg, name, copy.registry)
                         if not rel.startswith(("anatomy/", INSTRUMENT))]
        base["body_files"] = [rel for rel in base["files"] if rel.startswith(("bodyparts/", "wardrobe/"))]
        base["parts"] = {label: _digest(build()) for label, build in _parts(cfg, copy.registry, base["body_files"])}
        base["build_inputs"] = _build_inputs(cfg, copy.registry, base["files"])
    if metrics and "values" not in base:
        base["inputs"] = load_inputs(name, characters_dir, copy.registry)
        base["values"] = _values(compute(name, cfg, base["inputs"], copy.registry))
    return base


def _evaluate(copy: _Copy, name: str, key_path: str, base: dict, metrics: bool) -> tuple:
    _validate(copy, key_path.partition(":")[0])
    cfg = _load(copy.registry, f"{CHARACTERS}{name}.json")
    changed = (_build_inputs(cfg, copy.registry, base["files"]) != base["build_inputs"]
               and _signature_changed(cfg, copy.registry, base["parts"], key_path, base["body_files"]))
    if not (changed and metrics):
        return changed, {}, {}
    return (changed, *_diff(base["values"], _values(compute(name, cfg, base["inputs"], copy.registry))))


def _attempt(copy: _Copy, name: str, key_path: str, base: dict, metrics: bool, path: str,
             original: bytes, value, steps: list, errors: list):
    for signed in steps:
        try:
            set_key(copy.registry, key_path, value + signed)
            return signed, _evaluate(copy, name, key_path, base, metrics)
        except Exception as err:
            errors.append(f"{signed:+g}: {type(err).__name__}: {err}")
        finally:
            with open(path, "wb") as f:
                f.write(original)
    return None


def perturb(name: str, key_path: str, registry_dir: str, work_dir: str,
            characters_dir: str = "characters", metrics: bool = True) -> dict:
    copy = _copy(registry_dir, work_dir)
    base = _baseline(copy, name, characters_dir, metrics)
    path = os.path.join(copy.registry, key_path.partition(":")[0])
    with open(path, "rb") as f:
        original = f.read()
    value = get_key(copy.registry, key_path)
    step = step_for(value)
    steps = [step, -step]
    if isinstance(value, int):
        # an integer 0 in a float field cannot take a whole step inside a narrow range
        steps += [_float_step(value), -_float_step(value)]
    errors = []
    found = _attempt(copy, name, key_path, base, metrics, path, original, value, steps, errors)
    if found is None:
        return {"key": key_path, "step": step, "status": "invalid_step", "signature_changed": False,
                "deltas": {}, "state_changes": {}, "errors": errors}
    signed, (changed, deltas, states) = found
    status = "ok" if changed else "dead"
    if not changed:
        big = _quantised_step(signed, value)
        retry = _attempt(copy, name, key_path, base, metrics, path, original, value, [big, -big], [])
        if retry is not None and retry[1][0]:
            signed, (changed, deltas, states) = retry
            status = "quantised"
    return {"key": key_path, "step": signed, "status": status,
            "signature_changed": changed, "deltas": deltas, "state_changes": states}


def parameter_files(cfg: dict, name: str, registry_dir: str = "registry") -> list:
    return [rel for rel in reached_files(cfg, name, registry_dir) if not rel.startswith(INSTRUMENT)]


def key_paths(registry_dir: str, rel: str) -> list:
    return [f"{rel}:{pointer}" for pointer in numeric_keys(_load(registry_dir, rel))]


def _job(args: tuple) -> dict:
    name, key_path, registry_dir, work_root, characters_dir, metrics = args
    work_dir = os.path.join(work_root, str(os.getpid()))
    return {"name": name, **perturb(name, key_path, registry_dir, work_dir, characters_dir, metrics)}


def _under(path: str, root: str) -> bool:
    try:
        return os.path.commonpath([path, root]) == root
    except ValueError:
        # paths on different drives share no root
        return False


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
                for result in pool.map(_job, tasks, chunksize=1 if metrics else 4):
                    out.append(result)
                    if progress:
                        progress(len(out), len(tasks))
    finally:
        root = os.path.abspath(work_root)
        for key in [k for k in _COPIES if _under(k[1], root)]:
            del _COPIES[key]
        shutil.rmtree(work_root, ignore_errors=True)
    return out


def _header(cfg: dict, name: str, registry_dir: str, characters_dir: str) -> dict:
    hashes = load_inputs(name, characters_dir, registry_dir)[4]
    plugins = {m.SPEC.name: m.SPEC.version for m in load_metrics(registry_dir)}
    plugins[f"{STAGE}.step_rule"] = STEP_RULE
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
