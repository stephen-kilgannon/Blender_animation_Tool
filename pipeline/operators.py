import bpy


class PipelineModalOperator(bpy.types.Operator):
    bl_idname = "pipeline.modal_base"
    bl_label = "Pipeline Modal Base"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type == "ESC":
            return self.cancel(context)
        return {"PASS_THROUGH"}

    def cancel(self, context):
        return {"CANCELLED"}
