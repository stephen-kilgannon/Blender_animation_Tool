---
name: pipeline-testing
description: Use when writing tests for pipeline Python modules, debugging test failures, or adding a new pipeline script — covers the venv rule, bpy mock boundary, conftest fixtures, test scope, and the pure/bpy function split pattern.
---

# Pipeline Testing

## The Venv Rule

Always use the project venv. System Python lacks `fake-bpy-module`.

```powershell
# From repo root
.venv\Scripts\python.exe -m pytest tests/ -v

# Single file
.venv\Scripts\python.exe -m pytest tests/test_foo.py -v

# From a worktree
..\..\venv\Scripts\python.exe -m pytest tests/ -v
```

Expected baseline: **621 tests passing**. Run before and after every change.

## The bpy Boundary

Blender's `bpy` module is not importable outside Blender. Pipeline code crosses this boundary. Tests handle it two ways:

**1. Pure Python functions — test directly:**
```python
from pipeline.gp_utils import hex_to_rgba, darken, bezier_oval

def test_bezier_oval_point_count():
    pts = bezier_oval(0, 0, 1, 1, n=200)
    assert len(pts) == 200

def test_darken():
    result = darken((1.0, 0.5, 0.2, 1.0), 0.55)
    assert result == (0.55, 0.275, 0.11, 1.0)
```

**2. bpy-dependent functions — patch `bpy`:**
```python
from unittest.mock import patch, MagicMock

def test_make_gp_material_sets_flags():
    mock_bpy = MagicMock()
    mock_mat = MagicMock()
    mock_bpy.data.materials.new.return_value = mock_mat
    with patch("pipeline.gp_utils.bpy", mock_bpy):
        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Skin", fill_color=(1,0,0,1), show_stroke=False, show_fill=True)
    mock_mat.grease_pencil.show_fill = True  # assert via mock calls
```

## Conftest Fixtures

`tests/conftest.py` provides the mock bpy hierarchy. Import from there:

```python
# In your test file
import pytest
# conftest fixtures are auto-discovered — no explicit import needed
# see tests/conftest.py for available fixtures
```

Do not build your own bpy mock from scratch — the conftest hierarchy is already calibrated to the fake-bpy-module shape.

## What to Test

- Parameter calculations: `bezier_oval(n=200)` → `len(pts) == 200`
- Registry loading: `load_registry("registry/characters")` → one dict per character file
- Shot expansion: `expand_shots(template)` → correct cartesian product
- Stroke geometry math: `catmull_rom(ctrl_pts, subdiv=12)` → correct point count
- Color validation: `darken((r,g,b,a), 0.55)` → correct RGB multiply
- StrokeSpec layer routing: spec with `layer="shadow"` → placed in shadow frame

## What NOT to Test

- `bpy` internals (whether Blender's frame system works)
- Blender operator side effects (`bpy.ops.*` return values)
- Render output pixel values
- Whether Blender opens a `.blend` file correctly

## New Script Rule

When adding a new pipeline script, separate pure-Python logic from bpy calls:

```python
# GOOD — testable core
def compute_shadow_region(body_pts: list, coverage: float) -> list:
    """Pure Python — takes plain coordinates, returns plain coordinates."""
    n = len(body_pts)
    cutoff = int(n * coverage)
    return body_pts[n - cutoff:]

# GOOD — thin bpy wrapper
def draw_shadow(frame, body_pts, mat_idx, coverage=0.35):
    shadow_pts = compute_shadow_region(body_pts, coverage)
    add_curve_stroke(frame, shadow_pts, mat_idx, base_radius=0.005, taper=0.0, cyclic=True)
```

Test `compute_shadow_region()` directly. `draw_shadow()` needs a bpy mock — usually not worth it unless the routing logic is complex.

## Test File Naming

`tests/test_<module_name>.py` matching the pipeline module:
- `pipeline/gp/infrastructure/gp_utils.py` → `tests/test_gp_utils.py`
- `pipeline/gp/domain/stroke_spec.py` → `tests/test_stroke_spec.py`
- `pipeline/draw/compositor.py` → `tests/test_draw_compositor.py`

## Commit Rule

Never commit with failing tests. Run the full suite before every commit:
```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
