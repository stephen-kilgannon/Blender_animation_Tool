import json
import os
import bpy
from pipeline.scene.application.shot_expander import expand_shots


def get_character_path(name, characters_dir):
    return f"{characters_dir}/{name}/{name}.blend"


def build_scene(concrete_shot, characters_dir, animations_library_path, output_dir):
    shot_name = concrete_shot["name"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = concrete_shot["duration_frames"]
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.fps = concrete_shot["fps"]

    rp = concrete_shot["render_profile"]
    scene.render.resolution_x = rp["resolution"][0]
    scene.render.resolution_y = rp["resolution"][1]

    world = bpy.data.worlds.new("SceneWorld")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = rp["world"]["background_color"]
        bg_node.inputs[1].default_value = rp["world"]["strength"]
    scene.world = world

    scene_collection = bpy.context.scene.collection
    for char_entry in concrete_shot["characters"]:
        char_path = get_character_path(char_entry["name"], characters_dir)

        with bpy.data.libraries.load(char_path, link=False) as (data_from, data_to):
            data_to.objects = [o for o in data_from.objects if o.endswith(".GP")]

        for obj in data_to.objects:
            if obj is None:
                continue
            scene_collection.objects.link(obj)
            obj.location = char_entry["location"]

            with bpy.data.libraries.load(animations_library_path, link=True) as (data_from, data_to_anim):
                data_to_anim.actions = [char_entry["action_name"]]
            action = bpy.data.actions.get(char_entry["action_name"])
            if action is not None:
                obj.animation_data_create()
                track = obj.animation_data.nla_tracks.new()
                track.name = char_entry["action_name"]
                strip = track.strips.new(
                    char_entry["action_name"],
                    char_entry["start_frame"],
                    action,
                )
                if action.slots:
                    strip.action_slot = action.slots[0]
                else:
                    print(f"[scene_builder] WARNING: no slots on action {action.name!r}")
                strip.repeat = concrete_shot["duration_frames"] / char_entry["duration_frames"]
                strip.extrapolation = 'NOTHING'
                strip.blend_type = 'ADD'

    cam_cfg = rp["camera"]
    cam_data = bpy.data.cameras.new("SceneCamera")
    cam_data.type = cam_cfg["type"]
    if cam_cfg["type"] == "ORTHO":
        cam_data.ortho_scale = cam_cfg["ortho_scale"]
    cam_obj = bpy.data.objects.new("SceneCamera", cam_data)
    scene_collection.objects.link(cam_obj)
    cam_obj.location = cam_cfg["location"]
    cam_obj.rotation_euler = cam_cfg["rotation_euler"]
    scene.camera = cam_obj

    os.makedirs(output_dir, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=f"{output_dir}/{shot_name}.blend")


def main(shots_registry_path, layouts_registry_path, render_profiles_path,
         animations_registry_path, characters_dir, animations_library_path, output_dir):
    with open(shots_registry_path) as f:
        shots = json.load(f)
    with open(layouts_registry_path) as f:
        layouts = json.load(f)
    with open(render_profiles_path) as f:
        render_profiles_cfg = json.load(f)
    with open(animations_registry_path) as f:
        animations = json.load(f)
    clips = animations["clips"]
    concrete_shots = expand_shots(shots, layouts, render_profiles_cfg, clips)
    for concrete_shot in concrete_shots:
        build_scene(concrete_shot, characters_dir, animations_library_path, output_dir)
        print(f"[scene_builder] {concrete_shot['name']} → {output_dir}/{concrete_shot['name']}.blend")


if __name__ == "__main__":
    import sys
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    shots_reg    = _resolve(args[0] if len(args) > 0 else "registry/scenes/shots.json")
    layouts_reg  = _resolve(args[1] if len(args) > 1 else "registry/scenes/layouts.json")
    profiles_reg = _resolve(args[2] if len(args) > 2 else "registry/render/render_profiles.json")
    anim_reg     = _resolve(args[3] if len(args) > 3 else "registry/scenes/animations.json")
    chars_dir    = _resolve(args[4] if len(args) > 4 else "characters")
    anim_lib     = _resolve(args[5] if len(args) > 5 else "library/animations_library.blend")
    out_dir      = _resolve(args[6] if len(args) > 6 else "scenes")
    main(shots_reg, layouts_reg, profiles_reg, anim_reg, chars_dir, anim_lib, out_dir)
