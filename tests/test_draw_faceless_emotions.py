import copy
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pipeline.character.domain.character_schema import validate_character
from pipeline.draw.constants import EMOTION_FRAME_MAP, EMOTIONS
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette, glow_hex

ROOT = Path(__file__).resolve().parent.parent
FACELESS = ["cryptolocker", "enforcer"]


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _pose_only(name):
    cfg = _cfg(name)
    cfg["emotions"] = {e: {"pose": {"targets": {"head": {"anchor": "head", "dv": -0.01 * i}}}}
                       for i, e in enumerate(EMOTIONS)}
    cfg["emotions"]["Neutral"] = {}
    return cfg


@pytest.mark.parametrize("name", FACELESS)
def test_faceless_emotions_accept_pose_only(name):
    validate_character(name, _pose_only(name))


def test_faceless_emotions_accept_glow():
    cfg = _pose_only("enforcer")
    cfg["emotions"]["Angry"]["glow"] = 1.6
    validate_character("enforcer", cfg)


def test_faceless_emotions_accept_screen():
    cfg = _pose_only("enforcer")
    cfg["emotions"]["Angry"]["screen"] = "visor_angry"
    validate_character("enforcer", cfg)


def test_faceless_emotion_with_face_transform_rejected():
    cfg = _pose_only("enforcer")
    cfg["emotions"]["Angry"]["brow.L"] = {"dv": 0.1}
    with pytest.raises(ValueError):
        validate_character("enforcer", cfg)


def test_glow_outside_its_range_rejected():
    cfg = _pose_only("enforcer")
    cfg["emotions"]["Angry"]["glow"] = 2.5
    with pytest.raises(ValueError):
        validate_character("enforcer", cfg)


def test_a_face_still_requires_emotions():
    cfg = _cfg("sasha")
    del cfg["emotions"]
    with pytest.raises(ValueError):
        validate_character("sasha", cfg)


@pytest.mark.parametrize("name", FACELESS)
def test_a_faceless_emotion_draws_no_face(name):
    cfg = _pose_only(name)
    assert build_paths(cfg, next(iter(cfg["looks"])), "front", emotion="Angry") == []


def _adapter_for(cfg):
    from pipeline.character.infrastructure import assemble_characters as ac
    adapter = MagicMock()
    adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
    with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
        ac._draw_engine_looks(MagicMock(), cfg, "registry")
    return adapter


@pytest.mark.parametrize("name", FACELESS)
def test_faceless_emotion_frames_built(name):
    adapter = _adapter_for(_cfg(name))
    frames = {c.args[0]["frame"] for c in adapter.apply.call_args_list}
    assert {EMOTION_FRAME_MAP[e] for e in EMOTIONS} <= frames


@pytest.mark.parametrize("name", FACELESS)
def test_faceless_emotions_are_posed_distinctly(name):
    cfg = _cfg(name)
    assert all("pose" in cfg["emotions"][e] for e in EMOTIONS if e != "Neutral")
    adapter = _adapter_for(cfg)
    by_frame = {}
    for c in adapter.apply.call_args_list:
        by_frame.setdefault(c.args[0]["frame"], []).extend(c.args[1])
    assert len({repr(by_frame[EMOTION_FRAME_MAP[e]]) for e in EMOTIONS}) == 6


def test_glow_hex_scales_toward_black_and_white():
    assert glow_hex("#DC143C", 1.0) == "#DC143C"
    assert glow_hex("#DC143C", 2.0) == "#FFFFFF"
    assert glow_hex("#DC143C", 0.0) == "#000000"


def test_enforcer_glow_varies_by_emotion():
    cfg = _cfg("enforcer")
    base = build_palette(cfg["palette"], cfg["style"])["glow"]
    adapter = _adapter_for(cfg)
    keyed = {c.args[2]: c.args[3] for c in adapter.key_role_colour.call_args_list if c.args[1] == "glow"}
    for emotion in EMOTIONS:
        factor = cfg["emotions"][emotion].get("glow", 1.0)
        assert keyed[EMOTION_FRAME_MAP[emotion]] == glow_hex(base, factor), emotion
    assert keyed[EMOTION_FRAME_MAP["Angry"]] != keyed[EMOTION_FRAME_MAP["Defeated"]]
    after = max(EMOTION_FRAME_MAP.values()) + 1
    assert keyed[after] == base


def test_no_glow_keys_without_emotion_glow():
    adapter = _adapter_for(_cfg("sasha"))
    assert adapter.key_role_colour.call_count == 0
