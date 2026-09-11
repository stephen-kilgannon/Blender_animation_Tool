import pytest
from unittest.mock import MagicMock, patch
from pipeline.animation.infrastructure.gen_animation_clips import build_keyframes, build_clip_keyframes, _parse_prop


def test_build_keyframes_returns_correct_frame_count():
    kfs = build_keyframes(amplitude=0.04, frequency=0.8, duration_frames=48)
    assert len(kfs) == 48


def test_build_keyframes_frame_zero_value_is_zero():
    kfs = build_keyframes(amplitude=0.04, frequency=0.8, duration_frames=48)
    frame, value = kfs[0]
    assert frame == 0
    assert value == pytest.approx(0.0, abs=1e-9)


def test_build_keyframes_peak_value_equals_amplitude():
    # freq=0.5, fps=24: exact peak lands at frame 12 → sin(2π*0.5*12/24) = sin(π/2) = 1.0
    kfs = build_keyframes(amplitude=0.04, frequency=0.5, duration_frames=48, fps=24)
    values = [v for _, v in kfs]
    assert max(values) == pytest.approx(0.04)


def test_build_keyframes_doubled_amplitude_doubles_all_values():
    kfs_1x = build_keyframes(amplitude=0.04, frequency=0.5, duration_frames=48)
    kfs_2x = build_keyframes(amplitude=0.08, frequency=0.5, duration_frames=48)
    for (_, v1), (_, v2) in zip(kfs_1x, kfs_2x):
        assert v2 == pytest.approx(2.0 * v1)


def test_build_clip_keyframes_unknown_preset_raises_value_error():
    clip_cfg = {
        "character": "sasha",
        "preset": "nonexistent",
        "amplitude_scale": 1.0,
        "duration_frames": 48,
    }
    presets = {
        "breathing": {"tracks": [{"prop": "location.z", "amplitude": 0.04, "frequency": 0.8}]}
    }
    with pytest.raises(ValueError, match="nonexistent"):
        build_clip_keyframes(clip_cfg, presets)


def test_build_clip_keyframes_applies_amplitude_scale():
    clip_cfg = {
        "character": "trevor",
        "preset": "breathing",
        "amplitude_scale": 2.0,
        "duration_frames": 48,
    }
    presets = {
        "breathing": {"tracks": [{"prop": "location.z", "amplitude": 0.04, "frequency": 0.5}]}
    }
    result = build_clip_keyframes(clip_cfg, presets)
    values = [v for _, v in result["location.z"]]
    assert max(values) == pytest.approx(0.08)  # 0.04 * amplitude_scale 2.0


def test_parse_prop_location_z():
    data_path, index = _parse_prop("location.z")
    assert data_path == "location"
    assert index == 2


def test_parse_prop_scale_x():
    data_path, index = _parse_prop("scale.x")
    assert data_path == "scale"
    assert index == 0


def test_parse_prop_no_dot_returns_zero_index():
    data_path, index = _parse_prop("location")
    assert data_path == "location"
    assert index == 0


def test_create_action_for_clip_calls_actions_new_with_clip_name():
    from pipeline.animation.infrastructure.gen_animation_clips import create_action_for_clip
    mock_bpy = MagicMock()
    keyframes_by_prop = {"location.z": [(0, 0.0), (12, 0.04), (24, 0.0)]}
    with patch("pipeline.animation.infrastructure.gen_animation_clips.bpy", mock_bpy):
        create_action_for_clip("sasha_idle", keyframes_by_prop)
    mock_bpy.data.actions.new.assert_called_once_with(name="sasha_idle")


def test_generate_animations_library_saves_to_output_path():
    from pipeline.animation.infrastructure.gen_animation_clips import generate_animations_library
    registry = {
        "presets": {
            "breathing": {"tracks": [{"prop": "location.z", "amplitude": 0.04, "frequency": 0.8}]}
        },
        "clips": {
            "sasha_idle": {
                "character": "sasha",
                "preset": "breathing",
                "amplitude_scale": 1.0,
                "duration_frames": 48,
            }
        },
    }
    mock_bpy = MagicMock()
    with patch("pipeline.animation.infrastructure.gen_animation_clips.bpy", mock_bpy), \
         patch("pipeline.animation.infrastructure.gen_animation_clips.os.makedirs"):
        generate_animations_library(registry, "library/animations_library.blend")
    mock_bpy.ops.wm.save_as_mainfile.assert_called_once_with(
        filepath="library/animations_library.blend"
    )


def test_create_action_for_clip_creates_fcurve_with_correct_data_path():
    from pipeline.animation.infrastructure.gen_animation_clips import create_action_for_clip
    mock_bpy = MagicMock()
    keyframes_by_prop = {"location.z": [(0, 0.0), (12, 0.04), (24, 0.0)]}
    with patch("pipeline.animation.infrastructure.gen_animation_clips.bpy", mock_bpy):
        create_action_for_clip("sasha_idle", keyframes_by_prop)
    channelbag = (
        mock_bpy.data.actions.new.return_value
        .layers.new.return_value
        .strips.new.return_value
        .channelbags.new.return_value
    )
    channelbag.fcurves.new.assert_called_once_with(data_path="location", index=2)
