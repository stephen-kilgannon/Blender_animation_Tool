from unittest.mock import MagicMock, patch


def test_apply_booleans_operator_has_correct_bl_idname():
    from pipeline.modeling_operators import ApplyBooleansOperator
    assert ApplyBooleansOperator.bl_idname == "pipeline.apply_booleans"


def test_apply_booleans_operator_skips_non_mesh_objects():
    from pipeline.modeling_operators import ApplyBooleansOperator
    op = ApplyBooleansOperator()
    context = MagicMock()
    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    light_obj = MagicMock()
    light_obj.type = "LIGHT"
    context.selected_objects = [mesh_obj, light_obj]

    with patch("pipeline.modeling_operators.apply_booleans", return_value=1) as mock_ab:
        result = op.execute(context)

    mock_ab.assert_called_once_with(mesh_obj)
    assert result == {"FINISHED"}


def test_greebify_operator_has_correct_bl_idname():
    from pipeline.modeling_operators import GreebifyOperator
    assert GreebifyOperator.bl_idname == "pipeline.greebify"


def test_greebify_operator_cancels_when_active_object_is_not_mesh():
    from pipeline.modeling_operators import GreebifyOperator
    op = GreebifyOperator()
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_smart_unwrap_operator_has_correct_bl_idname():
    from pipeline.modeling_operators import SmartUnwrapOperator
    assert SmartUnwrapOperator.bl_idname == "pipeline.smart_unwrap"


def test_smart_unwrap_operator_execute_returns_finished():
    from pipeline.modeling_operators import SmartUnwrapOperator
    op = SmartUnwrapOperator()
    op.texture_size = 1024
    op.max_density = 10.0
    context = MagicMock()
    context.selected_objects = []

    with patch("pipeline.modeling_operators.smart_unwrap_selected", return_value=0):
        with patch("pipeline.modeling_operators.find_overdense_objects", return_value=[]):
            result = op.execute(context)

    assert result == {"FINISHED"}
