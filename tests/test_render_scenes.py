import os
import pytest
from unittest.mock import MagicMock, patch


def test_list_scene_files_returns_only_blend_sorted(tmp_path):
    (tmp_path / "b_shot.blend").touch()
    (tmp_path / "a_shot.blend").touch()
    (tmp_path / "readme.txt").touch()
    from pipeline.render.infrastructure.render_scenes import list_scene_files
    result = list_scene_files(str(tmp_path))
    assert result == [
        str(tmp_path / "a_shot.blend"),
        str(tmp_path / "b_shot.blend"),
    ]


def test_list_scene_files_empty_when_dir_empty(tmp_path):
    from pipeline.render.infrastructure.render_scenes import list_scene_files
    assert list_scene_files(str(tmp_path)) == []


def test_shot_name_from_path():
    from pipeline.render.infrastructure.render_scenes import shot_name_from_path
    assert shot_name_from_path("scenes/office_scene_01.blend") == "office_scene_01"


def test_frame_output_path():
    from pipeline.render.infrastructure.render_scenes import frame_output_path
    result = frame_output_path("output", "office_scene_01")
    assert result == os.path.join("output", "office_scene_01", "frame_####.png")


def test_render_scene_calls_animation_render(tmp_path):
    mock_bpy = MagicMock()
    mock_scene = MagicMock()
    mock_bpy.context.scene = mock_scene

    with patch("pipeline.render.infrastructure.render_scenes.bpy", mock_bpy), \
         patch("pipeline.render.infrastructure.render_scenes.os.makedirs"):
        from pipeline.render.infrastructure.render_scenes import render_scene
        render_scene("office_scene_01", "scenes/office_scene_01.blend", str(tmp_path))

    mock_bpy.ops.render.render.assert_called_once_with(animation=True)
    mock_bpy.data.worlds.new.assert_not_called()
