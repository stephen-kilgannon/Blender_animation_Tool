import bpy
import json as _json
import os as _os
from pipeline.character.domain.gen_params import get_build_params, get_attach_bone
from pipeline.gp.infrastructure.gp_utils import hex_to_rgba, new_gp_layer, new_gp_frame, add_polyline_stroke, make_gp_material



def compute_head_bounds(body_top: float, head_height: float) -> dict:
    chin = body_top - head_height
    return {
        "top": body_top,
        "chin": chin,
        "centre_y": (body_top + chin) / 2,
        "head_height": head_height,
    }


def scale_stroke_points_to_head_count(
    points: list, bounds: dict, target_head_count: float
) -> list:
    chin = bounds["chin"]
    current_body_h = chin
    target_body_h = (target_head_count - 1.0) * bounds["head_height"]
    if current_body_h == 0:
        return points
    scale = target_body_h / current_body_h
    result = []
    for x, y, z in points:
        if z >= chin:
            result.append((x, y, z))
        else:
            # Scale from chin downward: chin stays fixed, floor stretches down for
            # taller characters (6.8 heads → body 5.8 units below chin, floor at -1.8).
            # Previous formula (z * scale) pushed neck/shoulder ABOVE the head crown.
            result.append((x, y, chin + (z - chin) * scale))
    return result


def shoulder_x_for_build(build: str, base_x: float) -> float:
    params = get_build_params(build)
    return base_x * params["shoulder_scale"]


def apply_scale_to_gp_object(gp_obj, target_head_count: float) -> None:
    gp_data = gp_obj.data
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                pts = [(p.position[0], p.position[1], p.position[2]) for p in stroke.points]
                scaled = scale_stroke_points_to_head_count(pts, bounds, target_head_count)
                for i, co in enumerate(scaled):
                    stroke.points[i].position = co


def apply_build_variant_to_gp_object(gp_obj, build: str) -> None:
    params = get_build_params(build)
    scale = params["shoulder_scale"]
    gp_data = gp_obj.data
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                for pt in stroke.points:
                    x, y, z = pt.position[0], pt.position[1], pt.position[2]
                    if 1.5 <= z <= 3.6:
                        pt.position = (x * scale, y, z)


def _get_armature(gp_obj):
    p = gp_obj.parent
    return p if (p and p.type == "ARMATURE") else None


def _override_first_material_fill(gp_obj, color_hex: str) -> None:
    rgba = hex_to_rgba(color_hex)
    if gp_obj.data.materials:
        gp_obj.data.materials[0].grease_pencil.fill_color = rgba


def attach_hair(scene, gp_obj, hair_config: dict, hair_library_path: str) -> None:
    mode  = hair_config.get("mode", "none")
    color = hair_config.get("color", "#000000")

    if mode == "none":
        return

    if mode == "procedural":
        rgba = hex_to_rgba(color)
        for mat in gp_obj.data.materials:
            if mat and mat.name == "GP.Hair":
                mat.grease_pencil.fill_color = rgba

        strand_count    = hair_config.get("strand_count", 0)
        highlight_hex   = hair_config.get("highlight_color")
        cap_top_z       = hair_config["cap_top_z"]
        cap_bottom_z    = hair_config["cap_bottom_z"]
        cap_half_w      = hair_config["cap_half_w"]
        inward_curve    = hair_config["inward_curve"]
        strand_width    = hair_config["strand_width"]
        highlight_width = hair_config["highlight_width"]
        highlight_pts   = hair_config["highlight_pts"]

        if strand_count or highlight_hex:
            overlay_layer = new_gp_layer(gp_obj.data, "detail.hair")
            overlay_frame = new_gp_frame(overlay_layer, 1)
            hair_mat_idx = next(
                (i for i, m in enumerate(gp_obj.data.materials) if m and m.name == "GP.Hair"),
                0,
            )
            for i in range(strand_count):
                t = (i + 1) / (strand_count + 1)
                sx = -cap_half_w + t * cap_half_w * 2
                add_polyline_stroke(
                    overlay_frame,
                    [(sx, 0, cap_top_z - abs(sx) * inward_curve),
                     (sx * 0.95, 0, cap_bottom_z)],
                    mat_idx=hair_mat_idx, line_width=strand_width, cyclic=False,
                )
            if highlight_hex:
                h_rgba = hex_to_rgba(highlight_hex)
                hl_mat = make_gp_material("GP.Hair.Highlight",
                                          fill_color=None, stroke_color=h_rgba)
                gp_obj.data.materials.append(hl_mat)
                hl_idx = len(gp_obj.data.materials) - 1
                pts = [(p[0], 0, p[1]) for p in highlight_pts]
                add_polyline_stroke(overlay_frame, pts,
                                    mat_idx=hl_idx, line_width=highlight_width, cyclic=False)
        return

    library_object = hair_config.get("library_object", "")
    for layer in gp_obj.data.layers:
        if layer.name == "fill.hair":
            for frame in layer.frames:
                frame.drawing.remove_strokes()

    bpy.ops.wm.append(
        filepath=hair_library_path + "/Collection/" + library_object,
        directory=hair_library_path + "/Collection/",
        filename=library_object,
    )
    hair_name = f"hair.{library_object}"
    if hair_name in bpy.data.objects:
        hair_obj = bpy.data.objects[hair_name]
        arm_obj = _get_armature(gp_obj)
        if arm_obj:
            hair_obj.parent = arm_obj
            hair_obj.parent_type = "BONE"
            hair_obj.parent_bone = "head"
        else:
            hair_obj.parent = gp_obj
        _override_first_material_fill(hair_obj, color)


def attach_accessory(scene, gp_obj, acc_config: dict, props_library_path: str) -> None:
    acc_type = acc_config["type"]
    color = acc_config["color"]
    attach = acc_config["attach"]
    bone_name = get_attach_bone(attach)

    bpy.ops.wm.append(
        filepath=props_library_path + "/Collection/" + acc_type,
        directory=props_library_path + "/Collection/",
        filename=acc_type,
    )
    prop_name = f"prop.{acc_type}"
    if prop_name in bpy.data.objects:
        prop_obj = bpy.data.objects[prop_name]
        arm_obj = _get_armature(gp_obj)
        if arm_obj and bone_name in arm_obj.data.bones:
            prop_obj.parent = arm_obj
            prop_obj.parent_type = "BONE"
            prop_obj.parent_bone = bone_name
            _override_first_material_fill(prop_obj, color)
        else:
            prop_obj.hide_render = True
        if acc_config.get("hide_mesh"):
            prop_obj.hide_render = True
