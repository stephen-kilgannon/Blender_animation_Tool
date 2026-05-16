import json
import os
import sys
import bpy


def get_character_path(name, characters_dir):
    return f"{characters_dir}/{name}/{name}.blend"


def get_clip_action_name(clip_name):
    return clip_name


def resolve_shot_config(shot_cfg, clips_cfg):
    result = {
        "duration_frames": shot_cfg["duration_frames"],
        "fps": shot_cfg.get("fps", 24),
        "characters": [],
    }
    for char_entry in shot_cfg["characters"]:
        clip_name = char_entry["clip"]
        if clip_name not in clips_cfg:
            raise KeyError(f"Unknown clip: {clip_name!r}")
        clip = clips_cfg[clip_name]
        result["characters"].append({
            "name": char_entry["name"],
            "clip": clip_name,
            "action_name": get_clip_action_name(clip_name),
            "character": clip["character"],
            "duration_frames": clip["duration_frames"],
            "location": char_entry["location"],
            "start_frame": char_entry.get("start_frame", 1),
        })
    return result


def build_scene(shot_name, resolved_shot, characters_dir, animations_library_path, output_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = resolved_shot["duration_frames"]

    scene_collection = bpy.context.scene.collection
    for char_entry in resolved_shot["characters"]:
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
                strip.repeat = resolved_shot["duration_frames"] / char_entry["duration_frames"]
                strip.extrapolation = 'NOTHING'
                strip.blend_type = 'ADD'

    cam_data = bpy.data.cameras.new("SceneCamera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 8.0
    cam_obj = bpy.data.objects.new("SceneCamera", cam_data)
    scene_collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -10.0, 3.5)
    cam_obj.rotation_euler = (1.5707963, 0.0, 0.0)  # 90° around X: look along +Y toward characters
    scene.camera = cam_obj

    os.makedirs(output_dir, exist_ok=True)
    output_path = f"{output_dir}/{shot_name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=output_path)


def main(shots_registry_path, animations_registry_path, characters_dir, animations_library_path, output_dir):
    with open(shots_registry_path) as f:
        shots = json.load(f)
    with open(animations_registry_path) as f:
        animations = json.load(f)
    clips = animations["clips"]
    for shot_name, shot_cfg in shots.items():
        resolved = resolve_shot_config(shot_cfg, clips)
        build_scene(shot_name, resolved, characters_dir, animations_library_path, output_dir)
        print(f"[scene_builder] {shot_name} → {output_dir}/{shot_name}.blend")


if __name__ == "__main__":
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    shots_reg  = _resolve(args[0] if len(args) > 0 else "shots_registry.json")
    anim_reg   = _resolve(args[1] if len(args) > 1 else "animations_registry.json")
    chars_dir  = _resolve(args[2] if len(args) > 2 else "characters")
    anim_lib   = _resolve(args[3] if len(args) > 3 else "library/animations_library.blend")
    out_dir    = _resolve(args[4] if len(args) > 4 else "scenes")
    main(shots_reg, anim_reg, chars_dir, anim_lib, out_dir)
