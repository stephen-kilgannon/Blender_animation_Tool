import bpy

VALID_LIMIT_KEYS = frozenset({
    "use_ik_limit_x", "ik_min_x", "ik_max_x",
    "use_ik_limit_y", "ik_min_y", "ik_max_y",
    "use_ik_limit_z", "ik_min_z", "ik_max_z",
})


def build_bone_chain(armature, bone_specs):
    """
    Build a bone chain in armature from specs. Returns count of bones created.

    Each spec dict keys: name (str), parent (str or None), head (3-tuple),
    tail (3-tuple), lock_location, lock_rotation, lock_scale (3-tuple of bools, optional).
    """
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        edit_bones = armature.data.edit_bones
        created = {}
        for spec in bone_specs:
            bone = edit_bones.new(spec["name"])
            bone.head = spec["head"]
            bone.tail = spec["tail"]
            parent_name = spec.get("parent")
            if parent_name:
                if parent_name not in created:
                    raise ValueError(
                        f"Bone spec '{spec['name']}' references parent '{parent_name}' "
                        "which has not been created yet. List parent specs before child specs."
                    )
                bone.parent = created[parent_name]
            created[spec["name"]] = bone
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")

    for spec in bone_specs:
        pose_bone = armature.pose.bones[spec["name"]]
        pose_bone.lock_location = spec.get("lock_location", (False, False, False))
        pose_bone.lock_rotation = spec.get("lock_rotation", (False, False, False))
        pose_bone.lock_scale = spec.get("lock_scale", (False, False, False))

    return len(bone_specs)


def add_ik_constraint(armature, bone_name, target, chain_count=2, iterations=500):
    """
    Add an IK constraint to bone_name on armature. Returns the constraint.

    Note: calling this multiple times on the same bone adds multiple IK constraints.
    Blender permits this but the interactions are non-obvious; callers should ensure
    the bone does not already have an IK constraint before calling.
    """
    pose_bone = armature.pose.bones[bone_name]
    constraint = pose_bone.constraints.new("IK")
    constraint.target = target
    constraint.chain_count = chain_count
    constraint.iterations = iterations
    return constraint


def set_bone_rotation_limits(armature, bone_name, limits):
    """
    Apply IK rotation limits to a pose bone.

    Valid keys: use_ik_limit_x/y/z, ik_min_x/y/z, ik_max_x/y/z
    Min/max values must be in radians.
    Returns the pose bone.
    """
    invalid = set(limits) - VALID_LIMIT_KEYS
    if invalid:
        raise ValueError(f"Unrecognised rotation limit keys: {invalid}")
    bone = armature.pose.bones[bone_name]
    for attr, value in limits.items():
        setattr(bone, attr, value)
    return bone
