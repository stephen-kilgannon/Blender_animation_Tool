from unittest.mock import MagicMock, patch

import pytest

import pipeline.render.infrastructure.render_batch as rb


@pytest.fixture(autouse=True)
def _flat_background():
    with patch("pipeline.render.infrastructure.render_batch.set_flat_background") as paint:
        yield paint


def test_setup_render_uses_eevee_next():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    assert scene.render.engine == "BLENDER_EEVEE"


def test_setup_render_paints_the_world_flat_grey(_flat_background):
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    _flat_background.assert_called_once_with(mock_world)
    assert scene.world is mock_world


def test_setup_render_sets_png_format():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    assert scene.render.image_settings.file_format == "PNG"


def test_setup_render_sets_resolution():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    assert scene.render.resolution_x == 1024
    assert scene.render.resolution_y == 1024


def test_setup_render_sets_standard_view_transform():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    assert scene.view_settings.view_transform == "Standard"
    assert scene.view_settings.look == "None"


def test_render_resolution_is_1024():
    from unittest.mock import MagicMock
    from pipeline.render.infrastructure.render_batch import _set_render_settings
    scene = MagicMock()
    _set_render_settings(scene)
    assert scene.render.resolution_x == 1024
    assert scene.render.resolution_y == 1024


def test_render_batch_imports_the_frame_map_from_draw_constants():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "render"
           / "infrastructure" / "render_batch.py").read_text(encoding="utf-8")
    assert "from pipeline.draw.constants import EMOTION_FRAME_MAP" in src
    assert "gen_humanoid_template" not in src


def test_render_batch_still_sees_all_six_frames():
    from pipeline.render.infrastructure.render_batch import EMOTION_FRAME_MAP
    assert len(EMOTION_FRAME_MAP) == 6


# cameras are framed on the strokes at assembly, so rendering never moves them
def test_render_batch_has_no_bot_camera_override():
    assert not hasattr(rb, "_adjust_cameras_for_bot")
    assert not hasattr(rb, "_BOT_CAMERA_PARAMS")
