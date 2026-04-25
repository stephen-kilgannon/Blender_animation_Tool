import bpy
from pipeline.boolean_tools import apply_booleans, create_proxy
from pipeline.greebling import greebify
from pipeline.uv_tools import smart_unwrap_selected, find_overdense_objects


class ApplyBooleansOperator(bpy.types.Operator):
    bl_idname = "pipeline.apply_booleans"
    bl_label = "Apply All Booleans"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        count = sum(
            apply_booleans(obj)
            for obj in context.selected_objects
            if obj.type == "MESH"
        )
        self.report({"INFO"}, f"Applied {count} boolean modifiers")
        return {"FINISHED"}


class GreebifyOperator(bpy.types.Operator):
    bl_idname = "pipeline.greebify"
    bl_label = "Greebify Selected"
    bl_options = {"REGISTER", "UNDO"}

    min_scale: bpy.props.FloatProperty(name="Min Scale", default=0.8, min=0.01)
    max_scale: bpy.props.FloatProperty(name="Max Scale", default=1.2, min=0.01)
    rot_clamp_deg: bpy.props.FloatProperty(name="Rotation Clamp (deg)", default=30.0)

    def __init__(self):
        if not hasattr(self, "min_scale") or not isinstance(self.min_scale, float):
            self.min_scale = 0.8
        if not hasattr(self, "max_scale") or not isinstance(self.max_scale, float):
            self.max_scale = 1.2
        if not hasattr(self, "rot_clamp_deg") or not isinstance(self.rot_clamp_deg, float):
            self.rot_clamp_deg = 30.0

    def execute(self, context):
        target = context.active_object
        if target is None or target.type != "MESH":
            self.report({"ERROR"}, "Active object must be a mesh")
            return {"CANCELLED"}
        coll = bpy.data.collections.get("GreebleDetails")
        if coll is None:
            self.report({"ERROR"}, "Collection 'GreebleDetails' not found in scene")
            return {"CANCELLED"}
        instances = greebify(target, coll, self.min_scale, self.max_scale, self.rot_clamp_deg)
        self.report({"INFO"}, f"Created {len(instances)} greeble instances")
        return {"FINISHED"}


class SmartUnwrapOperator(bpy.types.Operator):
    bl_idname = "pipeline.smart_unwrap"
    bl_label = "Smart Unwrap Selected"
    bl_options = {"REGISTER", "UNDO"}

    texture_size: bpy.props.IntProperty(name="Texture Size", default=1024, min=64)
    max_density: bpy.props.FloatProperty(name="Max Texel Density", default=10.0, min=0.1)

    def __init__(self):
        if not hasattr(self, "texture_size") or not isinstance(self.texture_size, int):
            self.texture_size = 1024
        if not hasattr(self, "max_density") or not isinstance(self.max_density, float):
            self.max_density = 10.0

    def execute(self, context):
        mesh_objects = [o for o in context.selected_objects if o.type == "MESH"]
        count = smart_unwrap_selected(mesh_objects)
        overdense = find_overdense_objects(mesh_objects, self.texture_size, self.max_density)
        if overdense:
            names = ", ".join(o.name for o, _ in overdense)
            self.report({"WARNING"}, f"High texel density on: {names}")
        self.report({"INFO"}, f"Unwrapped {count} objects")
        return {"FINISHED"}
