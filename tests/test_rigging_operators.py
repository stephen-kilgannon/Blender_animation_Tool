from unittest.mock import MagicMock, patch


def test_build_bone_chain_operator_has_correct_bl_idname():
    from pipeline.animation.infrastructure.rigging_operators import BuildBoneChainOperator
    assert BuildBoneChainOperator.bl_idname == "pipeline.build_bone_chain"


def test_build_bone_chain_operator_cancels_if_active_object_is_not_armature():
    from pipeline.animation.infrastructure.rigging_operators import BuildBoneChainOperator
    op = BuildBoneChainOperator()
    context = MagicMock()
    context.active_object.type = "MESH"
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_add_ik_constraint_operator_has_correct_bl_idname():
    from pipeline.animation.infrastructure.rigging_operators import AddIKConstraintOperator
    assert AddIKConstraintOperator.bl_idname == "pipeline.add_ik_constraint"


def test_add_ik_constraint_operator_cancels_if_active_object_is_not_armature():
    from pipeline.animation.infrastructure.rigging_operators import AddIKConstraintOperator
    op = AddIKConstraintOperator()
    op.bone_name = "forearm"
    op.chain_count = 2
    op.iterations = 500
    context = MagicMock()
    context.active_object.type = "MESH"
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_add_driver_operator_has_correct_bl_idname():
    from pipeline.animation.infrastructure.rigging_operators import AddDriverOperator
    assert AddDriverOperator.bl_idname == "pipeline.add_driver"


def test_add_driver_operator_execute_returns_finished():
    from pipeline.animation.infrastructure.rigging_operators import AddDriverOperator
    op = AddDriverOperator()
    op.target_path = "location[0]"
    op.source_path = "rotation_euler[2]"
    op.expression = "var"
    context = MagicMock()
    target_obj = MagicMock()
    source_obj = MagicMock()
    context.active_object = target_obj
    context.selected_objects = [target_obj, source_obj]

    with patch("pipeline.animation.infrastructure.rigging_operators.add_driver", return_value=MagicMock()):
        result = op.execute(context)

    assert result == {"FINISHED"}
