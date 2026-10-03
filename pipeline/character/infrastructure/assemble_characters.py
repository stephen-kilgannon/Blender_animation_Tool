import json
import os
import shutil
import sys
import bpy
from pipeline.gp.infrastructure.gp_utils import hex_to_rgba, new_gp_layer, new_gp_frame, make_gp_material, add_rect_stroke
from pipeline.gp.infrastructure.stroke_variants import (
    apply_scale_to_gp_object,
    apply_build_variant_to_gp_object,
    attach_hair,
    attach_accessory,
)
from pipeline.character.infrastructure.character_library import load_registry
from pipeline.character.domain.character_schema import validate_character
from pipeline.character.infrastructure.registry_loader import Registry as _Registry
from pipeline.character.domain.look_frames import VIEW_FRAMES, look_frame
from pipeline.shared.infrastructure.world import set_flat_background

_REGISTRY = None

def _get_registry() -> _Registry:
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = _Registry()
    return _REGISTRY

HUMANOID_SLOT_MAP = {
    "suit":       "GP.Suit",
    "jacket":     "GP.Suit",
    "jumpsuit":   "GP.Suit",
    "hoodie":     "GP.Suit",
    "chassis":    "GP.Suit",
    "undershirt": "GP.Shirt",
    "shirt":      "GP.Shirt",
    "blazer":     "GP.Suit",
    "trousers":   "GP.Suit",
    "jeans":      "GP.Suit",
    "boots":      "GP.Suit",
    "shoes":      "GP.Suit",
    "vest":       "GP.Suit",
    "tie":        "GP.Accent",
    "sneakers":   "GP.Accent",
    "glow":       "GP.Glow",
    "display":    "GP.Glow",
    "accent":     "GP.Accent",
    "visor":      "GP.Accent",
    "cage":       "GP.Accent",
    "terminal":   "GP.Glow",
    "secondary":  "GP.Accent",
    # new look color keys
    "bodysuit":   "GP.Suit",
    "scan_line":  "GP.Accent",
}

BOT_SLOT_MAP = {
    "head_casing": "GP.Chassis",
    "torso_casing": "GP.Chassis",
    "arm_casing":   "GP.Chassis",
    "chassis":      "GP.Chassis",
    "secondary":    "GP.Accent",
    "display":      "GP.Screen",
    "cage":         "GP.Cage",
}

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
    if archetype == "bot":
        key = f"bot:{bot_class}" if bot_class else "bot:companion"
    else:
        key = body_template if body_template else archetype
    if key not in TEMPLATE_MAP:
        raise ValueError(f"Unknown template key: {key!r}. Valid: {list(TEMPLATE_MAP)}")
    return f"{library_dir}/{TEMPLATE_MAP[key]}"


def get_output_path(name: str, base_dir: str) -> str:
    return f"{base_dir}/{name}/{name}.blend"


_FILL_VARIANTS = {"GP.Suit": "GP.Suit.Fill"}

def apply_color_overrides(gp_data, colors: dict, slot_map: dict) -> None:
    for color_key, hex_val in colors.items():
        mat_name = slot_map.get(color_key)
        if mat_name is None:
            continue
        rgba = hex_to_rgba(hex_val)
        targets = {mat_name, _FILL_VARIANTS.get(mat_name)}
        for mat in gp_data.materials:
            if mat and mat.name in targets:
                mat.grease_pencil.fill_color = rgba


def apply_skin_tone(gp_data, skin_tone: str) -> None:
    rgba = hex_to_rgba(skin_tone)
    for mat in gp_data.materials:
        if mat and mat.name == "GP.Skin":
            mat.grease_pencil.fill_color = rgba
            break


def apply_face_materials(gp_data, face_cfg: dict) -> None:
    overrides = {}
    if "iris_color" in face_cfg:
        overrides["GP.Eye.Iris"] = hex_to_rgba(face_cfg["iris_color"])
    if "lip_color" in face_cfg:
        overrides["GP.Lip"] = hex_to_rgba(face_cfg["lip_color"])
    if "highlight_color" in face_cfg:
        overrides["GP.Skin.Highlight"] = hex_to_rgba(face_cfg["highlight_color"])
    if not overrides:
        return
    for mat in gp_data.materials:
        if mat and mat.name in overrides:
            mat.grease_pencil.fill_color = overrides[mat.name]


def apply_face_scale(gp_data, face_scale: float) -> None:
    if face_scale == 1.0:
        return
    for layer in gp_data.layers:
        if layer.name != "face" and not layer.name.startswith("face."):
            continue
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                for pt in stroke.points:
                    x, y, z = pt.position
                    pt.position = (x * face_scale, y, z)


def apply_emotion_specs(gp_data, emotions_cfg: dict, anatomy: dict, face_cfg: dict) -> None:
    # The registry emotions block uses the draw-engine transform vocabulary
    # (brow.L, eye.L, mouth). The legacy path cannot read it, so it falls back
    # to _EMOTION_SPECS until Phase 5 migrates the character.
    if any("." in key for block in emotions_cfg.values() for key in block):
        emotions_cfg = {}
    if not emotions_cfg:
        return
    from pipeline.character.infrastructure.gen_humanoid_template import (
        EMOTION_FRAME_MAP, _resolve_emotion_spec,
        _brows, _eyes, _nose, _mouth,
        compute_landmarks,
    )
    from pipeline.gp.infrastructure.gp_utils import new_gp_frame

    lm = compute_landmarks({**anatomy, "head_count": 5.0})
    mi = {mat.name: i for i, mat in enumerate(gp_data.materials) if mat}
    face_layer = next((l for l in gp_data.layers if l.name == "face"), None)
    if face_layer is None:
        return

    _brow_w = anatomy.get("brow_weight", 22)
    _eye_rx = anatomy.get("eye_rx")
    _eye_rz = anatomy.get("eye_rz")
    _base_arch = face_cfg.get("brow_arch", 0.0)

    for emotion, emo_frame in EMOTION_FRAME_MAP.items():
        if emotion not in emotions_cfg:
            continue
        spec = _resolve_emotion_spec(emotion, emotions_cfg)

        existing = next((f for f in face_layer.frames if f.frame_number == emo_frame), None)
        if existing is not None:
            face_layer.frames.remove(existing.frame_number)
        frame = face_layer.frames.new(frame_number=emo_frame)

        _brows(frame, lm, mi.get("GP.Outline", 0),
               inner_dz=spec["inner_dz"],
               outer_dz=spec["outer_dz"],
               line_width=spec.get("brow_weight", _brow_w),
               arch=spec.get("brow_arch", _base_arch))
        _eyes(frame, lm, mi, openness=spec["openness"],
              rx_sclera=_eye_rx, rz_sclera=_eye_rz)
        _nose(frame, lm, mi.get("GP.Outline", 0))
        _mouth(frame, lm, mi, shape=spec["mouth"])


def apply_signature_fx(gp_data, fx_list: list, lm: dict = None) -> None:
    if not fx_list:
        return

    fx_layer = new_gp_layer(gp_data, "fx")
    frame    = new_gp_frame(fx_layer, 1)

    for fx in fx_list:
        attach = fx.get("attach", "")
        if attach and lm is None:
            continue

        fx_type   = fx["type"]
        color_hex = fx["color"]
        rgba      = hex_to_rgba(color_hex)
        size      = fx.get("size", fx.get("default_size", 0.05))

        cx, cz = 0.0, 0.0
        if attach and lm is not None:
            pos = lm.get(attach)
            if isinstance(pos, tuple):
                cx, cz = pos[0], pos[1]

        fx_fill = rgba if fx.get("show_fill", False) else None
        mat_name = f"GP.FX.{fx_type}"
        mat = make_gp_material(
            mat_name,
            fill_color   = fx_fill,
            stroke_color = rgba,
            show_stroke  = fx.get("show_stroke", False),
        )
        gp_data.materials.append(mat)
        mat_idx = len(gp_data.materials) - 1
        add_rect_stroke(frame, cx - size, cz - size, cx + size, cz + size,
                        mat_idx=mat_idx, line_width=5, fill_color=fx_fill)



def _add_gp_effects(gp_obj) -> None:
    # Subtle glow only — rim effects made 2D characters look dark/alien
    fx = gp_obj.shader_effects
    glow = fx.new(name="Glow", type="FX_GLOW")
    glow.threshold = 0.9
    glow.size = (4, 4)



def _legacy_looks(cfg: dict) -> list:
    if "looks" in cfg:
        return list(cfg["looks"].values())
    if "look" in cfg:
        return [cfg["look"]]
    if "costumes" in cfg:
        return [{"pieces": v.get("pieces", []), "colors": v.get("colors", {})}
                for v in cfg["costumes"].values()]
    return []


def _legacy_looks_draw(gp_obj, cfg: dict, anatomy: dict, gen: dict) -> None:
    from pipeline.character.infrastructure.gen_humanoid_template import (
        compute_landmarks, LAYERS as _CANONICAL_LAYERS,
    )
    from pipeline.gp.application.draw_registry import draw_look as _draw_look
    # Legacy template strokes live in a 5.0-head space (apply_scale_to_gp_object only
    # rescales strokes that exist before this point), so legacy costumes must match it.
    # Verified 2026-10-03: true head_count put trevor's chest badge on his forehead.
    lm = compute_landmarks({**anatomy, "head_count": 5.0})
    apply_signature_fx(gp_obj.data, gen.get("signature_fx", []), lm=lm)

    for index, look in enumerate(_legacy_looks(cfg)):
        apply_color_overrides(gp_obj.data, look.get("colors", {}), HUMANOID_SLOT_MAP)
        frames = {}
        for view in VIEW_FRAMES:
            layers_dict = {}
            for layer_name, _, _ in _CANONICAL_LAYERS:
                layer_obj = gp_obj.data.layers.get(layer_name)
                if layer_obj is None:
                    layer_obj = new_gp_layer(gp_obj.data, layer_name)
                layers_dict[layer_name] = new_gp_frame(layer_obj, look_frame(index, view))
            frames[view] = layers_dict
        # Legacy costume functions emit front-view geometry onto the default "color"
        # layer; the draw engine replaces both, and Phase 6 deletes this path.
        front = {**frames["front"], "color": frames["front"].get("torso")}
        _draw_look(front, lm, anatomy, look, gp_obj.data)


def _clear_gp_data(gp_data) -> None:
    for layer in list(gp_data.layers):
        gp_data.layers.remove(layer)
    gp_data.materials.clear()


def _draw_engine_looks(gp_obj, cfg: dict, registry_dir: str) -> None:
    from pipeline.draw.adapter import DrawAdapter
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.compositor import composite
    from pipeline.draw.constants import LAYER_STACK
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
    height = solve_skeleton(anatomy).height()

    def specs_for(paths, view):
        return composite(paths, view, cfg["style"], palette, height)

    for index, look_name in enumerate(cfg["looks"]):
        for view in VIEW_FRAMES:
            frames = adapter.frames_for(gp_obj.data, look_frame(index, view))
            for emotion in (None, "Neutral"):
                paths = build_paths(cfg, look_name, view, registry_dir, emotion=emotion)
                adapter.apply(frames, specs_for(paths, view), gp_obj.data)

    # Frame 1 is both the front view and Neutral, so only the other five get their own
    # frame. They key every face layer and nothing else: an empty key on a body layer
    # would end Grease Pencil's hold of frame 1's body, and an unkeyed face layer would
    # hold the previous emotion's strokes.
    face_layers = {name for name in LAYER_STACK if name.startswith("face")}
    first_look = next(iter(cfg["looks"]))
    for emotion, frame in EMOTION_FRAMES.items():
        if emotion == "Neutral":
            continue
        specs = specs_for(build_paths(cfg, first_look, "front", registry_dir,
                                      emotion=emotion), "front")
        frames = adapter.frames_for(gp_obj.data, frame, layers=face_layers)
        adapter.apply(frames, specs, gp_obj.data)


def assemble_character(name: str, cfg: dict, library_dir: str, output_dir: str,
                       registry_dir: str = "registry") -> None:
    validate_character(name, cfg)

    archetype = cfg["archetype"]
    gen = cfg.get("gen", {})

    if "anatomy" in cfg:
        _reg = _get_registry()
        anatomy = _reg.resolve_anatomy(cfg)
        gen = gen.copy()
        gen.setdefault("head_count",    cfg["anatomy"].get("head_count", 5.0))
        gen.setdefault("build",         cfg["anatomy"].get("build", "athletic"))
        gen.setdefault("gender",        cfg["anatomy"].get("gender", "neutral"))
        gen.setdefault("hair",          cfg.get("hair", {"mode": "none", "color": "#000000"}))
        gen.setdefault("accessories",   cfg.get("accessories", []))
        gen.setdefault("signature_fx",  cfg.get("fx", []))
        gen.setdefault("skin_tone",     cfg.get("skin", {}).get("tone", "#C49D6C"))
        gen.setdefault("face_scale",    cfg.get("face", {}).get("scale", 1.0))
        gen.setdefault("face",          cfg.get("face",     {}))
        gen.setdefault("emotions",      cfg.get("emotions", {}))
        gen.setdefault("body_template", None)
        gen.setdefault("silhouette",    "clean_severe")
    else:
        from pipeline.character.application.anatomy_profiles import resolve_anatomy
        anatomy = resolve_anatomy(gen)

    body_template = gen.get("body_template")
    bot_class = gen.get("bot_class")
    template_path = get_template_path(archetype, library_dir, body_template, bot_class)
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
        for layer in gp_obj.data.layers:
            layer.use_lights = False

    if gp_obj and archetype == "humanoid" and uses_draw_engine(cfg):
        _clear_gp_data(gp_obj.data)
        _draw_engine_looks(gp_obj, cfg, registry_dir)
        _add_gp_effects(gp_obj)

    elif gp_obj and archetype == "humanoid":
        head_count = gen["head_count"]
        build = gen["build"]
        hair_config = gen["hair"]
        accessories = gen["accessories"]
        hair_lib = os.path.join(library_dir, "hair_library.blend")
        props_lib = os.path.join(library_dir, "props_library.blend")

        apply_scale_to_gp_object(gp_obj, head_count)

        attach_hair(bpy.context.scene, gp_obj, hair_config, hair_lib)
        for acc_config in accessories:
            attach_accessory(bpy.context.scene, gp_obj, acc_config, props_lib)

        apply_skin_tone(gp_obj.data, gen["skin_tone"])
        apply_face_materials(gp_obj.data, gen.get("face", {}))
        apply_face_scale(gp_obj.data, gen["face_scale"])
        apply_emotion_specs(
            gp_obj.data,
            gen.get("emotions", {}),
            anatomy,
            gen.get("face", {}),
        )

        top_colors = cfg.get("colors", {})
        if top_colors:
            apply_color_overrides(gp_obj.data, top_colors, HUMANOID_SLOT_MAP)

        _legacy_looks_draw(gp_obj, cfg, anatomy, gen)
        _add_gp_effects(gp_obj)

    elif gp_obj and archetype == "bot":
        bot_colors = cfg.get("colors", {})
        apply_color_overrides(gp_obj.data, bot_colors, BOT_SLOT_MAP)
        apply_signature_fx(gp_obj.data, gen.get("signature_fx", []))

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
