import bpy

_SHOT_COLLECTIONS = (".anim", ".fx", ".lighting")


def build_shot_collections(scene):
    for name in _SHOT_COLLECTIONS:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return scene


def link_asset(filepath, data_type, name):
    bpy.ops.wm.link(
        filepath=filepath,
        directory=f"{filepath}/{data_type}/",
        filename=name,
    )
    return name
