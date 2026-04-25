import bpy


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
            if parent_name and parent_name in created:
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
    """Add an IK constraint to bone_name on armature. Returns the constraint."""
    pose_bone = armature.pose.bones[bone_name]
    constraint = pose_bone.constraints.new("IK")
    constraint.target = target
    constraint.chain_count = chain_count
    constraint.iterations = iterations
    return constraint


def set_bone_rotation_limits(armature, bone_name, limits):
    """
    Apply IK rotation limits to a pose bone.

    limits: dict with keys from: use_ik_limit_x/y/z, ik_min_x/y/z, ik_max_x/y/z
    Values for min/max must be in radians.
    Returns the pose bone.
    """
    bone = armature.pose.bones[bone_name]
    for attr, value in limits.items():
        setattr(bone, attr, value)
    return bone
