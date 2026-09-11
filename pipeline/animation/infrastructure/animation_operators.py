import bpy
from pipeline.animation.infrastructure.fcurves import insert_keyframes_safe, insert_keyframes_bulk
from pipeline.animation.infrastructure.camera_rig import build_camera_rig, add_dolly_zoom


class InsertKeyframesOperator(bpy.types.Operator):
    bl_idname = "pipeline.insert_keyframes"
    bl_label = "Insert Keyframes"
    bl_options = {"REGISTER", "UNDO"}

    data_path: bpy.props.StringProperty(name="Data Path", default="location")
    use_bulk: bpy.props.BoolProperty(name="Use Bulk Mode", default=False)
    interpolation: bpy.props.StringProperty(name="Interpolation", default="LINEAR")

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        frame = context.scene.frame_current
        if self.use_bulk:
            insert_keyframes_bulk(obj, self.data_path, [(frame, 0.0)], self.interpolation)
        else:
            insert_keyframes_safe(obj, self.data_path, [frame], self.interpolation)
        self.report({"INFO"}, f"Inserted keyframe at frame {frame} on {obj.name}")
        return {"FINISHED"}


class BuildCameraRigOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_camera_rig"
    bl_label = "Build Camera Rig"
    bl_options = {"REGISTER", "UNDO"}

    offset: bpy.props.FloatProperty(name="Path Offset", default=0.0)

    def execute(self, context):
        cameras = [o for o in context.selected_objects if o.type == "CAMERA"]
        curves = [o for o in context.selected_objects if o.type == "CURVE"]
        if not cameras or not curves:
            self.report({"ERROR"}, "Select exactly one camera and one curve object")
            return {"CANCELLED"}
        build_camera_rig(cameras[0], curves[0], offset=self.offset)
        self.report({"INFO"}, f"Camera rig: {cameras[0].name} → {curves[0].name}")
        return {"FINISHED"}


class DollyZoomOperator(bpy.types.Operator):
    bl_idname = "pipeline.dolly_zoom"
    bl_label = "Dolly Zoom"
    bl_options = {"REGISTER", "UNDO"}

    start_frame: bpy.props.IntProperty(name="Start Frame", default=1, min=0)
    end_frame: bpy.props.IntProperty(name="End Frame", default=50, min=1)
    start_focal: bpy.props.FloatProperty(name="Start Focal Length (mm)", default=50.0, min=1.0)
    end_focal: bpy.props.FloatProperty(name="End Focal Length (mm)", default=24.0, min=1.0)

    def execute(self, context):
        camera = context.active_object
        if camera is None or camera.type != "CAMERA":
            self.report({"ERROR"}, "Active object must be a camera")
            return {"CANCELLED"}
        add_dolly_zoom(camera, self.start_frame, self.end_frame, self.start_focal, self.end_focal)
        self.report(
            {"INFO"},
            f"Dolly zoom: {self.start_focal}mm → {self.end_focal}mm "
            f"over frames {self.start_frame}–{self.end_frame}",
        )
        return {"FINISHED"}


_classes = (
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
)
