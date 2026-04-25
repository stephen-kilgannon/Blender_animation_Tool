import bpy


def smart_unwrap_selected(objects):
    """Apply smart UV project to each object. Returns count of processed objects."""
    count = 0
    for obj in objects:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.editmode_toggle()
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project()
        bpy.ops.object.editmode_toggle()
        count += 1
    return count


def estimate_texel_density(uv_area_fraction, world_surface_area, texture_size=1024):
    """
    Calculate texel density in texels per unit².

    uv_area_fraction: fraction [0.0–1.0] of UV space occupied by the mesh
    world_surface_area: total polygon surface area in scene units
    texture_size: texture resolution in pixels (square assumed)
    """
    if world_surface_area <= 0.0:
        return 0.0
    return (uv_area_fraction * texture_size * texture_size) / world_surface_area


def _uv_coverage(obj):
    """Fraction [0.0–1.0] of UV space used by obj's active UV map."""
    uv_layer = obj.data.uv_layers.active
    if uv_layer is None:
        return 0.0
    loops = list(uv_layer.data)
    if not loops:
        return 0.0
    total = sum(abs(loop.uv[0]) * abs(loop.uv[1]) for loop in loops)
    return min(total / len(loops), 1.0)


def _world_area(obj):
    """Total polygon surface area of obj in scene units."""
    return sum(p.area for p in obj.data.polygons)


def find_overdense_objects(objects, texture_size=1024, max_density=10.0):
    """Return list of (obj, density) pairs where density exceeds max_density."""
    results = []
    for obj in objects:
        uv_frac = _uv_coverage(obj)
        world = _world_area(obj)
        density = estimate_texel_density(uv_frac, world, texture_size)
        if density > max_density:
            results.append((obj, density))
    return results
