from unittest.mock import patch, MagicMock
import sys


def test_init_imports_from_contexts():
    with patch.dict(sys.modules, {"bpy": MagicMock(), "bpy.utils": MagicMock()}):
        import importlib
        import pipeline
        importlib.reload(pipeline)
        assert hasattr(pipeline, "register")
        assert hasattr(pipeline, "unregister")
