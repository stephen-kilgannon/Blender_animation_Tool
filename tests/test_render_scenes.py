import os
import pytest
from unittest.mock import MagicMock, patch


def test_list_scene_files_returns_only_blend_sorted(tmp_path):
    (tmp_path / "b_shot.blend").touch()
    (tmp_path / "a_shot.blend").touch()
    (tmp_path / "readme.txt").touch()
    from pipeline.render_scenes import list_scene_files
    result = list_scene_files(str(tmp_path))
    assert result == [
        str(tmp_path / "a_shot.blend"),
        str(tmp_path / "b_shot.blend"),
    ]


def test_list_scene_files_empty_when_dir_empty(tmp_path):
    from pipeline.render_scenes import list_scene_files
    assert list_scene_files(str(tmp_path)) == []


def test_shot_name_from_path():
    from pipeline.render_scenes import shot_name_from_path
    assert shot_name_from_path("scenes/office_scene_01.blend") == "office_scene_01"


def test_frame_output_path():
    from pipeline.render_scenes import frame_output_path
    result = frame_output_path("output", "office_scene_01")
    assert result == os.path.join("output", "office_scene_01", "frame_####.png")
