import math
from unittest.mock import MagicMock


def test_build_bone_chain_returns_correct_count():
    from pipeline.animation.infrastructure.rigging import build_bone_chain
    arm = MagicMock()
    specs = [
        {"name": "bone_a", "parent": None, "head": (0.0, 0.0, 0.0), "tail": (0.0, 0.0, 1.0)},
        {"name": "bone_b", "parent": "bone_a", "head": (0.0, 0.0, 1.0), "tail": (0.0, 0.0, 2.0)},
    ]
    assert build_bone_chain(arm, specs) == 2


def test_build_bone_chain_sets_head_and_tail():
    from pipeline.animation.infrastructure.rigging import build_bone_chain
    arm = MagicMock()
    bone_mock = MagicMock()
    arm.data.edit_bones.new.return_value = bone_mock
    specs = [{"name": "root", "parent": None, "head": (1.0, 2.0, 3.0), "tail": (1.0, 2.0, 4.0)}]
    build_bone_chain(arm, specs)
    assert bone_mock.head == (1.0, 2.0, 3.0)
    assert bone_mock.tail == (1.0, 2.0, 4.0)


def test_build_bone_chain_parents_child_to_parent():
    from pipeline.animation.infrastructure.rigging import build_bone_chain
    arm = MagicMock()
    parent_bone = MagicMock()
    child_bone = MagicMock()
    arm.data.edit_bones.new.side_effect = [parent_bone, child_bone]
    specs = [
        {"name": "root", "parent": None, "head": (0.0, 0.0, 0.0), "tail": (0.0, 0.0, 1.0)},
        {"name": "child", "parent": "root", "head": (0.0, 0.0, 1.0), "tail": (0.0, 0.0, 2.0)},
    ]
    build_bone_chain(arm, specs)
    assert child_bone.parent is parent_bone


def test_add_ik_constraint_configures_target_chain_count_and_iterations():
    from pipeline.animation.infrastructure.rigging import add_ik_constraint
    arm = MagicMock()
    target = MagicMock()
    pose_bone = MagicMock()
    constraint = MagicMock()
    arm.pose.bones.__getitem__.return_value = pose_bone
    pose_bone.constraints.new.return_value = constraint

    add_ik_constraint(arm, "forearm", target, chain_count=3, iterations=200)

    pose_bone.constraints.new.assert_called_once_with("IK")
    assert constraint.chain_count == 3
    assert constraint.iterations == 200
    assert constraint.target is target


def test_set_bone_rotation_limits_applies_all_keys():
    from pipeline.animation.infrastructure.rigging import set_bone_rotation_limits
    arm = MagicMock()
    bone = MagicMock()
    arm.pose.bones.__getitem__.return_value = bone
    limits = {
        "use_ik_limit_x": True,
        "ik_min_x": math.radians(-45.0),
        "ik_max_x": math.radians(45.0),
    }
    set_bone_rotation_limits(arm, "upper_arm", limits)
    assert bone.use_ik_limit_x is True
    assert abs(bone.ik_min_x - math.radians(-45.0)) < 1e-6
    assert abs(bone.ik_max_x - math.radians(45.0)) < 1e-6


def test_build_bone_chain_raises_if_parent_not_yet_created():
    from pipeline.animation.infrastructure.rigging import build_bone_chain
    import pytest
    arm = MagicMock()
    specs = [
        # child listed before parent — must raise
        {"name": "child", "parent": "root", "head": (0.0, 0.0, 1.0), "tail": (0.0, 0.0, 2.0)},
        {"name": "root", "parent": None, "head": (0.0, 0.0, 0.0), "tail": (0.0, 0.0, 1.0)},
    ]
    with pytest.raises(ValueError, match="root"):
        build_bone_chain(arm, specs)


def test_set_bone_rotation_limits_raises_on_invalid_key():
    from pipeline.animation.infrastructure.rigging import set_bone_rotation_limits
    import pytest
    arm = MagicMock()
    with pytest.raises(ValueError, match="ik_min_X"):
        set_bone_rotation_limits(arm, "upper_arm", {"ik_min_X": 0.0})  # wrong case
