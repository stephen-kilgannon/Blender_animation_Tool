import argparse
import os
import sys
import bpy
from pipeline.character.infrastructure.character_library import load_registry
from pipeline.character.infrastructure.gen_humanoid_template import EMOTION_FRAME_MAP

RENDER_DIR = os.path.abspath("renders")


def _set_render_settings(scene) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = False
    world.color = (0.200, 0.200, 0.200)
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
        gp_data = getattr(gp_obj, "data", None)
        if gp_data is not None and hasattr(gp_data, "layers"):
            for layer in gp_data.layers:
                if layer.name == "fx":
                    prev = getattr(layer, "hide", False)
                    saved.append(("layer_hide", layer, prev))
                    try:
                        layer.hide = True
                    except AttributeError:
                        pass
                prev_opacity = getattr(layer, "opacity", 1.0)
                saved.append(("layer_opacity", layer, prev_opacity))
                try:
                    layer.opacity = 1.0
                except AttributeError:
                    pass
        for mat_slot in gp_obj.material_slots:
            mat = mat_slot.material
            if mat is None:
                continue
            gp = getattr(mat, "grease_pencil", None)
            if gp is None:
                continue
            saved.append(("mat", gp, "stroke_color", tuple(gp.color)))
            gp.color = (0.0, 0.0, 0.0, 1.0)
            saved.append(("mat", gp, "fill_color", tuple(gp.fill_color)))
            gp.fill_color = (0.0, 0.0, 0.0, 1.0)
            prev_show_fill = getattr(gp, "show_fill", True)
            saved.append(("mat_show_fill", gp, prev_show_fill))
            try:
                gp.show_fill = True
            except AttributeError:
                pass
    return saved


def restore_fills(saved: list) -> None:
    for item in saved:
        if item[0] == "layer_hide":
            _, layer, prev = item
            try:
                layer.hide = prev
            except AttributeError:
                pass
        elif item[0] == "layer_opacity":
            _, layer, prev = item
            try:
                layer.opacity = prev
            except AttributeError:
                pass
        elif item[0] == "mat_show_fill":
            _, gp, prev = item
            try:
                gp.show_fill = prev
            except AttributeError:
                pass
        else:
            _, gp, kind, colour = item
            if kind == "stroke_color":
                gp.color = colour
            else:
                gp.fill_color = colour


_ANGLE_OFFSETS = {"front": 0, "side": 9, "quarter": 19}
_LOOK_FRAME_BASE = {"default": 1, "office": 1, "field": 31}


_BOT_CAMERA_PARAMS = {
    "companion":  {"ortho_scale": 7.0,  "center_z": 3.0},
    "heavy_mech": {"ortho_scale": 12.0, "center_z": 3.0},
}


def _angle_frame(base: int, angle: str) -> int:
    return base + _ANGLE_OFFSETS[angle]


def _bot_camera_params(bot_class: str) -> dict | None:
    return _BOT_CAMERA_PARAMS.get(bot_class)


def _adjust_cameras_for_bot(char_name: str, bot_class: str) -> None:
    params = _bot_camera_params(bot_class)
    if params is None:
        return
    for angle in ("front", "side", "quarter"):
        cam = bpy.data.objects.get(f"{char_name}_{angle}_cam")
        if cam is not None:
            cam.data.ortho_scale = params["ortho_scale"]
            cam.location.z = params["center_z"]


def render_character(name: str, blend_path: str, cfg: dict = None) -> None:
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    _set_render_settings(scene)
    bot_class = (cfg or {}).get("gen", {}).get("bot_class")
    if bot_class:
        _adjust_cameras_for_bot(name, bot_class)
    out_dir = os.path.join(RENDER_DIR, name)
    os.makedirs(out_dir, exist_ok=True)

    gp_objects = [o for o in bpy.data.objects if o.type == "GREASEPENCIL"]

    looks = (cfg or {}).get("looks", {})
    if looks:
        for look_name in looks:
            base_frame = _LOOK_FRAME_BASE.get(look_name, 1)
            for angle in ("front", "side", "quarter"):
                scene.frame_set(_angle_frame(base_frame, angle))
                render_pass(scene, f"{name}_{angle}_cam",
                            os.path.join(out_dir, f"turnaround_{look_name}_{angle}.png"))
            saved = override_all_fills_black(gp_objects)
            for angle in ("front", "side", "quarter"):
                scene.frame_set(_angle_frame(base_frame, angle))
                render_pass(scene, f"{name}_{angle}_cam",
                            os.path.join(out_dir, f"silhouette_{look_name}_{angle}.png"))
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
    emotion_cam = f"{name}_emotion_cam"
    if bpy.data.objects.get(emotion_cam) is None:
        emotion_cam = f"{name}_front_cam"
    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        scene.frame_set(frame_num)
        render_pass(scene, emotion_cam,
                    os.path.join(out_dir, f"emotion_{emotion.lower()}.png"))

    scene.frame_set(1)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--character", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--registry", default="registry/characters")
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
