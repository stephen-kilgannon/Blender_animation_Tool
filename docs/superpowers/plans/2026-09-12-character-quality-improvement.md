# Character Quality Improvement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring all 9 procedural Grease Pencil character renders to ≥7.0 silhouette/turnaround/emotion scores and ≥8.0 technical score against reference images.

**Architecture:** Two parallel streams (bug fixes + drawing code upgrades) converging on a per-character MCP visual tuning pass. Bug fixes restore correct proportions and costume visibility; drawing upgrades raise the quality ceiling; per-character tuning closes the remaining gap to reference.

**Tech Stack:** Blender 5.1 GP v3, Python 3.11, pytest with fake-bpy-module, MCP for live viewport iteration.

**Spec:** `docs/superpowers/specs/2026-09-12-character-quality-improvement-design.md`

## Global Constraints

- Always run tests with `.venv\Scripts\python.exe -m pytest tests/ -v` — never system Python
- Blender binary: `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`
- Template head count is always 5.0 (the default for `gen_humanoid_template.py`)
- Registry files live in `registry/characters/<name>.json`
- Renders land in `renders/<name>/`
- Quality gates: silhouette/turnaround/emotion avg ≥7.0; technical avg ≥8.0; color ≥95%
- One CHANGELOG entry per commit (short hash, date, sentence)
- Commit attribution: add `Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2` to every commit message

---

## Stream 1 — Bug Fixes

### Task 1: Fix character height scaling — apply_scale_to_gp_object uses wrong template head count

**Root cause:** `stroke_variants.py:apply_scale_to_gp_object` calls `compute_head_bounds(body_top=6.8, head_height=1.0)`. The standard template is built at `head_count=5.0` (chin at z=4.0), not 6.8 (chin at z=5.8). With the wrong value, scale for Sasha (6.8 heads) = 5.8/5.8 = 1.0 (no scaling — character stays at 5 heads). For Neil (6.5 heads), scale = 5.5/5.8 = 0.948 (body shrinks). Fix: change `body_top` from 6.8 to 5.0.

**Files:**
- Modify: `pipeline/gp/infrastructure/stroke_variants.py`
- Test: `tests/test_stroke_variants.py`

**Interfaces:**
- Modifies: `apply_scale_to_gp_object(gp_obj, target_head_count: float) -> None`

- [ ] **Step 1: Write failing tests**

```python
# In tests/test_stroke_variants.py — add these tests
from pipeline.gp.infrastructure.stroke_variants import (
    compute_head_bounds, scale_stroke_points_to_head_count
)

def test_head_bounds_uses_5_head_template():
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    assert bounds["chin"] == pytest.approx(4.0)

def test_scale_6_8_expands_body():
    """A 6.8-head target applied to a 5.0-head template must INCREASE body height."""
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    pts = [(0.0, 0.0, 2.0)]  # a point in the body (below chin at 4.0)
    scaled = scale_stroke_points_to_head_count(pts, bounds, target_head_count=6.8)
    assert scaled[0][2] > 2.0, f"Body point must move up for 6.8 heads, got z={scaled[0][2]}"

def test_scale_6_8_does_not_move_head_points():
    """Head points (z >= chin=4.0) must not be scaled."""
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    pts = [(0.0, 0.0, 4.5)]  # in the head region
    scaled = scale_stroke_points_to_head_count(pts, bounds, target_head_count=6.8)
    assert scaled[0][2] == pytest.approx(4.5)
```

- [ ] **Step 2: Run to confirm fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_stroke_variants.py::test_scale_6_8_expands_body -v
```
Expected: FAIL — body point does not expand (scale is 1.0 with wrong body_top=6.8)

- [ ] **Step 3: Fix stroke_variants.py**

In `pipeline/gp/infrastructure/stroke_variants.py`, change line 44:
```python
# Before:
bounds = compute_head_bounds(body_top=6.8, head_height=1.0)

# After:
bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
```

- [ ] **Step 4: Run tests to confirm pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_stroke_variants.py -v
```
Expected: all pass

- [ ] **Step 5: Rebuild Sasha and verify height**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_front.png` — Sasha should now read as clearly taller (~6.8 heads, visibly lanky) compared to the previous stubby render.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gp/infrastructure/stroke_variants.py tests/test_stroke_variants.py
git commit -m "fix: correct template head count in apply_scale_to_gp_object

body_top was hardcoded to 6.8 but the standard template is built at 5.0
heads; scaling was a no-op for 6.8-head characters and slightly shrunk
others. Fix: use 5.0 as the source bounds.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md with a one-sentence entry.

---

### Task 2: Diagnose and fix Neil's missing costume via MCP inspection

**Context:** Neil's `looks.default.pieces` = `["hoodie", "jeans_slim", "shoes_canvas", "glasses_thick"]`. All four are in `DRAW_REGISTRY`. Yet the render shows a near-white body. Root cause is unknown without live inspection — use MCP to see exactly what GP layers and material assignments exist after assembly.

**Files:**
- Inspect (MCP): `characters/neil/neil.blend`
- Likely modify: `pipeline/costume/infrastructure/costume_pieces.py` (draw_hoodie fill material) and/or `pipeline/character/infrastructure/assemble_characters.py` (color override chain)
- Test: `tests/test_costume_pieces.py`

- [ ] **Step 1: Open neil.blend in live Blender via MCP and inspect GP layers**

With Blender running and MCP server started, execute:

```python
import bpy

gp_obj = bpy.data.objects.get("HUM.GP")
if gp_obj is None:
    print("HUM.GP not found — check blend file loaded correctly")
else:
    for layer in gp_obj.data.layers:
        frames_with_strokes = [f.frame_number for f in layer.frames if len(f.drawing.strokes) > 0]
        print(f"Layer '{layer.name}': frames_with_strokes={frames_with_strokes}")
    print("\nMaterials:")
    for i, mat in enumerate(gp_obj.data.materials):
        if mat:
            gp = mat.grease_pencil
            print(f"  [{i}] {mat.name}: fill={tuple(round(c,3) for c in gp.fill_color)}, show_fill={gp.show_fill}")
```

Record which layers have strokes and what fill colors are on each material.

- [ ] **Step 2: Identify the cause from inspection output**

Compare what you see against what is expected:
- **If hoodie/jeans_slim layers have no strokes at frame 1:** the `draw_look` call is failing silently — add a try/except around `draw_fn(lm, resolved)` in `draw_registry.py` to surface the error
- **If layers have strokes but GP.Suit.fill_color is near-white:** `apply_color_overrides` is not reaching `GP.Suit` — verify material name matches exactly
- **If GP.Suit.fill_color is correct but renders white:** the `fill_id=1` hack is masking fills — remove or investigate the `_s.fill_id = 1` block in `assemble_characters.py:278-285`

- [ ] **Step 3: Apply fix based on diagnosis**

Most likely fix A (wrong material name / color override miss):
```python
# In pipeline/character/infrastructure/assemble_characters.py
# Extend HUMANOID_SLOT_MAP so hoodie and jeans map to fill variant too
# (already handled by _FILL_VARIANTS = {"GP.Suit": "GP.Suit.Fill"} in apply_color_overrides)
# If the issue is that HUMANOID_SLOT_MAP doesn't have the right key:
HUMANOID_SLOT_MAP = {
    ...
    "hoodie": "GP.Suit",   # verify this entry exists and the key matches neil.json colors key exactly
    "jeans":  "GP.Suit",   # verify this is "jeans" not "jeans_slim"
    ...
}
```

Most likely fix B (fill_id hack breaking GP v3 fills):
```python
# In gen_humanoid_template.py and assemble_characters.py, remove the fill_id loop:
# DELETE the block that does:
#   if _mat and getattr(_mat.grease_pencil, "show_fill", False):
#       _s.fill_id = 1
# In GP v3 (Blender 5.1), show_fill on the material is sufficient; fill_id may not exist
```

- [ ] **Step 4: Rebuild Neil and verify costume appears**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character neil
& $b --factory-startup --background --python pipeline/render_batch.py -- --character neil
```

View `renders/neil/turnaround_default_front.png` — must show dark olive-charcoal (#454840) hoodie, dark indigo jeans (#1C2040), off-white sneakers (#F0EDE8).

- [ ] **Step 5: Write regression test**

```python
# In tests/test_assemble_characters.py
from unittest.mock import MagicMock, patch, call
import pipeline.character.infrastructure.assemble_characters as ac

def test_apply_color_overrides_updates_gp_suit_and_fill_variant():
    mat_suit = MagicMock()
    mat_suit.name = "GP.Suit"
    mat_suit.grease_pencil = MagicMock()
    mat_fill = MagicMock()
    mat_fill.name = "GP.Suit.Fill"
    mat_fill.grease_pencil = MagicMock()
    gp_data = MagicMock()
    gp_data.materials = [mat_suit, mat_fill]

    ac.apply_color_overrides(gp_data, {"hoodie": "#454840"}, ac.HUMANOID_SLOT_MAP)

    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    expected = hex_to_rgba("#454840")
    assert mat_suit.grease_pencil.fill_color == expected
    assert mat_fill.grease_pencil.fill_color == expected
```

- [ ] **Step 6: Run test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v
```
Expected: all pass

- [ ] **Step 7: Commit**

```powershell
git add pipeline/ tests/test_assemble_characters.py
git commit -m "fix: restore Neil costume visibility

[description of actual root cause found in Step 2]

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md.

---

### Task 3: Add unknown costume piece guard — silent skips become loud errors

**Context:** `draw_registry.py:draw_look` currently prints a warning and `continue`s when a piece name is not in `DRAW_REGISTRY`. This silently skips broken costumes with no test failure. Change to raise `ValueError` so the error surfaces during assembly.

**Files:**
- Modify: `pipeline/gp/application/draw_registry.py`
- Test: `tests/test_draw_registry.py`

**Interfaces:**
- Modifies: `draw_look(layers, lm, anatomy, look, gp_data) -> None` — now raises `ValueError` for unknown piece names

- [ ] **Step 1: Write failing test**

```python
# In tests/test_draw_registry.py — add:
import pytest
from unittest.mock import MagicMock
from pipeline.gp.application.draw_registry import draw_look

def test_draw_look_raises_on_unknown_piece():
    look = {"pieces": ["not_a_real_piece"], "colors": {}}
    with pytest.raises(ValueError, match="Unknown costume piece"):
        draw_look({}, {}, {}, look, MagicMock())
```

- [ ] **Step 2: Run to confirm fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_draw_registry.py::test_draw_look_raises_on_unknown_piece -v
```
Expected: FAIL (no ValueError raised, currently just prints and continues)

- [ ] **Step 3: Change draw_registry.py**

In `pipeline/gp/application/draw_registry.py`, replace:
```python
        if piece_name not in DRAW_REGISTRY:
            print(f"[draw_registry] Unknown piece: {piece_name!r} — skipped")
            continue
```
With:
```python
        if piece_name not in DRAW_REGISTRY:
            raise ValueError(
                f"Unknown costume piece {piece_name!r}. "
                f"Valid pieces: {sorted(DRAW_REGISTRY)}"
            )
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_draw_registry.py -v
```
Expected: all pass

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gp/application/draw_registry.py tests/test_draw_registry.py
git commit -m "fix: raise ValueError for unknown costume pieces instead of silently skipping

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md.

---

## Stream 2 — Drawing Code Upgrades

### Task 4: Eye fill clarity and catchlight

**Context:** Eye sclera (`GP.Eye.White`) and pupil (`GP.Eye.Pupil`) are correctly set to `show_fill=true` in `registry/materials.json`. The draw strokes at `line_width=1` make the eye outlines invisible at render resolution. The lid stroke uses `line_width=22` (good). Missing: a white catchlight dot — the single detail that makes eyes read as "alive" rather than flat. Also: the iris uses `mi["GP.Hair"]` material (wrong — should use a dedicated iris color or GP.Suit for dark irises).

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py`
- Test: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Modifies: `_eyes(frame, lm, mi, openness=1.0, rx_sclera=0.155, rz_sclera=0.090) -> None`

- [ ] **Step 1: Write failing test**

```python
# In tests/test_gen_humanoid_template.py — add:
from unittest.mock import MagicMock, call
from pipeline.character.infrastructure.gen_humanoid_template import _eyes, bezier_oval

def _make_mock_frame():
    frame = MagicMock()
    frame.drawing = MagicMock()
    frame.drawing.strokes = MagicMock()
    frame.drawing.strokes.new = MagicMock(return_value=MagicMock())
    return frame

def test_eyes_draws_catchlight():
    """_eyes must draw a catchlight (small oval) per eye — 2 catchlights total."""
    mi = {
        "GP.Hair": 0, "GP.Eye.White": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3,
        "GP.Eye.Iris": 4,
    }
    lm = {"eye_z": 5.2}
    frame = _make_mock_frame()
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke") as mock_stroke, \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke"):
        _eyes(frame, lm, mi)
    # Count calls where mat_idx == mi["GP.Eye.White"] and point count is small (catchlight)
    catchlight_calls = [
        c for c in mock_stroke.call_args_list
        if c.kwargs.get("mat_idx") == mi["GP.Eye.White"]
        and len(c.args[1]) <= 24  # catchlight is a small oval
    ]
    assert len(catchlight_calls) == 2, f"Expected 2 catchlights, got {len(catchlight_calls)}"
```

- [ ] **Step 2: Run to confirm fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_eyes_draws_catchlight -v
```
Expected: FAIL (no catchlight drawn yet)

- [ ] **Step 3: Update _eyes() in gen_humanoid_template.py**

Find the `_eyes` function (around line 370) and replace:
```python
def _eyes(frame, lm, mi, openness=1.0, rx_sclera=0.155, rz_sclera=0.090):
    ey = lm["eye_z"]
    rx_iris,  rz_iris  = rx_sclera * 0.72, rz_sclera * 0.78
    rx_pupil, rz_pupil = rx_sclera * 0.34, rz_sclera * 0.38
    mat_fill   = mi["GP.Hair"]
    mat_white  = mi["GP.Eye.White"]
    mat_pupil  = mi["GP.Eye.Pupil"]
    mat_out    = mi["GP.Outline"]
    for ex in (-0.195, 0.195):
        _stroke(frame, _almond_pts(ex, ey, rx_sclera, rz_sclera), mat_white, 1)
        _stroke(frame, _almond_pts(ex, ey, rx_iris,   rz_iris),   mat_fill, 1)
        _stroke(frame, bezier_oval(ex, ey, rx_pupil, rz_pupil, n=24), mat_pupil, 1)
        h = rz_sclera * openness
        _stroke(frame, [
            (ex - rx_sclera,        0, ey),
            (ex - rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex,                    0, ey + h),
            (ex + rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex + rx_sclera,        0, ey),
        ], mat_out, 22, cyclic=False)
```

With:
```python
def _eyes(frame, lm, mi, openness=1.0, rx_sclera=0.155, rz_sclera=0.090):
    ey = lm["eye_z"]
    rx_iris,  rz_iris  = rx_sclera * 0.72, rz_sclera * 0.78
    rx_pupil, rz_pupil = rx_sclera * 0.34, rz_sclera * 0.38
    mat_white  = mi["GP.Eye.White"]
    mat_iris   = mi["GP.Eye.Pupil"]  # dark iris reads as eye colour
    mat_pupil  = mi["GP.Eye.Pupil"]
    mat_out    = mi["GP.Outline"]
    for ex in (-0.195, 0.195):
        # Sclera fill — 8px outline so white area reads clearly
        _stroke(frame, _almond_pts(ex, ey, rx_sclera, rz_sclera), mat_white, 8)
        # Iris fill
        _stroke(frame, _almond_pts(ex, ey, rx_iris, rz_iris), mat_iris, 4)
        # Pupil fill
        _stroke(frame, bezier_oval(ex, ey, rx_pupil, rz_pupil, n=24), mat_pupil, 3)
        # Catchlight — small white dot at upper-right of iris
        cl_x = ex + rx_sclera * 0.28
        cl_z = ey + rz_sclera * 0.52
        add_polyline_stroke(frame, bezier_oval(cl_x, cl_z, rx_sclera * 0.18, rz_sclera * 0.22, n=12),
                            mat_idx=mat_white, line_width=2, cyclic=True)
        # Upper lid stroke — bold cel-shaded arc
        h = rz_sclera * openness
        _stroke(frame, [
            (ex - rx_sclera,        0, ey),
            (ex - rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex,                    0, ey + h),
            (ex + rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex + rx_sclera,        0, ey),
        ], mat_out, 28, cyclic=False)
```

- [ ] **Step 4: Run all tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass

- [ ] **Step 5: Rebuild template + Sasha and view eyes**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/emotion_neutral.png` — eyes must have visible white sclera, dark iris, and a white catchlight dot at upper right. If catchlight is too large or too small, adjust `rx_sclera * 0.18` up or down by 0.02.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: add catchlight to eyes; increase eye stroke weights for cel-shaded clarity

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md.

---

### Task 5: Brow arch clarity + nose weight reduction

**Context:** `_brows()` uses 4 control points producing a slightly flat arch. Adding a 5th midpoint gives a cleaner upward curve. `_nose()` uses `line_width=15` for nostrils — too heavy, dominates the face. Reduce to 10.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py`
- Test: `tests/test_gen_humanoid_template.py`

- [ ] **Step 1: Write failing tests**

```python
# In tests/test_gen_humanoid_template.py
from unittest.mock import patch, MagicMock
from pipeline.character.infrastructure.gen_humanoid_template import _brows, _nose

def test_brows_has_five_control_points():
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke") as mock:
        lm = {"brow_z": 5.5}
        frame = MagicMock()
        _brows(frame, lm, mat_idx=0)
    assert mock.call_count == 2
    for c in mock.call_args_list:
        pts = c.args[1]
        assert len(pts) == 5, f"Expected 5 brow points, got {len(pts)}"

def test_nose_nostril_line_width_is_10():
    captured = []
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke",
               side_effect=lambda frame, pts, mat_idx, line_width, **kw: captured.append(line_width)):
        lm = {"nose_z": 5.0}
        frame = MagicMock()
        _nose(frame, lm, mat_idx=0)
    nostril_width = captured[1]  # second call is the nostril arc
    assert nostril_width == 10, f"Expected 10, got {nostril_width}"
```

- [ ] **Step 2: Run to confirm fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_brows_has_five_control_points tests/test_gen_humanoid_template.py::test_nose_nostril_line_width_is_10 -v
```
Expected: both FAIL

- [ ] **Step 3: Update _brows and _nose**

In `_brows()` (around line 392), change the `pts` list from 4 to 5 points by inserting a midpoint:
```python
def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0, line_width=30):
    bz = lm["brow_z"]
    for side in (-1, 1):
        ex = side * 0.185
        mid_dz = (inner_dz + outer_dz) * 0.4
        pts = [
            (ex - side * 0.12, 0, bz + outer_dz),
            (ex - side * 0.06, 0, bz + mid_dz * 0.4),   # new midpoint — smooths arch
            (ex - side * 0.02, 0, bz + mid_dz * 0.6),
            (ex,               0, bz + mid_dz),
            (ex + side * 0.11, 0, bz + inner_dz),
        ]
        add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=False)
```

In `_nose()` (around line 406), change the second `add_polyline_stroke` call's `line_width` from 15 to 10:
```python
def _nose(frame, lm, mat_idx):
    nz = lm["nose_z"]
    add_polyline_stroke(frame,
        [(0.0, 0, nz + 0.12), (0.0, 0, nz + 0.02)],
        mat_idx=mat_idx, line_width=15, cyclic=False)
    add_polyline_stroke(frame,
        [(-0.07, 0, nz + 0.05), (-0.03, 0, nz), (0.03, 0, nz), (0.07, 0, nz + 0.05)],
        mat_idx=mat_idx, line_width=10, cyclic=False)   # was 15
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass

- [ ] **Step 5: Rebuild template + Sasha, view face**

Rebuild as in Task 4 Step 5. View `renders/sasha/emotion_angry.png` — brow arch must be clearly arched downward (Angry spec: inner_dz=-0.22). Nose should read as a small accent below the eyes, not dominate the face.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: refine brow arch with 5-point control; reduce nose line weight to 10px

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md.

---

### Task 6: Three-tier line weight system in costume pieces

**Context:** Most fill strokes in `costume_pieces.py` use `line_width=1` making costume interior reads as flat. System: outer/silhouette=26-30 (already set in outline layer), major seams (lapel edges, waistband, sleeve seams)=14-18, minor details (buttons, collar points, stitching)=8-10.

**Files:**
- Modify: `pipeline/costume/infrastructure/costume_pieces.py`
- Test: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing tests**

```python
# In tests/test_costume_pieces.py — add:
from unittest.mock import MagicMock, patch
from pipeline.costume.infrastructure.costume_pieces import (
    BlazerParams, draw_blazer,
    TrousersSlimParams, draw_trousers_slim,
    LapelParams, draw_lapels,
)

def _capture_line_widths(draw_fn, lm, params):
    widths = []
    with patch("pipeline.costume.infrastructure.costume_pieces.add_polyline_stroke",
               side_effect=lambda frame, pts, mat_idx, line_width=1, **kw: widths.append(line_width)), \
         patch("pipeline.costume.infrastructure.costume_pieces.add_curve_stroke",
               side_effect=lambda frame, pts, mat_idx, line_width=1, **kw: widths.append(line_width)):
        draw_fn({}, MagicMock(), params)
    return widths

def _make_lm():
    return {
        "neck_bottom": (0, 5.4), "armpit_left": (-0.55, 4.8), "armpit_right": (0.55, 4.8),
        "waist_left": (-0.38, 4.2), "waist_right": (0.38, 4.2),
        "hip_left": (-0.62, 3.9), "hip_right": (0.62, 3.9),
        "shoulder_left": (-0.55, 5.4), "shoulder_right": (0.55, 5.4),
        "crotch_left": (-0.1, 3.7), "crotch_right": (0.1, 3.7),
        "knee_left": (-0.2, 2.5), "knee_right": (0.2, 2.5),
        "ankle_left": (-0.2, 1.0), "ankle_right": (0.2, 1.0),
        "floor": 0.0, "arm_o": 0.55, "sh_neck": 0.44, "sh_peak_z": 5.2,
    }

def test_blazer_major_seams_at_least_14px():
    """Blazer body stroke (jacket body perimeter) must use ≥14px."""
    widths = _capture_line_widths(draw_blazer, _make_lm(), BlazerParams.resolve({}, {}, {}))
    assert any(w >= 14 for w in widths), f"No stroke ≥14px in blazer draw: {widths}"

def test_lapels_stroke_at_least_12px():
    """Lapel fill strokes must be ≥12px to read at render resolution."""
    widths = _capture_line_widths(draw_lapels, _make_lm(), LapelParams.resolve({}, {}, {}))
    assert any(w >= 12 for w in widths), f"No stroke ≥12px in lapels draw: {widths}"
```

- [ ] **Step 2: Run to confirm fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_blazer_major_seams_at_least_14px tests/test_costume_pieces.py::test_lapels_stroke_at_least_12px -v
```
Expected: FAIL

- [ ] **Step 3: Update line widths in costume_pieces.py**

Search for `line_width=1` in `draw_blazer`, `draw_lapels`, `draw_collar_points`, `draw_trousers_slim`, `draw_shoes_heeled`, `draw_hoodie`, `draw_jeans_slim` and apply the three-tier system:

| Function | What it draws | New line_width |
|----------|---------------|----------------|
| `draw_blazer` — jacket body fill perimeter | major seam | 16 |
| `draw_lapels` — lapel fill shape | major seam | 14 |
| `draw_collar_points` — collar points fill | minor detail | 10 |
| `draw_trousers_slim` — trouser fill | major seam | 14 |
| `draw_shoes_heeled` — shoe fill | major seam | 14 |
| `draw_hoodie` — hoodie body fill | major seam | 16 |
| `draw_jeans_slim` — jeans fill | major seam | 14 |

For each function, find the `add_polyline_stroke` or `add_curve_stroke` calls that currently use `line_width=1` and update them to the appropriate tier value.

- [ ] **Step 4: Run full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all pass

- [ ] **Step 5: Rebuild Sasha and Neil, view costume**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character neil
& $b --factory-startup --background --python pipeline/render_batch.py -- --character neil
```

View `renders/sasha/turnaround_office_front.png` — blazer body should have visible seam lines at lapel edges and waistband. View `renders/neil/turnaround_default_front.png` — hoodie should have a pocket seam at kangaroo pocket.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/costume/infrastructure/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: apply three-tier line weight system to costume fill strokes

Major seams 14-16px, minor details 10px, replacing 1px placeholder weights.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md.

---

### Task 7: Blazer lapel gorge line

**Context:** The "gorge line" is the cut between the collar and lapel on a blazer — a single diagonal stroke that makes lapels read unmistakably as blazer lapels rather than a generic V-neck. It runs from the collar notch (near neck centre) diagonally outward to the lapel point.

**Files:**
- Modify: `pipeline/costume/infrastructure/costume_pieces.py`
- Test: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing test**

```python
# In tests/test_costume_pieces.py
from pipeline.costume.infrastructure.costume_pieces import BlazerParams, draw_blazer

def test_blazer_draws_gorge_line():
    """draw_blazer must emit at least 2 short diagonal strokes (gorge lines, one per side)."""
    stroke_counts = []
    with patch("pipeline.costume.infrastructure.costume_pieces.add_polyline_stroke",
               side_effect=lambda frame, pts, **kw: stroke_counts.append(len(pts))):
        draw_blazer({}, MagicMock(), BlazerParams.resolve({}, {}, {}))
    # Gorge lines are 2-point strokes; at least 2 must appear in the output
    two_pt_strokes = [c for c in stroke_counts if c == 2]
    assert len(two_pt_strokes) >= 2, f"Expected ≥2 gorge line strokes, got {two_pt_strokes}"
```

- [ ] **Step 2: Run to confirm fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_blazer_draws_gorge_line -v
```
Expected: FAIL

- [ ] **Step 3: Add _draw_gorge_line inside draw_blazer**

Find `draw_blazer` in `pipeline/costume/infrastructure/costume_pieces.py`. After the lapel body strokes are drawn, add gorge lines using existing landmark points:

```python
def _draw_gorge_line(frame, lm, mat_idx, lapel_width=0.14):
    """Diagonal cut between collar and lapel — the defining read of a blazer."""
    _, neck_z = lm["neck_bottom"]
    sr_x, _ = lm.get("shoulder_right", (0.55, neck_z))
    # Gorge notch: starts near collar centre at collar-point height
    collar_z = neck_z - 0.08
    notch_x = lapel_width * 0.5
    # Gorge tip: where collar ends and lapel begins, slightly outward
    tip_x = lapel_width + 0.04
    tip_z = collar_z - 0.12
    for side in (1, -1):
        add_polyline_stroke(frame, [
            (side * notch_x, 0.01, collar_z),
            (side * tip_x,   0.01, tip_z),
        ], mat_idx=mat_idx, line_width=12, cyclic=False)
```

Call `_draw_gorge_line(frame, lm, mat_idx, lapel_width=params.lapel_width)` at the end of `draw_blazer`, after all other strokes.

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py -v
```
Expected: all pass

- [ ] **Step 5: Rebuild Sasha, inspect lapels**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_quarter.png` (quarter view best shows lapel read). The gorge notch should be visible as a small diagonal cut above each lapel. If it's too large or positioned wrong, adjust `notch_x`, `tip_x`, and `tip_z` values.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/costume/infrastructure/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: add gorge line to draw_blazer for lapel read clarity

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md.

---

### Task 8: Hair highlight crescent reshape

**Context:** `_fill_hair_highlight()` draws a simple diagonal stroke that reads as a scratch rather than a volume light. Reshaping to a crescent following the crown arc makes the hair read as a rounded 3D shape.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py`

- [ ] **Step 1: Update _fill_hair_highlight**

Find `_fill_hair_highlight` (around line 233). Replace the control points:

```python
def _fill_hair_highlight(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Primary crescent: follows crown arc from left temple to right — reads as volume
    _stroke(frame, [
        (-0.32, 0, chin + 0.92),  # left temple start
        (-0.14, 0, chin + 0.99),  # left crown
        ( 0.00, 0, chin + 1.01),  # crown peak
        ( 0.20, 0, chin + 0.99),  # right crown
        ( 0.40, 0, chin + 0.94),  # right arch drop
    ], mat_idx, 18, cyclic=False)
    # Secondary: narrow accent near the part line — reads as specular pop
    _stroke(frame, [
        (-0.06, 0, chin + 0.97),
        ( 0.08, 0, chin + 0.98),
        ( 0.18, 0, chin + 0.96),
    ], mat_idx, 10, cyclic=False)
```

Also increase `_outline_hair_bob_front` line_width from 28 to 32 (find the `_stroke(frame, pts, mat_idx, 28, cyclic=True)` call inside it and change 28→32).

- [ ] **Step 2: Rebuild template + Sasha, view hair**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_front.png` — hair crown should show a crescent highlight that reads as volume, not a scratch mark. If the crescent extends too far down the sides, reduce the z values on the outer endpoints.

- [ ] **Step 3: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all pass

- [ ] **Step 4: Commit**

```powershell
git add pipeline/character/infrastructure/gen_humanoid_template.py
git commit -m "feat: reshape hair highlight from diagonal scratch to crown crescent for volume read

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WsVEo6UKrZr4df6YzYRwQ2"
```

Update CHANGELOG.md.

---

## Stream 3 — Per-Character Visual Tuning

**Pre-condition for all tuning tasks:** Tasks 1–8 must be complete and all 9 characters must have been rebuilt with the latest pipeline:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```

**Protocol (same for every character task below):**

1. Read `characters/<name>/character_spec.md`
2. View `characters/<name>/front.jpeg` (or `reference_mockup.jpeg`)
3. View all renders in `renders/<name>/` (18 images: 6 turnarounds, 6 silhouettes, 6 emotions)
4. Score each category avg 0-10. Record scores.
5. For any category below threshold — identify cause from the parameter table — update `registry/characters/<name>.json`
6. Rebuild: `assemble_characters.py --character <name>` → `render_batch.py --character <name>`
7. Re-score. Repeat until all pass.
8. Run `validate_blend_colors.py --character <name>`. Must reach ≥95%.
9. Open `characters/<name>/<name>.blend` in Blender GUI for final sanity.
10. Commit registry changes with score summary in commit message.

**Parameter quick-reference:**

| Render failure | Registry key | Adjustment |
|----------------|--------------|------------|
| Silhouette too squat | `anatomy.head_count` ↑ | +0.25–0.5 |
| Silhouette too boxy | `anatomy.build` | lean / athletic / stocky |
| Shoulders too wide | `anatomy.torso_hw_s`, `anatomy.shoulder_scale` | -0.02–0.05 |
| Face too wide/narrow | `anatomy.face_width` | ±0.02 |
| Eyes too small/large | `anatomy.eye_rx`, `anatomy.eye_rz` | ±0.01 |
| Brows too heavy | `anatomy.brow_weight` | 20–40 range |
| Skin tone off | `skin.tone` | match spec hex |
| Waist wrong | `anatomy.waist_pinch` | 0.70–0.95 |
| Colors wrong | `looks.<variant>.colors.<key>` | match spec hex |

---

### Task 9: Sasha visual tuning (calibration character)

**Target:** 5'8" (6.8 heads), athletic build, cyan lapel pin. Dark navy suit (#2A3447), pale ice blue shirt (#B8D0E4), warm olive skin (#B89870). Silhouette must read "commanding professional." References: `characters/sasha/front.jpeg`, `side.jpeg`, `back.jpeg`, `silhouette.jpeg`, `expressions.jpeg`.

Follow the protocol above. Sasha is the calibration character — use her to validate that all Stream 1+2 improvements are working before moving to other characters. If any render reveals a new pipeline issue (not a parameter issue), fix the pipeline code first before scoring.

- [ ] View all 18 Sasha renders and score (silhouette avg, turnaround avg, emotion avg, technical avg)
- [ ] Adjust registry if any category < threshold, rebuild, re-score
- [ ] Run color validation: `& $b --background --python pipeline/validate_blend_colors.py -- registry/characters characters validation_blend --character sasha`
- [ ] Open `characters/sasha/sasha.blend` in GUI for final check
- [ ] Commit registry changes with scores in commit message

---

### Task 10: Neil visual tuning

**Target:** 5'9" (6.5 heads), lean build, wide alert eyes, thick glasses, tousled dark hair. Dark olive hoodie (#454840), dark indigo jeans (#1C2040), off-white sneakers (#F0EDE8), warm tan skin (#C8A882). Silhouette must read "the techie" — oversized hoodie creates top-heavy profile. References: `characters/neil/front.jpeg`, `side.jpeg`, `back.jpeg`.

Confirm costume bug from Task 2 is visually resolved. Neil's hoodie should be visible and coloured correctly. Glasses must read as thick rectangular frames.

Follow the full tuning protocol. Special attention: `eye_rx: 0.175` (wide eyes from spec) — verify eyes look larger than Sasha's.

- [ ] View all 18 Neil renders and score
- [ ] Adjust registry if any category < threshold, rebuild, re-score
- [ ] Run color validation
- [ ] Open GUI, final check
- [ ] Commit with scores

---

### Task 11: Trevor visual tuning (known color validation failure)

**Target:** Review `characters/trevor/character_spec.md` for exact spec. Known issue: Trevor previously failed `validate_blend_colors.py`. During tuning, check the color validation output first to identify which color slots are failing, then fix `registry/characters/trevor.json` `looks.colors` entries before visual scoring.

- [ ] View reference `characters/trevor/front.jpeg`, `side.jpeg`, `back.jpeg`
- [ ] Run color validation first: `& $b --background --python pipeline/validate_blend_colors.py -- registry/characters characters validation_blend --character trevor`
- [ ] Fix any failing color slots in `registry/characters/trevor.json`
- [ ] View all 18 renders and score
- [ ] Adjust registry for any failing category, rebuild, re-score
- [ ] Re-run color validation: must pass ≥95%
- [ ] Open GUI, final check
- [ ] Commit with scores

---

### Task 12: Lynx visual tuning (known color validation failure)

**Target:** Review `characters/lynx/character_spec.md`. Same approach as Trevor — fix color validation failure first, then visual tuning.

- [ ] View reference `characters/lynx/front.jpeg`, `side.jpeg`, `back.jpeg`
- [ ] Run color validation first
- [ ] Fix failing color slots in `registry/characters/lynx.json`
- [ ] View all 18 renders and score
- [ ] Adjust registry, rebuild, re-score as needed
- [ ] Re-run color validation: must pass ≥95%
- [ ] Open GUI, final check
- [ ] Commit with scores

---

### Task 13: Steve visual tuning

**Target:** Review `characters/steve/character_spec.md`. No known color issues.

- [ ] View reference `characters/steve/front.jpeg`, `side.jpeg`, `back.jpeg`
- [ ] View all 18 renders and score
- [ ] Adjust registry for any failing category, rebuild, re-score
- [ ] Run color validation ≥95%
- [ ] Open GUI, final check
- [ ] Commit with scores

---

### Task 14: Enforcer visual tuning

**Target:** Review `characters/enforcer/character_spec.md`. Only reference is `reference_mockup.jpeg` — rely heavily on spec for detail calls. Corp faction (magenta palette).

- [ ] View `characters/enforcer/reference_mockup.jpeg` and read spec
- [ ] View all 18 renders and score
- [ ] Adjust registry for any failing category, rebuild, re-score
- [ ] Run color validation ≥95%
- [ ] Open GUI, final check
- [ ] Commit with scores

---

### Task 15: Cryptolocker visual tuning

**Target:** Review `characters/cryptolocker/character_spec.md`. Only reference is `reference_mockup.jpeg`. Corp faction.

- [ ] View `characters/cryptolocker/reference_mockup.jpeg` and read spec
- [ ] View all 18 renders and score
- [ ] Adjust registry for any failing category, rebuild, re-score
- [ ] Run color validation ≥95%
- [ ] Open GUI, final check
- [ ] Commit with scores

---

### Task 16: Syndicate visual tuning

**Target:** Review `characters/syndicate/character_spec.md`. Only reference is `reference_mockup.jpeg`. Corp faction.

- [ ] View `characters/syndicate/reference_mockup.jpeg` and read spec
- [ ] View all 18 renders and score
- [ ] Adjust registry for any failing category, rebuild, re-score
- [ ] Run color validation ≥95%
- [ ] Open GUI, final check
- [ ] Commit with scores

---

### Task 17: Auditor visual tuning

**Target:** Review `characters/auditor/character_spec.md`. Minimal reference — only `front.jpeg`. Rely heavily on spec. Corp faction.

- [ ] View `characters/auditor/front.jpeg` and read spec
- [ ] View all 18 renders and score
- [ ] Adjust registry for any failing category, rebuild, re-score
- [ ] Run color validation ≥95%
- [ ] Open GUI, final check
- [ ] Commit with scores

---

## Completion Checklist

All 17 tasks complete when:

- [ ] `apply_scale_to_gp_object` uses `body_top=5.0` — characters render at correct height
- [ ] Neil renders with dark olive hoodie, dark indigo jeans, off-white sneakers
- [ ] `draw_look` raises `ValueError` for unknown piece names
- [ ] Eyes have visible sclera fill, dark iris, white catchlight dot
- [ ] Brows have 5-point arch; nose nostril weight is 10px
- [ ] Costume seam strokes are ≥14px for major seams, ≥10px for details
- [ ] Blazer lapels have gorge line diagonal cut
- [ ] Hair highlight reads as a crown crescent, not a scratch
- [ ] All 9 characters: silhouette avg ≥7.0, turnaround avg ≥7.0, emotion avg ≥7.0, technical avg ≥8.0
- [ ] All 9 characters: color validation ≥95%
- [ ] All 9 characters: `.blend` opened in GUI with no errors
