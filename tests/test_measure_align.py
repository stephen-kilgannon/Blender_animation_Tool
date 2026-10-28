import json
import math
import pathlib

import numpy as np
import pytest

from pipeline.character.domain.sprite_framing import to_pixel
from pipeline.draw.landmarks import build_landmarks
from pipeline.qa.measure.align import (
    INCONSISTENT_FRAC, align_unit, ref_to_head_units, render_points, to_head_units,
)
from pipeline.qa.measure.manifest import RENDER_FACING, Unit
from pipeline.qa.measure.raster import rasterise, render_frame
from pipeline.qa.measure.vocabulary import load_vocabulary, vocabulary_for

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
HUMANOID = load_vocabulary("humanoid", REG)
FACELESS = load_vocabulary("humanoid_faceless", REG)
OTHER_FACING = "right" if RENDER_FACING == "left" else "left"

# world (u, v): a 7-unit figure standing on v = 0, head height 1
FRONT = {
    "ground": (0.05, 0.0), "head.top": (0.0, 7.0), "crown": (0.0, 6.9), "chin": (0.0, 5.9),
    "neck.collar.L": (-0.3, 5.3), "neck.collar.R": (0.3, 5.3),
    "eye.outer.L": (-0.35, 6.4), "eye.outer.R": (0.35, 6.4),
}
# nose toward -u, as the engine draws its side; chin forward of the skull
SIDE = {"ground": (0.2, 0.0), "head.top": (0.15, 7.0), "crown": (0.15, 6.9), "chin": (-0.4, 5.9)}
QUARTER = {"ground": (0.1, 0.0), "head.top": (0.0, 7.0), "crown": (0.0, 6.9), "chin": (-0.2, 5.9),
           "eye.outer.L": (0.1, 6.4), "eye.outer.R": (-0.45, 6.45)}


def _unit(view="front", align="figure", projection="orthographic", facing=None):
    return Unit(image="img", panel=None, view=view, kind="turnaround", look="office", emotion=None,
                projection=projection, facing=facing, align=align, box=None)


def _ann(points_px, hidden=()):
    return {"points": {n: {"xy": list(xy), "checked_by": "claude"} for n, xy in points_px.items()},
            "not_visible": list(hidden)}


def _to_px(world, scale=80.0, origin=(300.0, 700.0), mirror=False, angle=0.0):
    c, s = math.cos(angle), math.sin(angle)
    out = {}
    for name, (u, v) in world.items():
        u, v = c * u - s * v, s * u + c * v
        out[name] = (origin[0] + (-u if mirror else u) * scale, origin[1] - v * scale)
    return out


def _without(points, *names):
    return {n: p for n, p in points.items() if n not in names}


def test_a_scaled_shifted_copy_aligns_with_zero_residual():
    a = align_unit(_unit(), _ann(_without(_to_px(FRONT), "crown")), FRONT, HUMANOID)
    assert a.scale == pytest.approx(1 / 80.0)
    assert a.residual_frac == pytest.approx(0.0, abs=1e-9)
    assert set(a.residuals) == {"ground", "head.top", "chin", "neck.collar.L", "neck.collar.R"}
    assert all(r == pytest.approx(0.0, abs=1e-9) for r in a.residuals.values())
    assert not a.inconsistent and not a.mirrored and a.orthographic
    world = ref_to_head_units(_to_px(FRONT), a)
    for name, hu in to_head_units(FRONT, a).items():
        assert world[name] == pytest.approx(hu, abs=1e-9)


def test_alignment_never_rotates_an_orthographic_reference():
    tilted = _to_px(FRONT, angle=math.radians(5))
    a = align_unit(_unit(), _ann(_without(tilted, "crown")), FRONT, HUMANOID)
    assert a.rotation == 0.0
    assert a.residual_frac > 0.0


def test_a_posed_reference_gets_a_similarity_with_rotation_and_no_orthographic_flag():
    tilted = _to_px(FRONT, angle=math.radians(5))
    a = align_unit(_unit(projection="posed"), _ann(_without(tilted, "crown")), FRONT, HUMANOID)
    assert not a.orthographic
    assert a.rotation == pytest.approx(math.radians(-5))
    assert a.residual_frac == pytest.approx(0.0, abs=1e-9)


def test_a_right_facing_side_is_mirrored_before_fitting():
    ref = _without(_to_px(SIDE, mirror=True), "crown")
    a = align_unit(_unit("side", facing=OTHER_FACING), _ann(ref), SIDE, HUMANOID)
    assert a.mirrored
    assert a.residual_frac == pytest.approx(0.0, abs=1e-9)
    assert set(a.residuals) == {"ground", "head.top", "chin"}
    assert ref_to_head_units(ref, a)["chin"] == pytest.approx(to_head_units(SIDE, a)["chin"], abs=1e-9)


def test_mirroring_flips_coordinates_and_never_renames_left_and_right():
    # .R is the near side in both: the mirrored image's .R must land on the render's .R
    ref = _without(_to_px(QUARTER, mirror=True), "crown")
    a = align_unit(_unit("quarter", align="head", projection="posed", facing=OTHER_FACING),
                   _ann(ref), QUARTER, HUMANOID)
    assert a.mirrored
    assert set(a.residuals) == {"head.top", "chin", "eye.outer.L", "eye.outer.R"}
    assert a.residuals["eye.outer.R"] == pytest.approx(0.0, abs=1e-9)
    hu = ref_to_head_units(ref, a)
    assert hu["eye.outer.R"] == pytest.approx(to_head_units(QUARTER, a)["eye.outer.R"], abs=1e-9)
    assert hu["eye.outer.R"] != pytest.approx(to_head_units(QUARTER, a)["eye.outer.L"])


def test_an_unmirrored_opposite_facing_side_is_flagged_inconsistent():
    ref = _without(_to_px(SIDE, mirror=True), "crown")
    a = align_unit(_unit("side", facing=RENDER_FACING), _ann(ref), SIDE, HUMANOID)
    assert not a.mirrored
    assert a.inconsistent


def test_inconsistent_reference_is_flagged_above_two_percent():
    figure = FRONT["head.top"][1] - FRONT["ground"][1]
    for shift, flagged in ((0.01, False), (0.03, True)):
        moved = dict(FRONT, chin=(FRONT["chin"][0] + shift * figure * 1.5, FRONT["chin"][1]))
        a = align_unit(_unit(), _ann(_without(_to_px(moved), "crown")), FRONT, HUMANOID)
        assert (a.residual_frac > INCONSISTENT_FRAC) is flagged
        assert a.inconsistent is flagged


def test_head_units_put_crown_minus_chin_at_one():
    a = align_unit(_unit(), _ann(_without(_to_px(FRONT), "crown")), FRONT, HUMANOID)
    hu = to_head_units(FRONT, a)
    assert math.dist(hu["crown"], hu["chin"]) == pytest.approx(1.0)
    assert a.head_height == pytest.approx(1.0)
    assert hu["ground"] == pytest.approx((FRONT["ground"][0], 0.0))
    assert hu["head.top"] == pytest.approx((0.0, 7.0))


def test_head_height_ratio_compares_head_top_to_chin_on_each_side():
    big = dict(FRONT, **{"head.top": (0.0, 7.1)})
    a = align_unit(_unit(), _ann(_without(_to_px(big), "crown")), FRONT, HUMANOID)
    assert a.head_height_ratio == pytest.approx(1.2 / 1.1, rel=0.02)
    exact = align_unit(_unit(), _ann(_without(_to_px(FRONT), "crown")), FRONT, HUMANOID)
    assert exact.head_height_ratio == pytest.approx(1.0)


def test_head_height_ratio_is_head_top_to_chin_even_with_a_crown_checked():
    big = dict(FRONT, **{"head.top": (0.0, 7.1)})
    a = align_unit(_unit(), _ann(_to_px(big)), FRONT, HUMANOID)
    assert a.head_height_ratio == pytest.approx(1.2 / 1.1, rel=0.02)


def test_a_bot_head_height_ratio_uses_its_unit_pair():
    bot = load_vocabulary("bot", REG)
    render = {"ground": (0.0, 0.0), "head.top": (0.0, 8.0), "head_box.top": (0.0, 7.0),
              "head_box.bottom": (0.0, 5.5), "chassis.top.L": (-1.0, 5.0), "chassis.top.R": (1.0, 5.0)}
    antenna_up = dict(render, **{"head.top": (0.0, 9.0)})
    a = align_unit(_unit(), _ann(_to_px(antenna_up)), render, bot)
    assert a.head_height_ratio == pytest.approx(1.0)


def test_head_height_ratio_is_none_when_the_reference_lacks_its_pair():
    ref = {n: _to_px(FRONT)[n] for n in ("head.top", "ground")}
    a = align_unit(_unit(), _ann(ref, hidden=("chin", "crown")), FRONT, FACELESS)
    assert a.head_height_ratio is None
    assert a.residual_frac == pytest.approx(0.0, abs=1e-9)


def test_head_only_unit_aligns_on_the_head_set():
    ref = {n: _to_px(FRONT)[n] for n in ("head.top", "chin", "eye.outer.L", "eye.outer.R")}
    a = align_unit(_unit(align="head"), _ann(ref), FRONT, HUMANOID)
    assert set(a.residuals) == set(ref)
    assert a.residual_frac == pytest.approx(0.0, abs=1e-9)


def test_a_head_unit_judges_its_residual_against_the_head_not_the_figure():
    moved = dict(FRONT, **{"eye.outer.R": (FRONT["eye.outer.R"][0] + 0.08, FRONT["eye.outer.R"][1])})
    ref = {n: _to_px(moved)[n] for n in ("head.top", "chin", "eye.outer.L", "eye.outer.R")}
    a = align_unit(_unit(align="head"), _ann(ref), FRONT, HUMANOID)
    assert 0.04 < max(a.residuals.values()) < 0.07
    assert a.residual_frac == pytest.approx(max(a.residuals.values()))
    assert a.inconsistent


def test_a_unit_aligns_on_the_checked_part_of_its_set():
    ref = _without(_to_px(FRONT), "crown", "ground")
    a = align_unit(_unit(), _ann(ref, hidden=("ground",)), FRONT, HUMANOID)
    assert set(a.residuals) == {"head.top", "chin", "neck.collar.L", "neck.collar.R"}
    unchecked = _ann(_without(_to_px(FRONT), "crown"))
    unchecked["points"]["chin"]["checked_by"] = None
    assert "chin" not in align_unit(_unit(), unchecked, FRONT, HUMANOID).residuals


def test_ground_is_a_line_so_its_position_along_it_never_moves_the_fit():
    # a reference's lowest sole pixel falls on one foot; the render's flat soles tie across both
    on_one_foot = dict(_to_px(FRONT), ground=(_to_px(FRONT)["ground"][0] + 60.0, _to_px(FRONT)["ground"][1]))
    a = align_unit(_unit(), _ann(_without(on_one_foot, "crown")), FRONT, HUMANOID)
    assert a.residual_frac == pytest.approx(0.0, abs=1e-9)
    lifted = dict(_to_px(FRONT), ground=(_to_px(FRONT)["ground"][0], _to_px(FRONT)["ground"][1] - 30.0))
    assert align_unit(_unit(), _ann(_without(lifted, "crown")), FRONT, HUMANOID).residuals["ground"] > 0.01


def test_a_similarity_needs_two_landmarks_fixed_in_both_axes():
    ref = {n: _to_px(FRONT)[n] for n in ("head.top", "ground")}
    with pytest.raises(ValueError, match="ground"):
        align_unit(_unit(projection="posed"), _ann(ref), FRONT, FACELESS)


def test_too_few_stable_landmarks_raises_naming_them():
    ref = {"head.top": _to_px(FRONT)["head.top"]}
    with pytest.raises(ValueError) as err:
        align_unit(_unit(), _ann(ref), FRONT, HUMANOID)
    for name in ("ground", "chin", "neck.collar.L", "neck.collar.R"):
        assert name in str(err.value)


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def test_render_head_top_and_ground_sit_on_the_outer_ink():
    cfg = _cfg("sasha")
    vocab = vocabulary_for(cfg, REG)
    centres = build_landmarks(cfg, "office", "front", vocab.landmarks, REG)
    inked = render_points(cfg, "office", "front", vocab, REG)
    assert inked["head.top"][0] == centres["head.top"][0]
    assert inked["ground"][0] == centres["ground"][0]
    assert inked["head.top"][1] > centres["head.top"][1]
    assert inked["ground"][1] < centres["ground"][1]
    assert inked["chin"] == centres["chin"]

    cam = render_frame(cfg, "office", "front", REG)
    rows = np.nonzero((rasterise(cfg, "office", "front", vocab, REG) > 0).any(axis=1))[0]
    assert to_pixel(*inked["head.top"], cam)[1] == pytest.approx(rows[0], abs=1.0)
    assert to_pixel(*inked["ground"], cam)[1] == pytest.approx(rows[-1] + 1, abs=1.0)
