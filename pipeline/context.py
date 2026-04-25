import bpy


def get_active_object():
    return bpy.context.active_object


def iter_objects(scene=None):
    scene = scene or bpy.context.scene
    yield from scene.objects


def iter_materials():
    yield from bpy.data.materials


def get_scene():
    return bpy.context.scene
