def test_build_shot_filename_formats_correctly():
    from pipeline.scene.application.shot_utils import build_shot_filename
    result = build_shot_filename("PRJ", "LYT", "ep01_sh010", "anim", 1)
    assert result == "PRJ-LYT-ep01_sh010-anim-v001.blend"


def test_build_shot_filename_zero_pads_version_to_three_digits():
    from pipeline.scene.application.shot_utils import build_shot_filename
    assert "v007" in build_shot_filename("PRJ", "LYT", "ep01_sh010", "anim", 7)


def test_build_shot_filename_uses_provided_extension():
    from pipeline.scene.application.shot_utils import build_shot_filename
    result = build_shot_filename("PRJ", "FX", "ep01_sh010", "sim", 3, ext="abc")
    assert result == "PRJ-FX-ep01_sh010-sim-v003.abc"


def test_build_shot_path_formats_correctly():
    from pipeline.scene.application.shot_utils import build_shot_path
    result = build_shot_path("ep01", "sh010")
    assert result == "svn/pro/shots/ep01/sh010/sh010.blend"
