import json
import math
import pathlib

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.constants import LAYER_HINTS, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.projection import project
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def sasha_anatomy():
    cfg = json.loads((ROOT / "registry" / "characters" / "sasha.json").read_text())
    return resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])


def sasha_skeleton():
    return solve_skeleton(sasha_anatomy())


def prim_defaults(name):
    return dict(load_anatomy("humanoid", REG)["primitive_defaults"][name])


def assert_wellformed(paths, prim_name):
    assert paths, f"{prim_name} emitted nothing"
    for p in paths:
        assert p.role in ROLES, f"{prim_name}: bad role {p.role!r}"
        assert p.weight in WEIGHT_CLASSES, f"{prim_name}: bad weight {p.weight!r}"
        assert p.layer_hint in LAYER_HINTS, f"{prim_name}: bad hint {p.layer_hint!r}"
        assert isinstance(p.points, tuple)
        assert isinstance(p.depth, float)
        assert all(math.isfinite(c) for v in p.points for c in (v.x, v.y, v.z)), prim_name


def assert_density(paths, prim_name):
    floor = MIN_POINTS[prim_name]
    for p in paths:
        assert len(p.points) >= floor, (
            f"{prim_name}: {len(p.points)} points, floor is {floor}"
        )


def assert_no_duplicate_consecutive_points(paths, tol=1e-9):
    for p in paths:
        for a, b in zip(p.points, p.points[1:]):
            assert abs(a.x - b.x) + abs(a.y - b.y) + abs(a.z - b.z) > tol


def projected_bounds(path, view):
    us = [project(v, view)[0] for v in path.points]
    vs = [project(v, view)[1] for v in path.points]
    return (min(us), max(us), min(vs), max(vs))


def assert_emits_in_every_view(emit_fn, skeleton, params, prim_name):
    for view in VIEWS:
        paths = emit_fn(skeleton, view, params)
        assert paths, f"{prim_name} emitted nothing for view {view!r}"
        assert_wellformed(paths, prim_name)


PHASE1_OFFICE_PIECES = ("blazer", "shirt_v", "trousers_slim", "shoes_heeled")


def sasha_draw_cfg():
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )
    office = dict(cfg["looks"]["office"])
    office["pieces"] = list(PHASE1_OFFICE_PIECES)
    cfg["looks"] = {**cfg["looks"], "office": office}
    return cfg
