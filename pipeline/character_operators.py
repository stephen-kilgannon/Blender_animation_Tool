import bpy
from pipeline.character_library import (
    load_registry,
    get_character_config,
    get_template_name,
    get_palette_colors,
    setup_emotion_shape_keys,
    setup_sprite_cameras,
    link_library_vfx,
    PALETTE_COLORS,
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
        except (FileNotFoundError, KeyError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        template_name = get_template_name(config["archetype"])
        template_path = f"{self.library_dir}{template_name}"
        bpy.ops.wm.link(
            filepath=template_path,
            directory=f"{template_path}/Collection/",
            filename=self.character_name,
        )
        self.report({"INFO"}, f"Created '{self.character_name}' from {template_name}")
        return {"FINISHED"}


class ApplyFactionPaletteOperator(bpy.types.Operator):
    bl_idname = "pipeline.apply_faction_palette"
    bl_label = "Apply Faction Palette"
    bl_options = {"REGISTER", "UNDO"}

    palette_name: bpy.props.StringProperty(name="Palette Name", default="crew_cyan")

    def execute(self, context):
        selected = context.selected_objects
        if not selected:
            self.report({"ERROR"}, "No objects selected")
            return {"CANCELLED"}
        if self.palette_name not in PALETTE_COLORS:
            self.report({"ERROR"}, f"Unknown palette: {self.palette_name!r}")
            return {"CANCELLED"}
        colors = PALETTE_COLORS[self.palette_name]
        for obj in selected:
            if obj.type == "MESH":
                for slot in obj.material_slots:
                    if slot.material and slot.material.use_nodes:
                        for node in slot.material.node_tree.nodes:
                            if node.type == "BSDF_PRINCIPLED":
                                node.inputs["Base Color"].default_value = colors["primary"]
        self.report(
            {"INFO"}, f"Applied palette '{self.palette_name}' to {len(selected)} objects"
        )
        return {"FINISHED"}
