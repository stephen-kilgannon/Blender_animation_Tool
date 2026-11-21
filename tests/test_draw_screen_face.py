import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pipeline.character.domain.character_schema import validate_character
from pipeline.draw.constants import EMOTION_FRAME_MAP, EMOTIONS, VIEWS
from pipeline.draw.engine import build_paths, emotion_cfg
from pipeline.draw.face import load_screen_glyph, screen_glyph_parts
from pipeline.draw.schema import validate_registry
from scripts.regen_golden import serialise

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "golden" / "draw"
ALL_GLYPHS = sorted(p.stem for p in (ROOT / "registry" / "screens").glob("*.json"))
# steve's CRT glyphs are named after the emotions; other screens (enforcer's visor) prefix theirs
GLYPHS = [g for g in ALL_GLYPHS if "_" not in g]
VISOR_GLYPHS = [g for g in ALL_GLYPHS if g.startswith("visor_")]


def _steve():
    return json.loads((ROOT / "registry" / "characters" / "steve.json").read_text(encoding="utf-8"))


def _crt():
    return json.loads((ROOT / "registry" / "wardrobe" / "crt_head.json").read_text(encoding="utf-8"))["parts"]


def _screen():
    return next(p for p in _crt() if p.get("id") == "screen")


def test_the_six_glyphs_exist():
    assert set(GLYPHS) == {e.lower() for e in EMOTIONS}


def test_the_glyph_files_validate():
    validate_registry()


@pytest.mark.parametrize("glyph", GLYPHS)
def test_each_glyph_inside_screen_panel(glyph):
    screen = _screen()
    doc = load_screen_glyph(glyph)
    assert doc["rects"]
    for r in doc["rects"]:
        assert abs(r["du"]) + r["w"] / 2 <= screen["w"] / 2, (glyph, r)
        assert abs(r["dv"]) + r["h"] / 2 <= screen["h"] / 2, (glyph, r)


def test_glyph_parts_sit_on_the_screen():
    screen = _screen()
    slot = next(p for p in _crt() if p.get("prim") == "glyphs")
    parts = screen_glyph_parts(screen, slot, {"rects": [{"du": 0.1, "dv": -0.05, "w": 0.04, "h": 0.03, "mat": "iris"}]})
    assert parts == [{"prim": "patch", "anchor": screen["anchor"], "kind": "welt",
                      "du": screen["du"] + 0.1, "dv": screen["dv"] - 0.05, "w": 0.04, "h": 0.03,
                      "mat": "iris", "weight": slot["weight"], "layer_hint": slot["layer_hint"]}]


def test_glyph_slot_views_carry_to_its_patches():
    slot = {"prim": "glyphs", "of": "screen", "default": "x", "mat": "glow", "weight": "detail",
            "layer_hint": "fx", "views": ["front", "quarter"]}
    parts = screen_glyph_parts(_screen(), slot, {"rects": [{"du": 0.0, "dv": 0.0, "w": 0.04, "h": 0.03}]})
    assert parts[0]["views"] == ["front", "quarter"]


def test_the_six_visor_glyphs_exist():
    assert set(VISOR_GLYPHS) == {f"visor_{e.lower()}" for e in EMOTIONS}


def _visor():
    doc = json.loads((ROOT / "registry" / "wardrobe" / "helmet_visor.json").read_text(encoding="utf-8"))
    return next(p for p in doc["parts"] if p.get("id") == "visor")


@pytest.mark.parametrize("glyph", VISOR_GLYPHS)
def test_each_visor_glyph_inside_the_visor(glyph):
    pts = _visor()["pts"]["front"]
    us, vs = [p[0] for p in pts], [p[1] for p in pts]
    for r in load_screen_glyph(glyph)["rects"]:
        assert min(us) <= r["du"] - r["w"] / 2 and r["du"] + r["w"] / 2 <= max(us), (glyph, r)
        assert min(vs) <= r["dv"] - r["h"] / 2 and r["dv"] + r["h"] / 2 <= max(vs), (glyph, r)


def test_unknown_glyph_lists_known():
    with pytest.raises(KeyError) as exc:
        load_screen_glyph("grumpy")
    assert "neutral" in str(exc.value)


def _front(cfg):
    return serialise(build_paths(cfg, next(iter(cfg["looks"])), "front"))


def test_glyphs_differ_per_emotion():
    cfg = _steve()
    assert all(cfg["emotions"][e]["screen"] == e.lower() for e in EMOTIONS)
    drawn = {e: json.dumps(_front(emotion_cfg(cfg, e))) for e in EMOTIONS}
    assert len(set(drawn.values())) == 6
    rects = {g: json.dumps(load_screen_glyph(g)["rects"]) for g in GLYPHS}
    assert len(set(rects.values())) == 6


@pytest.mark.parametrize("view", VIEWS)
def test_steve_neutral_turnaround_golden_unchanged(view):
    golden = json.loads((GOLDEN / f"steve_default_{view}.json").read_text(encoding="utf-8"))
    assert serialise(build_paths(_steve(), "default", view)) == golden


def test_steve_emotion_frames_draw_their_glyph():
    from pipeline.character.infrastructure import assemble_characters as ac
    adapter = MagicMock()
    adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
    with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
        ac._draw_engine_looks(MagicMock(), _steve(), "registry")
    by_frame = {}
    for c in adapter.apply.call_args_list:
        by_frame.setdefault(c.args[0]["frame"], []).extend(c.args[1])
    assert len({repr(by_frame[EMOTION_FRAME_MAP[e]]) for e in EMOTIONS}) == 6


def test_bot_emotions_accept_screen_and_pose():
    cfg = _steve()
    cfg["emotions"]["Happy"]["pose"] = {"targets": {"head": {"anchor": "head", "dv": 0.05}}}
    validate_character("steve", cfg)


def test_bot_emotion_with_face_transform_rejected():
    cfg = _steve()
    cfg["emotions"]["Angry"]["mouth"] = {"shape": "frown"}
    with pytest.raises(ValueError):
        validate_character("steve", cfg)
