import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.occlusion import OVERLAP_MIN, is_hidden, occlude
from pipeline.draw.types import Path, Vec3


def _limb(x, y=0.0, role="skin", hint="body", depth=None):
    # Spread in both x and y so the limb has width in every view; side view
    # projects y to screen-u and x to depth (near = +x, the R side).
    pts = (Vec3(x - 0.1, y - 0.1, 3.0), Vec3(x + 0.1, y + 0.1, 3.0),
           Vec3(x + 0.1, y + 0.1, 1.0), Vec3(x - 0.1, y - 0.1, 1.0))
    return Path(points=pts, closed=True, role=role, weight="contour",
                layer_hint=hint, depth=-x if depth is None else depth)


def test_front_view_hides_nothing():
    paths = [_limb(-0.6), _limb(0.6)]
    assert len(occlude(paths, "front")) == 2


def test_front_view_preserves_order():
    paths = [_limb(-0.6), _limb(0.6)]
    assert occlude(paths, "front") == paths


def test_side_view_hides_the_far_limb_of_an_overlapping_pair():
    near = _limb(0.6)
    far = _limb(-0.6)
    kept = occlude([near, far], "side")
    assert kept == [near]


def test_side_view_keeps_both_when_they_do_not_overlap():
    a = _limb(0.6, y=-0.9)
    b = _limb(-0.6, y=0.9)
    assert len(occlude([a, b], "side")) == 2


def test_quarter_view_keeps_both_limbs():
    assert len(occlude([_limb(0.6), _limb(-0.6)], "quarter")) == 2


def test_quarter_view_sorts_the_far_limb_first():
    kept = occlude([_limb(0.6), _limb(-0.6)], "quarter")
    assert kept[0].depth > kept[1].depth


def test_a_single_path_is_never_hidden():
    lone = _limb(0.6)
    assert occlude([lone], "side") == [lone]


def test_centre_line_paths_at_equal_depth_do_not_hide_each_other():
    torso = _limb(0.0)
    chest = _limb(0.0, y=0.05)
    assert occlude([torso, chest], "side") == [torso, chest]


def test_garment_paths_occlude_the_same_way_as_body_paths():
    near = _limb(0.6, role="suit", hint="garment")
    far = _limb(-0.6, role="suit", hint="garment")
    assert len(occlude([near, far], "side")) == 1


def test_fx_paths_are_never_hidden():
    near = _limb(0.6, role="glow", hint="fx")
    far = _limb(-0.6, role="glow", hint="fx")
    assert len(occlude([near, far], "side")) == 2


def test_face_paths_are_never_hidden():
    near = _limb(0.1, role="line", hint="face")
    far = _limb(-0.1, role="line", hint="face")
    assert len(occlude([near, far], "side")) == 2


def test_hair_paths_are_never_hidden():
    near = _limb(0.1, role="hair", hint="hair")
    far = _limb(-0.1, role="hair", hint="hair")
    assert len(occlude([near, far], "side")) == 2


def _seam(x, depth):
    pts = (Vec3(x - 0.1, -0.1, 2.9), Vec3(x + 0.1, 0.1, 2.9),
           Vec3(x + 0.1, 0.1, 1.1), Vec3(x - 0.1, -0.1, 1.1))
    return Path(points=pts, closed=False, role="suit.shadow", weight="detail",
                layer_hint="garment", depth=depth)


def test_a_line_on_a_higher_layer_is_not_hidden_by_a_farther_fill_beneath_it():
    panel = _limb(0.0, role="suit", hint="garment", depth=0.2)
    seam = _seam(0.0, depth=0.0)
    assert is_hidden(seam, [panel], "side") is False


def test_a_shadow_seam_is_hidden_by_a_nearer_garment_fill_in_side_view():
    sleeve = _limb(0.0, role="suit", hint="garment", depth=-0.655)
    placket = _seam(0.0, depth=0.0)
    assert is_hidden(placket, [sleeve], "side") is True


def test_a_highlight_overlay_is_hidden_by_a_nearer_fill_in_side_view():
    from dataclasses import replace
    near_leg = _limb(0.0, role="suit", hint="garment", depth=-0.353)
    far_hi = replace(_seam(0.0, depth=0.352), role="skin.hi")
    assert is_hidden(far_hi, [near_leg], "side") is True


def test_a_shade_band_is_never_hidden_by_its_own_fill():
    from dataclasses import replace
    fill = _limb(0.6, role="suit", hint="garment")
    band = replace(fill, role="suit.shadow", depth=fill.depth + 1e-15)
    assert is_hidden(band, [fill], "side") is False


def test_a_base_fill_is_still_not_hidden_by_a_nearer_fill_drawn_beneath_it():
    arm = _limb(0.6)
    sleeve = _limb(-0.6, role="suit", hint="garment")
    assert is_hidden(sleeve, [arm], "side") is False


def test_overlays_are_hidden_by_depth_in_side_view_only():
    sleeve = _limb(0.0, role="suit", hint="garment", depth=-0.655)
    placket = _seam(0.0, depth=0.0)
    assert occlude([placket, sleeve], "front") == [placket, sleeve]
    assert placket in occlude([placket, sleeve], "quarter")


def test_an_open_path_never_occludes():
    seam = _seam(0.6, depth=-0.6)
    far = _limb(-0.6, role="suit.shadow", hint="garment")
    assert is_hidden(far, [seam], "side") is False


def test_a_body_path_is_hidden_by_a_nearer_garment_fill_drawn_above_it():
    blazer = _limb(0.0, role="suit", hint="garment", depth=-0.2)
    far_arm = _limb(-0.6)
    assert is_hidden(far_arm, [blazer], "side") is True


def test_a_garment_fill_is_not_hidden_by_a_nearer_body_fill_drawn_beneath_it():
    arm = _limb(0.6)
    sleeve = _limb(-0.6, role="suit", hint="garment")
    assert is_hidden(sleeve, [arm], "side") is False


def test_a_nearer_inner_garment_never_hides_the_outer_one_drawn_over_it():
    from dataclasses import replace
    shirt = replace(_limb(0.7, role="shirt", hint="garment"), order=1)
    blazer = replace(_limb(0.6, role="suit", hint="garment"), order=4)
    assert is_hidden(blazer, [shirt], "side") is False


def test_an_outer_garment_hides_an_inner_one_even_when_it_sits_farther():
    from dataclasses import replace
    shirt = replace(_limb(0.7, role="shirt", hint="garment"), order=1)
    blazer = replace(_limb(0.6, role="suit", hint="garment"), order=4)
    assert is_hidden(shirt, [blazer], "side") is True


def test_is_hidden_needs_more_than_the_minimum_overlap():
    near = _limb(0.6)
    far = _limb(-0.6)
    assert is_hidden(far, [near], "side") is True
    shifted = _limb(-0.6, y=5.0)
    assert is_hidden(shifted, [near], "side") is False


def test_a_partial_overlap_below_the_minimum_is_not_hidden():
    near = _limb(0.6)
    # shifted by 0.12 of a 0.2-wide limb: 40% overlap, under OVERLAP_MIN
    far = _limb(-0.6, y=0.12)
    assert is_hidden(far, [near], "side") is False


def test_a_seventy_percent_covered_path_stays_visible_in_side_view():
    near = _limb(0.6)
    far = _limb(-0.6, y=0.06)
    assert is_hidden(far, [near], "side") is False


def test_a_ninety_percent_covered_path_is_hidden_in_side_view():
    near = _limb(0.6)
    far = _limb(-0.6, y=0.02)
    assert is_hidden(far, [near], "side") is True


def test_sasha_office_side_keeps_the_trouser_seat_panel():
    import json
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.engine import build_paths
    from pipeline.draw.skeleton import solve_skeleton
    with open("registry/characters/sasha.json", encoding="utf-8") as f:
        cfg = json.load(f)
    hip_z = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", "registry"),
                                           cfg["anatomy"]))["hip.L"].pos.z
    kept = occlude(build_paths(cfg, "office", "side", "registry"), "side")
    seat = [p for p in kept
            if p.role == "suit" and p.layer_hint == "garment" and p.closed
            and abs(min(v.z for v in p.points) - hip_z) < 0.02
            and max(v.z for v in p.points) > 3.5]
    assert len(seat) == 1


def test_the_near_limb_is_never_hidden_by_the_far_one():
    near = _limb(0.6)
    far = _limb(-0.6)
    assert is_hidden(near, [far], "side") is False


def test_overlap_minimum_is_a_fraction_between_zero_and_one():
    assert 0.0 < OVERLAP_MIN < 1.0


def test_occlude_handles_an_empty_list():
    assert occlude([], "side") == []


def test_occlude_is_defined_for_every_view():
    for view in VIEWS:
        assert occlude([_limb(0.6)], view)


def test_an_unknown_view_raises():
    with pytest.raises(ValueError):
        occlude([_limb(0.6)], "back")


def _noisy_pair():
    from dataclasses import replace
    fill = _limb(0.6)
    seam = replace(fill, closed=False, weight="detail", depth=fill.depth + 1e-15)
    return fill, seam


def test_a_fill_never_hides_a_stroke_at_its_own_depth():
    fill, seam = _noisy_pair()
    assert not is_hidden(seam, [fill, seam], "side")


def test_quarter_keeps_the_authored_order_of_paths_at_one_depth():
    fill, seam = _noisy_pair()
    assert occlude([fill, seam], "quarter") == [fill, seam]


def _bbox_covered(path, by, view="side"):
    from pipeline.draw.occlusion import _overlap_fraction
    return _overlap_fraction(path, by, view)


def test_sasha_office_side_drops_the_shirt_seams_the_near_sleeve_covers():
    import json
    from pipeline.draw.engine import build_paths
    with open("registry/characters/sasha.json", encoding="utf-8") as f:
        cfg = json.load(f)
    paths = build_paths(cfg, "office", "side", "registry")
    sleeves = [p for p in paths if p.closed and p.role == "suit" and p.depth < -0.5]
    seams = [p for p in paths if p.role == "shirt.shadow"]
    covered = [s for s in seams if any(_bbox_covered(s, sl) >= 0.80 for sl in sleeves)]
    assert covered, "the near sleeve should cover at least one shirt seam"
    kept = occlude(paths, "side")
    assert not [s for s in covered if s in kept]


def test_sasha_office_side_keeps_the_near_trouser_outseam():
    import json
    from pipeline.draw.engine import build_paths
    with open("registry/characters/sasha.json", encoding="utf-8") as f:
        cfg = json.load(f)
    kept = occlude(build_paths(cfg, "office", "side", "registry"), "side")
    near_outseam = [p for p in kept if p.role == "suit.shadow" and not p.closed
                    and -0.36 < p.depth < -0.34]
    assert len(near_outseam) == 1
