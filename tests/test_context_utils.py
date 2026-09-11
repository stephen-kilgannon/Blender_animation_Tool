import sys
from unittest.mock import MagicMock


def test_get_active_object_returns_context_value():
    from pipeline.shared.infrastructure.context import get_active_object
    mock_obj = object()
    sys.modules["bpy"].context.active_object = mock_obj
    assert get_active_object() is mock_obj


def test_get_active_object_returns_none_when_not_set():
    from pipeline.shared.infrastructure.context import get_active_object
    sys.modules["bpy"].context.active_object = None
    assert get_active_object() is None


def test_iter_objects_yields_scene_objects():
    from pipeline.shared.infrastructure.context import iter_objects
    obj1, obj2 = object(), object()
    sys.modules["bpy"].context.scene.objects = [obj1, obj2]
    assert list(iter_objects()) == [obj1, obj2]


def test_iter_objects_accepts_explicit_scene():
    from pipeline.shared.infrastructure.context import iter_objects
    mock_scene = MagicMock()
    obj1 = object()
    mock_scene.objects = [obj1]
    assert list(iter_objects(scene=mock_scene)) == [obj1]


def test_iter_materials_yields_data_materials():
    from pipeline.shared.infrastructure.context import iter_materials
    mat1, mat2 = object(), object()
    sys.modules["bpy"].data.materials = [mat1, mat2]
    assert list(iter_materials()) == [mat1, mat2]


def test_get_scene_returns_context_scene():
    from pipeline.shared.infrastructure.context import get_scene
    bpy = sys.modules["bpy"]
    assert get_scene() is bpy.context.scene
