from unittest.mock import MagicMock, patch


def test_insert_keyframes_operator_has_correct_bl_idname():
    from pipeline.animation.infrastructure.animation_operators import InsertKeyframesOperator
    assert InsertKeyframesOperator.bl_idname == "pipeline.insert_keyframes"


def test_insert_keyframes_operator_cancels_if_no_active_object():
    from pipeline.animation.infrastructure.animation_operators import InsertKeyframesOperator
    op = InsertKeyframesOperator()
    op.data_path = "location[0]"
    op.use_bulk = False
    op.interpolation = "LINEAR"
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_build_camera_rig_operator_has_correct_bl_idname():
    from pipeline.animation.infrastructure.animation_operators import BuildCameraRigOperator
    assert BuildCameraRigOperator.bl_idname == "pipeline.build_camera_rig"


def test_build_camera_rig_operator_cancels_if_no_camera_or_curve_selected():
    from pipeline.animation.infrastructure.animation_operators import BuildCameraRigOperator
    op = BuildCameraRigOperator()
    op.offset = 0.0
    context = MagicMock()
    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    context.selected_objects = [mesh_obj]
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_dolly_zoom_operator_has_correct_bl_idname():
    from pipeline.animation.infrastructure.animation_operators import DollyZoomOperator
    assert DollyZoomOperator.bl_idname == "pipeline.dolly_zoom"


def test_dolly_zoom_operator_execute_returns_finished():
    from pipeline.animation.infrastructure.animation_operators import DollyZoomOperator
    op = DollyZoomOperator()
    op.start_frame = 1
    op.end_frame = 50
    op.start_focal = 50.0
    op.end_focal = 24.0
    context = MagicMock()
    camera = MagicMock()
    camera.type = "CAMERA"
    context.active_object = camera

    with patch("pipeline.animation.infrastructure.animation_operators.add_dolly_zoom", return_value=2):
        result = op.execute(context)

    assert result == {"FINISHED"}
