import os
import sys
import bpy


def sample_positions(scene, frame):
    scene.frame_set(frame)
    result = {}
    for obj in scene.objects:
        if obj.animation_data and obj.animation_data.nla_tracks:
            result[obj.name] = (
                tuple(obj.location),
                tuple(obj.scale),
                tuple(obj.rotation_euler),
            )
    return result


def positions_differ(pos_a, pos_b, threshold=1e-4):
    loc_a, scale_a, rot_a = pos_a
    loc_b, scale_b, rot_b = pos_b
    return (
        any(abs(a - b) > threshold for a, b in zip(loc_a, loc_b))
        or any(abs(a - b) > threshold for a, b in zip(scale_a, scale_b))
        or any(abs(a - b) > threshold for a, b in zip(rot_a, rot_b))
    )


def compare_frames(frame0_data, frame24_data, threshold=1e-4):
    for name in frame0_data:
        if name in frame24_data:
            if positions_differ(frame0_data[name], frame24_data[name], threshold):
                return True
    return False


def main(blend_path):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    frame0 = sample_positions(scene, 0)
    frame24 = sample_positions(scene, 24)
    label = os.path.basename(blend_path)
    if not frame0:
        print(f"[validate_animation] FAIL: no animated objects in {label}")
        sys.exit(1)
    if compare_frames(frame0, frame24):
        print(f"[validate_animation] PASS: animation confirmed playing in {label}")
    else:
        print(f"[validate_animation] FAIL: all objects static between frame 0 and 24 in {label}")
        sys.exit(1)


if __name__ == "__main__":
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(_resolve(args[0] if args else "scenes/office_scene_01.blend"))
