import glob
import os
import sys
import bpy


def scenes_in_dir(scenes_dir):
    return sorted(
        p for p in glob.glob(os.path.join(scenes_dir, "*.blend"))
        if not p.endswith(".blend1")
    )


def _count_fcurves(action):
    if action is None:
        return 0
    try:
        return sum(
            len(cb.fcurves)
            for layer in action.layers
            for strip in layer.strips
            for cb in strip.channelbags
        )
    except AttributeError:
        return len(action.fcurves)


def check_has_animation(objects_data):
    return any(o["has_animation_data"] for o in objects_data)


def format_report(scene_name, objects_data):
    lines = [f"\n=== {scene_name} ==="]
    for obj in objects_data:
        if not obj["has_animation_data"]:
            continue
        lines.append(f"  {obj['name']}:")
        for track in obj["nla_tracks"]:
            for strip in track["strips"]:
                lines.append(
                    f"    action={strip['action_name']} repeat={strip['repeat']:.2f} "
                    f"blend={strip['blend_type']} fcurves={strip['fcurve_count']}"
                )
    if not any(o["has_animation_data"] for o in objects_data):
        lines.append("  [no animated objects]")
    return "\n".join(lines)


def inspect_scene(blend_path):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    result = []
    for obj in bpy.data.objects:
        entry = {"name": obj.name, "has_animation_data": False, "nla_tracks": []}
        if obj.animation_data and obj.animation_data.nla_tracks:
            entry["has_animation_data"] = True
            for track in obj.animation_data.nla_tracks:
                track_info = {"name": track.name, "strips": []}
                for strip in track.strips:
                    action = strip.action
                    track_info["strips"].append({
                        "action_name": action.name if action else None,
                        "repeat": strip.repeat,
                        "blend_type": strip.blend_type,
                        "fcurve_count": _count_fcurves(action),
                    })
                entry["nla_tracks"].append(track_info)
        result.append(entry)
    return result


def main(scenes_dir):
    blends = scenes_in_dir(scenes_dir)
    if not blends:
        print(f"[inspect_scenes] No .blend files found in {scenes_dir}")
        sys.exit(1)
    failed = []
    for blend_path in blends:
        scene_name = os.path.basename(blend_path)
        objects_data = inspect_scene(blend_path)
        print(format_report(scene_name, objects_data))
        if not check_has_animation(objects_data):
            print(f"[inspect_scenes] FAIL: {scene_name} has no animated objects")
            failed.append(scene_name)
    if failed:
        print(f"\n[inspect_scenes] {len(failed)} scene(s) failed: {failed}")
        sys.exit(1)
    print(f"\n[inspect_scenes] All {len(blends)} scene(s) have animation data.")


if __name__ == "__main__":
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(_resolve(args[0] if args else "scenes"))
