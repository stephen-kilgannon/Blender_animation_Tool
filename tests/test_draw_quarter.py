import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette
from pipeline.draw.projection import half_extent, screen_right
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def _specs(view):
    cfg = _cfg()
    palette = build_palette(cfg["palette"], cfg["style"])
    return composite(build_paths(cfg, "office", view, REG), view,
                     cfg["style"], palette, cfg["anatomy"]["head_count"])


def _u(view, p):
    # Each view is drawn in the plane its camera faces; u runs along screen-right.
    r = screen_right(view)
    return p[0] * r.x + p[1] * r.y


def _width(view):
    us = [_u(view, p) for s in _specs(view) for p in s.points]
    return max(us) - min(us)


def test_every_joint_projects_to_an_intermediate_width_at_quarter():
    anatomy = resolve_anatomy(load_anatomy("humanoid", REG), _cfg()["anatomy"])
    s = solve_skeleton(anatomy)
    for name, joint in s.joints.items():
        f = half_extent(joint.girth, "front")
        d = half_extent(joint.girth, "side")
        q = half_extent(joint.girth, "quarter")
        lo, hi = min(f, d), max(f, d)
        assert lo - 1e-9 <= q <= hi + 1e-9, (name, f, d, q)


def test_the_figure_width_at_quarter_lies_between_front_and_side():
    f, s, q = _width("front"), _width("side"), _width("quarter")
    lo, hi = min(f, s), max(f, s)
    assert lo <= q <= hi, (f, s, q)


def test_the_quarter_view_is_not_a_copy_of_either_neighbour():
    f = [s.points for s in _specs("front")]
    d = [s.points for s in _specs("side")]
    q = [s.points for s in _specs("quarter")]
    assert q != f and q != d


def test_the_quarter_view_has_at_least_as_many_paths_as_the_side_view():
    assert len(_specs("quarter")) >= len(_specs("side"))


def test_no_path_crosses_the_midline_in_quarter_unless_it_does_in_front():
    def crossers(view):
        out = 0
        for spec in _specs(view):
            us = [_u(view, p) for p in spec.points]
            if min(us) < -1e-6 and max(us) > 1e-6:
                out += 1
        return out

    assert crossers("quarter") <= crossers("front") + crossers("side")


def test_quarter_paths_are_depth_sorted_within_each_layer():
    from pipeline.draw.constants import LAYER_STACK
    specs = _specs("quarter")
    indices = [LAYER_STACK.index(s.layer) for s in specs]
    assert indices == sorted(indices)


def test_the_quarter_figure_stands_on_the_floor_and_is_six_heads_tall():
    zs = [p[2] for s in _specs("quarter") for p in s.points]
    assert min(zs) == pytest.approx(0.0, abs=0.12)
    assert max(zs) == pytest.approx(6.0, abs=0.15)


def test_the_quarter_view_carries_garment_geometry():
    assert [s for s in _specs("quarter") if s.layer.startswith("garment")]


def test_the_far_half_of_the_blazer_still_covers_the_inner_pieces():
    # A panel half is a front-facing outline: its far half is still the front
    # of the jacket, so it must draw over the shirt and the trouser waistband.
    from pipeline.draw.compositor import sort_key
    paths = build_paths(_cfg(), "office", "quarter", REG)
    pieces = _cfg()["looks"]["office"]["pieces"]
    blazer = pieces.index("blazer") + 1
    halves = [p for p in paths if p.order == blazer and p.closed and p.role == "suit"
              and len(p.points) >= 100 and p.weight == "contour"]
    inner = [p for p in paths if 0 < p.order < blazer and p.closed and p.role in ("suit", "shirt")
             and min(v.z for v in p.points) > 2.4]
    assert len(halves) >= 2 and inner
    for half in halves[:2]:
        for p in inner:
            assert sort_key(p) < sort_key(half), (p.role, p.weight)


def test_there_is_no_quarter_reference_image_and_that_is_recorded():
    doc = (ROOT / "docs" / "qa" / "sasha-side-quarter-iteration.md").read_text(
        encoding="utf-8")
    assert "no quarter reference" in doc.lower(), (
        "the iteration log must state that Tier B cannot score the quarter view"
    )
    assert not (ROOT / "characters" / "sasha" / "quarter.jpeg").exists()
