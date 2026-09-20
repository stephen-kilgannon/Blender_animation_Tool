import bpy
from pipeline import handlers
from pipeline.operators import PipelineModalOperator
from pipeline.animation.infrastructure.rigging_operators import (
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
)
from pipeline.animation.infrastructure.animation_operators import (
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
)
from pipeline.asset.infrastructure.asset_operators import (
    MarkAssetOperator,
    ClearAssetOperator,
)
from pipeline.scene.infrastructure.shot_operators import BuildShotCollectionsOperator

_classes = (
    PipelineModalOperator,
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
    MarkAssetOperator,
    ClearAssetOperator,
    BuildShotCollectionsOperator,
)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()


def unregister():
    handlers.unregister()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
