import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame, hex_to_rgba,
)

# Each prop is a GP object in its own named collection.
# Coordinates are in local space (prop origin = parent bone head).

PROPS = {
    "executive_tablet": {"fill": "#1A1A1A", "glow": "#00FFFF"},
    "lapel_pin_cyan":   {"fill": "#00FFFF", "glow": None},
    "hoodie_overlay":   {"fill": "#1A1A1A", "glow": None},
    "tool_belt":        {"fill": "#4B3621", "glow": None},
    "usb_tail":         {"fill": "#A0A0A0", "glow": None},
    "cup_holder":       {"fill": "#808080", "glow": None},
}


def _draw_prop(gp_data, prop_id: str, fill_hex: str, glow_hex) -> None:
    mat = make_gp_material(f"prop.{prop_id}",
                           fill_color=hex_to_rgba(fill_hex),
                           stroke_color=(0.0, 0.0, 0.0, 1.0))
    gp_data.materials.append(mat)
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)

    if prop_id == "executive_tablet":
        add_rect_stroke(frame, -0.25, -0.35, 0.25, 0.35, mat_idx=0, line_width=25)
        if glow_hex:
            gm = make_gp_material(f"prop.{prop_id}.glow",
                                  fill_color=hex_to_rgba(glow_hex),
                                  stroke_color=(0.0, 0.0, 0.0, 1.0))
            gm.grease_pencil.show_stroke = False
            gp_data.materials.append(gm)
            glow_layer = new_gp_layer(gp_data, "fill.glow")
            gf = new_gp_frame(glow_layer, 1)
            add_rect_stroke(gf, -0.22, -0.32, 0.22, 0.32, mat_idx=1, line_width=1)
    elif prop_id == "lapel_pin_cyan":
        add_polyline_stroke(frame,
                            [(0.06 * i / 8, 0, 0.06) for i in range(9)],
                            mat_idx=0, line_width=10, cyclic=True)
    elif prop_id == "hoodie_overlay":
        add_rect_stroke(frame, -0.55, -0.9, 0.55, 0.9, mat_idx=0, line_width=25)
    elif prop_id == "tool_belt":
        add_rect_stroke(frame, -0.5, -0.12, 0.5, 0.12, mat_idx=0, line_width=15)
        for xi in [-0.35, -0.15, 0.05, 0.25]:
            add_rect_stroke(frame, xi, -0.28, xi + 0.12, 0.12, mat_idx=0, line_width=10)
    elif prop_id == "usb_tail":
        add_polyline_stroke(frame,
                            [(0, 0, 0), (0.05, 0, -0.3), (0.1, 0, -0.6)],
                            mat_idx=0, line_width=8)
    elif prop_id == "cup_holder":
        add_rect_stroke(frame, -0.1, -0.15, 0.1, 0.15, mat_idx=0, line_width=15)

    fill_layer = new_gp_layer(gp_data, "fill")
    ff = new_gp_frame(fill_layer, 1)
    add_rect_stroke(ff, -0.01, -0.01, 0.01, 0.01, mat_idx=0, line_width=1)


def build_props_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    for prop_id, cfg in PROPS.items():
        coll = bpy.data.collections.new(prop_id)
        bpy.context.scene.collection.children.link(coll)
        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
        gp_obj.name = f"prop.{prop_id}"
        for c in gp_obj.users_collection:
            c.objects.unlink(gp_obj)
        coll.objects.link(gp_obj)
        _draw_prop(gp_obj.data, prop_id, cfg["fill"], cfg.get("glow"))

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_props_library] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/props_library.blend"
    build_props_library(output)
