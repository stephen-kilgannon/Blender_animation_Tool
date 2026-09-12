# Testing

## Running the Test Suite

```powershell
# Full suite (always use the project venv)
.venv\Scripts\python.exe -m pytest tests/ -v

# Single file
.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py -v

# Single test
.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py::test_hex_to_rgba_black -v
```

All tests run outside Blender using `unittest.mock`. No Blender installation is required.

## Test Structure

```
tests/
├── conftest.py                          # bpy + gazu mocks, autouse fixtures
├── blender_smoke_test.py               # in-Blender smoke test (requires Blender runtime)
│
├── # Extension operator tests (Phase 1)
├── test_manifest.py
├── test_registration.py
├── test_context_utils.py
├── test_handlers.py
├── test_depsgraph.py
├── test_operators.py
├── test_boolean_tools.py
├── test_greebling.py
├── test_uv_tools.py
├── test_modeling_operators.py
├── test_rigging.py
├── test_drivers.py
├── test_rigging_operators.py
├── test_fcurves.py
├── test_camera_rig.py
├── test_animation_operators.py
├── test_asset_library.py
├── test_asset_operators.py
├── test_kitsu.py
├── test_shot_utils.py
├── test_shot_builder.py
├── test_shot_operators.py
├── test_shading.py
├── test_render_utils.py
├── test_render_operators.py
├── test_character_library.py
├── test_character_operators.py
│
├── # GP character pipeline tests (Phase 2)
├── test_registry_loader.py             # Registry class, resolve_anatomy, resolve_pose
├── test_character_registry.py          # registry/characters/*.json schema validation
├── test_character_schema.py            # character_schema.py field validation
├── test_anatomy_profiles.py            # BASE_HUMANOID proportions
├── test_compute_landmarks.py           # gen_humanoid_template landmark computation
├── test_gen_params.py                  # gen_params.py helpers
├── test_gp_utils.py                    # make_gp_material, add_rect_stroke, hex_to_rgba
├── test_gp_utils_fill.py               # fill_id / fill_color per-stroke propagation
├── test_stroke_spec.py                 # StrokeSpec + GpAdapter
├── test_stroke_variants.py             # hair and accessory attachment
├── test_costume_pieces.py              # costume piece Params.resolve() — no module constants
├── test_parametric_pieces.py           # parametric piece end-to-end
├── test_piece_primitives.py            # low-level piece geometry helpers
├── test_draw_registry.py               # draw_look() dispatch
├── test_gen_humanoid_template.py       # template build (mocked bpy)
├── test_gen_hair_library.py            # hair style drawers
├── test_gen_props_library.py           # props library drawers
├── test_gen_heavy_mech_template.py     # heavy mech template
├── test_assemble_characters.py         # assembler integration
├── test_character_pipeline_integration.py  # end-to-end character pipeline
├── test_render_batch.py                # render_batch looks/frame mapping
│
├── # Scene pipeline tests (Phase 3)
├── test_shot_expander.py               # shot template expansion (pure Python)
├── test_scene_builder.py               # scene assembly
├── test_gen_animation_clips.py         # animation clip generation
├── test_render_scenes.py               # scene rendering
├── test_inspect_scenes.py              # scene sanity checks
├── test_validate_animation.py          # animation validation
│
└── # Quality + validation tools
    ├── test_validate_colors.py
    ├── test_iterate_quality.py
    └── test_analyze_iteration.py
```

## conftest.py — How Mocking Works

`tests/conftest.py` installs a `MagicMock`-based `bpy` module into `sys.modules` **before** any test file imports pipeline code. Pipeline modules see a fake `bpy` with controllable return values.

Key fixtures:

| Mock | Why it's special |
|---|---|
| `bpy.types.Operator` | Real Python class so operator subclasses work |
| `bpy.app.handlers.persistent` | Pass-through decorator so decorated functions stay callable |
| `bpy.app.handlers.load_post` etc. | Real Python lists so `append`/`remove` work |
| `gazu` | MagicMock — return values set per-test |
| `_reset_handler_lists` | `autouse=True` — clears handler lists before/after every test |

## Adding Tests for a New Module

1. Create `tests/test_<module_name>.py`
2. Import the function under test (not `bpy` directly — mock is already in `sys.modules`)
3. Use `unittest.mock.patch` or configure `bpy_mock` return values in the test body

```python
from unittest.mock import MagicMock, patch
import sys

bpy_mock = sys.modules["bpy"]

from pipeline.my_module import my_function

def test_my_function_does_the_thing():
    bpy_mock.data.objects = {"Target": MagicMock()}
    result = my_function("Target")
    assert result == "expected"
```

For bpy-dependent code, patch at the module level:

```python
with patch("pipeline.my_module.bpy") as mock_bpy:
    mock_bpy.data.materials.new.return_value = MagicMock()
    result = my_function()
    assert result is not None
```
