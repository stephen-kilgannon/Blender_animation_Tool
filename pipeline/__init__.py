import bpy
from pipeline import handlers
from pipeline.operators import PipelineModalOperator
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
from pipeline.rigging_operators import (
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
)
from pipeline.animation_operators import (
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
)
from pipeline.asset_operators import (
    MarkAssetOperator,
    ClearAssetOperator,
)
from pipeline.shot_operators import BuildShotCollectionsOperator
from pipeline.render_operators import (
    CreatePBRShaderOperator,
    SetRenderSettingsOperator,
)
from pipeline.character_operators import (
    CreateCharacterOperator,
    ApplyFactionPaletteOperator,
    BuildEmotionMapOperator,
    SetupSpriteCamerasOperator,
    LinkLibraryVFXOperator,
)

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
    MarkAssetOperator,
    ClearAssetOperator,
    BuildShotCollectionsOperator,
    CreatePBRShaderOperator,
    SetRenderSettingsOperator,
    CreateCharacterOperator,
    ApplyFactionPaletteOperator,
    BuildEmotionMapOperator,
    SetupSpriteCamerasOperator,
    LinkLibraryVFXOperator,
)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()


def unregister():
    handlers.unregister()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
