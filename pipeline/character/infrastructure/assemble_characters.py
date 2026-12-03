import os
import sys
import bpy
from pipeline.character.domain.registry import load_registry
from pipeline.character.domain.character_schema import validate_character
from pipeline.character.domain.look_frames import (
    VIEW_FRAMES, emotion_shell_frame, look_frame, shell_frame,
)
from pipeline.character.domain.sprite_framing import (
    emotion_floor, figure_height, frame_bounds, frame_passes, framing_specs, sprite_cameras,
)
from pipeline.shared.infrastructure.world import set_flat_background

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
    from pipeline.draw.compositor import composite
    from pipeline.draw.engine import build_paths, emotion_cfg
    from pipeline.draw.face import EMOTION_FRAMES
    from pipeline.draw.palette import build_palette, glow_hex

    adapter = DrawAdapter()
    palette = build_palette(cfg["palette"], cfg["style"])
    adapter.build_materials(gp_obj.data, palette)
    adapter.build_layers(gp_obj.data)
    height = figure_height(cfg, registry_dir)

    def specs_for(paths, view):
        return composite(paths, view, cfg["style"], palette, height)

    from pipeline.draw.shell import emit_shell, load_shell, shell_emotion, shell_for

    for index, look_name in enumerate(cfg["looks"]):
        for view in VIEW_FRAMES:
            frames = adapter.frames_for(gp_obj.data, look_frame(index, view))
            for paths in frame_passes(cfg, look_name, view, registry_dir):
                adapter.apply(frames, specs_for(paths, view), gp_obj.data)
        if shell_for(cfg, look_name, "back"):
            frames = adapter.frames_for(gp_obj.data, shell_frame(index, "back"))
            paths = build_paths(cfg, look_name, "back", registry_dir)
            adapter.apply(frames, specs_for(paths, "front"), gp_obj.data)

    if "emotions" not in cfg:
        return

    # Frame 1 is both the front view and Neutral, so only the other five get their own
    # frame. Each keys every layer: the first look's front body in that emotion's pose,
    # plus its face. An unkeyed layer would hold the previous frame's strokes.
    first_look = next(iter(cfg["looks"]))
    for emotion, frame in EMOTION_FRAMES.items():
        rel = shell_emotion(cfg, first_look, emotion)
        if rel:
            paths = emit_shell(load_shell(rel, registry_dir), rel)
            adapter.apply(adapter.frames_for(gp_obj.data, emotion_shell_frame(emotion)),
                          specs_for(paths, "front"), gp_obj.data)
            continue
        if emotion == "Neutral":
            continue
        posed = emotion_cfg(cfg, emotion)
        body = specs_for(build_paths(posed, first_look, "front", registry_dir), "front")
        face = specs_for(build_paths(posed, first_look, "front", registry_dir,
                                     emotion=emotion), "front")
        adapter.apply(adapter.frames_for(gp_obj.data, frame), body + face, gp_obj.data)

    # an emotion's glow keys the glow material on its frame; the key after the last emotion
    # restores the palette colour for every turnaround frame
    if any("glow" in cfg["emotions"][e] for e in EMOTION_FRAMES):
        for emotion, frame in EMOTION_FRAMES.items():
            adapter.key_role_colour(gp_obj.data, "glow", frame,
                                    glow_hex(palette["glow"], cfg["emotions"][emotion].get("glow", 1.0)))
        adapter.key_role_colour(gp_obj.data, "glow", max(EMOTION_FRAMES.values()) + 1, palette["glow"])


def assemble_character(name: str, cfg: dict, output_dir: str,
                       registry_dir: str = "registry") -> None:
    validate_character(name, cfg)

    output_path = get_output_path(name, output_dir)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP" if cfg["archetype"] == "humanoid" else "BOT.GP"
    gp_obj.data.name = gp_obj.name

    _clear_gp_data(gp_obj.data)
    _draw_engine_looks(gp_obj, cfg, registry_dir)
    _add_gp_effects(gp_obj)

    scene = bpy.context.scene
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_end = 60
    _add_sprite_cameras(scene, name, framing_specs(cfg, registry_dir), emotion_floor(cfg, registry_dir))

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


def _add_sprite_cameras(scene, char_name: str, framed_specs: list, floor: float) -> None:
    for framing in sprite_cameras(*frame_bounds(framed_specs), floor).values():
        bpy.ops.object.camera_add(rotation=framing.rotation, location=framing.location)
        cam = bpy.context.active_object
        cam.name = f"{char_name}_{framing.name}_cam"
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = framing.ortho_scale


def main(registry_path: str, output_dir: str, registry_dir: str = "registry") -> None:
    registry = load_registry(registry_path)
    for name, cfg in registry.items():
        assemble_character(name, cfg, output_dir, registry_dir)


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
    if len(positional) > 2:
        # a third positional is the pre-Phase-6 library argument; silently shifting it
        # into the output slot would write .blend files into library/
        print(f"[assemble] usage: <registry> <output_dir> [--character NAME]; got {positional}")
        sys.exit(1)
    reg_path = positional[0] if len(positional) > 0 else os.path.join(registry_dir, "characters")
    out      = positional[1] if len(positional) > 1 else "characters"

    if character_filter:
        registry = load_registry(reg_path)
        cfg = registry.get(character_filter)
        if cfg is None:
            print(f"[assemble] Character not found: {character_filter}")
            sys.exit(1)
        assemble_character(character_filter, cfg, out, registry_dir)
    else:
        main(reg_path, out, registry_dir)
