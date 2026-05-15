import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame, hex_to_rgba,
)

# Placeholder fill colors — assembler overrides from acc_config["color"] at assembly time.
PROPS = {
    "hip_pouch":         {"fill": "#535C38"},
    "laptop_bag":        {"fill": "#3A3A3A"},
    "lanyard":           {"fill": "#C8A882"},
    "wallet_chain":      {"fill": "#9A9A9A"},
    "lapel_pin":         {"fill": "#00FFFF"},
    "glasses":           {"fill": "#1A1A1A"},
    "clipboard":         {"fill": "#D4D4D4"},
    "compliance_shield": {"fill": "#FF00FF"},
    "tablet":            {"fill": "#1A1A1E"},
    "armor_plating":     {"fill": "#1A1A1A"},
    "pitch_device":      {"fill": "#2A2A2A"},
    "id_badge":          {"fill": "#7A7A7A"},
    "coiled_cable":      {"fill": "#1A1A1A"},
    # Legacy (kept for backward compat with existing blends)
    "executive_tablet":  {"fill": "#1A1A1A", "glow": "#00FFFF"},
    "lapel_pin_cyan":    {"fill": "#00FFFF", "glow": None},
    "hoodie_overlay":    {"fill": "#1A1A1A", "glow": None},
    "tool_belt":         {"fill": "#4B3621", "glow": None},
    "usb_tail":          {"fill": "#A0A0A0", "glow": None},
    "cup_holder":        {"fill": "#808080", "glow": None},
}


def _draw_prop(gp_data, prop_id: str, fill_hex: str, glow_hex=None) -> None:
    mat = make_gp_material(f"prop.{prop_id}",
                           fill_color=hex_to_rgba(fill_hex),
                           stroke_color=(0.0, 0.0, 0.0, 1.0))
    gp_data.materials.append(mat)
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)

    if prop_id in ("hip_pouch",):
        # Compact belt pouch — rectangular with zipper line
        add_rect_stroke(frame, -0.12, -0.15, 0.12, 0.15, mat_idx=0, line_width=20)
        add_polyline_stroke(frame, [(-0.12, 0, 0.1), (0.12, 0, 0.1)],
                            mat_idx=0, line_width=8, cyclic=False)
    elif prop_id in ("laptop_bag",):
        # Shoulder bag — taller rectangle with strap stub
        add_rect_stroke(frame, -0.2, -0.25, 0.2, 0.25, mat_idx=0, line_width=20)
        add_polyline_stroke(frame, [(-0.2, 0, 0.25), (-0.3, 0, 0.45)],
                            mat_idx=0, line_width=10, cyclic=False)
    elif prop_id in ("lanyard",):
        # Vertical strip with badge rectangle at bottom
        add_polyline_stroke(frame, [(0, 0, 0.5), (0, 0, -0.1)],
                            mat_idx=0, line_width=8, cyclic=False)
        add_rect_stroke(frame, -0.08, -0.18, 0.08, -0.08, mat_idx=0, line_width=12)
    elif prop_id in ("wallet_chain",):
        # Chain curve from belt loop downward
        add_polyline_stroke(frame,
            [(0, 0, 0.0), (0.08, 0, -0.15), (0.05, 0, -0.3), (-0.05, 0, -0.35)],
            mat_idx=0, line_width=8, cyclic=False)
    elif prop_id in ("lapel_pin",):
        add_polyline_stroke(frame,
                            [(0.06 * i / 8, 0, 0.06) for i in range(9)],
                            mat_idx=0, line_width=10, cyclic=True)
    elif prop_id in ("glasses",):
        # Two lens rectangles connected by bridge
        add_rect_stroke(frame, -0.18, -0.04, -0.04, 0.04, mat_idx=0, line_width=12)
        add_rect_stroke(frame,  0.04, -0.04,  0.18, 0.04, mat_idx=0, line_width=12)
        add_polyline_stroke(frame, [(-0.04, 0, 0.0), (0.04, 0, 0.0)],
                            mat_idx=0, line_width=8, cyclic=False)
    elif prop_id in ("clipboard",):
        add_rect_stroke(frame, -0.18, -0.28, 0.18, 0.28, mat_idx=0, line_width=20)
        add_rect_stroke(frame, -0.05, 0.22, 0.05, 0.32, mat_idx=0, line_width=12)
    elif prop_id in ("compliance_shield",):
        # Shield silhouette: wide top, pointed bottom
        add_polyline_stroke(frame,
            [(-0.2, 0, 0.25), (0.2, 0, 0.25), (0.2, 0, -0.05),
             (0.0, 0, -0.25), (-0.2, 0, -0.05), (-0.2, 0, 0.25)],
            mat_idx=0, line_width=20, cyclic=True)
    elif prop_id in ("tablet",):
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
    elif prop_id in ("armor_plating",):
        # Full-body overlay — large flat rectangle
        add_rect_stroke(frame, -0.65, 0.0, 0.65, 5.0, mat_idx=0, line_width=10)
    elif prop_id in ("pitch_device",):
        # Handheld pitch device — rounded oblong
        add_rect_stroke(frame, -0.08, -0.2, 0.08, 0.2, mat_idx=0, line_width=20)
    elif prop_id in ("id_badge",):
        add_rect_stroke(frame, -0.06, -0.08, 0.06, 0.08, mat_idx=0, line_width=12)
    elif prop_id in ("coiled_cable",):
        add_polyline_stroke(frame,
            [(0.06 * i / 6, 0, -0.05 * i) for i in range(7)],
            mat_idx=0, line_width=8, cyclic=False)
    # Legacy props
    elif prop_id == "executive_tablet":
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
        while len(gp_obj.data.materials) > 0:
            gp_obj.data.materials.pop(index=0)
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
