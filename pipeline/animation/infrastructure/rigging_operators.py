import bpy
from pipeline.animation.infrastructure.rigging import build_bone_chain, add_ik_constraint
from pipeline.animation.infrastructure.drivers import add_driver

_ROBOT_ARM_SPECS = [
    {
        "name": "upper_arm",
        "parent": None,
        "head": (0.0, 0.0, 0.0),
        "tail": (0.0, 0.0, 1.0),
        "lock_location": (True, True, True),
        "lock_rotation": (False, False, False),
        "lock_scale": (True, True, True),
    },
    {
        "name": "forearm",
        "parent": "upper_arm",
        "head": (0.0, 0.0, 1.0),
        "tail": (0.0, 0.0, 2.0),
        "lock_location": (True, True, True),
        "lock_rotation": (False, True, True),
        "lock_scale": (True, True, True),
    },
    {
        "name": "hand",
        "parent": "forearm",
        "head": (0.0, 0.0, 2.0),
        "tail": (0.0, 0.0, 2.5),
        "lock_location": (True, True, True),
        "lock_rotation": (False, False, True),
        "lock_scale": (True, True, True),
    },
]


class BuildBoneChainOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_bone_chain"
    bl_label = "Build Robot Arm Chain"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        arm = context.active_object
        if arm is None or arm.type != "ARMATURE":
            self.report({"ERROR"}, "Active object must be an armature")
            return {"CANCELLED"}
        count = build_bone_chain(arm, _ROBOT_ARM_SPECS)
        self.report({"INFO"}, f"Built {count} bones in {arm.name}")
        return {"FINISHED"}


class AddIKConstraintOperator(bpy.types.Operator):
    bl_idname = "pipeline.add_ik_constraint"
    bl_label = "Add IK Constraint"
    bl_options = {"REGISTER", "UNDO"}

    bone_name: bpy.props.StringProperty(name="Bone Name", default="")
    chain_count: bpy.props.IntProperty(name="Chain Count", default=2, min=1)
    iterations: bpy.props.IntProperty(name="Iterations", default=500, min=1)

    def execute(self, context):
        arm = context.active_object
        if arm is None or arm.type != "ARMATURE":
            self.report({"ERROR"}, "Active object must be an armature")
            return {"CANCELLED"}
        target = bpy.data.objects.get("IK_Target")
        if target is None:
            self.report({"ERROR"}, "Object 'IK_Target' not found in scene")
            return {"CANCELLED"}
        add_ik_constraint(arm, self.bone_name, target, self.chain_count, self.iterations)
        self.report({"INFO"}, f"Added IK to {self.bone_name} (chain={self.chain_count})")
        return {"FINISHED"}


class AddDriverOperator(bpy.types.Operator):
    bl_idname = "pipeline.add_driver"
    bl_label = "Add Expression Driver"
    bl_options = {"REGISTER", "UNDO"}

    target_path: bpy.props.StringProperty(name="Target Path", default="")
    source_path: bpy.props.StringProperty(name="Source Path", default="")
    expression: bpy.props.StringProperty(name="Expression", default="var")

    def execute(self, context):
        target_obj = context.active_object
        source_objs = [o for o in context.selected_objects if o is not target_obj]
        if not source_objs:
            self.report({"ERROR"}, "Select exactly 2 objects: source and active target")
            return {"CANCELLED"}
        source_obj = source_objs[0]
        add_driver(target_obj, self.target_path, source_obj, self.source_path, self.expression)
        self.report({"INFO"}, f"Driver: {source_obj.name}.{self.source_path} → {self.expression}")
        return {"FINISHED"}


_classes = (
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
)
