import math
import random
import bpy


def greebify(target_obj, detail_collection, min_scale=0.8, max_scale=1.2, rot_clamp_deg=30.0):
    """
    Place instances from detail_collection on each face of target_obj.

    Seed: target_obj.name — same object always produces identical placement.
    Rotation X/Y clamped to ±rot_clamp_deg; Z is free (0–360°).
    Returns list of created instance objects.
    """
    detail_objects = list(detail_collection.objects)
    if not detail_objects:
        return []

    rng = random.Random(target_obj.name)
    clamp = math.radians(rot_clamp_deg)
    scene = bpy.context.scene

    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = target_obj.evaluated_get(depsgraph)
    mesh = obj_eval.to_mesh()

    instances = []
    try:
        for poly in mesh.polygons:
            src = detail_objects[rng.randrange(len(detail_objects))]
            instance = bpy.data.objects.new(f"{src.name}_grb", src.data)
            scene.collection.objects.link(instance)
            instance.location = poly.center
            s = rng.uniform(min_scale, max_scale)
            instance.scale = (s, s, s)
            rx = rng.uniform(-clamp, clamp)
            ry = rng.uniform(-clamp, clamp)
            rz = rng.uniform(0.0, 2.0 * math.pi)
            instance.rotation_euler = (rx, ry, rz)
            instances.append(instance)
    finally:
        obj_eval.to_mesh_clear()

    return instances
