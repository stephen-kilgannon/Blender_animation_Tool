import argparse
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.character_library import load_registry
from pipeline.emotion_frames import EMOTION_FRAME_MAP

RENDER_DIR = os.path.abspath("renders")


def setup_workbench(scene) -> None:
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "FLAT"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (0.75, 0.75, 0.75, 1.0)
        bg_node.inputs[1].default_value = 1.0
    scene.world = world


def render_pass(scene, camera_name: str, filepath: str) -> None:
    cam = bpy.data.objects.get(camera_name)
    if cam is None:
        print(f"[render_batch] WARNING: camera {camera_name!r} not found, skipping")
        return
    scene.camera = cam
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"[render_batch] Rendered: {filepath}")


def override_all_fills_black(gp_objects: list) -> list:
    saved = []
    for gp_obj in gp_objects:
        for layer in gp_obj.data.layers:
            for frame in layer.frames:
                for stroke in frame.drawing.strokes:
                    if stroke.cyclic:
                        saved.append((stroke, tuple(stroke.fill_color), stroke.fill_opacity))
                        stroke.fill_color = (0.0, 0.0, 0.0, 1.0)
                        stroke.fill_opacity = 1.0
    return saved


def restore_fills(saved: list) -> None:
    for stroke, colour, opacity in saved:
        stroke.fill_color = colour
        stroke.fill_opacity = opacity


# Side and quarter frames are always base+9 and base+19 relative to the
# costume's front-view base frame (e.g. office base=1 → side=10, quarter=20).
_ANGLE_OFFSETS = {"front": 0, "side": 9, "quarter": 19}


def _angle_frame(base: int, angle: str) -> int:
    return base + _ANGLE_OFFSETS[angle]


def render_character(name: str, blend_path: str, cfg: dict = None) -> None:
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    setup_workbench(scene)
    out_dir = os.path.join(RENDER_DIR, name)
    os.makedirs(out_dir, exist_ok=True)

    gp_objects = [o for o in bpy.data.objects if o.type == "GREASEPENCIL"]

    costumes = (cfg or {}).get("costumes", {})
    if costumes:
        for variant_name, variant_cfg in costumes.items():
            base_frame = variant_cfg["frame"]
            for angle in ("front", "side", "quarter"):
                scene.frame_set(_angle_frame(base_frame, angle))
                render_pass(scene, f"{name}_{angle}_cam",
                            os.path.join(out_dir, f"turnaround_{variant_name}_{angle}.png"))
            saved = override_all_fills_black(gp_objects)
            for angle in ("front", "side", "quarter"):
                scene.frame_set(_angle_frame(base_frame, angle))
                render_pass(scene, f"{name}_{angle}_cam",
                            os.path.join(out_dir, f"silhouette_{variant_name}_{angle}.png"))
            restore_fills(saved)
    else:
        for angle in ("front", "side", "quarter"):
            scene.frame_set(_angle_frame(1, angle))
            render_pass(scene, f"{name}_{angle}_cam",
                        os.path.join(out_dir, f"turnaround_{angle}.png"))
        saved = override_all_fills_black(gp_objects)
        for angle in ("front", "side", "quarter"):
            scene.frame_set(_angle_frame(1, angle))
            render_pass(scene, f"{name}_{angle}_cam",
                        os.path.join(out_dir, f"silhouette_{angle}.png"))
        restore_fills(saved)

    scene.frame_set(1)
    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        scene.frame_set(frame_num)
        render_pass(scene, f"{name}_front_cam",
                    os.path.join(out_dir, f"emotion_{emotion.lower()}.png"))

    scene.frame_set(1)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--character", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--registry", default="characters/characters_registry.json")
    parser.add_argument("--characters-dir", default="characters")
    args = parser.parse_args(argv)

    registry = load_registry(args.registry)

    if args.all:
        names = list(registry.keys())
    elif args.character:
        names = [args.character]
    else:
        print("Specify --character NAME or --all")
        sys.exit(1)

    for name in names:
        blend_path = os.path.join(args.characters_dir, name, f"{name}.blend")
        if not os.path.exists(blend_path):
            print(f"[render_batch] SKIP {name}: {blend_path} not found")
            continue
        cfg = registry.get(name, {})
        render_character(name, blend_path, cfg=cfg)


if __name__ == "__main__":
    main()
