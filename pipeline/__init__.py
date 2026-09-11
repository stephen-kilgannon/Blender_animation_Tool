import bpy
from pipeline.shared.infrastructure import handlers
from pipeline.character.infrastructure import character_operators as _char_ops
from pipeline.animation.infrastructure import animation_operators as _anim_ops
from pipeline.animation.infrastructure import rigging_operators as _rig_ops
from pipeline.render.infrastructure import render_operators as _render_ops
from pipeline.asset.infrastructure import asset_operators as _asset_ops
from pipeline.scene.infrastructure import shot_operators as _scene_ops
from pipeline.gp.infrastructure import gp_utils as _gp_infra  # noqa: F401 — side-effectful imports

# Operators that don't belong to any bounded context (3D modeling tools — not migrated)
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
from pipeline.operators import PipelineModalOperator

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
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
