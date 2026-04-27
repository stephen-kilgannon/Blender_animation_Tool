import bpy
from pipeline.gen_params import get_build_params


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
    current_body_h = chin  # body goes from Z=0 to Z=chin
    target_body_h = (target_head_count - 1.0) * bounds["head_height"]
    if current_body_h == 0:
        return points
    scale = target_body_h / current_body_h
    result = []
    for x, y, z in points:
        if z >= chin:
            result.append((x, y, z))  # head zone — unchanged
        else:
            result.append((x, y, z * scale))  # body zone — scaled
    return result


def shoulder_x_for_build(build: str, base_x: float) -> float:
    params = get_build_params(build)  # raises ValueError on unknown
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
                    # Torso zone matches template proportions (Z 1.5–3.3)
                    if 1.5 <= z <= 3.3:
                        pt.position = (x * scale, y, z)


def _get_armature(gp_obj):
    # GP object is parented to its armature by the template generator
    p = gp_obj.parent
    return p if (p and p.type == "ARMATURE") else None


def attach_hair(scene, gp_obj, hair_style: str, hair_library_path: str) -> None:
    if hair_style == "none":
        return
    bpy.ops.wm.append(
        filepath=hair_library_path + "/Collection/" + hair_style,
        directory=hair_library_path + "/Collection/",
        filename=hair_style,
    )
    hair_name = f"hair.{hair_style}"
    if hair_name in bpy.data.objects:
        hair_obj = bpy.data.objects[hair_name]
        arm_obj = _get_armature(gp_obj)
        if arm_obj:
            hair_obj.parent = arm_obj
            hair_obj.parent_type = "BONE"
            hair_obj.parent_bone = "head"
        else:
            hair_obj.parent = gp_obj


def attach_accessory(scene, gp_obj, acc_id: str, props_library_path: str) -> None:
    from pipeline.gen_params import get_accessory_bone
    bone_name = get_accessory_bone(acc_id)
    bpy.ops.wm.append(
        filepath=props_library_path + "/Collection/" + acc_id,
        directory=props_library_path + "/Collection/",
        filename=acc_id,
    )
    prop_name = f"prop.{acc_id}"
    if prop_name in bpy.data.objects:
        prop_obj = bpy.data.objects[prop_name]
        arm_obj = _get_armature(gp_obj)
        if arm_obj:
            prop_obj.parent = arm_obj
            prop_obj.parent_type = "BONE"
            prop_obj.parent_bone = bone_name
        else:
            prop_obj.parent = gp_obj
