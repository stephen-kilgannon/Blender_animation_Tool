import bpy
from pipeline.asset.infrastructure.asset_library import mark_asset, clear_asset


class MarkAssetOperator(bpy.types.Operator):
    bl_idname = "pipeline.mark_asset"
    bl_label = "Mark Asset"
    bl_options = {"REGISTER", "UNDO"}

    catalog: bpy.props.StringProperty(name="Catalog", default="")
    description: bpy.props.StringProperty(name="Description", default="")
    author: bpy.props.StringProperty(name="Author", default="")

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        mark_asset(obj, catalog=self.catalog, description=self.description, author=self.author)
        self.report({"INFO"}, f"Marked {obj.name} as asset")
        return {"FINISHED"}


class ClearAssetOperator(bpy.types.Operator):
    bl_idname = "pipeline.clear_asset"
    bl_label = "Clear Asset"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        clear_asset(obj)
        self.report({"INFO"}, f"Cleared asset status from {obj.name}")
        return {"FINISHED"}


_classes = (
    MarkAssetOperator,
    ClearAssetOperator,
)
