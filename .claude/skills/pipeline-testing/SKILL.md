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
```

Baseline at `6c29019`: 2925 passed, 17 skipped (about 16 minutes; background it). Run before and
after every change. Work in the main checkout on a branch, never a worktree.

## The bpy Boundary

Blender's `bpy` module is not importable outside Blender. Pipeline code crosses this boundary. Tests handle it two ways:

**1. Pure Python functions — test directly** (everything in `pipeline/draw/` except `adapter.py` is pure):
```python
from pipeline.draw.curves import catmull_rom_closed
from pipeline.gp.domain.stroke_envelope import envelope

def test_closed_curve_has_subdivided_points():
    pts = catmull_rom_closed([(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], subdivisions=12)
    assert len(pts) >= 48

def test_cyclic_strokes_never_taper():
    assert envelope(5, 10, cyclic=True, taper=0.35) == 1.0
```

**2. bpy-dependent functions — patch `bpy` where the module imports it:**
```python
from unittest.mock import patch, MagicMock

from pipeline.gp.infrastructure.gp_utils import make_gp_material

def test_make_gp_material_sets_flags():
    with patch("pipeline.gp.infrastructure.gp_utils.bpy"):
        mat = make_gp_material("GP.Skin", fill_color=(1, 0, 0, 1), show_stroke=False, show_fill=True)
    assert mat.grease_pencil.show_fill is True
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
