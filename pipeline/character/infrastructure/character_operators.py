import bpy
from pipeline.character.infrastructure.character_library import (
    setup_emotion_shape_keys,
    setup_sprite_cameras,
    link_library_vfx,
    FACTION_VFX,
)


class BuildEmotionMapOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_emotion_map"
    bl_label = "Build Emotion Map"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        if obj.type != "MESH":
            self.report({"ERROR"}, "Active object must be a mesh")
            return {"CANCELLED"}
        states = setup_emotion_shape_keys(obj)
        self.report({"INFO"}, f"Created {len(states)} emotion shape keys: {', '.join(states)}")
        return {"FINISHED"}


class SetupSpriteCamerasOperator(bpy.types.Operator):
    bl_idname = "pipeline.setup_sprite_cameras"
    bl_label = "Setup Sprite Cameras"
    bl_options = {"REGISTER", "UNDO"}

    character_name: bpy.props.StringProperty(name="Character Name", default="character")

    def execute(self, context):
        if not self.character_name:
            self.report({"ERROR"}, "Character name is required")
            return {"CANCELLED"}
        camera_names = setup_sprite_cameras(context.scene, self.character_name)
        self.report(
            {"INFO"}, f"Created {len(camera_names)} sprite cameras: {', '.join(camera_names)}"
        )
        return {"FINISHED"}


class LinkLibraryVFXOperator(bpy.types.Operator):
    bl_idname = "pipeline.link_library_vfx"
    bl_label = "Link Library VFX"
    bl_options = {"REGISTER", "UNDO"}

    faction: bpy.props.StringProperty(name="Faction", default="crew")
    library_path: bpy.props.StringProperty(
        name="Library Path", default="library/devsecops_library.blend"
    )

    def execute(self, context):
        if self.faction not in FACTION_VFX:
            self.report({"ERROR"}, f"Unknown faction: {self.faction!r}")
            return {"CANCELLED"}
        vfx_name = link_library_vfx(context.scene, self.faction, self.library_path)
        self.report({"INFO"}, f"Linked VFX node group '{vfx_name}' from library")
        return {"FINISHED"}


_classes = (
    BuildEmotionMapOperator,
    SetupSpriteCamerasOperator,
    LinkLibraryVFXOperator,
)
