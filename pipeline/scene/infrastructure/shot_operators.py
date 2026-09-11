import bpy
from pipeline.scene.infrastructure.shot_builder import build_shot_collections


class BuildShotCollectionsOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_shot_collections"
    bl_label = "Build Shot Collections"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        build_shot_collections(context.scene)
        self.report({"INFO"}, "Created .anim, .fx, .lighting collections")
        return {"FINISHED"}


_classes = (BuildShotCollectionsOperator,)
