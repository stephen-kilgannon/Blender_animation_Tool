# Testing

## Running the Test Suite

```powershell
# Full suite
.venv\Scripts\python.exe -m pytest tests/ -v

# Single module
.venv\Scripts\python.exe -m pytest tests/test_modeling_operators.py -v

# Single test
.venv\Scripts\python.exe -m pytest tests/test_modeling_operators.py::test_apply_booleans_operator -v
```

All tests run outside Blender using `unittest.mock`. No Blender installation is required.

## Test Structure

One test file per `pipeline/` module:

```
tests/
├── conftest.py                     # bpy + gazu mocks, autouse fixtures
├── blender_smoke_test.py           # in-Blender smoke test (requires Blender runtime)
├── test_manifest.py                # blender_manifest.toml schema validation
├── test_registration.py            # register/unregister lifecycle
├── test_context_utils.py           # pipeline/context.py
├── test_handlers.py                # pipeline/handlers.py
├── test_depsgraph.py               # pipeline/depsgraph.py
├── test_operators.py               # pipeline/operators.py (modal base)
├── test_boolean_tools.py           # pipeline/boolean_tools.py
├── test_greebling.py               # pipeline/greebling.py
├── test_uv_tools.py                # pipeline/uv_tools.py
├── test_modeling_operators.py      # pipeline/modeling_operators.py
├── test_rigging.py                 # pipeline/rigging.py
├── test_drivers.py                 # pipeline/drivers.py
├── test_rigging_operators.py       # pipeline/rigging_operators.py
├── test_fcurves.py                 # pipeline/fcurves.py
├── test_camera_rig.py              # pipeline/camera_rig.py
├── test_animation_operators.py     # pipeline/animation_operators.py
├── test_asset_library.py           # pipeline/asset_library.py
├── test_asset_operators.py         # pipeline/asset_operators.py
├── test_kitsu.py                   # pipeline/kitsu.py
├── test_shot_utils.py              # pipeline/shot_utils.py
├── test_shot_builder.py            # pipeline/shot_builder.py
├── test_shot_operators.py          # pipeline/shot_operators.py
├── test_shading.py                 # pipeline/shading.py
├── test_render_utils.py            # pipeline/render_utils.py
└── test_render_operators.py        # pipeline/render_operators.py
```

## conftest.py — How Mocking Works

`tests/conftest.py` installs a `MagicMock`-based `bpy` module into `sys.modules` **before** any test file imports pipeline code. This means pipeline modules see a fake `bpy` with controllable return values.

Key fixtures and patches set up in `conftest.py`:

| Mock | Why it's special |
|---|---|
| `bpy.types.Operator` | A real Python class (not a MagicMock) so operator subclasses work |
| `bpy.app.handlers.persistent` | A pass-through decorator so decorated functions stay callable |
| `bpy.app.handlers.load_post` etc. | Real Python lists so `append`/`remove` work |
| `gazu` | MagicMock — return values set per-test |
| `_reset_handler_lists` | `autouse=True` fixture — clears all handler lists before and after every test |

## Adding Tests for a New Module

1. Create `tests/test_<module_name>.py`.
2. Import the function under test (not `bpy` directly — the mock is already in `sys.modules`).
3. Use `unittest.mock.patch` or configure `bpy_mock` return values in the test body.
4. Follow the pattern: arrange mock state → call function → assert return value and mock calls.

Example skeleton:

```python
# tests/test_my_module.py
from unittest.mock import MagicMock, patch
import sys

# bpy_mock is already injected by conftest.py
bpy_mock = sys.modules["bpy"]

from pipeline.my_module import my_function

def test_my_function_does_the_thing():
    bpy_mock.data.objects = {"Target": MagicMock()}
    result = my_function("Target")
    assert result == "expected"
```
