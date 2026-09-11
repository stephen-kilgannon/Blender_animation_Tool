import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import math
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

LAYER_ORDER = ["fill.chassis", "fill.screen", "fill.glow", "fill.accent", "detail", "outline"]

MATERIALS = [
    ("GP.Chassis", (0.63, 0.63, 0.63, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Screen",  (0.0,  1.0,  1.0,  1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Glow",    (0.0,  1.0,  1.0,  1.0), None),
    ("GP.Accent",  (1.0,  0.0,  0.502, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Outline", None,                      (0.0, 0.0, 0.0, 1.0)),
]


def build_template(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "BOT.GP"
    gp_data = gp_obj.data
    gp_data.name = "BOT.GP"

    while len(gp_data.materials) > 0:
        gp_data.materials.pop(index=0)

    mat_index = {}
    for i, (name, fill, stroke) in enumerate(MATERIALS):
        mat = make_gp_material(name, fill_color=fill, stroke_color=stroke or (0, 0, 0, 1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = i

    layers = {name: new_gp_layer(gp_data, name) for name in LAYER_ORDER}

    _draw_body(layers, mat_index)
    _draw_screen_expressions(layers["fill.screen"], mat_index)
    _build_armature(gp_obj)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_bot_template] Saved: {output_path}")


def _draw_body(layers: dict, mat_index: dict) -> None:
    out_frame = new_gp_frame(layers["outline"], 1)

    # Head (CRT monitor box): y 3.5–5.0, x -0.7–0.7
    add_rect_stroke(out_frame, -0.7, 3.5, 0.7, 5.0,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    # Screen inset
    add_rect_stroke(out_frame, -0.55, 3.65, 0.55, 4.85,
                    mat_idx=mat_index["GP.Outline"], line_width=10)

    # Antennas
    add_polyline_stroke(out_frame,
                        [(-0.3, 0.0, 5.0), (-0.3, 0.0, 5.6)],
                        mat_idx=mat_index["GP.Outline"], line_width=10)
    # bent antenna
    add_polyline_stroke(out_frame,
                        [(0.25, 0.0, 5.0), (0.35, 0.0, 5.5)],
                        mat_idx=mat_index["GP.Outline"], line_width=10)

    # Torso: y 1.5–3.3, x -0.6–0.6
    add_rect_stroke(out_frame, -0.6, 1.5, 0.6, 3.3,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    # Chest window
    add_rect_stroke(out_frame, -0.2, 2.3, 0.2, 2.8,
                    mat_idx=mat_index["GP.Outline"], line_width=10)

    # Arms (hydraulic)
    add_rect_stroke(out_frame, 0.62, 2.0, 0.9, 3.1,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    add_rect_stroke(out_frame, -0.9, 2.0, -0.62, 3.1,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    # Wheel: 8-point ellipse approximation
    cx, cy, rx, ry = 0.0, 0.75, 0.55, 0.3
    pts = [(cx + rx * math.cos(2 * math.pi * i / 8), 0.0,
            cy + ry * math.sin(2 * math.pi * i / 8)) for i in range(8)]
    add_polyline_stroke(out_frame, pts,
                        mat_idx=mat_index["GP.Outline"], line_width=25, cyclic=True)

    # Chassis fill
    ch_frame = new_gp_frame(layers["fill.chassis"], 1)
    add_rect_stroke(ch_frame, -0.7, 3.5, 0.7, 5.0,
                    mat_idx=mat_index["GP.Chassis"], line_width=1)
    add_rect_stroke(ch_frame, -0.6, 1.5, 0.6, 3.3,
                    mat_idx=mat_index["GP.Chassis"], line_width=1)

    # Glow fill (chest window)
    glow_frame = new_gp_frame(layers["fill.glow"], 1)
    add_rect_stroke(glow_frame, -0.18, 2.32, 0.18, 2.78,
                    mat_idx=mat_index["GP.Glow"], line_width=1)


def _draw_screen_expressions(screen_layer, mat_index: dict) -> None:
    expressions = {
        1: [((-0.3, 0.0, 4.3), (-0.1, 0.0, 4.1)), ((0.1, 0.0, 4.1), (0.3, 0.0, 4.3))],   # ^_^
        2: [((-0.3, 0.0, 4.25), (-0.1, 0.0, 4.25)), ((0.1, 0.0, 4.25), (0.3, 0.0, 4.25))],  # -_-
        3: [((-0.3, 0.0, 4.4), (-0.1, 0.0, 4.4)), ((0.1, 0.0, 4.4), (0.3, 0.0, 4.4)),
            ((-0.2, 0.0, 4.1), (0.2, 0.0, 4.2))],  # sad
        4: [((-0.35, 0.0, 4.3), (-0.05, 0.0, 4.2)), ((0.05, 0.0, 4.2), (0.35, 0.0, 4.3))],  # glitch
        5: [((-0.3, 0.0, 4.4), (-0.1, 0.0, 4.2)), ((-0.1, 0.0, 4.4), (-0.3, 0.0, 4.2)),   # X_X
            ((0.1, 0.0, 4.4), (0.3, 0.0, 4.2)), ((0.3, 0.0, 4.4), (0.1, 0.0, 4.2))],
    }
    for frame_num, strokes in expressions.items():
        frame = new_gp_frame(screen_layer, frame_num)
        for pts in strokes:
            add_polyline_stroke(frame, list(pts),
                                mat_idx=mat_index["GP.Screen"], line_width=15)


def _build_armature(gp_obj) -> None:
    bpy.ops.object.armature_add(enter_editmode=True)
    arm_obj = bpy.context.active_object
    arm_obj.name = "BOT.Armature"
    arm = arm_obj.data
    bpy.ops.armature.select_all(action="SELECT")
    bpy.ops.armature.delete()

    def add_bone(name, head, tail, parent_name=None):
        bpy.ops.armature.bone_primitive_add(name=name)
        b = arm.edit_bones[name]
        b.head = head
        b.tail = tail
        if parent_name:
            b.parent = arm.edit_bones[parent_name]

    add_bone("torso",       (0, 0, 1.5),   (0, 0, 3.3))
    add_bone("head_tilt",   (0, 0, 3.3),   (0, 0, 5.0),   "torso")
    add_bone("arm_upper.L", (0.62, 0, 3.1), (0.62, 0, 2.5), "torso")
    add_bone("arm_lower.L", (0.62, 0, 2.5), (0.62, 0, 2.0), "arm_upper.L")
    add_bone("claw.L",      (0.62, 0, 2.0), (0.62, 0, 1.7), "arm_lower.L")
    add_bone("arm_upper.R", (-0.62, 0, 3.1), (-0.62, 0, 2.5), "torso")
    add_bone("arm_lower.R", (-0.62, 0, 2.5), (-0.62, 0, 2.0), "arm_upper.R")
    add_bone("claw.R",      (-0.62, 0, 2.0), (-0.62, 0, 1.7), "arm_lower.R")
    add_bone("wheel_spin",  (0, 0, 0.75),  (0, 0, 1.2))

    bpy.ops.object.mode_set(mode="OBJECT")
    gp_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/bot_template.blend"
    build_template(output)
