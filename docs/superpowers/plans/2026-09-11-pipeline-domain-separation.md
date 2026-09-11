# Pipeline Domain Separation Refactor — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Compute `arm_o`, `sh_neck`, and `sh_peak_z` exactly once in `compute_landmarks()` and pass them everywhere, eliminating 7 duplicate recomputations that caused the shoulder "wing" bug.

**Architecture:** Enrich `compute_landmarks()` return dict with derived shoulder geometry fields; thread those fields through all body-drawing and costume-drawing functions; move `compute_landmarks()` to `pipeline/body/geometry.py`; add abstract `CostumePiece` base in `pipeline/costume/base.py`. `gen_humanoid_template.py` stays the CLI entry point and delegates.

**Tech Stack:** Python 3.11, Blender 5.1, Grease Pencil v3, pytest + fake-bpy-module, `.venv\Scripts\python.exe`

**Spec:** `docs/next_session_prompt.md`

## Global Constraints

- Visual output MUST be pixel-identical before and after every task (full rebuild + render)
- CLI for `gen_humanoid_template.py`, `assemble_characters.py`, `render_batch.py` must remain unchanged
- `gen_humanoid_template.py` must remain the runnable entry point; new modules are delegates
- All tests in `tests/` must pass after every task
- Use `.venv\Scripts\python.exe -m pytest tests/ -v` (never system Python)
- Full rebuild command (copy-paste):
  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```
  After full success, also run `--all` to cover all 9 characters.

---

## File Map

| File | Action | Purpose |
|------|--------|---------|
| `pipeline/gen_humanoid_template.py` | Modify | Thread `lm["arm_o"]`, `lm["sh_neck"]`, `lm["sh_peak_z"]` through 4 draw functions; update imports |
| `pipeline/costume_pieces.py` | Modify | `draw_blazer` reads from lm instead of recomputing; `draw_dress_shirt` left unchanged (intentional `+0.04`) |
| `pipeline/body/__init__.py` | Create | Package marker |
| `pipeline/body/geometry.py` | Create | `BodyGeometry` TypedDict + `compute_landmarks()` moved here |
| `pipeline/costume/__init__.py` | Create | Package marker |
| `pipeline/costume/base.py` | Create | Abstract `CostumePiece` base class |
| `tests/test_body_geometry.py` | Create | Unit tests for derived geometry fields |

---

### Task 1: Enrich `compute_landmarks()` with derived shoulder geometry fields

**Files:**
- Modify: `pipeline/gen_humanoid_template.py:160-197` (return dict of `compute_landmarks`)
- Create: `tests/test_body_geometry.py`

**Interfaces:**
- Produces: `lm["arm_o"]` (float), `lm["sh_neck"]` (float), `lm["sh_peak_z"]` (float), `lm["sh_peak_z_side"]` (float) — available in return dict of `compute_landmarks()`

**Root bug context:** `_fill_torso` (line 354) computes `sh_neck = (TORSO_HW_S + 0.05) * 0.88` using the **module constant** `TORSO_HW_S = 0.50`, not the anatomy-specific value. When a character has a different `torso_hw_s`, the fill and outline disagree → shoulder wing artifact.

- [ ] **Step 1.1: Write the failing tests**

```python
# tests/test_body_geometry.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gen_humanoid_template import compute_landmarks


def test_arm_o_derived_from_anatomy():
    lm = compute_landmarks({"torso_hw_s": 0.50})
    assert abs(lm["arm_o"] - 0.55) < 1e-9, lm.get("arm_o")


def test_sh_neck_is_arm_o_times_088():
    lm = compute_landmarks({"torso_hw_s": 0.50})
    assert abs(lm["sh_neck"] - lm["arm_o"] * 0.88) < 1e-9


def test_sh_neck_varies_with_torso_hw_s():
    lm1 = compute_landmarks({"torso_hw_s": 0.45})
    lm2 = compute_landmarks({"torso_hw_s": 0.60})
    assert lm1["sh_neck"] < lm2["sh_neck"]


def test_sh_neck_not_using_module_constant():
    # Key regression test: arm_o must come from anatomy, not the 0.50 module constant
    lm_narrow = compute_landmarks({"torso_hw_s": 0.40})
    lm_wide   = compute_landmarks({"torso_hw_s": 0.60})
    assert abs(lm_narrow["sh_neck"] - (0.40 + 0.05) * 0.88) < 1e-9
    assert abs(lm_wide["sh_neck"]   - (0.60 + 0.05) * 0.88) < 1e-9


def test_sh_peak_z_is_neck_bot_minus_020():
    lm = compute_landmarks({})
    assert abs(lm["sh_peak_z"] - (lm["neck_bot"] - 0.20)) < 1e-9


def test_sh_peak_z_side_is_neck_bot_minus_018():
    lm = compute_landmarks({})
    assert abs(lm["sh_peak_z_side"] - (lm["neck_bot"] - 0.18)) < 1e-9


def test_arm_o_uses_default_when_anatomy_omits_torso_hw_s():
    lm = compute_landmarks({})
    # Default TORSO_HW_S = 0.50, so arm_o should be 0.55
    assert abs(lm["arm_o"] - 0.55) < 1e-9
```

- [ ] **Step 1.2: Run tests to confirm they FAIL**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_body_geometry.py -v
```
Expected: `KeyError: 'arm_o'` (or similar) for every test.

- [ ] **Step 1.3: Add derived fields to `compute_landmarks()` return dict**

In `pipeline/gen_humanoid_template.py`, inside `compute_landmarks()`, just before the `return {` statement (around line 160), add:

```python
    # Derived shoulder geometry — computed once here, used by all draw functions
    torso_hw_s_resolved = anatomy.get("torso_hw_s", TORSO_HW_S)
    arm_o_val  = torso_hw_s_resolved + 0.05
    sh_neck_val = arm_o_val * 0.88
```

Then inside the returned dict, add these four new keys (after the existing `"torso_hw_s"` entry):

```python
        "arm_o":          arm_o_val,
        "sh_neck":        sh_neck_val,
        "sh_peak_z":      neck_bot - 0.20,
        "sh_peak_z_side": neck_bot - 0.18,
```

Note: `torso_hw_s_resolved` is the same expression as `anatomy.get("torso_hw_s", TORSO_HW_S)` already used for the `"torso_hw_s"` key — compute it once and use it for both.

- [ ] **Step 1.4: Run tests to confirm they PASS**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_body_geometry.py -v
```
Expected: all 7 tests PASS.

- [ ] **Step 1.5: Run full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all existing tests still pass (no regressions).

- [ ] **Step 1.6: Commit**

```
git add pipeline/gen_humanoid_template.py tests/test_body_geometry.py
git commit -m "feat: add arm_o/sh_neck/sh_peak_z to compute_landmarks() return dict"
```

---

### Task 2: Thread geometry through `gen_humanoid_template.py` drawing functions

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — 4 functions: `_fill_torso`, `_outline_front`, `_fill_torso_quarter`, `_outline_quarter`

**Interfaces:**
- Consumes: `lm["arm_o"]`, `lm["sh_neck"]`, `lm["sh_peak_z"]` from Task 1

This is a pure substitution — no logic changes. After this task, the 4 functions never touch `TORSO_HW_S` or `lm.get("torso_hw_s", ...)` directly.

- [ ] **Step 2.1: Fix `_fill_torso` (line ~349)**

Current (lines 349–369) uses `(TORSO_HW_S + 0.05)` and `(TORSO_HW_S + 0.04)` and derives `sh_neck` from the module constant. Replace the body with:

```python
def _fill_torso(frame, lm, mat_idx):
    top       = lm["neck_bot"]
    armpit_z  = lm["armpit_left"][1]
    waist_z   = lm["waist_left"][1]
    hip_z     = lm["hip_left"][1]
    sh_neck   = lm["sh_neck"]
    arm_o     = lm["arm_o"]
    sh_peak_z = lm["sh_peak_z"]
    waist_hw  = JACKET_WAIST_HW - 0.02
    ctrl = [
        (-sh_neck,      0, top),
        (-arm_o,        0, sh_peak_z),
        (-(arm_o-0.01), 0, armpit_z),
        (-waist_hw,     0, waist_z + 0.08),
        (-HIP_HW,       0, hip_z),
        ( HIP_HW,       0, hip_z),
        ( waist_hw,     0, waist_z + 0.08),
        ( arm_o-0.01,   0, armpit_z),
        ( arm_o,        0, sh_peak_z),
        ( sh_neck,      0, top),
    ]
    pts = catmull_rom(ctrl + [ctrl[0]], subdivisions=20)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=3, cyclic=True, taper=0.0)
```

Verification: `TORSO_HW_S = 0.50` → `arm_o = 0.55`. Old: `TORSO_HW_S + 0.05 = 0.55` ✓ Old: `TORSO_HW_S + 0.04 = 0.54` = `arm_o - 0.01` ✓. The only numeric change is `sh_neck` now reads from anatomy instead of module constant — this is the intentional bug fix.

- [ ] **Step 2.2: Fix `_outline_front` (line ~579)**

Remove local `twhs`, `arm_w_a`, `arm_o`, `sh_neck`, `sh_peak_z` lines (lines ~589–593). Replace with:

```python
    arm_o     = lm["arm_o"]
    sh_neck   = lm["sh_neck"]
    sh_peak_z = lm["sh_peak_z"]
```

The `arm_o_b = arm_o` assignment further down (for the arm loop) stays but just reads the new local.

- [ ] **Step 2.3: Fix `_fill_torso_quarter` (line ~914)**

Remove local `twhs`, `arm_w_a`, `arm_o_q`, `sh_neck`, `sh_peak_z` lines (~920–923). Add:

```python
    arm_o     = lm["arm_o"]
    sh_neck   = lm["sh_neck"]
    sh_peak_z = lm["sh_peak_z"]
```

Replace `arm_o_q` with `arm_o` throughout.

- [ ] **Step 2.4: Fix `_outline_quarter` (line ~947)**

Same pattern: remove local `twhs`, `arm_w_a`, `arm_o`, `sh_neck`, `sh_peak_z` lines (~956–960). Add:

```python
    arm_o     = lm["arm_o"]
    sh_neck   = lm["sh_neck"]
    sh_peak_z = lm["sh_peak_z"]
```

- [ ] **Step 2.5: Run full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

- [ ] **Step 2.6: Full rebuild + render (Sasha)**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Visually verify `renders/sasha/` renders match pre-refactor baseline (no wing artifacts, no shape changes).

- [ ] **Step 2.7: Commit**

```
git add pipeline/gen_humanoid_template.py
git commit -m "refactor: remove local arm_o/sh_neck/sh_peak_z recomputations from 4 draw functions"
```

---

### Task 3: Thread geometry through `costume_pieces.py` `draw_blazer`

**Files:**
- Modify: `pipeline/costume_pieces.py:511-539` (`draw_blazer`)

**Interfaces:**
- Consumes: `lm["arm_o"]`, `lm["sh_neck"]`, `lm["sh_peak_z"]` from Task 1

**Scope note:** Only `draw_blazer` is in scope. Leave these untouched:
- `draw_dress_shirt` — intentionally uses `params.torso_hw_s + 0.04` (0.01 narrower than blazer). Different value, different piece.
- `_draw_jacket_body` — legacy old-style API that reads `lm["neck_bottom"]` (different key format). This function is only called by `draw_office_costume` / `draw_office_blazer` which are in turn not called by the current assembly path. Leave it alone to avoid breaking the old path.

- [ ] **Step 3.1: Update `draw_blazer`**

Current lines 517–519:
```python
    arm_o     = params.torso_hw_s + 0.05
    sh_neck   = arm_o * 0.88
    sh_peak_z = neck_z - 0.20
```

Replace with:
```python
    arm_o     = lm.get("arm_o",     params.torso_hw_s + 0.05)
    sh_neck   = lm.get("sh_neck",   arm_o * 0.88)
    sh_peak_z = lm.get("sh_peak_z", neck_z - 0.20)
```

Using `.get()` with the old formula as fallback keeps backward compatibility if `draw_blazer` is ever called with an un-enriched lm dict.

- [ ] **Step 3.2: Run full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

- [ ] **Step 3.3: Full rebuild + render (all characters)**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```

Compare `renders/` for all 9 characters against pre-refactor baseline.

- [ ] **Step 3.4: Commit**

```
git add pipeline/costume_pieces.py
git commit -m "refactor: draw_blazer reads arm_o/sh_neck/sh_peak_z from lm instead of recomputing"
```

---

### Task 4: Move `compute_landmarks()` to `pipeline/body/geometry.py`

**Files:**
- Create: `pipeline/body/__init__.py`
- Create: `pipeline/body/geometry.py`
- Modify: `pipeline/gen_humanoid_template.py` — replace function def with import + re-export

**Interfaces:**
- Produces: `pipeline.body.geometry.compute_landmarks(anatomy: dict) -> dict`
- `gen_humanoid_template.compute_landmarks` must continue to work (re-export) — `assemble_characters.py` line 243 imports it directly

- [ ] **Step 4.1: Create `pipeline/body/__init__.py`**

```python
# pipeline/body/__init__.py
```

(Empty — just the package marker.)

- [ ] **Step 4.2: Create `pipeline/body/geometry.py`**

Move the complete `compute_landmarks()` function here along with its constants (`TORSO_HW_S`, `ARM_W`, etc.) and the `BodyGeometry` TypedDict:

```python
# pipeline/body/geometry.py
from __future__ import annotations
from typing import TypedDict

TORSO_HW_S = 0.50
ARM_W      = 0.22
NECK_FRAC           = 0.066
TORSO_H_FRAC        = 0.310
TORSO_TO_WAIST_FRAC = 0.208
WAIST_TO_HIP_FRAC   = 0.102
HIP_TO_CROTCH_FRAC  = 0.064
THIGH_FRAC          = 0.192
SHIN_FRAC           = 0.192
ARMPIT_DROP_FRAC    = 0.093
SHOE_FRAC           = 0.093


class BodyGeometry(TypedDict):
    # Scalar landmarks
    top: float
    chin_z: float
    neck_bot: float
    torso_bot: float
    shoe_top: float
    floor: float
    head_cz: float
    eye_z: float
    brow_z: float
    nose_z: float
    mouth_z: float
    head_rx: float
    head_rz: float
    # Positional tuples (x, z)
    head_top: tuple
    chin: tuple
    neck_bottom: tuple
    shoulder_left: tuple
    shoulder_right: tuple
    armpit_left: tuple
    armpit_right: tuple
    waist_left: tuple
    waist_right: tuple
    hip_left: tuple
    hip_right: tuple
    crotch_left: tuple
    crotch_right: tuple
    knee_left: tuple
    knee_right: tuple
    ankle_left: tuple
    ankle_right: tuple
    elbow_left: tuple
    elbow_right: tuple
    wrist_left: tuple
    wrist_right: tuple
    # Anatomy scalar overrides
    torso_hw_s: float
    arm_w_anat: float
    # Derived shoulder geometry (computed once here)
    arm_o: float
    sh_neck: float
    sh_peak_z: float
    sh_peak_z_side: float


def compute_landmarks(anatomy: dict) -> BodyGeometry:
    # ... (exact same body as currently in gen_humanoid_template.py)
    ...
```

Copy the complete function body from `gen_humanoid_template.py:119-197` verbatim (including the derived-field block added in Task 1).

- [ ] **Step 4.3: Update `pipeline/gen_humanoid_template.py`**

Remove the `compute_landmarks` function definition. Add at the top (with the other imports):

```python
from pipeline.body.geometry import compute_landmarks  # noqa: F401 — re-exported
```

Also import constants that the rest of gen_humanoid_template.py still uses directly:

```python
from pipeline.body.geometry import TORSO_HW_S, ARM_W  # still needed by draw functions
```

(Only if gen_humanoid_template.py references these constants outside compute_landmarks — check grep after move.)

- [ ] **Step 4.4: Run full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

If test_body_geometry.py imports from `gen_humanoid_template`, it still works via the re-export. Optionally add an import from `pipeline.body.geometry` directly to test the new module path.

- [ ] **Step 4.5: Full rebuild (template only — quick smoke test)**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
```

Expected: Saved: `library/humanoid_template.blend` — no Python import errors.

- [ ] **Step 4.6: Commit**

```
git add pipeline/body/__init__.py pipeline/body/geometry.py pipeline/gen_humanoid_template.py
git commit -m "refactor: move compute_landmarks() to pipeline/body/geometry.py"
```

---

### Task 5 (Secondary): Abstract `CostumePiece` base class

**Files:**
- Create: `pipeline/costume/__init__.py`
- Create: `pipeline/costume/base.py`

**Interfaces:**
- Produces: `CostumePiece` abstract base with `draw(frame, geometry: dict) -> None`

This task is lower risk and lower urgency — Tasks 1–4 eliminate the bug. Task 5 is architecture for future costume development.

- [ ] **Step 5.1: Create `pipeline/costume/__init__.py`**

Empty package marker.

- [ ] **Step 5.2: Create `pipeline/costume/base.py`**

```python
# pipeline/costume/base.py
from __future__ import annotations
from abc import ABC, abstractmethod


class CostumePiece(ABC):
    """
    Abstract base for all costume pieces. Each concrete piece receives
    pre-computed body geometry and writes GP strokes to the given frame.
    No local geometry derivation is permitted in subclasses.
    """

    @abstractmethod
    def draw(self, frame, geometry: dict) -> None:
        """Draw this costume piece onto `frame` using `geometry` from compute_landmarks()."""
        ...
```

- [ ] **Step 5.3: Verify import works**

```powershell
.venv\Scripts\python.exe -c "from pipeline.costume.base import CostumePiece; print('OK')"
```

- [ ] **Step 5.4: Commit**

```
git add pipeline/costume/__init__.py pipeline/costume/base.py
git commit -m "feat: add abstract CostumePiece base class in pipeline/costume/base.py"
```

---

## Appendix: Known Issues Found During Analysis

### `stroke_variants.py` line 49 — hardcoded `body_top=6.8`

```python
bounds = compute_head_bounds(body_top=6.8, head_height=1.0)
```

The template is built at `head_count=5.0`, so `body_top = 5.0` (the `top` value from compute_landmarks). The value `6.8` does not match any expected head_count. `assemble_characters.py` line 305 also hardcodes `head_count=5.0` for camera placement.

`apply_scale_to_gp_object` uses this to scale strokes — if `body_top=6.8` is wrong, the scale formula `scale = target_body_h / current_body_h` will produce wrong scale factors for all characters. This should be investigated and, if confirmed as a bug, fixed as a separate task after this refactor is complete (it is pre-existing and unrelated to the sh_neck/arm_o issue).

### `_draw_jacket_body` legacy API

`_draw_jacket_body` uses `lm["neck_bottom"]` (with `bottom`) while the new API uses `lm["neck_bot"]`. This function is called only by the old `draw_office_costume()` / `draw_office_blazer()` path. Not in scope for this refactor but worth noting — these functions could be removed once the StrokeSpec API fully replaces them.

---

## Self-Review Checklist

- **Spec coverage**: ✓ All four migration steps from `docs/next_session_prompt.md` covered (Tasks 1–5). The secondary goal (unified BlazerCostume / shoulder junction fix at root) is explicitly deferred — mark as follow-up after Task 3 is verified.
- **Placeholder scan**: All steps have actual code. No TBDs.
- **Type consistency**: `compute_landmarks()` returns a `dict` throughout (not changed to a class until Task 4's TypedDict annotation, which is additive-only). All draw functions remain `(frame, lm, mat_idx, ...)` signatures — no signature changes in Tasks 1–3.
- **Visual regression risk**: Tasks 1 and 4–5 have zero visual effect (additive or move-only). Tasks 2–3 are pure substitutions with numerically identical values for `torso_hw_s=0.50` characters. Only characters with non-default `torso_hw_s` will see a change — and that change is the intended bug fix.
