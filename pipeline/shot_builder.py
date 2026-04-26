import bpy

_SHOT_COLLECTIONS = (".anim", ".fx", ".lighting")


def build_shot_collections(scene):
    """
    Create the standard department collections in scene.

    .anim — animation output; .fx — simulation (links .anim); .lighting — final comp (links both).
    Collections are created unconditionally; calling this twice produces duplicates with
    Blender's automatic '.001' suffix — callers are responsible for not calling it twice.
    Returns scene.
    """
    for name in _SHOT_COLLECTIONS:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return scene


def link_asset(filepath, data_type, name):
    """
    Link a named data-block from a blend-file into the current scene.

    data_type: Blender data type directory string, e.g. "Object" or "Material".
    Returns name.
    """
    bpy.ops.wm.link(
        filepath=filepath,
        directory=f"{filepath}/{data_type}/",
        filename=name,
    )
    return name
