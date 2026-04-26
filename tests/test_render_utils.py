from unittest.mock import MagicMock


def test_set_render_settings_sets_engine():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert scene.render.engine == "CYCLES"


def test_set_render_settings_sets_resolution_and_frame_range():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert scene.render.resolution_x == 1920
    assert scene.render.resolution_y == 1080
    assert scene.frame_start == 1
    assert scene.frame_end == 50


def test_set_render_settings_sets_output_path_and_format():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/frame_", file_format="OPEN_EXR")
    assert scene.render.filepath == "/output/frame_"
    assert scene.render.image_settings.file_format == "OPEN_EXR"


def test_set_render_settings_returns_scene():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    result = set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert result is scene


def test_build_render_command_returns_correct_arg_list():
    from pipeline.render_utils import build_render_command
    cmd = build_render_command(
        "/usr/bin/blender",
        "scene.blend",
        1,
        50,
        "/output/frame_",
    )
    assert cmd[0] == "/usr/bin/blender"
    assert "--background" in cmd
    assert "scene.blend" in cmd
    assert "--render-output" in cmd
    assert "/output/frame_" in cmd
    assert "--render-anim" in cmd
    assert "--frame-start" in cmd
    assert "1" in cmd
    assert "--frame-end" in cmd
    assert "50" in cmd
    assert "--render-format" in cmd
