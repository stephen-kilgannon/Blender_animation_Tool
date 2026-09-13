from unittest.mock import MagicMock, patch
import pipeline.render.infrastructure.render_batch as rb


def test_setup_render_uses_eevee_next():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    assert scene.render.engine == "BLENDER_EEVEE"


def test_setup_render_world_uses_no_nodes():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    assert mock_world.use_nodes is False


def test_setup_render_world_colour_is_grey():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb._set_render_settings(scene)
    assert mock_world.color == (0.200, 0.200, 0.200)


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


def test_bot_camera_params_companion():
    assert rb._bot_camera_params("companion") == {"ortho_scale": 7.0, "center_z": 3.0}


def test_bot_camera_params_heavy_mech():
    assert rb._bot_camera_params("heavy_mech") == {"ortho_scale": 12.0, "center_z": 3.0}


def test_bot_camera_params_unknown_returns_none():
    assert rb._bot_camera_params("unknown_class") is None


def test_render_character_adjusts_cameras_for_companion_bot():
    with patch("pipeline.render.infrastructure.render_batch.bpy") as mock_bpy, \
         patch("pipeline.render.infrastructure.render_batch._set_render_settings"), \
         patch("pipeline.render.infrastructure.render_batch._adjust_cameras_for_bot") as mock_adj, \
         patch("pipeline.render.infrastructure.render_batch.render_pass"), \
         patch("os.makedirs"):
        mock_bpy.context.scene = MagicMock()
        mock_bpy.data.objects.__iter__ = MagicMock(return_value=iter([]))
        rb.render_character(
            "steve",
            "characters/steve/steve.blend",
            cfg={"gen": {"bot_class": "companion"}, "costumes": {}},
        )
    mock_adj.assert_called_once_with("steve", "companion")


def test_render_character_skips_camera_adjust_for_humanoid():
    with patch("pipeline.render.infrastructure.render_batch.bpy") as mock_bpy, \
         patch("pipeline.render.infrastructure.render_batch._set_render_settings"), \
         patch("pipeline.render.infrastructure.render_batch._adjust_cameras_for_bot") as mock_adj, \
         patch("pipeline.render.infrastructure.render_batch.render_pass"), \
         patch("os.makedirs"):
        mock_bpy.context.scene = MagicMock()
        mock_bpy.data.objects.__iter__ = MagicMock(return_value=iter([]))
        rb.render_character(
            "sasha",
            "characters/sasha/sasha.blend",
            cfg={"gen": {}, "costumes": {"office": {"frame": 1, "colors": {}}}},
        )
    mock_adj.assert_not_called()


def test_render_resolution_is_1024():
    from unittest.mock import MagicMock
    from pipeline.render.infrastructure.render_batch import _set_render_settings
    scene = MagicMock()
    _set_render_settings(scene)
    assert scene.render.resolution_x == 1024
    assert scene.render.resolution_y == 1024
