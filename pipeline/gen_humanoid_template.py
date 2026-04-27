import sys
import math
import bpy
from pipeline.gp_utils import (
    hex_to_rgba, make_gp_material, add_rect_stroke,
    add_polyline_stroke, new_gp_layer, new_gp_frame,
)

# Coordinate system: X = left/right, Y = depth (world-Y kept 0 for 2D),
# Z = up/down on the XZ canvas plane.
# 1 unit = 1 head height. Base template is 5 heads tall.

HEAD_H = 1.0
HEAD_W = 0.85
NECK_H = 0.25
TORSO_H = 1.8
ARM_W = 0.25
LEG_W = 0.32

LAYER_ORDER = [
    "fill.suit", "fill.skin", "fill.hair", "fill.accent", "fill.glow",
    "detail", "outline", "face",
]

MATERIALS = [
    ("GP.Suit",    (0.17, 0.17, 0.17, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Skin",    (0.96, 0.80, 0.65, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Hair",    (0.20, 0.20, 0.20, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Accent",  (0.0,  1.0,  1.0,  1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Glow",    (0.0,  1.0,  1.0,  1.0), None),
    ("GP.Outline", None,                     (0.0, 0.0, 0.0, 1.0)),
]

EMOTION_FRAMES = {
    1: "Neutral", 2: "Angry", 3: "Stressed",
    4: "Happy",   5: "Focused", 6: "Defeated",
}


def build_template(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP"
    gp_data = gp_obj.data
    gp_data.name = "HUM.GP"

    mat_index = {}
    for i, (name, fill, stroke) in enumerate(MATERIALS):
        mat = make_gp_material(name, fill_color=fill, stroke_color=stroke or (0, 0, 0, 1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = i

    layers = {}
    for name in LAYER_ORDER:
        layers[name] = new_gp_layer(gp_data, name)

    _draw_body(layers, mat_index, frame_number=1)

    for frame_num in range(2, 7):
        new_gp_frame(layers["face"], frame_number=frame_num)

    _build_armature(gp_obj)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_humanoid_template] Saved: {output_path}")


def _draw_body(layers: dict, mat_index: dict, frame_number: int) -> None:
    y_top = 5.0
    y_chin = y_top - HEAD_H
    y_neck_bot = y_chin - NECK_H
    y_torso_bot = y_neck_bot - TORSO_H
    y_floor = 0.0

    out_frame = new_gp_frame(layers["outline"], frame_number)

    hw = HEAD_W / 2
    add_rect_stroke(out_frame, -hw, y_chin, hw, y_top,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    tw = 0.55
    add_rect_stroke(out_frame, -tw, y_torso_bot, tw, y_neck_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    ax = tw + 0.02
    add_rect_stroke(out_frame, ax, y_torso_bot + 1.0, ax + ARM_W, y_neck_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    add_rect_stroke(out_frame, -(ax + ARM_W), y_torso_bot + 1.0, -ax, y_neck_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    lx = LEG_W / 2 + 0.05
    add_rect_stroke(out_frame, -lx - LEG_W, y_floor, -lx, y_torso_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    add_rect_stroke(out_frame, lx, y_floor, lx + LEG_W, y_torso_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    suit_frame = new_gp_frame(layers["fill.suit"], frame_number)
    add_rect_stroke(suit_frame, -tw, y_torso_bot, tw, y_neck_bot,
                    mat_idx=mat_index["GP.Suit"], line_width=1)
    add_rect_stroke(suit_frame, -lx - LEG_W, y_floor, -lx, y_torso_bot,
                    mat_idx=mat_index["GP.Suit"], line_width=1)
    add_rect_stroke(suit_frame, lx, y_floor, lx + LEG_W, y_torso_bot,
                    mat_idx=mat_index["GP.Suit"], line_width=1)

    skin_frame = new_gp_frame(layers["fill.skin"], frame_number)
    add_rect_stroke(skin_frame, -hw, y_chin, hw, y_top,
                    mat_idx=mat_index["GP.Skin"], line_width=1)
    add_rect_stroke(skin_frame, -0.15, y_neck_bot, 0.15, y_chin,
                    mat_idx=mat_index["GP.Skin"], line_width=1)

    hair_frame = new_gp_frame(layers["fill.hair"], frame_number)
    add_rect_stroke(hair_frame, -hw, y_top - 0.4, hw, y_top,
                    mat_idx=mat_index["GP.Hair"], line_width=1)

    face_frame = new_gp_frame(layers["face"], frame_number)
    eye_y = y_top - 0.55
    add_polyline_stroke(face_frame,
                        [(-0.22, 0.0, eye_y), (-0.12, 0.0, eye_y)],
                        mat_idx=mat_index["GP.Outline"], line_width=10)
    add_polyline_stroke(face_frame,
                        [(0.12, 0.0, eye_y), (0.22, 0.0, eye_y)],
                        mat_idx=mat_index["GP.Outline"], line_width=10)


def _build_armature(gp_obj) -> None:
    bpy.ops.object.armature_add(enter_editmode=True)
    arm_obj = bpy.context.active_object
    arm_obj.name = "HUM.Armature"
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

    add_bone("spine",       (0, 0, 1.5),  (0, 0, 3.2))
    add_bone("chest",       (0, 0, 3.2),  (0, 0, 3.7),  "spine")
    add_bone("neck",        (0, 0, 3.7),  (0, 0, 4.0),  "chest")
    add_bone("head",        (0, 0, 4.0),  (0, 0, 5.0),  "neck")
    add_bone("shoulder.L",  (0, 0, 3.5),  (0.55, 0, 3.5), "chest")
    add_bone("upper_arm.L", (0.55, 0, 3.5), (0.55, 0, 2.8), "shoulder.L")
    add_bone("forearm.L",   (0.55, 0, 2.8), (0.55, 0, 2.1), "upper_arm.L")
    add_bone("hand.L",      (0.55, 0, 2.1), (0.55, 0, 1.8), "forearm.L")
    add_bone("prop.L",      (0.55, 0, 1.8), (0.55, 0, 1.5), "hand.L")
    add_bone("shoulder.R",  (0, 0, 3.5),   (-0.55, 0, 3.5), "chest")
    add_bone("upper_arm.R", (-0.55, 0, 3.5), (-0.55, 0, 2.8), "shoulder.R")
    add_bone("forearm.R",   (-0.55, 0, 2.8), (-0.55, 0, 2.1), "upper_arm.R")
    add_bone("hand.R",      (-0.55, 0, 2.1), (-0.55, 0, 1.8), "forearm.R")
    add_bone("prop.R",      (-0.55, 0, 1.8), (-0.55, 0, 1.5), "hand.R")
    add_bone("thigh.L",     (0.22, 0, 1.5), (0.22, 0, 0.8), "spine")
    add_bone("shin.L",      (0.22, 0, 0.8), (0.22, 0, 0.2), "thigh.L")
    add_bone("foot.L",      (0.22, 0, 0.2), (0.22, 0, 0.0), "shin.L")
    add_bone("thigh.R",     (-0.22, 0, 1.5), (-0.22, 0, 0.8), "spine")
    add_bone("shin.R",      (-0.22, 0, 0.8), (-0.22, 0, 0.2), "thigh.R")
    add_bone("foot.R",      (-0.22, 0, 0.2), (-0.22, 0, 0.0), "shin.R")

    bpy.ops.object.mode_set(mode="OBJECT")

    gp_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/humanoid_template.blend"
    build_template(output)
