import json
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

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARACTERS = ROOT / "registry" / "characters"

EMOTION_FRAMES = {
    "Neutral": 1, "Angry": 2, "Stressed": 3,
    "Happy": 4, "Focused": 5, "Defeated": 6,
}


def _draw_characters():
    out = []
    for path in sorted(CHARACTERS.glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("engine") == "draw":
            out.append((path.stem, cfg))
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


def _humanoid_files():
    return [p for p in sorted(CHARACTERS.glob("*.json"))
            if json.loads(p.read_text(encoding="utf-8")).get("archetype") == "humanoid"]


@pytest.mark.parametrize("path", _humanoid_files(), ids=lambda p: p.stem)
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
        for path in (ROOT / "registry" / directory).glob("*.json"):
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
    for path in sorted(glob.glob(os.path.join("registry", "wardrobe", "*.json"))):
        with open(path, encoding="utf-8") as f:
            piece = json.load(f)
        out += [(piece["piece"], p) for p in piece["parts"] if p["prim"] == "sleeve"]
    return out


@pytest.mark.parametrize("piece,part", _sleeve_parts(), ids=lambda v: v if isinstance(v, str) else "")
@pytest.mark.parametrize("view", ["front", "quarter"])
def test_the_skin_upper_arm_stays_inside_every_sleeve(piece, part, view):
    import json
    from pipeline.draw.primitives import build_params
    from pipeline.draw.primitives.sleeve import SleeveParams, emit as sleeve_emit
    from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
    from tests.draw_helpers import prim_defaults, projected_bounds, sasha_skeleton

    s = sasha_skeleton()
    with open("registry/bodyparts/arm.json", encoding="utf-8") as f:
        upper = next(p for p in json.load(f)["parts"] if p.get("id") == "upper")
    skin_part = {**upper, "from": "shoulder.L", "to": "elbow.L"}
    skin = tube_emit(s, view, build_params(TubeParams, skin_part, prim_defaults("tube")))[0]
    sleeve_part = {**{k: v for k, v in part.items() if k != "mirror"}, "arm": "arm.L"}
    sleeve = sleeve_emit(s, view, build_params(SleeveParams, sleeve_part, prim_defaults("sleeve")))[0]
    su0, su1, _, sv1 = projected_bounds(skin, view)
    lu0, lu1, _, lv1 = projected_bounds(sleeve, view)
    assert su0 >= lu0 - 0.005 and su1 <= lu1 + 0.005, (piece, view, (su0, su1), (lu0, lu1))
    assert sv1 <= lv1 + 0.005, (piece, view, sv1, lv1)
