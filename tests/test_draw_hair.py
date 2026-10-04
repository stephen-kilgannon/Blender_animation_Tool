import json
import pathlib
import sys

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite, layer_for
from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths, resolve_bodypart
from pipeline.draw.palette import build_palette
from pipeline.draw.schema import validate
from pipeline.draw.types import Path

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )


def _hair_doc():
    return json.loads(
        (ROOT / "registry" / "bodyparts" / "hair.json").read_text(encoding="utf-8")
    )


def _hair_paths(view="front", cfg=None):
    return [p for p in build_paths(cfg or _cfg(), "office", view, REG)
            if p.layer_hint == "hair"]


def _specs(view="front"):
    cfg = _cfg()
    return composite(build_paths(cfg, "office", view, REG), view, cfg["style"],
                     build_palette(cfg["palette"], cfg["style"]), 6.0)


def _with_part(cfg, part, **values):
    out = dict(cfg)
    parts = cfg["hair"]["parts"]
    out["hair"] = {**cfg["hair"], "parts": {**parts, part: {**parts[part], **values}}}
    return out


def test_the_hair_bodypart_file_exists_and_validates():
    validate("bodypart", _hair_doc(), "hair", REG)


def test_hair_is_in_the_archetype_bodyparts_list():
    assert "hair" in load_anatomy("humanoid", REG)["bodyparts"]


def test_sasha_validates():
    validate("character", _cfg(), "sasha", REG)


def test_the_cap_model_keys_are_rejected_by_schema():
    cfg = _cfg()
    cfg["hair"]["cap_top_z"] = 5.05
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "cap_top_z" in str(exc.value)


@pytest.mark.parametrize("key", ["mode", "cap_bottom_z", "cap_half_w",
                                 "highlight_pts", "color", "colour"])
def test_every_cap_model_key_and_a_duplicate_hair_colour_is_rejected(key):
    cfg = _cfg()
    cfg["hair"][key] = "#3D2B1A"
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_the_hair_block_is_a_part_list():
    parts = _cfg()["hair"]["parts"]
    assert set(parts) <= {"mass", "fringe", "strand", "shadow", "highlight"}
    assert "mass" in parts


def test_hair_emits_paths():
    assert _hair_paths()


def test_hair_emits_in_every_view():
    for view in VIEWS:
        assert _hair_paths(view), view


def test_hair_uses_only_the_hair_roles():
    assert {p.role for p in _hair_paths()} <= {"hair", "hair.shadow", "hair.hi"}


@pytest.mark.parametrize("view", VIEWS)
def test_the_mass_lands_behind_the_head_and_the_fringe_in_front(view):
    layers = {s.layer for s in _specs(view) if s.material.startswith("GP.Hair")}
    assert "back_hair" in layers
    assert "front_hair" in layers


def test_the_mass_and_its_outline_shadow_are_both_on_the_back_layer():
    doc = _hair_doc()
    mass = next(p for p in doc["parts"] if p.get("id") == "mass")
    seams = [p for p in doc["parts"] if p.get("path_of") == "mass"]
    assert mass["sub_layer"] == "back"
    assert seams and all(p["sub_layer"] == "back" for p in seams)


def test_layer_for_routes_the_sub_layer():
    assert layer_for("hair", "silhouette", "hair", "back") == "back_hair"
    assert layer_for("hair", "contour", "hair", "front") == "front_hair"
    assert layer_for("hair", "contour", "hair") == "front_hair"


def test_an_unknown_sub_layer_raises():
    with pytest.raises(KeyError) as exc:
        layer_for("hair", "contour", "hair", "middle")
    assert "middle" in str(exc.value) and "back" in str(exc.value)


def test_a_path_defaults_to_no_sub_layer():
    p = Path(points=(), closed=True, role="hair", weight="contour",
             layer_hint="hair", depth=0.0)
    assert p.sub_layer == ""


def test_the_mass_is_emitted_before_the_head():
    paths = build_paths(_cfg(), "office", "front", REG)
    first_hair = next(i for i, p in enumerate(paths) if p.layer_hint == "hair")
    first_body = next(i for i, p in enumerate(paths) if p.layer_hint == "body")
    assert first_hair < first_body


def test_hair_geometry_scales_with_the_hair_block_not_a_fixed_z():
    def span(c):
        us = [v.x for p in _hair_paths(cfg=c) for v in p.points]
        return max(us) - min(us)

    assert span(_with_part(_cfg(), "mass", width=1.60)) > span(
        _with_part(_cfg(), "mass", width=0.80))


def test_hair_scales_in_head_units():
    cfg = _cfg()
    mass = next(p for p in _hair_paths(cfg=cfg) if p.sub_layer == "back" and p.closed)
    half = max(abs(v.x) for v in mass.points)
    authored = max(abs(du) for du, _ in next(
        p for p in _hair_doc()["parts"] if p.get("id") == "mass")["pts"]["front"])
    want = authored * cfg["hair"]["parts"]["mass"]["width"] * cfg["hair"]["volume"]
    assert half == pytest.approx(want, rel=0.05)


def test_hair_scales_with_head_count_rather_than_an_absolute_coordinate():
    cfg = _cfg()
    tall = dict(cfg)
    tall["anatomy"] = {**cfg["anatomy"], "head_count": 7.5}

    def top(c):
        return max(v.z for p in _hair_paths(cfg=c) for v in p.points)

    assert top(tall) > top(cfg), (
        "the old cap_top_z was an absolute coordinate and only worked at "
        "head_count 6.0"
    )


def test_a_missing_hair_value_raises_naming_it():
    cfg = _cfg()
    del cfg["hair"]["parts"]["fringe"]["sweep"]
    with pytest.raises(KeyError) as exc:
        build_paths(cfg, "office", "front", REG)
    assert "hair.parts.fringe.sweep" in str(exc.value)


def test_the_fringe_side_mirrors_the_sweep():
    left = _hair_paths(cfg=_with_part(_cfg(), "fringe", side="L"))
    right = _hair_paths(cfg=_with_part(_cfg(), "fringe", side="R"))
    front = [i for i, p in enumerate(left) if p.sub_layer == "front"]
    assert front
    for i in front:
        mean_l = sum(v.x for v in left[i].points) / len(left[i].points)
        mean_r = sum(v.x for v in right[i].points) / len(right[i].points)
        assert mean_r == pytest.approx(-mean_l, abs=1e-9)


def test_an_unknown_fringe_side_raises():
    cfg = _with_part(_cfg(), "fringe", side="up")
    with pytest.raises(ValueError) as exc:
        build_paths(cfg, "office", "front", REG)
    assert "up" in str(exc.value)


def _eyes(cfg):
    from pipeline.draw.face import face_anchors
    from pipeline.draw.skeleton import solve_skeleton
    s = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", REG),
                                       cfg["anatomy"]))
    anchors = face_anchors(s, cfg["face"])
    return anchors["eye.L"], anchors["eye.R"]


def test_hair_does_not_cover_the_eyes():
    cfg = _cfg()
    eye_z = _eyes(cfg)[0].z
    front = [p for p in _hair_paths() if p.sub_layer != "back"]
    for path in front:
        lowest = min(v.z for v in path.points)
        assert lowest > eye_z - 0.02, (
            f"a front-hair part reaches below the eye line ({lowest} vs "
            f"{eye_z}); hair frames the face, it does not cover it"
        )


EYE_CLEARANCE = 0.06


def _inside(pt, poly):
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


# off-front a bob's near side hangs past the eye line to the jaw, behind the eye, so
# there the test is that no front-hair fill reaches the eye itself
@pytest.mark.parametrize("view", VIEWS)
def test_no_front_hair_fill_reaches_an_eye_in_any_view(view):
    from pipeline.draw.projection import project
    cfg = _cfg()
    fills = [p for p in _hair_paths(view) if p.sub_layer == "front" and p.closed]
    assert fills
    for eye in _eyes(cfg):
        u, v, _ = project(eye, view)
        probes = [(u + du, v + dv) for du in (-EYE_CLEARANCE, 0.0, EYE_CLEARANCE)
                  for dv in (-EYE_CLEARANCE, 0.0, EYE_CLEARANCE)]
        for path in fills:
            poly = [project(p, view)[:2] for p in path.points]
            covered = [pt for pt in probes if _inside(pt, poly)]
            assert not covered, (view, path.role, covered)


def test_a_strand_count_of_zero_emits_no_strands():
    assert _cfg()["hair"]["parts"]["strand"]["count"] == 0
    assert not [p for p in _hair_doc()["parts"] if p.get("id") == "strand"]


def test_resolved_hair_parts_carry_no_engine_only_keys():
    for part in _hair_doc()["parts"]:
        spec = resolve_bodypart("hair", part, _cfg())
        assert "scale_from" not in spec and "side_from" not in spec


def test_goldens_record_the_hair_sub_layer_and_nothing_else_gains_the_key():
    sys.path.insert(0, str(ROOT / "scripts"))
    from regen_golden import serialise
    rows = serialise(build_paths(_cfg(), "office", "front", REG))
    tagged = [r for r in rows if "sub_layer" in r]
    assert {r["sub_layer"] for r in tagged} == {"back", "front"}
    assert all(r["layer_hint"] == "hair" for r in tagged)


@pytest.mark.parametrize("view", VIEWS)
def test_hair_never_hides_the_skull_it_frames(view):
    from pipeline.draw.occlusion import occlude
    paths = build_paths(_cfg(), "office", view, REG)
    skull = next(p for p in paths if p.layer_hint == "body" and p.weight == "silhouette"
                 and p.role == "skin")
    assert skull in occlude(paths, view), (
        f"{view}: a hair fill hid the skull; hair overlays part of the head, so it "
        f"must never count as an occluder"
    )


def test_no_open_hair_stroke_strays_outside_the_hair_outline():
    paths = _hair_paths("front")
    outline = next(p for p in paths if p.closed and p.weight == "silhouette")
    lo = min(q.x for q in outline.points) - 0.01
    hi = max(q.x for q in outline.points) + 0.01
    strays = [p for p in paths if not p.closed
              and any(q.x < lo or q.x > hi for q in p.points)]
    assert not strays, (
        f"open hair strokes outside the outline's x range [{lo:.3f}, {hi:.3f}]: "
        f"{[(p.role, min(q.x for q in p.points), max(q.x for q in p.points)) for p in strays]}"
    )
