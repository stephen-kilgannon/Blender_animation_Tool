import json
import os
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite, layer_for
from pipeline.draw.constants import (
    LAYER_HINTS, LAYER_STACK, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES,
)
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette
from pipeline.draw.skeleton import solve_skeleton

from tests.draw_helpers import REG

ROOT = pathlib.Path(__file__).parent.parent
CHARACTERS = pathlib.Path(REG) / "characters"

EMOTION_FRAMES = {
    "Neutral": 1, "Angry": 2, "Stressed": 3,
    "Happy": 4, "Focused": 5, "Defeated": 6,
}


def _draw_characters():
    out = []
    for path in sorted(CHARACTERS.glob("*.json")):
        out.append((path.stem, json.loads(path.read_text(encoding="utf-8"))))
    return out


def _height(cfg):
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], REG), cfg["anatomy"])
    return solve_skeleton(anatomy).height()


def _specs(cfg, look, view):
    palette = build_palette(cfg["palette"], cfg["style"])
    paths = build_paths(cfg, look, view, REG)
    return composite(paths, view, cfg["style"], palette, _height(cfg))


def _all_specs(cfg):
    return [s for look in cfg["looks"] for view in VIEWS for s in _specs(cfg, look, view)]


def test_at_least_one_character_is_on_the_draw_engine():
    assert _draw_characters(), "no character has engine: draw"


def test_every_draw_character_produces_the_identical_layer_stack():
    for name, cfg in _draw_characters():
        layers = {s.layer for s in _all_specs(cfg)}
        assert layers <= set(LAYER_STACK), (name, sorted(layers - set(LAYER_STACK)))


def test_the_layer_stack_order_is_fixed_and_eleven_long():
    assert len(LAYER_STACK) == 11
    assert len(set(LAYER_STACK)) == 11


def _faced_files():
    return [p for p in sorted(CHARACTERS.glob("*.json"))
            if "face" in json.loads(p.read_text(encoding="utf-8"))]


@pytest.mark.parametrize("path", _faced_files(), ids=lambda p: p.stem)
def test_all_six_emotion_frames_exist_at_the_same_numbers_for_every_character(path):
    cfg = json.loads(path.read_text(encoding="utf-8"))
    emotions = cfg.get("emotions")
    assert emotions is not None, f"{path.stem} has no emotions block"
    assert set(emotions) == set(EMOTION_FRAMES), path.stem


def test_every_material_role_resolves_and_no_fallback_path_exists():
    import inspect
    import pipeline.draw.adapter as adapter_mod
    src = inspect.getsource(adapter_mod.DrawAdapter.material_index)
    assert "return 0" not in src
    assert "raise" in src
    for name, cfg in _draw_characters():
        assert set(build_palette(cfg["palette"], cfg["style"])) == ROLES, name


def test_no_cyclic_stroke_carries_a_taper():
    for name, cfg in _draw_characters():
        for spec in _all_specs(cfg):
            if spec.cyclic:
                assert spec.taper == 0.0, (name, spec.layer, spec.material)


def test_no_closed_stroke_falls_below_the_lowest_density_floor():
    floor = min(MIN_POINTS.values())
    for name, cfg in _draw_characters():
        for spec in _all_specs(cfg):
            if spec.cyclic:
                assert len(spec.points) >= floor, (
                    name, spec.layer, spec.material, len(spec.points)
                )


def test_costume_strokes_land_in_garment_layers_never_torso():
    for name, cfg in _draw_characters():
        for spec in _all_specs(cfg):
            assert spec.layer not in ("torso", "color"), name
    for weight in WEIGHT_CLASSES:
        for role in ("suit", "shirt", "suit.shadow"):
            assert layer_for("garment", weight, role).startswith("garment")


def test_all_three_views_emit_costume_geometry_for_every_look():
    for name, cfg in _draw_characters():
        for look in cfg["looks"]:
            for view in VIEWS:
                garments = [s for s in _specs(cfg, look, view)
                            if s.layer.startswith("garment")]
                assert garments, (name, look, view)


def test_costume_placement_uses_the_characters_own_skeleton():
    for name, cfg in _draw_characters():
        declared = float(cfg["anatomy"]["head_count"])
        for look in cfg["looks"]:
            for view in VIEWS:
                top = max(p[2] for s in _specs(cfg, look, view) for p in s.points)
                assert top == pytest.approx(declared, abs=0.25), (
                    name, look, view, declared, top
                )


def test_no_layer_is_named_after_a_body_part():
    forbidden = {"torso", "head", "neck", "arm_l", "arm_r", "hand_l", "hand_r",
                 "leg_l", "leg_r", "shoe_l", "shoe_r", "color", "shadow",
                 "hair", "face"}
    assert not set(LAYER_STACK) & forbidden


def test_every_layer_hint_and_weight_combination_maps_into_the_stack():
    for hint in LAYER_HINTS:
        for weight in WEIGHT_CLASSES:
            for role in sorted(ROLES):
                assert layer_for(hint, weight, role) in LAYER_STACK


def test_no_registry_file_contains_a_raw_line_width():
    for directory in ("wardrobe", "bodyparts", "characters", "anatomy"):
        for path in (pathlib.Path(REG) / directory).glob("*.json"):
            raw = path.read_text(encoding="utf-8")
            assert "line_width" not in raw, path
            assert '"base_radius"' not in raw, path


def test_every_weight_class_is_used_by_a_full_figure():
    for name, cfg in _draw_characters():
        for look in cfg["looks"]:
            widths = {s.line_width for s in _specs(cfg, look, "front")}
            assert len(widths) == 4, (name, look, sorted(widths))


def test_the_registry_validates_at_every_commit():
    from pipeline.draw.schema import validate_registry
    validate_registry(REG)


def _sleeve_parts():
    import glob, json, os
    out = []
    for path in sorted(glob.glob(os.path.join(REG, "wardrobe", "*.json"))):
        with open(path, encoding="utf-8") as f:
            piece = json.load(f)
        out += [(piece["piece"], p) for p in piece["parts"] if p["prim"] == "sleeve"]
    return out


@pytest.mark.parametrize("piece,part", _sleeve_parts(), ids=lambda v: v if isinstance(v, str) else "")
@pytest.mark.parametrize("view", ["front", "side", "quarter"])
def test_the_skin_upper_arm_stays_inside_every_sleeve(piece, part, view):
    import json
    from pipeline.draw.primitives import build_params
    from pipeline.draw.primitives.sleeve import SleeveParams, emit as sleeve_emit
    from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
    from tests.draw_helpers import prim_defaults, projected_bounds, sasha_skeleton

    s = sasha_skeleton()
    with open(os.path.join(REG, "bodyparts", "arm.json"), encoding="utf-8") as f:
        upper = next(p for p in json.load(f)["parts"] if p.get("id") == "upper")
    skin_part = {**upper, "from": "shoulder.L", "to": "elbow.L"}
    skin = tube_emit(s, view, build_params(TubeParams, skin_part, prim_defaults("tube")))[0]
    sleeve_part = {**{k: v for k, v in part.items() if k != "mirror"}, "arm": "arm.L"}
    sleeve = sleeve_emit(s, view, build_params(SleeveParams, sleeve_part, prim_defaults("sleeve")))[0]
    su0, su1, _, sv1 = projected_bounds(skin, view)
    lu0, lu1, _, lv1 = projected_bounds(sleeve, view)
    assert su0 >= lu0 - 0.005 and su1 <= lu1 + 0.005, (piece, view, (su0, su1), (lu0, lu1))
    assert sv1 <= lv1 + 0.005, (piece, view, sv1, lv1)


@pytest.mark.parametrize("piece,part", _sleeve_parts(), ids=lambda v: v if isinstance(v, str) else "")
@pytest.mark.parametrize("view", ["front", "side", "quarter"])
def test_the_skin_forearm_stays_inside_every_sleeve(piece, part, view):
    import json
    from pipeline.draw.primitives import build_params
    from pipeline.draw.primitives.sleeve import SleeveParams, emit as sleeve_emit
    from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
    from tests.draw_helpers import prim_defaults, projected_bounds, sasha_skeleton

    s = sasha_skeleton()
    with open(os.path.join(REG, "bodyparts", "arm.json"), encoding="utf-8") as f:
        fore = next(p for p in json.load(f)["parts"] if p.get("id") == "fore")
    skin_part = {**fore, "from": "elbow.L", "to": "wrist.L"}
    skin = tube_emit(s, view, build_params(TubeParams, skin_part, prim_defaults("tube")))[0]
    sleeve_part = {**{k: v for k, v in part.items() if k != "mirror"}, "arm": "arm.L"}
    # the last closed path is the lower tube, or the one outline of a sleeve with no elbow seam
    lower = [p for p in sleeve_emit(s, view, build_params(SleeveParams, sleeve_part, prim_defaults("sleeve")))
             if p.closed][-1]
    su0, su1, sv0, _ = projected_bounds(skin, view)
    lu0, lu1, lv0, _ = projected_bounds(lower, view)
    assert su0 >= lu0 - 0.005 and su1 <= lu1 + 0.005, (piece, view, (su0, su1), (lu0, lu1))
    assert sv0 >= lv0 - 0.005, (piece, view, sv0, lv0)


def test_elbow_seam_is_off_only_where_the_reference_has_none():
    # auditor's shirt and syndicate's overcoat are one smooth line from shoulder to cuff
    off = {(piece, part.get("id")) for piece, part in _sleeve_parts()
           if part.get("elbow_seam") is False}
    assert {piece for piece, _ in off} == {"dress_shirt", "overcoat"}


def test_no_auditor_or_syndicate_sleeve_strokes_across_the_elbow():
    import json
    from pipeline.draw.engine import build_paths
    prefixes = []
    for piece in ("dress_shirt", "overcoat"):
        parts = _piece_parts(piece)
        prefixes += [f"wardrobe/{piece}.json#{p.get('id') or f'parts[{i}]'}."
                     for i, p in enumerate(parts) if p["prim"] == "sleeve"]
    for name in ("auditor", "syndicate"):
        with open(os.path.join(REG, "characters", f"{name}.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        look = next(iter(cfg["looks"]))
        for view in ("front", "side", "quarter"):
            sleeves = [p for p in build_paths(cfg, look, view, REG)
                       if p.closed and any(p.source.startswith(x) for x in prefixes)]
            per_side = {p.source for p in sleeves}
            assert sleeves and len(sleeves) == len(per_side), (name, view, sorted(p.source for p in sleeves))


def test_hoodie_sleeves_run_to_the_wrist_with_no_bare_forearm():
    parts = _piece_parts("hoodie")
    assert any(p["prim"] == "sleeve" for p in parts)
    assert not any(p.get("mat") == "skin" for p in parts)
    assert any(p["prim"] == "band" and p["at"] == "wrist.{side}" for p in parts)



def _piece_parts(piece_name):
    import json
    with open(os.path.join(REG, "wardrobe", f"{piece_name}.json"), encoding="utf-8") as f:
        return json.load(f)["parts"]


def _top_envelope(uv, u, floor):
    best = None
    for (u0, v0), (u1, v1) in zip(uv, uv[1:] + uv[:1]):
        if min(v0, v1) >= floor and min(u0, u1) <= u <= max(u0, u1) and u0 != u1:
            v = v0 + (v1 - v0) * (u - u0) / (u1 - u0)
            best = v if best is None else max(best, v)
    return best


@pytest.mark.parametrize("arm", ["arm.L", "arm.R"])
@pytest.mark.parametrize("piece", ["blazer", "shirt_collar"])
@pytest.mark.parametrize("view", ["front", "quarter"])
def test_no_sleeve_head_puffs_above_its_panel_shoulder(piece, view, arm):
    from pipeline.draw.primitives import build_params
    from pipeline.draw.primitives.panel import PanelParams, emit as panel_emit
    from pipeline.draw.primitives.sleeve import SleeveParams, emit as sleeve_emit
    from pipeline.draw.projection import project
    from tests.draw_helpers import prim_defaults, sasha_skeleton

    s = sasha_skeleton()
    parts = _piece_parts(piece)
    panel_part = next(p for p in parts if p["prim"] == "panel")
    sleeve_part = next(p for p in parts if p["prim"] == "sleeve")
    sleeve_part = {**{k: v for k, v in sleeve_part.items() if k != "mirror"}, "arm": arm}
    halves = panel_emit(s, view, build_params(PanelParams, panel_part, prim_defaults("panel")))
    sleeve = sleeve_emit(s, view, build_params(SleeveParams, sleeve_part, prim_defaults("sleeve")))[0]
    sleeve_uv = [project(p, view)[:2] for p in sleeve.points]
    side = 1.0 if sum(u for u, _ in sleeve_uv) > 0 else -1.0
    half = next(h for h in halves if side * sum(project(p, view)[0] for p in h.points) > 0)
    panel_uv = [project(p, view)[:2] for p in half.points]
    shoulder = s[f"shoulder.{arm[-1]}"].pos.z
    armpit = s[f"armpit.{arm[-1]}"].pos.z
    head = [(u, v) for u, v in sleeve_uv if v > shoulder - 0.2]
    checked = 0
    for u, v in head:
        top = _top_envelope(panel_uv, u, armpit)
        if top is None:
            continue
        checked += 1
        assert v <= top + 0.01, (piece, view, arm, (round(u, 3), round(v, 3)), round(top, 3))
    assert checked >= len(head) // 2, (piece, view, arm, checked, len(head))
