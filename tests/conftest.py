import sys
import pytest
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# Build the bpy mock *before* any test file imports pipeline modules.
# conftest.py is loaded by pytest before any test collection begins.
# ---------------------------------------------------------------------------

bpy_mock = MagicMock()

# bpy.types.Operator must be a real class so pipeline/operators.py can subclass it.
class _MockOperator:
    bl_idname = ""
    bl_label = ""
    bl_options: set = set()

    def report(self, level, message):
        pass

bpy_mock.types.Operator = _MockOperator

# bpy.app.handlers.persistent must be a pass-through decorator, not a MagicMock,
# so decorated handler functions remain callable Python functions.
bpy_mock.app.handlers.persistent = lambda f: f

# Handler lists must be real Python lists so append/remove work in tests.
bpy_mock.app.handlers.load_post = []
bpy_mock.app.handlers.save_pre = []
bpy_mock.app.handlers.render_complete = []

sys.modules["bpy"] = bpy_mock
sys.modules["bpy.props"] = MagicMock()
sys.modules["bpy.types"] = bpy_mock.types
sys.modules["bpy.utils"] = bpy_mock.utils
sys.modules["bpy.app"] = bpy_mock.app
sys.modules["bpy.app.handlers"] = bpy_mock.app.handlers

gazu_mock = MagicMock()
sys.modules["gazu"] = gazu_mock


@pytest.fixture(autouse=True)
def _reset_handler_lists():
    """Clear Blender handler lists before and after every test."""
    bpy_mock.app.handlers.load_post.clear()
    bpy_mock.app.handlers.save_pre.clear()
    bpy_mock.app.handlers.render_complete.clear()
    yield
    bpy_mock.app.handlers.load_post.clear()
    bpy_mock.app.handlers.save_pre.clear()
    bpy_mock.app.handlers.render_complete.clear()
