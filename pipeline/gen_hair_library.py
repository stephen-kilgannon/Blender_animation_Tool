import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

# Coordinates: head top = Z 5.0, chin = Z 4.0
# Colors are placeholder — assembler overrides with gen.hair.color at assembly time


def _make_hair_mat(name: str):
    return make_gp_material(
        name,
        fill_color=(0.15, 0.15, 0.15, 1.0),
        stroke_color=(0.0, 0.0, 0.0, 1.0),
    )


def _draw_bob(gp_data, mat_idx: int, strand_count: int = 2) -> None:
    outline_layer = new_gp_layer(gp_data, "outline")
    outline_frame = new_gp_frame(outline_layer, 1)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)

    pts = [
        (-0.10, 0, 5.12),
        ( 0.18, 0, 5.10),
        ( 0.42, 0, 4.95),
        ( 0.40, 0, 4.18),
        ( 0.22, 0, 4.05),
        (-0.22, 0, 4.05),
        (-0.40, 0, 4.18),
        (-0.42, 0, 4.95),
    ]
    add_polyline_stroke(fill_frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
    add_polyline_stroke(outline_frame, pts, mat_idx=mat_idx, line_width=25, cyclic=True)

    # left parting stroke
    add_polyline_stroke(outline_frame,
        [(-0.08, 0, 5.12), (-0.05, 0, 4.85)],
        mat_idx=mat_idx, line_width=10, cyclic=False)

    # volume (strand) lines
    for i in range(strand_count):
        t = (i + 1) / (strand_count + 1)
        sx = -0.38 + t * 0.76
        add_polyline_stroke(outline_frame,
            [(sx, 0, 5.05 - abs(sx) * 0.05),
             (sx * 0.95, 0, 4.15)],
            mat_idx=mat_idx, line_width=8, cyclic=False)

    # highlight stroke across crown
    add_polyline_stroke(outline_frame,
        [(-0.05, 0, 5.10), (0.18, 0, 5.08), (0.30, 0, 4.90)],
        mat_idx=mat_idx, line_width=10, cyclic=False)


def _draw_tousled(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Wide crown mass — taller than bob
    add_rect_stroke(frame, -0.52, 4.20, 0.52, 5.20, mat_idx=mat_idx, line_width=25)
    # Swept crown — asymmetric, peaks right
    add_polyline_stroke(frame,
        [(-0.52, 0, 5.20), (-0.15, 0, 5.38), (0.30, 0, 5.25), (0.52, 0, 5.05)],
        mat_idx=mat_idx, line_width=20, cyclic=False)
    # Loose strand falling left
    add_polyline_stroke(frame,
        [(-0.28, 0, 5.10), (-0.35, 0, 4.80), (-0.30, 0, 4.50)],
        mat_idx=mat_idx, line_width=12, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.50, 4.22, 0.50, 5.18, mat_idx=mat_idx, line_width=1)


def _draw_undercut(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Faded sides — tight strip at temples only
    add_rect_stroke(frame, -0.44, 4.70, 0.44, 5.00, mat_idx=mat_idx, line_width=12)
    # Top section sweeps strongly right
    add_polyline_stroke(frame,
        [(-0.38, 0, 5.00), (-0.10, 0, 5.18), (0.25, 0, 5.12), (0.44, 0, 4.82)],
        mat_idx=mat_idx, line_width=22, cyclic=False)
    # Hard parting line — the defining undercut marker
    add_polyline_stroke(frame,
        [(-0.44, 0, 4.95), (0.44, 0, 4.95)],
        mat_idx=mat_idx, line_width=8, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.42, 4.72, 0.42, 4.98, mat_idx=mat_idx, line_width=1)


def _draw_styled(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Neat symmetrical mass
    add_rect_stroke(frame, -0.43, 4.60, 0.43, 5.08, mat_idx=mat_idx, line_width=25)
    # Centre part
    add_polyline_stroke(frame,
        [(0.0, 0, 5.08), (0.0, 0, 4.80)],
        mat_idx=mat_idx, line_width=8, cyclic=False)
    # Symmetrical side combs
    add_polyline_stroke(frame,
        [(-0.10, 0, 4.95), (-0.30, 0, 4.85)],
        mat_idx=mat_idx, line_width=10, cyclic=False)
    add_polyline_stroke(frame,
        [(0.10, 0, 4.95), (0.30, 0, 4.85)],
        mat_idx=mat_idx, line_width=10, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.41, 4.62, 0.41, 5.06, mat_idx=mat_idx, line_width=1)


def _draw_buzzcut(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.41, 4.67, 0.41, 4.98, mat_idx=mat_idx, line_width=1)


def _draw_braids(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Crown band
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.00, mat_idx=mat_idx, line_width=25)
    # Left braid — longer, hangs to shoulder level
    add_polyline_stroke(frame,
        [(-0.18, 0, 4.65), (-0.28, 0, 4.10), (-0.24, 0, 3.20),
         (-0.12, 0, 3.20), (-0.08, 0, 4.10), (-0.18, 0, 4.65)],
        mat_idx=mat_idx, line_width=28, cyclic=True)
    for bz in (4.45, 4.20, 3.95, 3.70, 3.45):
        add_polyline_stroke(frame,
            [(-0.26, 0, bz), (-0.10, 0, bz)],
            mat_idx=mat_idx, line_width=6, cyclic=False)
    # Right braid
    add_polyline_stroke(frame,
        [(0.18, 0, 4.65), (0.28, 0, 4.10), (0.24, 0, 3.20),
         (0.12, 0, 3.20), (0.08, 0, 4.10), (0.18, 0, 4.65)],
        mat_idx=mat_idx, line_width=28, cyclic=True)
    for bz in (4.45, 4.20, 3.95, 3.70, 3.45):
        add_polyline_stroke(frame,
            [(0.26, 0, bz), (0.10, 0, bz)],
            mat_idx=mat_idx, line_width=6, cyclic=False)


def _draw_hood(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.5, 3.7, 0.5, 5.1, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.48, 3.72, 0.48, 5.08, mat_idx=mat_idx, line_width=1)


_DRAWERS = {
    "bob":      _draw_bob,
    "tousled":  _draw_tousled,
    "undercut": _draw_undercut,
    "styled":   _draw_styled,
    "buzzcut":  _draw_buzzcut,
    "braids":   _draw_braids,
    "hood":     _draw_hood,
}


def build_hair_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    for style_name, drawer in _DRAWERS.items():
        coll = bpy.data.collections.new(style_name)
        bpy.context.scene.collection.children.link(coll)

        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
        while len(gp_obj.data.materials) > 0:
            gp_obj.data.materials.pop(index=0)
        gp_obj.name = f"hair.{style_name}"

        for c in gp_obj.users_collection:
            c.objects.unlink(gp_obj)
        coll.objects.link(gp_obj)

        mat = _make_hair_mat(f"hair.{style_name}")
        gp_obj.data.materials.append(mat)
        drawer(gp_obj.data, mat_idx=0)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_hair_library] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/hair_library.blend"
    build_hair_library(output)
