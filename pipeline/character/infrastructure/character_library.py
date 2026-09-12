import json
import bpy

# Sourced from World.md §5 and character spec sheets.
# crew palette: Cyan + Navy + Construction Orange  (World.md)
# corp palette: Magenta + Crimson + Terminal Green (World.md, baddies/profile.md)
PALETTE_COLORS = {
    "crew_cyan": {
        "primary":   (0.0,   1.0,   1.0,   1.0),  # crew cyan glow  #00FFFF
        "secondary": (0.0,   0.188, 0.376, 1.0),  # crew navy       #003060
        "accent":    (1.0,   0.420, 0.0,   1.0),  # construction orange #FF6B00
    },
    "corp_grey": {
        "primary":   (0.173, 0.173, 0.173, 1.0),  # corp charcoal   #2C2C2C
        "secondary": (0.863, 0.078, 0.235, 1.0),  # crimson red     #DC143C (enforcer visor)
        "accent":    (1.0,   0.0,   0.502, 1.0),  # corp magenta    #FF0080 (cryptolocker cage)
    },
}

FACTION_VFX = {
    "crew": "data_steam_blue",
    "corp": "laser_grid_red",
}

EMOTION_STATES = ["Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"]

SPRITE_ANGLES = {
    "front":   (1.5708, 0.0, 0.0),
    "side":    (1.5708, 0.0, 1.5708),
    "quarter": (1.5708, 0.0, 0.7854),
}


def load_registry(registry_path):
    import pathlib
    p = pathlib.Path(registry_path)
    if p.is_dir():
        return {
            f.stem: json.loads(f.read_text())
            for f in sorted(p.glob("*.json"))
        }
    with open(registry_path, "r") as f:
        return json.load(f)


def get_character_config(registry, name):
    if name not in registry:
        raise KeyError(f"Character '{name}' not found in registry")
    return registry[name]


def get_template_name(archetype):
    if archetype == "humanoid":
        return "humanoid_template.blend"
    if archetype == "bot":
        return "bot_template.blend"
    raise ValueError(f"Unknown archetype: {archetype!r}")


def get_palette_colors(palette_name):
    if palette_name not in PALETTE_COLORS:
        raise KeyError(f"Palette '{palette_name}' not defined")
    return PALETTE_COLORS[palette_name]


def setup_emotion_shape_keys(obj):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    for name in EMOTION_STATES:
        obj.shape_key_add(name=name)
    return EMOTION_STATES[:]


def setup_sprite_cameras(scene, character_name):
    camera_names = []
    for angle_name, rotation in SPRITE_ANGLES.items():
        cam_data = bpy.data.cameras.new(f"{character_name}_{angle_name}_cam")
        cam_obj = bpy.data.objects.new(f"{character_name}_{angle_name}_cam", cam_data)
        scene.collection.objects.link(cam_obj)
        cam_obj.rotation_euler = rotation
        camera_names.append(cam_obj.name)
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_end = 12
    return camera_names


def link_library_vfx(scene, faction, library_path):
    # scene reserved for future compositor node tree linking
    vfx_name = FACTION_VFX[faction]
    with bpy.data.libraries.load(library_path, link=True) as (data_from, data_to):
        if vfx_name in data_from.node_groups:
            data_to.node_groups = [vfx_name]
    return vfx_name
