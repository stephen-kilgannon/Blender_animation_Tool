try:
    import bpy
    HAS_BPY = True
except ImportError:
    HAS_BPY = False

if HAS_BPY:
    from pipeline.shared.infrastructure import handlers
    from pipeline.character.infrastructure import character_operators as _char_ops
    from pipeline.animation.infrastructure import animation_operators as _anim_ops
    from pipeline.animation.infrastructure import rigging_operators as _rig_ops
    from pipeline.render.infrastructure import render_operators as _render_ops
    from pipeline.asset.infrastructure import asset_operators as _asset_ops
    from pipeline.scene.infrastructure import shot_operators as _scene_ops
    from pipeline.gp.infrastructure import gp_utils as _gp_infra  # noqa: F401 — side-effectful imports

    from pipeline.operators import PipelineModalOperator

    _classes = (
        PipelineModalOperator,
        *_rig_ops._classes,
        *_anim_ops._classes,
        *_asset_ops._classes,
        *_render_ops._classes,
        *_char_ops._classes,
        *_scene_ops._classes,
    )


    def register():
        for cls in _classes:
            bpy.utils.register_class(cls)
        handlers.register()


    def unregister():
        handlers.unregister()
        for cls in reversed(_classes):
            bpy.utils.unregister_class(cls)
