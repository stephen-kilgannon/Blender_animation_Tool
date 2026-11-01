from __future__ import annotations
import concurrent.futures
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from collections import OrderedDict
from dataclasses import dataclass, field

import numpy as np
from scipy import optimize

from pipeline.draw.schema import load_schema
from pipeline.qa.measure.manifest import MANIFEST_FILE, load_manifest, measurement_units
from pipeline.qa.measure.measure import compute, load_inputs
from pipeline.qa.measure.metrics import HEAD_HEIGHT_RATIO, unit_id
from pipeline.qa.measure.metrics.landmark_error import RECONSTRUCTION_UNIT
from pipeline.qa.measure.raster import rasterise
from pipeline.qa.measure.reach import get_key, numeric_keys, set_key
from pipeline.qa.measure.schema import validate
from pipeline.qa.measure.sensitivity import (
    _COPIES, CHARACTERS, _copy, _load, _under, _validate, perturb_all, row_id, step_for,
)
from pipeline.qa.measure.vocabulary import vocabulary_for
from pipeline.qa.reference_metrics import (
    SIDE_FACES_RIGHT, SIDE_REFERENCE_FILES, load_reference_mask, normalise_height, reference_path,
    side_reference_path,
)

FIT_KEYS = "measurement/fit_keys.json"
DEAD_KEYS = "measurement/dead_keys.json"
TEMPLATE = "characters/{character}.json"
FAMILIES = ("/anatomy/widths/", "/anatomy/girths/", "/face/proportions/", "/face/eyes/", "/face/brows/")
LAMBDA = 0.1
LANDMARK_METRICS = frozenset({"landmark_error", "expression_fit"})
REGION_METRIC = "region_agreement"
REGION_GROUPS = frozenset({"iou", "boundary.p95"})
OBJECTIVE_METRICS = LANDMARK_METRICS | {REGION_METRIC}
COMPONENTS = ("dx", "dy")
# expected noise per residual group: head units for landmarks and boundary p95, a fraction for 1 - IoU
SIGMA = {"landmark": 0.02, "boundary.p95": 0.02, "iou": 0.02}
# a vanished row costs what a region with no overlap costs, so losing a landmark is never cheaper than drawing it badly
MISSING_PENALTY = 1.0 / SIGMA["iou"]
BAND = 0.5
PERTURBATION = 0.10
RECOVERY = 0.02
MIN_OFFSET = 2.5
MAX_NFEV = 30
POWELL_MAXFEV = 200
POWELL_TOLERANCES = {"xtol": 1e-3, "ftol": 1e-4}
STALL = 1e-6
MIN_GAIN = 0.05
CACHE_SIZE = 4
TOLERANCES = {"ftol": 1e-4, "xtol": 1e-3, "gtol": 1e-6}
GATES = {"front": ("front_iou", 0.85), "side": ("side_iou", 0.84)}
INVARIANTS = "tests/test_draw_invariants.py"
ROOT = pathlib.Path(__file__).resolve().parents[3]


@dataclass
class Proposal:
    diff: dict
    metric_deltas: dict
    gates: dict
    accepted: bool
    at_bound: list = field(default_factory=list)
    overlays: list = field(default_factory=list)


@dataclass
class FitContext:
    name: str
    keys: list
    x0: np.ndarray
    lower: np.ndarray
    upper: np.ndarray
    layout: list
    registry_dir: str
    characters_dir: str
    work_root: str
    posed: dict
    target: dict | None = None
    pool: object = None
    lam: float = LAMBDA
    anchor: np.ndarray | None = None
    cache: OrderedDict = field(default_factory=OrderedDict)

    @property
    def span(self) -> np.ndarray:
        return self.upper - self.lower


def resolve(template: str, name: str) -> str:
    return template.replace(TEMPLATE, f"{CHARACTERS}{name}.json")


def load_fit_keys(registry_dir: str = "registry") -> list:
    with open(os.path.join(registry_dir, FIT_KEYS), encoding="utf-8") as f:
        doc = json.load(f)
    validate("fit_keys", doc, FIT_KEYS, registry_dir)
    empty = [e["key"] for e in doc if e["min"] >= e["max"]]
    if empty:
        raise ValueError(f"{FIT_KEYS}: min must be below max for {empty}")
    return doc


def entries_for(name: str, registry_dir: str = "registry", keys: list | None = None,
                entries: list | None = None) -> list:
    listed = [e for e in (load_fit_keys(registry_dir) if entries is None else entries) if name in e["characters"]]
    if keys is None:
        return listed
    by_key = {e["key"]: e for e in listed}
    by_key.update({resolve(e["key"], name): e for e in listed})
    unknown = [k for k in keys if k not in by_key]
    if unknown:
        raise ValueError(f"{unknown} are not in {FIT_KEYS} for {name}")
    return [by_key[k] for k in keys]


# landmarks a reference shows in a pose the engine does not draw; their reconstructed targets
# carry the pose too, so the look's predicted rows drop them as well
def posed_landmarks(manifest: dict) -> dict:
    out: dict = {}
    for unit in measurement_units(manifest):
        if unit.posed:
            out.setdefault(unit_id(unit), set()).update(unit.posed)
            out.setdefault(RECONSTRUCTION_UNIT.format(look=unit.look), set()).update(unit.posed)
    return out


def in_objective(row: dict, posed: dict) -> bool:
    if row["metric"] in LANDMARK_METRICS:
        return row["key"] != HEAD_HEIGHT_RATIO and row["key"] not in posed.get(row["unit"], ())
    return row["metric"] == REGION_METRIC and row["group"] in REGION_GROUPS


def components(row: dict) -> tuple | None:
    if row["value"] is None:
        return None
    if row["metric"] in LANDMARK_METRICS:
        weight = row.get("weight", 1.0) / SIGMA["landmark"]
        return tuple(weight * row[c] for c in COMPONENTS if c in row)
    if row["group"] == "iou":
        return ((1.0 - row["value"]) / SIGMA["iou"],)
    return (row["value"] / SIGMA[row["group"]],)


_INPUTS: dict = {}


def _inputs(name: str, characters_dir: str, registry_dir: str) -> tuple:
    key = (name, os.path.abspath(characters_dir), os.path.abspath(registry_dir))
    if key not in _INPUTS:
        _INPUTS[key] = load_inputs(name, characters_dir, registry_dir)
    return _INPUTS[key]


def write_values(registry_dir: str, keys: list, x) -> None:
    for key, value in zip(keys, x, strict=True):
        set_key(registry_dir, key, float(value))


# every evaluation writes x into a work copy of the registry, never into registry_dir itself
def evaluate(name: str, keys: list, x, registry_dir: str, work_dir: str, characters_dir: str,
             posed: dict) -> dict:
    copy = _copy(registry_dir, work_dir)
    write_values(copy.registry, keys, x)
    for rel in sorted({k.partition(":")[0] for k in keys}):
        _validate(copy, rel)
    cfg = _load(copy.registry, f"{CHARACTERS}{name}.json")
    doc = compute(name, cfg, _inputs(name, characters_dir, copy.registry), copy.registry, OBJECTIVE_METRICS)
    return {row_id(r): r for r in doc["rows"] if in_objective(r, posed)}


def _job(args: tuple) -> dict:
    name, keys, x, registry_dir, work_root, characters_dir, posed = args
    return evaluate(name, keys, x, registry_dir, os.path.join(work_root, str(os.getpid())), characters_dir, posed)


def layout_of(rows: dict, target: dict | None = None) -> list:
    out = []
    for rid in sorted(rows):
        comps = components(rows[rid])
        if comps is None or (target is not None and components(target.get(rid, {"value": None})) is None):
            continue
        out.append((rid, len(comps)))
    return out


def residual_rows(rows: dict, layout: list, target: dict | None = None) -> np.ndarray:
    out = []
    for rid, n in layout:
        comps = components(rows[rid]) if rid in rows else None
        if comps is None or len(comps) != n:
            out += [MISSING_PENALTY] * n
            continue
        base = components(target[rid]) if target is not None else (0.0,) * n
        out += [c - b for c, b in zip(comps, base)]
    return np.array(out, dtype=float)


# least_squares asks for f and then J at the same x, so a few recent points are all that is reused
def _rows_at(ctx: FitContext, x: np.ndarray) -> dict:
    key = x.tobytes()
    if key in ctx.cache:
        ctx.cache.move_to_end(key)
    else:
        ctx.cache[key] = evaluate(ctx.name, ctx.keys, x, ctx.registry_dir, os.path.join(ctx.work_root, "main"),
                                  ctx.characters_dir, ctx.posed)
        while len(ctx.cache) > CACHE_SIZE:
            ctx.cache.popitem(last=False)
    return ctx.cache[key]


def _residual(rows: dict, x: np.ndarray, ctx: FitContext) -> np.ndarray:
    anchor = ctx.x0 if ctx.anchor is None else ctx.anchor
    data = residual_rows(rows, ctx.layout, ctx.target)
    return np.concatenate([data, ctx.lam * (x - anchor) / ctx.span])


def objective(x, ctx: FitContext) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return _residual(_rows_at(ctx, x), x, ctx)


def _step(value: float, lower: float, upper: float) -> float:
    h = step_for(float(value))
    if value + h <= upper:
        return h
    if value - h >= lower:
        return -h
    return upper - value if upper - value >= value - lower else lower - value


# a finite difference at the current x with the M8 step rule, not the M8 map, which holds at x0 only
def jacobian(x, ctx: FitContext) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    f0 = objective(x, ctx)
    steps = [_step(x[i], ctx.lower[i], ctx.upper[i]) for i in range(len(x))]
    points = [x + np.eye(len(x))[i] * steps[i] for i in range(len(x))]
    jobs = [(ctx.name, ctx.keys, p, ctx.registry_dir, ctx.work_root, ctx.characters_dir, ctx.posed)
            for p in points]
    results = ctx.pool.map(_job, jobs) if ctx.pool is not None else map(_job, jobs)
    columns = []
    for p, h, rows in zip(points, steps, results):
        columns.append((_residual(rows, p, ctx) - f0) / h)
    return np.stack(columns, axis=1)


def _bounds(entries: list) -> tuple:
    return (np.array([e["min"] for e in entries], dtype=float), np.array([e["max"] for e in entries], dtype=float))


# the regulariser pulls toward the registry's current values, whatever start the fit is given
def context(name: str, entries: list, registry_dir: str, characters_dir: str, work_root: str,
            x0=None, target: dict | None = None, pool=None, lam: float = LAMBDA) -> FitContext:
    keys = [resolve(e["key"], name) for e in entries]
    lower, upper = _bounds(entries)
    current = np.array([get_key(registry_dir, k) for k in keys], dtype=float)
    x0 = np.clip(np.asarray(current if x0 is None else x0, dtype=float), lower, upper)
    ctx = FitContext(name, keys, x0, lower, upper, [], os.path.abspath(registry_dir), characters_dir, work_root,
                     posed_for(name, registry_dir, characters_dir), target, pool, lam, current)
    ctx.layout = layout_of(_rows_at(ctx, x0), target)
    return ctx


def posed_for(name: str, registry_dir: str, characters_dir: str) -> dict:
    return posed_landmarks(load_manifest(name, characters_dir, registry_dir))


def _cost(x, ctx: FitContext) -> float:
    r = objective(x, ctx)
    return 0.5 * float(r @ r)


# a quantised objective can stop trf where it started with a converged status, so a fit that never
# left its start, or saw no gradient, also goes to the derivative-free search
def solve(ctx: FitContext) -> tuple:
    fit = optimize.least_squares(objective, ctx.x0, jac=jacobian, bounds=(ctx.lower, ctx.upper), method="trf",
                                 x_scale=ctx.span, max_nfev=MAX_NFEV, args=(ctx,), **TOLERANCES)
    stalled = bool(np.all(np.abs(fit.x - ctx.x0) <= STALL * ctx.span)) or not np.any(fit.grad)
    if fit.status > 0 and not stalled:
        return fit.x, f"least_squares: {fit.message}"
    reason = "stalled at its start" if fit.status > 0 else "did not converge"
    fallback = optimize.minimize(_cost, fit.x, args=(ctx,), method="Powell", bounds=list(zip(ctx.lower, ctx.upper)),
                                 options={"maxfev": POWELL_MAXFEV, **POWELL_TOLERANCES})
    return fallback.x, f"least_squares {reason} ({fit.message}); Powell: {fallback.message}"


def _gate_references(name: str, characters_dir: str) -> dict:
    out = {"front": (reference_path(name, characters_dir), False)}
    if name in SIDE_REFERENCE_FILES:
        out["side"] = (side_reference_path(name, characters_dir), name in SIDE_FACES_RIGHT)
    return out


# the raster silhouette of the first look and the reference mask today's gates read, both
# height-normalised as silhouette_iou does
def silhouettes(name: str, registry_dir: str, characters_dir: str = "characters") -> dict:
    cfg = _load(registry_dir, f"{CHARACTERS}{name}.json")
    vocab, look = vocabulary_for(cfg, registry_dir), next(iter(cfg["looks"]))
    out = {}
    for view, (path, mirror) in _gate_references(name, characters_dir).items():
        ref = load_reference_mask(path)
        out[view] = (normalise_height(ref[:, ::-1] if mirror else ref),
                     normalise_height(rasterise(cfg, look, view, vocab, registry_dir) > 0))
    return out


def gate_ious(name: str, registry_dir: str, characters_dir: str = "characters") -> dict:
    return {view: float((ref & render).sum() / (ref | render).sum())
            for view, (ref, render) in silhouettes(name, registry_dir, characters_dir).items()}


def _invariants(registry_dir: str) -> bool:
    env = {**os.environ, "DRAW_REGISTRY": os.path.abspath(registry_dir)}
    proc = subprocess.run([sys.executable, "-m", "pytest", INVARIANTS, "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, env=env, capture_output=True, text=True)
    lines = proc.stdout.strip().splitlines()
    summary = lines[-1] if lines else ""
    return proc.returncode == 0 and " passed" in summary and "failed" not in summary and "error" not in summary


def check_gates(name: str, proposal_registry_dir: str, characters_dir: str = "characters") -> dict:
    gates = {GATES[view][0]: iou >= GATES[view][1]
             for view, iou in gate_ious(name, proposal_registry_dir, characters_dir).items()}
    gates["invariants"] = _invariants(proposal_registry_dir)
    return gates


def _means(rows: dict, layout: list) -> dict:
    groups: dict = {}
    for rid, _ in layout:
        row = rows.get(rid)
        if row is not None and row["value"] is not None:
            groups.setdefault(f"{row['metric']}/{row['group']}", []).append(row["value"])
    return {k: float(np.mean(v)) for k, v in groups.items()}


def metric_deltas(ctx: FitContext, x: np.ndarray, before_ious: dict, after_ious: dict) -> dict:
    start = ctx.x0 if ctx.anchor is None else ctx.anchor
    before, after = _means(_rows_at(ctx, start), ctx.layout), _means(_rows_at(ctx, x), ctx.layout)
    out = {"objective": {"before": _cost(start, ctx), "after": _cost(x, ctx)}}
    out["objective"]["delta"] = out["objective"]["after"] - out["objective"]["before"]
    for group in sorted(before.keys() & after.keys()):
        out[group] = {"before": before[group], "after": after[group], "delta": after[group] - before[group]}
    for view in sorted(before_ious):
        out[f"gate/{GATES[view][0]}"] = {"before": before_ious[view], "after": after_ious[view],
                                         "delta": after_ious[view] - before_ious[view]}
    return out


def proposal_registry(registry_dir: str, keys: list, x, dest: str) -> str:
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.copytree(registry_dir, dest)
    write_values(dest, keys, x)
    return dest


class _Work:
    def __init__(self, workers: int | None):
        self.root = tempfile.mkdtemp(prefix="fit-")
        self.pool = concurrent.futures.ProcessPoolExecutor(workers) if workers and workers > 1 else None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.pool is not None:
            self.pool.shutdown()
        root = os.path.abspath(self.root)
        for key in [k for k in _COPIES if _under(k[1], root)]:
            del _COPIES[key]
        shutil.rmtree(self.root, ignore_errors=True)


# out_registry keeps the proposal's registry copy (for overlays); it is never registry_dir
def propose(name: str, registry_dir: str = "registry", keys: list | None = None, characters_dir: str = "characters",
            workers: int | None = os.cpu_count(), out_registry: str | None = None) -> Proposal:
    if out_registry is not None and os.path.abspath(out_registry) == os.path.abspath(registry_dir):
        raise ValueError("the proposal registry must not be the registry it was fitted from")
    entries = entries_for(name, registry_dir, keys)
    if not entries:
        raise ValueError(f"no key in {FIT_KEYS} is fittable for {name}")
    with _Work(workers) as work:
        ctx = context(name, entries, registry_dir, characters_dir, work.root, pool=work.pool)
        x, message = solve(ctx)
        dest = proposal_registry(registry_dir, ctx.keys, x, out_registry or os.path.join(work.root, "proposal"))
        gates = check_gates(name, dest, characters_dir)
        deltas = metric_deltas(ctx, x, gate_ious(name, registry_dir, characters_dir),
                               gate_ious(name, dest, characters_dir))
    deltas["solver"] = message
    current = [float(get_key(registry_dir, k)) for k in ctx.keys]
    diff = {k: (a, float(b)) for k, a, b in zip(ctx.keys, current, x) if a != b}
    gain, accepted = _acceptance(gates, deltas["objective"])
    deltas["objective"]["relative_gain"] = gain
    return Proposal(diff, deltas, gates, accepted, _at_bound(ctx.keys, x, ctx.lower, ctx.upper))


def _acceptance(gates: dict, objective_: dict) -> tuple:
    before = objective_["before"]
    gain = (before - objective_["after"]) / before if before else 0.0
    return gain, all(gates.values()) and gain >= MIN_GAIN


# trf stops on xtol, so a key pressed against a bound can finish up to that fraction of its range short
def _at_bound(keys: list, x: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> list:
    return [k for k, v, lo, hi in zip(keys, x, lower, upper) if min(v - lo, hi - v) <= TOLERANCES["xtol"] * (hi - lo)]


# 10% of a small value can fall inside a tolerance set on the range, which would pass before the
# fit runs, so a start is always at least MIN_OFFSET tolerances away, then clipped to the bounds
def _starts(original: float, lower: float, upper: float, tolerance: float) -> list:
    delta = max(PERTURBATION * (abs(original) if original else upper - lower), MIN_OFFSET * tolerance)
    return [min(original + delta, upper), max(original - delta, lower)]


# a start the bounds clip closer than MIN_OFFSET tolerances proves too little; the relative slack
# absorbs the rounding of original + delta - original
def _testable(start: float, original: float, tolerance: float) -> bool:
    return abs(start - original) >= MIN_OFFSET * tolerance * (1.0 - 1e-9)


# an untestable direction is left out; the rest must all recover, and a key with no testable
# direction is untestable, not recovered
def _verdict(directions: list) -> tuple:
    tested = [d for d in directions if not d.get("untestable")]
    return bool(tested) and all(d["recovered"] for d in tested), not tested


# synthetic targets: the unperturbed render's own rows stand in for the reference, so the data
# residual is zero exactly at the original value; the fit runs on the data alone (lambda 0)
def identifiability(name: str, key: str, registry_dir: str = "registry", characters_dir: str = "characters",
                    entries: list | None = None) -> dict:
    entry = entries_for(name, registry_dir, [key], entries)[0]
    resolved = resolve(entry["key"], name)
    original = float(get_key(registry_dir, resolved))
    span = entry["max"] - entry["min"]
    tolerance = RECOVERY * span
    began = time.time()
    directions = []
    with _Work(1) as work:
        target = evaluate(name, [resolved], [original], registry_dir, os.path.join(work.root, "target"),
                          characters_dir, posed_for(name, registry_dir, characters_dir))
        for start in _starts(original, entry["min"], entry["max"], tolerance):
            if not _testable(start, original, tolerance):
                directions.append({"start": start, "recovered": False, "untestable": True,
                                   "solver": f"the bound leaves no start {MIN_OFFSET} tolerances away"})
                continue
            ctx = context(name, [entry], registry_dir, characters_dir, work.root, x0=[start], target=target, lam=0.0)
            x, message = solve(ctx)
            directions.append({"start": start, "fit": float(x[0]), "recovered": abs(float(x[0]) - original) <= tolerance,
                               "untestable": False, "rows": len(ctx.layout), "solver": message})
    recovered, untestable = _verdict(directions)
    return {"character": name, "key": entry["key"], "original": original, "range": span, "tolerance": tolerance,
            "directions": directions, "recovered": recovered, "untestable": untestable,
            "seconds": time.time() - began}


def _identify(args: tuple) -> dict:
    name, key, registry_dir, characters_dir, entries = args
    try:
        return identifiability(name, key, registry_dir, characters_dir, entries)
    except Exception as err:
        return {"character": name, "key": key, "recovered": False, "error": f"{type(err).__name__}: {err}"}


def identifiability_all(registry_dir: str = "registry", characters_dir: str = "characters",
                        workers: int | None = os.cpu_count(), progress=None, entries: list | None = None) -> list:
    entries = load_fit_keys(registry_dir) if entries is None else entries
    jobs = [(name, e["key"], registry_dir, characters_dir, entries) for e in entries for name in e["characters"]]
    out = []
    with concurrent.futures.ProcessPoolExecutor(workers) as pool:
        for result in pool.map(_identify, jobs):
            out.append(result)
            if progress:
                progress(result, len(out), len(jobs))
    return out


def measurable(characters_dir: str, registry_dir: str) -> list:
    names = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(registry_dir, "characters"))
                   if f.endswith(".json"))
    return [n for n in names if os.path.isfile(os.path.join(characters_dir, n, MANIFEST_FILE))]


def _template(key: str, name: str) -> str:
    return key.replace(f"{CHARACTERS}{name}.json", TEMPLATE)


def _family_keys(registry_dir: str, name: str) -> list:
    rel = f"{CHARACTERS}{name}.json"
    return [f"{rel}:{p}" for p in numeric_keys(_load(registry_dir, rel)) if p.startswith(FAMILIES)]


def _moves_objective(result: dict, posed: dict) -> bool:
    for rid in [*result["deltas"], *result["state_changes"]]:
        metric, unit, _view, _emotion, key, group = rid.split("|")
        if in_objective({"metric": metric, "unit": unit, "key": key, "group": group}, posed):
            return True
    return False


# the cross-character span widened by half the largest magnitude each way, kept on the side of
# zero every character is on, and clipped to the schema's limits where it has them
def band(values: list, schema_min=None, schema_max=None) -> tuple:
    largest = max(abs(v) for v in values)
    lower, upper = min(values) - BAND * largest, max(values) + BAND * largest
    if min(values) > 0:
        lower = max(lower, BAND * min(values))
    if schema_min is not None:
        lower = max(lower, schema_min)
    if schema_max is not None:
        upper = min(upper, schema_max)
    return lower, upper


def schema_bounds(template: str, registry_dir: str = "registry") -> tuple:
    node = load_schema("character", registry_dir)
    for token in template.partition(":")[2].strip("/").split("/"):
        if token in node.get("properties", {}):
            node = node["properties"][token]
        elif isinstance(node.get("additionalProperties"), dict):
            node = node["additionalProperties"]
        elif token.isdigit() and isinstance(node.get("items"), dict):
            node = node["items"]
        else:
            return None, None
    lower = node.get("minimum", node.get("exclusiveMinimum"))
    return lower, node.get("maximum", node.get("exclusiveMaximum"))


def candidates(registry_dir: str = "registry", characters_dir: str = "characters",
               workers: int | None = os.cpu_count(), progress=None) -> tuple:
    names = measurable(characters_dir, registry_dir)
    dead = {e["key"] for e in _load(registry_dir, DEAD_KEYS)}
    family = {n: _family_keys(registry_dir, n) for n in names}
    jobs = [(n, k) for n in names for k in family[n] if _template(k, n) not in dead]
    results = perturb_all(jobs, registry_dir, workers, characters_dir, progress=progress)
    posed = {n: posed_for(n, registry_dir, characters_dir) for n in names}
    live, excluded = {}, {}
    for r in results:
        template = _template(r["key"], r["name"])
        if r["status"] != "ok":
            excluded.setdefault(template, {})[r["name"]] = r["status"]
        elif not _moves_objective(r, posed[r["name"]]):
            excluded.setdefault(template, {})[r["name"]] = "moves no landmark or region row"
        else:
            live.setdefault(template, []).append(r["name"])
    for n in names:
        for k in family[n]:
            if _template(k, n) in dead:
                excluded.setdefault(_template(k, n), {})[n] = "dead (dead_keys.json)"
    entries = []
    for template in sorted(live):
        values = [get_key(registry_dir, resolve(template, n)) for n in names if resolve(template, n) in family[n]]
        lower, upper = band(values, *schema_bounds(template, registry_dir))
        entries.append({"key": template, "min": lower, "max": upper, "characters": sorted(live[template])})
    return entries, excluded
