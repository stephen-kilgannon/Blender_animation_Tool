import argparse
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy


def list_scene_files(scenes_dir: str) -> list[str]:
    if not os.path.isdir(scenes_dir):
        return []
    return sorted(
        os.path.join(scenes_dir, f)
        for f in os.listdir(scenes_dir)
        if f.endswith(".blend")
    )


def shot_name_from_path(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def frame_output_path(output_dir: str, shot_name: str) -> str:
    return os.path.join(output_dir, shot_name, "frame_####.png")


def render_scene(shot_name: str, blend_path: str, output_dir: str) -> None:
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg_node.inputs[1].default_value = 3.0
    scene.world = world

    out_dir = os.path.join(output_dir, shot_name)
    os.makedirs(out_dir, exist_ok=True)
    scene.render.filepath = frame_output_path(output_dir, shot_name)
    bpy.ops.render.render(animation=True)
    print(f"[render_scenes] {shot_name} → {out_dir}/")


def main() -> None:
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--shot", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--scenes-dir", default="scenes")
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args(argv)

    scenes_dir = _resolve(args.scenes_dir)
    output_dir = _resolve(args.output_dir)

    if args.all:
        paths = list_scene_files(scenes_dir)
    elif args.shot:
        paths = [os.path.join(scenes_dir, f"{args.shot}.blend")]
    else:
        print("Specify --shot NAME or --all")
        sys.exit(1)

    for path in paths:
        if not os.path.exists(path):
            print(f"[render_scenes] SKIP {path}: not found")
            continue
        shot_name = shot_name_from_path(path)
        render_scene(shot_name, path, output_dir)


if __name__ == "__main__":
    main()
