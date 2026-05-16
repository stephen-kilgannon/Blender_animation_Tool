import pytest
from unittest.mock import MagicMock, patch
from pipeline.scene_builder import get_character_path, get_clip_action_name, resolve_shot_config


_CLIPS = {
    "sasha_idle":  {"character": "sasha",  "preset": "breathing", "amplitude_scale": 1.0, "duration_frames": 48},
    "trevor_idle": {"character": "trevor", "preset": "breathing", "amplitude_scale": 1.3, "duration_frames": 48},
}


def test_get_character_path_returns_correct_path():
    assert get_character_path("sasha", "characters") == "characters/sasha/sasha.blend"


def test_get_clip_action_name_returns_clip_name():
    assert get_clip_action_name("sasha_idle") == "sasha_idle"


def test_resolve_shot_config_expands_clip_to_character_and_action():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "sasha_idle", "location": [0, 0, 0], "start_frame": 1}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    char = result["characters"][0]
    assert char["character"] == "sasha"
    assert char["action_name"] == "sasha_idle"
    assert char["duration_frames"] == 48


def test_resolve_shot_config_unknown_clip_raises_key_error():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "unknown_clip", "location": [0, 0, 0]}],
    }
    with pytest.raises(KeyError, match="unknown_clip"):
        resolve_shot_config(shot_cfg, _CLIPS)


def test_resolve_shot_config_defaults_start_frame_to_one():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "sasha_idle", "location": [0, 0, 0]}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    assert result["characters"][0]["start_frame"] == 1


def test_resolve_shot_config_preserves_explicit_start_frame():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "trevor", "clip": "trevor_idle", "location": [2.5, 0, 0], "start_frame": 12}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    assert result["characters"][0]["start_frame"] == 12


def test_resolve_shot_config_passes_through_duration_and_fps():
    shot_cfg = {
        "duration_frames": 96,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "sasha_idle", "location": [0, 0, 0]}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    assert result["duration_frames"] == 96
    assert result["fps"] == 24


def test_build_scene_sets_frame_end_to_duration():
    from pipeline.scene_builder import build_scene
    resolved = {
        "duration_frames": 120,
        "characters": [],
    }
    mock_bpy = MagicMock()
    with patch("pipeline.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene_builder.os.makedirs"):
        build_scene("test_shot", resolved, "characters", "library/animations_library.blend", "scenes")
    assert mock_bpy.context.scene.frame_end == 120


def test_build_scene_saves_to_correct_output_path():
    from pipeline.scene_builder import build_scene
    resolved = {
        "duration_frames": 120,
        "characters": [],
    }
    mock_bpy = MagicMock()
    with patch("pipeline.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene_builder.os.makedirs"):
        build_scene("office_scene_01", resolved, "characters", "library/animations_library.blend", "scenes")
    mock_bpy.ops.wm.save_as_mainfile.assert_called_once_with(filepath="scenes/office_scene_01.blend")
