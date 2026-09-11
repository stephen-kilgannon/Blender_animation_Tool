import pytest
from unittest.mock import MagicMock, patch
from pipeline.scene.infrastructure.scene_builder import get_character_path


_RENDER_PROFILE = {
    "resolution": [512, 512],
    "camera": {
        "type": "ORTHO",
        "ortho_scale": 8.0,
        "location": [0.0, -10.0, 3.5],
        "rotation_euler": [1.5707963, 0.0, 0.0],
    },
    "world": {
        "background_color": [1.0, 1.0, 1.0, 1.0],
        "strength": 3.0,
    },
}


def _make_concrete_shot(name="test_shot", duration_frames=120, characters=None):
    return {
        "name": name,
        "duration_frames": duration_frames,
        "fps": 24,
        "render_profile": _RENDER_PROFILE,
        "characters": characters or [],
    }


def test_get_character_path_returns_correct_path():
    assert get_character_path("sasha", "characters") == "characters/sasha/sasha.blend"


def test_build_scene_sets_frame_end_to_duration():
    from pipeline.scene.infrastructure.scene_builder import build_scene
    mock_bpy = MagicMock()
    with patch("pipeline.scene.infrastructure.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene.infrastructure.scene_builder.os.makedirs"):
        build_scene(_make_concrete_shot(duration_frames=120), "characters", "library/animations_library.blend", "scenes")
    assert mock_bpy.context.scene.frame_end == 120


def test_build_scene_saves_to_correct_output_path():
    from pipeline.scene.infrastructure.scene_builder import build_scene
    mock_bpy = MagicMock()
    with patch("pipeline.scene.infrastructure.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene.infrastructure.scene_builder.os.makedirs"):
        build_scene(_make_concrete_shot(name="office_scene_01"), "characters", "library/animations_library.blend", "scenes")
    mock_bpy.ops.wm.save_as_mainfile.assert_called_once_with(filepath="scenes/office_scene_01.blend")


def test_build_scene_sets_resolution_from_render_profile():
    from pipeline.scene.infrastructure.scene_builder import build_scene
    mock_bpy = MagicMock()
    with patch("pipeline.scene.infrastructure.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene.infrastructure.scene_builder.os.makedirs"):
        build_scene(_make_concrete_shot(), "characters", "library/animations_library.blend", "scenes")
    assert mock_bpy.context.scene.render.resolution_x == 512
    assert mock_bpy.context.scene.render.resolution_y == 512


def test_build_scene_sets_camera_ortho_scale_from_render_profile():
    from pipeline.scene.infrastructure.scene_builder import build_scene
    mock_bpy = MagicMock()
    with patch("pipeline.scene.infrastructure.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene.infrastructure.scene_builder.os.makedirs"):
        build_scene(_make_concrete_shot(), "characters", "library/animations_library.blend", "scenes")
    cam_data = mock_bpy.data.cameras.new.return_value
    assert cam_data.ortho_scale == 8.0


def test_build_scene_sets_render_engine():
    from pipeline.scene.infrastructure.scene_builder import build_scene
    mock_bpy = MagicMock()
    with patch("pipeline.scene.infrastructure.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene.infrastructure.scene_builder.os.makedirs"):
        build_scene(_make_concrete_shot(), "characters", "library/animations_library.blend", "scenes")
    assert mock_bpy.context.scene.render.engine == "BLENDER_EEVEE"
