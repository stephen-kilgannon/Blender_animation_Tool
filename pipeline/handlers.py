import bpy


@bpy.app.handlers.persistent
def on_load_post(filepath):
    pass


@bpy.app.handlers.persistent
def on_save_pre(filepath):
    pass


@bpy.app.handlers.persistent
def on_render_complete(scene):
    pass


def register():
    if on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load_post)
    if on_save_pre not in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.append(on_save_pre)
    if on_render_complete not in bpy.app.handlers.render_complete:
        bpy.app.handlers.render_complete.append(on_render_complete)


def unregister():
    for func, lst in (
        (on_load_post, bpy.app.handlers.load_post),
        (on_save_pre, bpy.app.handlers.save_pre),
        (on_render_complete, bpy.app.handlers.render_complete),
    ):
        if func in lst:
            lst.remove(func)
