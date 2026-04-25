import bpy
from pipeline import handlers
from pipeline.operators import PipelineModalOperator

_classes = (PipelineModalOperator,)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()


def unregister():
    handlers.unregister()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
