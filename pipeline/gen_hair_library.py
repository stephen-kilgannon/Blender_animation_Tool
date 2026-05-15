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


def _draw_bob(gp_data, mat_idx: int) -> None:
    # Chin-length bob; slight volume; inward curve simulated by wider fill
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.45, 4.1, 0.45, 5.0, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.43, 4.12, 0.43, 4.98, mat_idx=mat_idx, line_width=1)


def _draw_tousled(gp_data, mat_idx: int) -> None:
    # Medium-length swept back; high volume at crown (wider at top)
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.48, 4.3, 0.48, 5.15, mat_idx=mat_idx, line_width=25)
    # Swept volume at crown — asymmetric right-leaning peak
    add_polyline_stroke(frame,
        [(-0.48, 0, 5.15), (0.0, 0, 5.3), (0.48, 0, 5.1)],
        mat_idx=mat_idx, line_width=20, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.46, 4.32, 0.46, 5.13, mat_idx=mat_idx, line_width=1)


def _draw_undercut(gp_data, mat_idx: int) -> None:
    # Faded sides, long sweep on top falling to one side
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Side fade — thin strip close to head
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0, mat_idx=mat_idx, line_width=15)
    # Top sweep — long single stroke falling rightward
    add_polyline_stroke(frame,
        [(-0.3, 0, 5.0), (0.0, 0, 5.1), (0.4, 0, 4.85)],
        mat_idx=mat_idx, line_width=20, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.41, 4.67, 0.41, 4.98, mat_idx=mat_idx, line_width=1)


def _draw_styled(gp_data, mat_idx: int) -> None:
    # Professional controlled style — neat, symmetrical
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.42, 4.6, 0.42, 5.05, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.40, 4.62, 0.40, 5.03, mat_idx=mat_idx, line_width=1)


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
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0, mat_idx=mat_idx, line_width=25)
    add_polyline_stroke(frame,
                        [(-0.15, 0, 4.65), (-0.25, 0, 4.2), (-0.2, 0, 3.4), (-0.1, 0, 3.4),
                         (-0.05, 0, 4.2), (-0.15, 0, 4.65)],
                        mat_idx=mat_idx, line_width=25, cyclic=True)
    add_polyline_stroke(frame,
                        [(0.15, 0, 4.65), (0.25, 0, 4.2), (0.2, 0, 3.4), (0.1, 0, 3.4),
                         (0.05, 0, 4.2), (0.15, 0, 4.65)],
                        mat_idx=mat_idx, line_width=25, cyclic=True)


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
