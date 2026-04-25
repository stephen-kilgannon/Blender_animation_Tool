import sys


def test_register_adds_handlers_to_lists():
    from pipeline import handlers
    handlers.register()
    bpy = sys.modules["bpy"]
    assert handlers.on_load_post in bpy.app.handlers.load_post
    assert handlers.on_save_pre in bpy.app.handlers.save_pre
    assert handlers.on_render_complete in bpy.app.handlers.render_complete


def test_register_is_idempotent():
    from pipeline import handlers
    handlers.register()
    handlers.register()
    bpy = sys.modules["bpy"]
    assert bpy.app.handlers.load_post.count(handlers.on_load_post) == 1
    assert bpy.app.handlers.save_pre.count(handlers.on_save_pre) == 1
    assert bpy.app.handlers.render_complete.count(handlers.on_render_complete) == 1


def test_unregister_removes_handlers():
    from pipeline import handlers
    handlers.register()
    handlers.unregister()
    bpy = sys.modules["bpy"]
    assert handlers.on_load_post not in bpy.app.handlers.load_post
    assert handlers.on_save_pre not in bpy.app.handlers.save_pre
    assert handlers.on_render_complete not in bpy.app.handlers.render_complete


def test_unregister_safe_when_not_registered():
    from pipeline import handlers
    handlers.unregister()  # Must not raise


def test_handler_functions_are_callable():
    from pipeline import handlers
    assert callable(handlers.on_load_post)
    assert callable(handlers.on_save_pre)
    assert callable(handlers.on_render_complete)
