import json
import math
import os
import sys
import bpy

_PROP_INDEX = {"x": 0, "y": 1, "z": 2}


def _parse_prop(prop):
    parts = prop.rsplit(".", 1)
    if len(parts) == 2 and parts[1] in _PROP_INDEX:
        return parts[0], _PROP_INDEX[parts[1]]
    return prop, 0


def build_keyframes(amplitude, frequency, duration_frames, fps=24, phase=0.0):
    result = []
    for frame in range(duration_frames):
        value = amplitude * math.sin(2 * math.pi * frequency * frame / fps + phase)
        result.append((frame, value))
    return result


def build_clip_keyframes(clip_cfg, presets):
    preset_name = clip_cfg["preset"]
    if preset_name not in presets:
        raise ValueError(f"Unknown preset: {preset_name!r}")
    preset = presets[preset_name]
    amplitude_scale = clip_cfg.get("amplitude_scale", 1.0)
    duration_frames = clip_cfg["duration_frames"]
    result = {}
    for track in preset["tracks"]:
        kfs = build_keyframes(
            track["amplitude"] * amplitude_scale,
            track["frequency"],
            duration_frames,
        )
        result[track["prop"]] = kfs
    return result


def create_action_for_clip(clip_name, keyframes_by_prop):
    action = bpy.data.actions.new(name=clip_name)
    action.use_fake_user = True
    slot = action.slots.new(id_type='OBJECT', name=clip_name)
    layer = action.layers.new(name='Layer')
    strip = layer.strips.new(type='KEYFRAME')
    channelbag = strip.channelbags.new(slot=slot)
    for prop, kfs in keyframes_by_prop.items():
        data_path, array_index = _parse_prop(prop)
        fcurve = channelbag.fcurves.new(data_path=data_path, index=array_index)
        for frame, value in kfs:
            kp = fcurve.keyframe_points.insert(frame, value)
            kp.interpolation = "BEZIER"
        fcurve.update()
    return action


def generate_animations_library(registry, output_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for clip_name, clip_cfg in registry["clips"].items():
        kfs_by_prop = build_clip_keyframes(clip_cfg, registry["presets"])
        create_action_for_clip(clip_name, kfs_by_prop)
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=output_path)


def main(registry_path, output_path):
    with open(registry_path) as f:
        registry = json.load(f)
    generate_animations_library(registry, output_path)


if __name__ == "__main__":
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reg = _resolve(args[0] if len(args) > 0 else "animations_registry.json")
    out = _resolve(args[1] if len(args) > 1 else "library/animations_library.blend")
    main(reg, out)
