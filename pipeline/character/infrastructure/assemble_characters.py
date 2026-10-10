import os
import shutil
import sys
import bpy
from pipeline.character.infrastructure.character_library import load_registry
from pipeline.character.domain.character_schema import validate_character
from pipeline.character.domain.look_frames import VIEW_FRAMES, look_frame
from pipeline.shared.infrastructure.world import set_flat_background

TEMPLATE_MAP = {
    "humanoid":          "humanoid_template.blend",
    "humanoid_template": "humanoid_template.blend",
    "bot:companion":     "bot_template.blend",
    "bot:heavy_mech":    "heavy_mech_template.blend",
}

def uses_draw_engine(cfg: dict) -> bool:
    return cfg.get("engine") == "draw"


def get_template_path(archetype: str, library_dir: str, body_template: str = None,
                      bot_class: str = None) -> str:
    key = {"bot": f"bot:{bot_class or 'companion'}"}.get(archetype, body_template or archetype)
    if key not in TEMPLATE_MAP:
        raise ValueError(f"Unknown template key: {key!r}. Valid: {list(TEMPLATE_MAP)}")
    return f"{library_dir}/{TEMPLATE_MAP[key]}"


def get_output_path(name: str, base_dir: str) -> str:
    return f"{base_dir}/{name}/{name}.blend"


def _add_gp_effects(gp_obj) -> None:
    # Subtle glow only — rim effects made 2D characters look dark/alien
    fx = gp_obj.shader_effects
    glow = fx.new(name="Glow", type="FX_GLOW")
    glow.threshold = 0.9
    glow.size = (4, 4)


def _clear_gp_data(gp_data) -> None:
    for layer in list(gp_data.layers):
        gp_data.layers.remove(layer)
    gp_data.materials.clear()


def _draw_engine_looks(gp_obj, cfg: dict, registry_dir: str) -> None:
    from pipeline.draw.adapter import DrawAdapter
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.compositor import composite
    from pipeline.draw.engine import build_paths
    from pipeline.draw.face import EMOTION_FRAMES
    from pipeline.draw.palette import build_palette
    from pipeline.draw.skeleton import solve_skeleton

    adapter = DrawAdapter()
    palette = build_palette(cfg["palette"], cfg["style"])
    adapter.build_materials(gp_obj.data, palette)
    adapter.build_layers(gp_obj.data)

    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], registry_dir),
                              cfg.get("anatomy", {}))
    height = solve_skeleton({**anatomy, "pose": cfg.get("pose", {})}).height()

    def specs_for(paths, view):
        return composite(paths, view, cfg["style"], palette, height)

    for index, look_name in enumerate(cfg["looks"]):
        for view in VIEW_FRAMES:
            frames = adapter.frames_for(gp_obj.data, look_frame(index, view))
            for emotion in (None, "Neutral") if "emotions" in cfg else (None,):
                paths = build_paths(cfg, look_name, view, registry_dir, emotion=emotion)
                adapter.apply(frames, specs_for(paths, view), gp_obj.data)

    # a bot's expression is its screen, drawn with its look, so it has no emotion frames
    if "emotions" not in cfg:
        return

    # Frame 1 is both the front view and Neutral, so only the other five get their own
    # frame. Each keys every layer: the first look's front body, unchanged, plus that
    # emotion's face. An unkeyed layer would hold the previous frame's strokes.
    first_look = next(iter(cfg["looks"]))
    body = specs_for(build_paths(cfg, first_look, "front", registry_dir), "front")
    for emotion, frame in EMOTION_FRAMES.items():
        if emotion == "Neutral":
            continue
        face = specs_for(build_paths(cfg, first_look, "front", registry_dir,
                                     emotion=emotion), "front")
        adapter.apply(adapter.frames_for(gp_obj.data, frame), body + face, gp_obj.data)


def assemble_character(name: str, cfg: dict, library_dir: str, output_dir: str,
                       registry_dir: str = "registry") -> None:
    validate_character(name, cfg)

    archetype = cfg["archetype"]
    template_path = get_template_path(archetype, library_dir,
                                      bot_class=cfg.get("gen", {}).get("bot_class"))
    output_path = get_output_path(name, output_dir)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy(template_path, output_path)
    bpy.ops.wm.open_mainfile(filepath=output_path)

    collection_name = "HUM_Template" if archetype == "humanoid" else "BOT_Template"
    bpy.ops.wm.append(
        filepath=template_path + f"/Collection/{collection_name}",
        directory=template_path + "/Collection/",
        filename=collection_name,
    )

    gp_name = "HUM.GP" if archetype == "humanoid" else "BOT.GP"
    gp_obj = bpy.data.objects.get(gp_name)
    for suffix in (".001", ".002", ".003"):
        dup = bpy.data.objects.get(f"{gp_name}{suffix}")
        if dup:
            bpy.data.objects.remove(dup, do_unlink=True)

    if gp_obj:
        _clear_gp_data(gp_obj.data)
        _draw_engine_looks(gp_obj, cfg, registry_dir)
        _add_gp_effects(gp_obj)

    scene = bpy.context.scene
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_end = 60
    _add_sprite_cameras(scene, name, gp_obj)

    # Grey background matching reference (#737373)
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    set_flat_background(world)

    # Standard (no tone mapping) — AgX crushes flat GP fills to near-black
    scene.view_settings.view_transform = "Standard"

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[assemble] {name} → {output_path}")


_FRAME_FILL = 0.97


def compute_ortho_scale(gp_height: float) -> float:
    return gp_height / _FRAME_FILL


def _add_sprite_cameras(scene, char_name: str, gp_obj) -> None:
    gp_height = 5.0
    center_z = 2.5
    if gp_obj is not None:
        # bound_box is cached until the depsgraph re-evaluates the strokes just drawn
        bpy.context.view_layer.update()
        bb = gp_obj.bound_box
        zs = [v[2] for v in bb]
        if zs:
            gp_height = max(zs) - min(zs)
            center_z = (max(zs) + min(zs)) / 2.0
    ortho_scale = compute_ortho_scale(gp_height)
    positions_rots = {
        "front":   ((0.0,    -6.0,  center_z), (1.5708, 0.0, 0.0)),
        "side":    ((6.0,     0.0,  center_z), (1.5708, 0.0, 1.5708)),
        "quarter": ((4.243, -4.243, center_z), (1.5708, 0.0, 0.7854)),
    }
    for angle_name, (loc, rot) in positions_rots.items():
        bpy.ops.object.camera_add(rotation=rot, location=loc)
        cam = bpy.context.active_object
        cam.name = f"{char_name}_{angle_name}_cam"
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho_scale

    max_z = center_z + gp_height / 2.0
    emotion_center_z = max_z - gp_height * 0.12
    emotion_ortho_scale = gp_height * 0.22 / _FRAME_FILL
    bpy.ops.object.camera_add(rotation=(1.5708, 0.0, 0.0), location=(0.0, -6.0, emotion_center_z))
    emo_cam = bpy.context.active_object
    emo_cam.name = f"{char_name}_emotion_cam"
    emo_cam.data.type = "ORTHO"
    emo_cam.data.ortho_scale = emotion_ortho_scale


def main(registry_path: str, library_dir: str, output_dir: str,
         registry_dir: str = "registry") -> None:
    registry = load_registry(registry_path)
    for name, cfg in registry.items():
        assemble_character(name, cfg, library_dir, output_dir, registry_dir)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    registry_dir = "registry"
    skip = set()
    if "--registry-dir" in args:
        idx = args.index("--registry-dir")
        if idx + 1 < len(args):
            registry_dir = args[idx + 1]
            skip = {idx, idx + 1}
        else:
            skip = {idx}

    character_filter = None
    char_skip = set()
    if "--character" in args:
        idx = args.index("--character")
        if idx + 1 < len(args):
            character_filter = args[idx + 1]
            char_skip = {idx, idx + 1}
        else:
            char_skip = {idx}

    positional = [a for i, a in enumerate(args) if i not in skip | char_skip and not a.startswith("--")]
    reg_path = positional[0] if len(positional) > 0 else os.path.join(registry_dir, "characters")
    lib      = positional[1] if len(positional) > 1 else "library"
    out      = positional[2] if len(positional) > 2 else "characters"

    if character_filter:
        registry = load_registry(reg_path)
        cfg = registry.get(character_filter)
        if cfg is None:
            print(f"[assemble] Character not found: {character_filter}")
            sys.exit(1)
        assemble_character(character_filter, cfg, lib, out, registry_dir)
    else:
        main(reg_path, lib, out, registry_dir)
