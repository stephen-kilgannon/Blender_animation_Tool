import copy
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pipeline.character.domain.sprite_framing import (
    character_cameras, chin_z, frame_bounds, framing_specs,
)
from pipeline.draw.constants import EMOTION_FRAME_MAP, EMOTIONS
from pipeline.draw.engine import build_paths, emotion_cfg
from scripts.regen_golden import serialise

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "golden" / "draw"
FACED = ["sasha", "trevor", "neil", "lynx", "auditor", "syndicate"]


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _head_drop(dv):
    return {"targets": {j: {"anchor": j, "dv": dv} for j in ("crown", "head", "chin")}}


def _unposed(cfg):
    cfg = copy.deepcopy(cfg)
    for emotion in cfg.get("emotions", {}).values():
        emotion.pop("pose", None)
    return cfg


def test_emotion_pose_moves_joint():
    cfg = _unposed(_cfg("sasha"))
    look = next(iter(cfg["looks"]))
    still = build_paths(cfg, look, "front", emotion="Defeated")
    cfg["emotions"]["Defeated"]["pose"] = _head_drop(-0.1)
    posed = build_paths(cfg, look, "front", emotion="Defeated")

    assert len(posed) == len(still)
    for a, b in zip(still, posed):
        for p, q in zip(a.points, b.points):
            assert q.x == pytest.approx(p.x, abs=1e-6)
            assert q.z == pytest.approx(p.z - 0.1, abs=1e-6)


def test_emotion_pose_merges_joint_by_joint_over_the_base_pose():
    cfg = _unposed(_cfg("auditor"))
    cfg["emotions"]["Defeated"]["pose"] = _head_drop(-0.05)
    posed = emotion_cfg(cfg, "Defeated")

    targets = posed["pose"]["targets"]
    assert targets["wrist.L"] == cfg["pose"]["targets"]["wrist.L"]
    assert targets["head"] == {"anchor": "head", "dv": -0.05}
    assert "head" not in cfg["pose"]["targets"]


def test_emotion_without_pose_is_identity():
    cfg = _unposed(_cfg("sasha"))
    assert emotion_cfg(cfg, "Happy") is cfg


def test_character_without_emotions_is_identity():
    cfg = _cfg("enforcer")
    cfg.pop("emotions", None)
    assert emotion_cfg(cfg, "Happy") is cfg


@pytest.mark.parametrize("name", FACED)
def test_unposed_goldens_unchanged(name):
    cfg = _cfg(name)
    look = next(iter(cfg["looks"]))
    unposed = [e for e in EMOTIONS if "pose" not in cfg["emotions"][e]]
    assert "Neutral" in unposed
    for emotion in unposed:
        golden = json.loads((GOLDEN / f"{name}_emotion_{emotion.lower()}.json").read_text(encoding="utf-8"))
        assert serialise(build_paths(cfg, look, "front", emotion=emotion)) == golden, emotion


def _applied_by_frame(cfg):
    from pipeline.character.infrastructure import assemble_characters as ac
    adapter = MagicMock()
    adapter.frames_for.side_effect = lambda gp, n, *a, **k: {"frame": n}
    with patch("pipeline.draw.adapter.DrawAdapter", return_value=adapter):
        ac._draw_engine_looks(MagicMock(), cfg, "registry")
    out = {}
    for c in adapter.apply.call_args_list:
        out.setdefault(c.args[0]["frame"], []).extend(c.args[1])
    return out


def test_emotion_frame_rebuilds_body():
    cfg = _unposed(_cfg("sasha"))
    moved = [e for e in EMOTIONS if e != "Neutral"]
    for i, emotion in enumerate(moved):
        cfg["emotions"][emotion]["pose"] = {"targets": {
            "shoulder.L": {"anchor": "shoulder.L", "dv": 0.01 * (i + 1)}}}
    applied = _applied_by_frame(cfg)
    unposed = _applied_by_frame(_unposed(cfg))

    # the poses move only the body, so any difference from the unposed frame is the body
    assert len({repr(applied[EMOTION_FRAME_MAP[e]]) for e in moved}) == len(moved)
    for emotion in moved:
        frame = EMOTION_FRAME_MAP[emotion]
        assert repr(applied[frame]) != repr(unposed[frame]), emotion
    assert repr(applied[EMOTION_FRAME_MAP["Neutral"]]) == repr(unposed[EMOTION_FRAME_MAP["Neutral"]])


@pytest.mark.parametrize("name", FACED)
def test_posed_emotion_stays_in_emotion_camera(name):
    cfg = _cfg(name)
    cam = character_cameras(cfg)["emotion"]
    for emotion in EMOTIONS:
        posed = emotion_cfg(cfg, emotion)
        assert cam.center_v - cam.ortho_scale / 2 < chin_z(posed), emotion
        assert cam.center_v + cam.ortho_scale / 2 > frame_bounds(framing_specs(posed))[1], emotion


def test_schema_accepts_emotion_pose():
    from pipeline.character.domain.character_schema import validate_character
    cfg = _unposed(_cfg("sasha"))
    cfg["emotions"]["Defeated"]["pose"] = _head_drop(-0.05)
    validate_character("sasha", cfg)


def test_schema_rejects_a_pose_target_without_anchor():
    from pipeline.character.domain.character_schema import validate_character
    cfg = _unposed(_cfg("sasha"))
    cfg["emotions"]["Defeated"]["pose"] = {"targets": {"head": {"dv": -0.05}}}
    with pytest.raises(Exception):
        validate_character("sasha", cfg)
