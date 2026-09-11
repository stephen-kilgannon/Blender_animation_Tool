from unittest.mock import MagicMock


def test_set_render_settings_sets_engine():
    from pipeline.render.application.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert scene.render.engine == "CYCLES"


def test_set_render_settings_sets_resolution():
    from pipeline.render.application.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert scene.render.resolution_x == 1920
    assert scene.render.resolution_y == 1080


def test_set_render_settings_sets_frame_range():
    from pipeline.render.application.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert scene.frame_start == 1
    assert scene.frame_end == 50


def test_set_render_settings_sets_output_path_and_format():
    from pipeline.render.application.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/frame_", file_format="OPEN_EXR")
    assert scene.render.filepath == "/output/frame_"
    assert scene.render.image_settings.file_format == "OPEN_EXR"


def test_set_render_settings_returns_scene():
    from pipeline.render.application.render_utils import set_render_settings
    scene = MagicMock()
    result = set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert result is scene


def test_build_render_command_returns_correct_arg_list():
    from pipeline.render.application.render_utils import build_render_command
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
    assert cmd[cmd.index("--frame-start") + 1] == "1"
    assert cmd[cmd.index("--frame-end") + 1] == "50"
    assert cmd[cmd.index("--render-output") + 1] == "/output/frame_"
    assert cmd[cmd.index("--render-format") + 1] == "PNG"
    assert len(cmd) == 12
