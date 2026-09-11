from unittest.mock import MagicMock


def test_build_camera_rig_adds_follow_path_constraint():
    from pipeline.animation.infrastructure.camera_rig import build_camera_rig
    camera = MagicMock()
    curve = MagicMock()
    build_camera_rig(camera, curve)
    camera.constraints.new.assert_called_once_with("FOLLOW_PATH")


def test_build_camera_rig_sets_target_offset_and_influence():
    from pipeline.animation.infrastructure.camera_rig import build_camera_rig
    camera = MagicMock()
    curve = MagicMock()
    constraint = MagicMock()
    camera.constraints.new.return_value = constraint
    build_camera_rig(camera, curve, offset=0.5, follow_influence=0.8)
    assert constraint.target is curve
    assert constraint.offset == 0.5
    assert constraint.influence == 0.8


def test_add_damped_track_adds_constraint_with_correct_type_and_target():
    from pipeline.animation.infrastructure.camera_rig import add_damped_track
    camera = MagicMock()
    target = MagicMock()
    constraint = MagicMock()
    camera.constraints.new.return_value = constraint
    add_damped_track(camera, target, influence=0.7)
    camera.constraints.new.assert_called_once_with("DAMPED_TRACK")
    assert constraint.target is target
    assert constraint.influence == 0.7


def test_add_dolly_zoom_keyframes_lens_at_both_frames():
    from pipeline.animation.infrastructure.camera_rig import add_dolly_zoom
    camera = MagicMock()
    add_dolly_zoom(camera, start_frame=1, end_frame=50, start_focal=50.0, end_focal=24.0)
    assert camera.data.keyframe_insert.call_count == 2


def test_add_dolly_zoom_returns_two():
    from pipeline.animation.infrastructure.camera_rig import add_dolly_zoom
    camera = MagicMock()
    result = add_dolly_zoom(camera, 1, 50, 50.0, 24.0)
    assert result == 2
