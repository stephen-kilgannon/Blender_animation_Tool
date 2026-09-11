import bpy
from pipeline.asset.infrastructure.shading import create_pbr_shader
from pipeline.render.application.render_utils import set_render_settings


class CreatePBRShaderOperator(bpy.types.Operator):
    bl_idname = "pipeline.create_pbr_shader"
    bl_label = "Create PBR Shader"
    bl_options = {"REGISTER", "UNDO"}

    roughness_seed: bpy.props.IntProperty(name="Roughness Seed", default=0)
    color_seed: bpy.props.IntProperty(name="Color Seed", default=0)

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        create_pbr_shader(obj, roughness_seed=self.roughness_seed, color_seed=self.color_seed)
        self.report({"INFO"}, f"Created PBR shader for {obj.name}")
        return {"FINISHED"}


class SetRenderSettingsOperator(bpy.types.Operator):
    bl_idname = "pipeline.set_render_settings"
    bl_label = "Set Render Settings"
    bl_options = {"REGISTER", "UNDO"}

    engine: bpy.props.StringProperty(name="Engine", default="CYCLES")
    resolution_x: bpy.props.IntProperty(name="Width", default=1920)
    resolution_y: bpy.props.IntProperty(name="Height", default=1080)
    frame_start: bpy.props.IntProperty(name="Frame Start", default=1)
    frame_end: bpy.props.IntProperty(name="Frame End", default=250)
    output_path: bpy.props.StringProperty(name="Output Path", default="//render/")
    file_format: bpy.props.StringProperty(name="File Format", default="PNG")

    def execute(self, context):
        set_render_settings(
            context.scene,
            engine=self.engine,
            resolution_x=self.resolution_x,
            resolution_y=self.resolution_y,
            frame_start=self.frame_start,
            frame_end=self.frame_end,
            output_path=self.output_path,
            file_format=self.file_format,
        )
        self.report(
            {"INFO"},
            f"Render settings: {self.engine} {self.resolution_x}x{self.resolution_y} "
            f"frames {self.frame_start}-{self.frame_end}",
        )
        return {"FINISHED"}


_classes = (
    CreatePBRShaderOperator,
    SetRenderSettingsOperator,
)
