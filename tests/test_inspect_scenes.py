import os
import tempfile
from pipeline.scene.infrastructure.inspect_scenes import scenes_in_dir, check_has_animation, format_report, _count_fcurves


def test_scenes_in_dir_finds_blend_files():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "shot_a.blend"), "w").close()
        open(os.path.join(d, "shot_b.blend"), "w").close()
        open(os.path.join(d, "shot_a.blend1"), "w").close()
        result = scenes_in_dir(d)
        names = [os.path.basename(p) for p in result]
        assert "shot_a.blend" in names
        assert "shot_b.blend" in names
        assert "shot_a.blend1" not in names


def test_scenes_in_dir_returns_sorted():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "z_shot.blend"), "w").close()
        open(os.path.join(d, "a_shot.blend"), "w").close()
        result = scenes_in_dir(d)
        names = [os.path.basename(p) for p in result]
        assert names == sorted(names)


def test_check_has_animation_true_when_any_animated():
    objects_data = [
        {"name": "sasha.GP", "has_animation_data": True, "nla_tracks": []},
        {"name": "Camera", "has_animation_data": False, "nla_tracks": []},
    ]
    assert check_has_animation(objects_data) is True


def test_check_has_animation_false_when_none_animated():
    objects_data = [
        {"name": "Camera", "has_animation_data": False, "nla_tracks": []},
    ]
    assert check_has_animation(objects_data) is False


def test_format_report_includes_scene_name():
    objects_data = [{"name": "sasha.GP", "has_animation_data": False, "nla_tracks": []}]
    report = format_report("office_scene_01.blend", objects_data)
    assert "office_scene_01.blend" in report
    assert "[no animated objects]" in report


def test_format_report_shows_action_info_when_animated():
    objects_data = [{
        "name": "sasha.GP",
        "has_animation_data": True,
        "nla_tracks": [{"name": "sasha_idle", "strips": [
            {"action_name": "sasha_idle", "repeat": 2.5, "blend_type": "ADD", "fcurve_count": 3}
        ]}],
    }]
    report = format_report("office_scene_01.blend", objects_data)
    assert "sasha_idle" in report
    assert "fcurves=3" in report


def test_count_fcurves_returns_zero_for_none():
    assert _count_fcurves(None) == 0
