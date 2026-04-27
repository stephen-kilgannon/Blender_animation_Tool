import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

# Stroke points relative to head centre: head top = Z 5.0, chin = Z 4.0, jaw = Z 4.1


def _make_hair_mat(name: str):
    return make_gp_material(
        name,
        fill_color=(0.15, 0.15, 0.15, 1.0),
        stroke_color=(0.0, 0.0, 0.0, 1.0),
    )


def _draw_power_bob(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.45, 4.1, 0.45, 5.0, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.43, 4.12, 0.43, 4.98, mat_idx=mat_idx, line_width=1)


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
    "power_bob": _draw_power_bob,
    "buzzcut":   _draw_buzzcut,
    "braids":    _draw_braids,
    "hood":      _draw_hood,
}


def build_hair_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    for style_name, drawer in _DRAWERS.items():
        coll = bpy.data.collections.new(style_name)
        bpy.context.scene.collection.children.link(coll)

        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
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
