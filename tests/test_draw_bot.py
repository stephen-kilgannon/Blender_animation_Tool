import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite, line_width_for
from pipeline.draw.constants import LAYER_STACK, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths, load_bodypart, load_wardrobe
from pipeline.draw.palette import build_palette
from pipeline.draw.primitives import emit_part
from pipeline.draw.projection import project
from pipeline.draw.schema import validate
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
BOT_BODYPARTS = ("chassis", "claw", "wheel")
BOT_PIECES = ("crt_head", "box_torso", "claw_arms", "wheel_base", "antenna",
              "chest_display", "stickers")


def _cfg(name):
    return json.loads(
        (ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _steve():
    return _cfg("steve")


def _height(cfg):
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], REG), cfg["anatomy"])
    return solve_skeleton({**anatomy, "pose": cfg.get("pose", {})}).height()


def _skeleton(cfg):
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], REG), cfg["anatomy"])
    return solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})


def _specs(view):
    cfg = _steve()
    palette = build_palette(cfg["palette"], cfg["style"])
    return composite(build_paths(cfg, "default", view, REG), view,
                     cfg["style"], palette, _height(cfg))


def test_the_bot_archetype_file_exists_and_validates():
    doc = load_anatomy("bot", REG)
    assert doc["archetype"] == "bot"
    validate("anatomy", doc, "bot", REG)


def test_the_bot_archetype_declares_no_face_features():
    assert load_anatomy("bot", REG)["features"] == []


def test_the_bot_bodyparts_are_chassis_claw_and_wheel():
    assert set(load_anatomy("bot", REG)["bodyparts"]) == set(BOT_BODYPARTS)


@pytest.mark.parametrize("name", BOT_BODYPARTS)
def test_each_bot_bodypart_validates_and_names_itself(name):
    doc = load_bodypart(name, REG)
    assert doc["part"] == name
    validate("bodypart", doc, name, REG)


@pytest.mark.parametrize("piece", BOT_PIECES)
def test_each_bot_wardrobe_piece_validates(piece):
    validate("wardrobe", load_wardrobe(piece, REG), piece, REG)


def test_steve_validates_against_the_character_schema():
    validate("character", _steve(), "steve", REG)


def test_steve_is_on_the_draw_engine_as_a_bot():
    cfg = _steve()
    assert cfg["engine"] == "draw"
    assert cfg["archetype"] == "bot"


def test_steve_declares_no_emotions_block():
    assert "emotions" not in _steve()


def test_steve_declares_no_face_block():
    assert "face" not in _steve()


def test_steve_has_a_palette_dict_not_a_top_level_colors_block():
    cfg = _steve()
    assert isinstance(cfg["palette"], dict)
    assert "colors" not in cfg, (
        "the top-level colors block was spec 4.2's fourth colour source"
    )


def test_steve_resolves_every_palette_role():
    cfg = _steve()
    assert set(build_palette(cfg["palette"], cfg["style"])) == ROLES


def test_steve_solves_to_a_valid_skeleton():
    cfg = _steve()
    s = _skeleton(cfg)
    assert s["crown"].pos.z <= float(cfg["anatomy"]["head_count"])
    assert min(j.pos.z for j in s.joints.values()) == pytest.approx(0.0)
    for joint in s.joints.values():
        assert joint.girth.w > 0 and joint.girth.d > 0, joint.name


def test_the_single_gyro_wheel_sits_on_the_midline():
    s = _skeleton(_steve())
    assert s["ankle.R"].pos.x == pytest.approx(0.0)
    assert s["ankle.L"].pos.x == pytest.approx(0.0)


def test_steve_uses_the_same_eleven_layer_stack():
    for view in VIEWS:
        layers = {s.layer for s in _specs(view)}
        assert layers <= set(LAYER_STACK), sorted(layers)


def test_steve_emits_in_every_view():
    for view in VIEWS:
        assert _specs(view), view


def test_steve_emits_chassis_on_the_body_layers():
    for view in VIEWS:
        assert [s for s in _specs(view) if s.layer.startswith("body")], view


def test_steve_emits_no_face_paths():
    for view in VIEWS:
        assert not [s for s in _specs(view) if s.layer.startswith("face")]


def test_steve_emits_the_screen_expression_on_the_fx_layer_over_a_glow_inside_the_head():
    s = _skeleton(_steve())
    specs = _specs("front")

    def in_head(p):
        return all(s["chin"].pos.z < pt[2] < s["crown"].pos.z for pt in p.points)

    # the glow is under fx so the contour-weight screen cannot paint over the detail-weight emoticon
    assert [p for p in specs if p.material == "GP.Glow" and in_head(p)]
    assert [p for p in specs if p.layer == "fx" and in_head(p)]


def test_steve_uses_every_weight_class():
    widths = {s.line_width for s in _specs("front")}
    assert len(widths) == len(WEIGHT_CLASSES), sorted(widths)


def test_no_cyclic_stroke_carries_a_taper():
    for view in VIEWS:
        for spec in _specs(view):
            if spec.cyclic:
                assert spec.taper == 0.0, spec.material


# the weight system is a fraction of figure height, so a shorter figure needs a larger
# fraction to draw the same absolute stroke when it shares a shot with a humanoid
def test_steve_reads_at_a_comparable_stroke_weight_to_a_humanoid():
    steve, sasha = _steve(), _cfg("sasha")
    steve_w = line_width_for("silhouette", steve["style"], _height(steve))
    sasha_w = line_width_for("silhouette", sasha["style"], _height(sasha))
    assert abs(steve_w - sasha_w) <= 4, (steve_w, sasha_w)
    assert steve["style"]["base_radius_frac"] > sasha["style"]["base_radius_frac"]


def test_a_bot_declaring_an_emotions_block_fails_validation():
    cfg = _steve()
    cfg["emotions"] = {e: {} for e in ("Neutral", "Angry", "Stressed", "Happy",
                                         "Focused", "Defeated")}
    with pytest.raises(ValueError):
        validate("character", cfg, "steve", REG)


def test_a_bot_declaring_a_face_block_fails_validation():
    cfg = _steve()
    cfg["face"] = _cfg("sasha")["face"]
    with pytest.raises(ValueError):
        validate("character", cfg, "steve", REG)


@pytest.mark.parametrize("block", ["face", "emotions"])
def test_a_humanoid_draw_character_still_requires_its_face_and_emotions(block):
    cfg = _cfg("sasha")
    del cfg[block]
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_the_bot_and_humanoid_stacks_have_not_forked():
    assert len(LAYER_STACK) == 11
    sasha = _cfg("sasha")
    sasha_palette = build_palette(sasha["palette"], sasha["style"])
    steve_palette = build_palette(_steve()["palette"], _steve()["style"])
    assert set(sasha_palette) == set(steve_palette) == ROLES


def _widened(cfg, factor):
    cfg = json.loads(json.dumps(cfg))
    girths = cfg["anatomy"]["girths"]
    for joint in ("neck", "chest", "waist", "hip"):
        girths[joint] = [g * factor for g in girths[joint]]
    return cfg


def _piece_points(cfg, piece, view):
    skeleton = _skeleton(cfg)
    defaults = load_anatomy("bot", REG)["primitive_defaults"]
    emitted, out = {}, []
    for part in load_wardrobe(piece, REG)["parts"]:
        for p in emit_part(skeleton, view, part, defaults, emitted=emitted):
            out += list(p.points)
    return out


def _extent(points, view):
    us = [project(v, view)[0] for v in points]
    return max(us) - min(us)


# cryptolocker reuses these on its own chassis, so they must size and sit by the
# skeleton's girths rather than by steve's numbers
@pytest.mark.parametrize("view", VIEWS)
def test_box_torso_scales_with_the_bots_own_chassis_girths(view):
    cfg = _steve()
    narrow = _extent(_piece_points(cfg, "box_torso", view), view)
    wide = _extent(_piece_points(_widened(cfg, 1.5), "box_torso", view), view)
    assert wide == pytest.approx(narrow * 1.5, rel=0.02)


@pytest.mark.parametrize("factor", [1.0, 1.5])
def test_chest_display_sits_on_the_front_of_whatever_chassis_it_is_given(factor):
    cfg = _widened(_steve(), factor)
    depth = _skeleton(cfg)["chest"].girth.d
    points = _piece_points(cfg, "chest_display", "front")
    assert points
    assert min(v.y for v in points) == pytest.approx(-depth, abs=0.05 * depth)
