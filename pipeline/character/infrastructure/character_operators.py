import bpy
from pipeline.character.infrastructure.character_library import (
    load_registry,
    get_character_config,
    get_template_name,
    setup_emotion_shape_keys,
    setup_sprite_cameras,
    link_library_vfx,
    FACTION_VFX,
)


class CreateCharacterOperator(bpy.types.Operator):
    bl_idname = "pipeline.create_character"
    bl_label = "Create Character"
    bl_options = {"REGISTER", "UNDO"}

    character_name: bpy.props.StringProperty(name="Character Name", default="")
    registry_path: bpy.props.StringProperty(
        name="Registry Path", default="characters/characters_registry.json"
    )
    library_dir: bpy.props.StringProperty(name="Library Dir", default="library/")

    def execute(self, context):
        if not self.character_name:
            self.report({"ERROR"}, "Character name is required")
            return {"CANCELLED"}
        try:
            registry = load_registry(self.registry_path)
            config = get_character_config(registry, self.character_name)
            template_name = get_template_name(config["archetype"])
        except (FileNotFoundError, KeyError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        template_path = f"{self.library_dir}{template_name}"
        bpy.ops.wm.link(
            filepath=template_path,
            directory=f"{template_path}/Collection/",
            filename=self.character_name,
        )
        self.report({"INFO"}, f"Created '{self.character_name}' from {template_name}")
        return {"FINISHED"}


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
    CreateCharacterOperator,
    BuildEmotionMapOperator,
    SetupSpriteCamerasOperator,
    LinkLibraryVFXOperator,
)
