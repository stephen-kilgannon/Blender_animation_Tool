import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

# Heavy mech template for Cryptolocker: safe-chassis body, industrial-lock head, tank treads.
# 7'0" height span: Z 0 (floor) to Z 7 (top of lock head).

LAYER_ORDER = ["fill.chassis", "fill.accent", "fill.glow", "detail", "outline"]

MATERIALS = [
    ("GP.Chassis", (0.102, 0.102, 0.102, 1.0), (0.0, 0.0, 0.0, 1.0)),  # #1A1A1A
    ("GP.Accent",  (1.0,   0.0,   1.0,   1.0), (0.0, 0.0, 0.0, 1.0)),  # magenta placeholder
    ("GP.Glow",    (0.0,   1.0,   0.0,   1.0), None),                    # terminal green placeholder
    ("GP.Outline", None,                         (0.0, 0.0, 0.0, 1.0)),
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
        mat = make_gp_material(name, fill_color=fill or (0, 0, 0, 1),
                               stroke_color=stroke or (0, 0, 0, 1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = i

    layers = {name: new_gp_layer(gp_data, name) for name in LAYER_ORDER}
    _draw_body(layers, mat_index)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_heavy_mech_template] Saved: {output_path}")


def _draw_body(layers: dict, mat_index: dict) -> None:
    out_frame = new_gp_frame(layers["outline"], 1)
    mi = mat_index

    # Lock-mechanism head: compact box Z 5.5–7.0, wide X -0.8–0.8
    add_rect_stroke(out_frame, -0.8, 5.5, 0.8, 7.0, mat_idx=mi["GP.Outline"], line_width=30)
    # Keyhole slot — centred on face
    add_rect_stroke(out_frame, -0.12, 5.85, 0.12, 6.5, mat_idx=mi["GP.Outline"], line_width=15)
    # Shackle arc above keyhole
    add_polyline_stroke(out_frame,
        [(-0.12, 0, 6.5), (-0.12, 0, 6.8), (0.12, 0, 6.8), (0.12, 0, 6.5)],
        mat_idx=mi["GP.Outline"], line_width=15, cyclic=False)

    # Main body — safe chassis: Z 1.2–5.4, X -1.0–1.0
    add_rect_stroke(out_frame, -1.0, 1.2, 1.0, 5.4, mat_idx=mi["GP.Outline"], line_width=35)
    # Door seam down the centre
    add_polyline_stroke(out_frame,
        [(0, 0, 1.2), (0, 0, 5.4)],
        mat_idx=mi["GP.Outline"], line_width=10, cyclic=False)
    # Locking bars — horizontal lines across door
    for z in (2.2, 3.2, 4.2):
        add_polyline_stroke(out_frame,
            [(-1.0, 0, z), (1.0, 0, z)],
            mat_idx=mi["GP.Outline"], line_width=10, cyclic=False)

    # Hydraulic legs: two thick columns Z 0–1.2
    for sx in (-0.6, 0.6):
        add_rect_stroke(out_frame, sx - 0.22, 0.0, sx + 0.22, 1.2,
                        mat_idx=mi["GP.Outline"], line_width=25)

    # Tank tread base: low flat rectangles under each leg
    for sx in (-0.6, 0.6):
        add_rect_stroke(out_frame, sx - 0.4, -0.25, sx + 0.4, 0.0,
                        mat_idx=mi["GP.Outline"], line_width=20)

    # Chassis fill
    ch_frame = new_gp_frame(layers["fill.chassis"], 1)
    add_rect_stroke(ch_frame, -0.8, 5.5, 0.8, 7.0, mat_idx=mi["GP.Chassis"], line_width=1)
    add_rect_stroke(ch_frame, -1.0, 1.2, 1.0, 5.4, mat_idx=mi["GP.Chassis"], line_width=1)

    # Accent fill — keyhole in accent color (cage/encryption effect zone)
    acc_frame = new_gp_frame(layers["fill.accent"], 1)
    add_rect_stroke(acc_frame, -0.10, 5.87, 0.10, 6.48, mat_idx=mi["GP.Accent"], line_width=1)

    # Glow layer — terminal data readout panel on body
    glow_frame = new_gp_frame(layers["fill.glow"], 1)
    add_rect_stroke(glow_frame, -0.5, 2.8, 0.5, 4.8, mat_idx=mi["GP.Glow"], line_width=1)


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/heavy_mech_template.blend"
    build_template(output)
