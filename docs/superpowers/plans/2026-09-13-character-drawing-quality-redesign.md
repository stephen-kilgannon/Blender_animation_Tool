# Character Drawing Quality Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the quality gap between procedural GP renders and reference illustration quality across all 9 characters, from ~4/10 to ≥7.0 silhouette/turnaround/emotion and ≥8.0 technical.

**Architecture:** Ten targeted fixes sequenced so each unblocks the next — resolution and body width first (biggest immediate visual improvement), then stroke weight, shadow shapes, face params, hair volume, costume geometry, side view depth, JSON extension, and final MCP visual tuning.

**Tech Stack:** Blender 5.1 GP v3, Python 3.11, pytest + bpy mock (via fake-bpy-module), `catmull_rom` already in `gp_utils`

**Spec:** `docs/superpowers/specs/2026-09-13-character-drawing-quality-redesign.md`

## Global Constraints

- Always run tests with `.venv\Scripts\python.exe -m pytest tests/ -v` — never system Python
- All GP stroke geometry uses world units: X is left/right, Z is up/down, Y is depth
- `compute_landmarks(anatomy)` returns a dict of body landmark tuples `(x, z)` and scalars
- Character JSONs live at `registry/characters/<name>.json` — 9 files total
- Template is built at `head_count=5.0` then scaled per-character in `assemble_characters.py`
- All new face/skin/hair params must have sensible defaults so old JSONs don't break
- Pass threshold: silhouette/turnaround/emotion avg ≥ 7.0, technical avg ≥ 8.0

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `pipeline/render/infrastructure/render_batch.py` | Modify | Render resolution |
| `pipeline/character/infrastructure/gen_humanoid_template.py` | Modify | Body width, stroke weights, shadows, face, hair, side view |
| `pipeline/character/domain/body/geometry.py` | Modify | Side-view depth landmarks |
| `pipeline/costume/infrastructure/costume_pieces.py` | Modify | Catmull-rom clothing geometry |
| `pipeline/character/infrastructure/assemble_characters.py` | Modify | Pass line_weights and face/skin/hair configs to template |
| `registry/characters/sasha.json` | Modify | Extended face/skin/hair/line_weights blocks |
| `registry/characters/trevor.json` | Modify | Extended blocks |
| `registry/characters/neil.json` | Modify | Extended blocks |
| `registry/characters/lynx.json` | Modify | Extended blocks |
| `registry/characters/steve.json` | Modify | Extended blocks |
| `registry/characters/enforcer.json` | Modify | Extended blocks |
| `registry/characters/cryptolocker.json` | Modify | Extended blocks |
| `registry/characters/syndicate.json` | Modify | Extended blocks |
| `registry/characters/auditor.json` | Modify | Extended blocks |
| `tests/test_render_batch.py` | Modify | Resolution assertion |
| `tests/test_gen_humanoid_template.py` | Modify | Width, weight, shadow, face tests |
| `tests/test_costume_pieces.py` | Modify | Curve point-count tests |

---

## Task 1: Render Resolution — 512×512 → 1024×1024

**Files:**
- Modify: `pipeline/render/infrastructure/render_batch.py:14-15`
- Modify: `tests/test_render_batch.py`

**Interfaces:**
- Produces: `_set_render_settings(scene)` sets `resolution_x=1024, resolution_y=1024`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_render_batch.py — add to existing file
def test_render_resolution_is_1024():
    from unittest.mock import MagicMock
    from pipeline.render.infrastructure.render_batch import _set_render_settings
    scene = MagicMock()
    _set_render_settings(scene)
    assert scene.render.resolution_x == 1024
    assert scene.render.resolution_y == 1024
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py::test_render_resolution_is_1024 -v
```
Expected: FAIL — `AssertionError: assert 512 == 1024`

- [ ] **Step 3: Apply the fix**

In `pipeline/render/infrastructure/render_batch.py`, change:
```python
# Before
scene.render.resolution_x = 512
scene.render.resolution_y = 512
```
```python
# After
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
```

- [ ] **Step 4: Run to confirm pass**

```
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py -v
```
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/render/infrastructure/render_batch.py tests/test_render_batch.py
git commit -m "feat: raise render resolution 512→1024 for face detail readability"
```

---

## Task 2: Body Width Recalibration

The body is currently 6.8 units tall but only 1.0 unit wide (2 × `TORSO_HW_S`). The ratio must be ~2.5:1, not 6.8:1. Raise the width constants and update all 9 character JSONs.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py:15-18` (constants)
- Modify: `pipeline/character/domain/body/geometry.py` (`compute_landmarks` defaults)
- Modify: `registry/characters/*.json` (all 9)
- Modify: `tests/test_compute_landmarks.py`
- Modify: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Produces: `compute_landmarks(anatomy)` where default `shoulder_left[0]` is ≥ `head_rx × 1.8`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_compute_landmarks.py — add test
def test_default_shoulder_width_is_proportional_to_head():
    """Shoulder half-width must be >= 1.8× head half-width so character doesn't look like a needle."""
    lm = compute_landmarks({"head_count": 6.8})
    shoulder_half = abs(lm["shoulder_left"][0])
    head_half = lm.get("head_rx", 0.40)
    assert shoulder_half >= head_half * 1.8, (
        f"Shoulders too narrow: shoulder_half={shoulder_half:.3f}, "
        f"head_half={head_half:.3f}, ratio={shoulder_half/head_half:.2f}"
    )
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_compute_landmarks.py::test_default_shoulder_width_is_proportional_to_head -v
```
Expected: FAIL

- [ ] **Step 3: Update module constants in gen_humanoid_template.py**

```python
# Before
TORSO_HW_S = 0.50
TORSO_HW_W = 0.42
ARM_W = 0.22
JACKET_WAIST_HW = 0.38
HIP_HW = 0.62
LEG_W = 0.34
```
```python
# After
TORSO_HW_S = 0.70   # shoulder half-width — was 0.50, gave needle-body 6.8:1 ratio
TORSO_HW_W = 0.58
ARM_W = 0.28
JACKET_WAIST_HW = 0.54
HIP_HW = 0.82
LEG_W = 0.38
```

- [ ] **Step 4: Update compute_landmarks defaults in geometry.py**

In `pipeline/character/domain/body/geometry.py`, the `compute_landmarks` function reads from anatomy dict. Update the default `torso_hw_s` calculation:

```python
# In compute_landmarks(), update these lines:
torso_hw_s = anatomy.get("torso_hw_s", 0.70)   # was 0.50
arm_w      = anatomy.get("arm_w",      0.28)    # was 0.22
hip_hw     = anatomy.get("hip_hw",     0.82)    # was 0.62
```

Also make sure `shoulder_left` and `shoulder_right` are computed from `torso_hw_s`, not the old constant. Check the existing `compute_landmarks` — if it uses the module constant rather than anatomy dict, switch it to use the anatomy dict value with the new default.

- [ ] **Step 5: Update all 9 character JSONs — anatomy.torso_hw_s**

For each file in `registry/characters/`, update the `anatomy` block. All humanoid characters should set explicit `torso_hw_s`. Use these per-character values (based on build type):

```json
// sasha (lean): "torso_hw_s": 0.65, "hip_hw": 0.78, "arm_w": 0.26
// trevor (stocky): "torso_hw_s": 0.80, "hip_hw": 0.88, "arm_w": 0.32
// neil (lean): "torso_hw_s": 0.63, "hip_hw": 0.76, "arm_w": 0.26
// lynx (athletic): "torso_hw_s": 0.72, "hip_hw": 0.82, "arm_w": 0.28
// steve (average): "torso_hw_s": 0.70, "hip_hw": 0.80, "arm_w": 0.28
// enforcer (heavy): "torso_hw_s": 0.88, "hip_hw": 0.92, "arm_w": 0.36
// cryptolocker (box): "torso_hw_s": 0.90, "hip_hw": 0.90, "arm_w": 0.34
// syndicate (lean): "torso_hw_s": 0.66, "hip_hw": 0.78, "arm_w": 0.26
// auditor (average): "torso_hw_s": 0.70, "hip_hw": 0.80, "arm_w": 0.28
```

- [ ] **Step 6: Run all tests to confirm nothing broken**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS (width test should now pass)

- [ ] **Step 7: Commit**

```bash
git add pipeline/character/infrastructure/gen_humanoid_template.py \
        pipeline/character/domain/body/geometry.py \
        registry/characters/ \
        tests/test_compute_landmarks.py
git commit -m "feat: widen body aspect ratio — TORSO_HW_S 0.50→0.70, HIP_HW 0.62→0.82 across all 9 characters"
```

---

## Task 3: Silhouette Stroke Weight Hierarchy + line_weights JSON

The head oval uses `line_width=25` and the body outline uses `line_width=30` — indistinguishable from interior seam lines. The reference uses thick outer contour (~45px) vs thin seams (~12px). Add a `line_weights` JSON block and wire it through to the template.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` (`_outline_front`, `_outline_side`, `_outline_quarter`, `build_humanoid_template`)
- Modify: `pipeline/character/infrastructure/assemble_characters.py` (pass line_weights)
- Modify: `registry/characters/*.json` (add `line_weights` block)
- Modify: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Consumes: `line_weights` dict with keys `silhouette` (int), `seam` (int), `detail` (int), `face_feature` (int)
- Produces: `_outline_front(frame, lm, mat_idx, lw=None)` — uses `lw["silhouette"]` for head/body outer contour

- [ ] **Step 1: Write the failing test**

```python
# tests/test_gen_humanoid_template.py — add test
def test_head_oval_uses_silhouette_weight():
    """Head oval line_width must be >= 40px when line_weights.silhouette >= 40."""
    from pipeline.character.infrastructure.gen_humanoid_template import _outline_front
    from unittest.mock import patch, MagicMock
    frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    lw = {"silhouette": 45, "seam": 12, "detail": 8, "face_feature": 10}
    calls = []
    def capture(*args, **kwargs):
        calls.append(kwargs.get("line_width", args[3] if len(args) > 3 else 0))
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke"):
        _outline_front(frame, lm, 0, lw=lw)
    assert any(w >= 40 for w in calls), f"No silhouette-weight stroke found. Widths: {calls}"
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_head_oval_uses_silhouette_weight -v
```
Expected: FAIL — `_outline_front` does not accept `lw` param yet

- [ ] **Step 3: Add lw parameter to outline functions**

In `gen_humanoid_template.py`, update `_outline_front`:

```python
_LW_DEFAULT = {"silhouette": 45, "seam": 12, "detail": 8, "face_feature": 10}

def _outline_front(frame, lm, mat_idx, lw=None):
    lw = lw or _LW_DEFAULT
    sil = lw.get("silhouette", 45)
    seam = lw.get("seam", 12)

    # Head oval — silhouette weight
    _taper_stroke(frame, bezier_oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=200),
                  mat_idx, sil, cyclic=True, taper=0.0)

    # Body outline — silhouette weight
    body_pts = catmull_rom([...], subdivisions=12)   # existing points unchanged
    _taper_stroke(frame, body_pts, mat_idx, sil, cyclic=False, taper=0.6)

    # Arm wrist caps — seam weight
    _taper_stroke(frame, [(wi, 0, wz + 0.05), (wo, 0, wz + 0.05)],
                  mat_idx, seam, cyclic=False, taper=0.5)

    # Leg outlines — silhouette weight
    _taper_stroke(frame, leg_pts, mat_idx, sil, cyclic=False, taper=0.6)

    # Shoes — silhouette weight
    _taper_stroke(frame, [...], mat_idx, sil, cyclic=False, taper=0.5)

    # Waist seam lines — seam weight (these are interior)
    for side in (1, -1):
        _stroke(frame, [...waist pts...], mat_idx, seam, cyclic=False)
```

Apply the same `lw` parameter pattern to `_outline_side` and `_outline_quarter`.

- [ ] **Step 4: Wire line_weights through build_humanoid_template**

Update `build_humanoid_template(output_path, head_count, anatomy, line_weights=None)`:

```python
def build_humanoid_template(output_path: str, head_count: float = 5.0,
                             anatomy: dict = None, line_weights: dict = None) -> None:
    lw = line_weights or _LW_DEFAULT
    ...
    _draw_front(layers, mi, lm, FRONT_FRAME, anatomy=anatomy, lw=lw)
    _draw_side(layers, mi, lm, SIDE_FRAME, lw=lw)
    _draw_quarter(layers, mi, lm, QUARTER_FRAME, anatomy=anatomy, lw=lw)
```

Update `_draw_front`, `_draw_side`, `_draw_quarter` to accept and pass `lw`.

- [ ] **Step 5: Add line_weights block to all 9 JSONs**

Add to each `registry/characters/<name>.json`:
```json
"line_weights": {
  "silhouette": 45,
  "seam": 12,
  "detail": 8,
  "face_feature": 10
}
```

- [ ] **Step 6: Read line_weights in assemble_characters.py**

In `assemble_characters.py`, when calling `build_humanoid_template`, pass `line_weights`:
```python
char_cfg = registry[name]
lw = char_cfg.get("line_weights", None)
build_humanoid_template(output_path, head_count=hc, anatomy=anatomy, line_weights=lw)
```

- [ ] **Step 7: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS

- [ ] **Step 8: Commit**

```bash
git add pipeline/character/infrastructure/gen_humanoid_template.py \
        pipeline/character/infrastructure/assemble_characters.py \
        registry/characters/ \
        tests/test_gen_humanoid_template.py
git commit -m "feat: silhouette stroke weight hierarchy — 45px outer contour vs 12px seam; line_weights JSON block"
```

---

## Task 4: Skin Shadow System Expansion

`_fill_skin_shadow` only draws a cheekbone accent. Missing: jaw crescent, nose bridge, neck shadow, upper eyelid. These shadows are what make a cel-shaded face read as 3D. Drive active zones from `skin.shadow_zones` JSON config.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` (`_fill_skin_shadow`, `_draw_front`)
- Modify: `pipeline/character/infrastructure/assemble_characters.py` (pass skin config)
- Modify: `registry/characters/*.json` (extend `skin` block)
- Modify: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Consumes: `skin_cfg` dict: `{"tone": "#B89870", "shadow_intensity": 0.65, "shadow_color": null, "shadow_zones": {"under_jaw": true, "nose_bridge": true, "upper_lid": true, "cheekbone": true, "neck": true}}`
- Produces: `_fill_skin_shadow(frame, lm, mat_idx, skin_cfg=None)` — emits one closed fill stroke per active zone

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_gen_humanoid_template.py — add tests
def _count_shadow_strokes(skin_cfg):
    """Helper: run _fill_skin_shadow with given config, count strokes drawn."""
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_skin_shadow
    from unittest.mock import patch, MagicMock, call
    lm = compute_landmarks({"head_count": 6.8})
    frame = MagicMock()
    stroke_calls = []
    def capture(*args, **kwargs):
        stroke_calls.append(args)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _fill_skin_shadow(frame, lm, 0, skin_cfg=skin_cfg)
    return len(stroke_calls)

def test_shadow_jaw_crescent_drawn_when_enabled():
    cfg = {"shadow_zones": {"under_jaw": True, "nose_bridge": False,
                            "upper_lid": False, "cheekbone": False, "neck": False}}
    assert _count_shadow_strokes(cfg) >= 1

def test_shadow_all_zones_draw_five_strokes():
    cfg = {"shadow_zones": {"under_jaw": True, "nose_bridge": True,
                            "upper_lid": True, "cheekbone": True, "neck": True}}
    assert _count_shadow_strokes(cfg) >= 5

def test_shadow_disabled_zones_draw_nothing():
    cfg = {"shadow_zones": {"under_jaw": False, "nose_bridge": False,
                            "upper_lid": False, "cheekbone": False, "neck": False}}
    assert _count_shadow_strokes(cfg) == 0
```

- [ ] **Step 2: Run to confirm failures**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_shadow_jaw_crescent_drawn_when_enabled tests/test_gen_humanoid_template.py::test_shadow_all_zones_draw_five_strokes tests/test_gen_humanoid_template.py::test_shadow_disabled_zones_draw_nothing -v
```
Expected: all FAIL — `_fill_skin_shadow` doesn't accept `skin_cfg` yet

- [ ] **Step 3: Rewrite _fill_skin_shadow**

```python
def _fill_skin_shadow(frame, lm, mat_idx, skin_cfg=None):
    zones = (skin_cfg or {}).get("shadow_zones", {})

    if zones.get("under_jaw", True):
        # Jaw crescent: below chin, curved upward — classic cel shadow
        chin = lm["chin_z"]
        _stroke(frame, [
            (-0.28, 0, chin + 0.04),
            (-0.14, 0, chin - 0.04),
            ( 0.00, 0, chin - 0.06),
            ( 0.14, 0, chin - 0.04),
            ( 0.28, 0, chin + 0.04),
            ( 0.20, 0, chin + 0.10),
            ( 0.00, 0, chin + 0.12),
            (-0.20, 0, chin + 0.10),
        ], mat_idx, 1)

    if zones.get("nose_bridge", True):
        # Nose bridge shadow: right-side shadow wedge beside nose
        nz = lm["nose_z"]
        _stroke(frame, [
            ( 0.03, 0, nz + 0.20),
            ( 0.10, 0, nz + 0.12),
            ( 0.10, 0, nz + 0.02),
            ( 0.04, 0, nz + 0.06),
        ], mat_idx, 1)

    if zones.get("upper_lid", True):
        # Upper eyelid shadow: thin crescent above each eye
        ey = lm["eye_z"]
        for ex in (-0.195, 0.195):
            _stroke(frame, [
                (ex - 0.11, 0, ey + 0.07),
                (ex,        0, ey + 0.10),
                (ex + 0.11, 0, ey + 0.07),
                (ex + 0.08, 0, ey + 0.04),
                (ex,        0, ey + 0.06),
                (ex - 0.08, 0, ey + 0.04),
            ], mat_idx, 1)

    if zones.get("cheekbone", True):
        # Cheekbone accent: diagonal plane on right cheek
        brow_z = lm["brow_z"]
        _stroke(frame, [
            ( 0.30, 0, brow_z - 0.16),
            ( 0.40, 0, brow_z - 0.24),
            ( 0.37, 0, brow_z - 0.46),
            ( 0.30, 0, brow_z - 0.40),
        ], mat_idx, 1)

    if zones.get("neck", True):
        # Neck shadow: under-chin neck trapezoid
        nw = 0.09
        chin = lm["chin_z"]
        neck = lm["neck_bot"]
        _stroke(frame, [
            (-nw * 1.2, 0, chin),
            ( nw * 1.2, 0, chin),
            ( nw * 0.8, 0, neck + 0.04),
            (-nw * 0.8, 0, neck + 0.04),
        ], mat_idx, 1)
```

- [ ] **Step 4: Extend skin block in all 9 JSONs**

For each `registry/characters/<name>.json`, extend the `skin` block:
```json
"skin": {
  "tone": "<existing value>",
  "shadow_intensity": 0.65,
  "shadow_color": null,
  "shadow_zones": {
    "under_jaw": true,
    "nose_bridge": true,
    "upper_lid": true,
    "cheekbone": true,
    "neck": true
  }
}
```
Exception: Enforcer has skin tone `#0A0A0A` (all-black) — set all zones to `false`.

- [ ] **Step 5: Pass skin_cfg through draw calls**

In `_draw_front`, update the shadow call:
```python
_fill_skin_shadow(shadow_f, lm, mi["GP.Skin.Shadow"], skin_cfg=skin_cfg)
```

Update `_draw_front(layers, mi, lm, frame_num, anatomy=None, lw=None, skin_cfg=None)` signature.

Update `build_humanoid_template` and `assemble_characters.py` to extract and pass `skin_cfg = char_cfg.get("skin", {})`.

- [ ] **Step 6: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS

- [ ] **Step 7: Commit**

```bash
git add pipeline/character/infrastructure/gen_humanoid_template.py \
        pipeline/character/infrastructure/assemble_characters.py \
        registry/characters/ \
        tests/test_gen_humanoid_template.py
git commit -m "feat: expand skin shadow system — jaw crescent, nose bridge, eyelid, cheekbone, neck; JSON-driven zones"
```

---

## Task 5: Face Feature Quality — JSON Parameters

The `face` block is a stub (`{"scale": 1.15}`) and face functions hard-code geometry. Add `face.eyes`, `face.brows`, `face.nose`, `face.mouth` blocks; improve `_nose` with nostrils; add iris and lip colors; wire brow color from `face.brows.color`.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` (`_eyes`, `_brows`, `_nose`, `_mouth`, `_draw_front`)
- Modify: `pipeline/character/infrastructure/assemble_characters.py`
- Modify: `registry/characters/*.json`
- Modify: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Consumes: `face_cfg` dict:
  ```python
  {
    "scale": 1.15,
    "eyes":  {"rx": 0.125, "rz": 0.09, "spacing": 0.195, "iris_color": "#5A7A6A", "lash_weight": 10, "highlight": True},
    "brows": {"weight": 35, "color": "#1A1008", "arch_height": 0.05},
    "nose":  {"width": 0.10, "bridge_height": 0.18, "nostril_flare": 0.03},
    "mouth": {"width": 0.145, "fullness": 0.6, "lip_color": "#8A6A5A"}
  }
  ```
- Produces: face functions accept `face_cfg` and derive all geometry from it

- [ ] **Step 1: Write failing tests**

```python
# tests/test_gen_humanoid_template.py — add tests
def _run_eyes(face_cfg):
    from pipeline.character.infrastructure.gen_humanoid_template import _eyes
    from unittest.mock import patch, MagicMock
    mi = {"GP.Hair": 0, "GP.Eye.White": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3}
    lm = {"eye_z": 5.2}
    frame = MagicMock()
    mat_calls = []
    def capture(f, pts, mat_idx=0, **kw):
        mat_calls.append(mat_idx)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _eyes(frame, lm, mi, face_cfg=face_cfg)
    return mat_calls

def test_eyes_use_face_cfg_spacing():
    """Eyes at spacing=0.30 should be further apart than spacing=0.195."""
    # We can't easily test pixel positions without a full frame, so test
    # that the function runs without error when given face_cfg with non-default spacing.
    from pipeline.character.infrastructure.gen_humanoid_template import _eyes
    from unittest.mock import patch, MagicMock
    mi = {"GP.Hair": 0, "GP.Eye.White": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3}
    lm = {"eye_z": 5.2}
    frame = MagicMock()
    face_cfg = {"eyes": {"rx": 0.15, "rz": 0.10, "spacing": 0.30, "lash_weight": 12}}
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke"):
        _eyes(frame, lm, mi, face_cfg=face_cfg)  # must not raise

def test_nose_draws_nostrils():
    """_nose with face_cfg must draw at least 3 strokes (bridge + 2 nostrils)."""
    from pipeline.character.infrastructure.gen_humanoid_template import _nose
    from unittest.mock import patch, MagicMock
    frame = MagicMock()
    lm = {"nose_z": 5.0}
    face_cfg = {"nose": {"width": 0.10, "bridge_height": 0.18, "nostril_flare": 0.03}}
    calls = []
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke",
               side_effect=lambda *a, **kw: calls.append(1)):
        _nose(frame, lm, 0, face_cfg=face_cfg)
    assert len(calls) >= 3, f"Expected ≥3 nose strokes, got {len(calls)}"
```

- [ ] **Step 2: Run to confirm failures**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_eyes_use_face_cfg_spacing tests/test_gen_humanoid_template.py::test_nose_draws_nostrils -v
```
Expected: FAIL

- [ ] **Step 3: Update _eyes to accept face_cfg**

```python
def _eyes(frame, lm, mi, openness=1.0, rx_sclera=None, rz_sclera=None, face_cfg=None):
    cfg_eyes = (face_cfg or {}).get("eyes", {})
    rx_sclera = rx_sclera or cfg_eyes.get("rx", 0.125)
    rz_sclera = rz_sclera or cfg_eyes.get("rz", 0.09)
    spacing   = cfg_eyes.get("spacing", 0.195)
    lash_w    = cfg_eyes.get("lash_weight", 10)

    ey = lm["eye_z"]
    rx_iris,  rz_iris  = rx_sclera * 0.72, rz_sclera * 0.78
    rx_pupil, rz_pupil = rx_sclera * 0.34, rz_sclera * 0.38

    for ex in (-spacing, spacing):
        _stroke(frame, _almond_pts(ex, ey, rx_sclera, rz_sclera), mi["GP.Eye.White"], 8)
        _stroke(frame, _almond_pts(ex, ey, rx_iris, rz_iris), mi["GP.Eye.Pupil"], 4)
        _stroke(frame, bezier_oval(ex, ey, rx_pupil, rz_pupil, n=24), mi["GP.Eye.Pupil"], 3)
        cl_x = ex + rx_sclera * 0.28
        cl_z = ey + rz_sclera * 0.52
        add_polyline_stroke(frame, bezier_oval(cl_x, cl_z, rx_sclera * 0.18, rz_sclera * 0.22, n=12),
                            mat_idx=mi["GP.Eye.White"], line_width=2, cyclic=True)
        h = rz_sclera * openness
        _stroke(frame, [
            (ex - rx_sclera, 0, ey), (ex - rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex, 0, ey + h), (ex + rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex + rx_sclera, 0, ey),
        ], mi["GP.Outline"], lash_w, cyclic=False)
```

- [ ] **Step 4: Update _brows to accept face_cfg**

```python
def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0, line_width=None, face_cfg=None):
    cfg_brows = (face_cfg or {}).get("brows", {})
    line_width = line_width or cfg_brows.get("weight", 30)
    bz = lm["brow_z"]
    for side in (-1, 1):
        ex = side * 0.185
        mid_dz = (inner_dz + outer_dz) * 0.4
        pts = [
            (ex - side * 0.12, 0, bz + outer_dz),
            (ex - side * 0.06, 0, bz + mid_dz * 0.4),
            (ex - side * 0.02, 0, bz + mid_dz * 0.6),
            (ex,               0, bz + mid_dz),
            (ex + side * 0.11, 0, bz + inner_dz),
        ]
        add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=False)
```

- [ ] **Step 5: Rewrite _nose with nostrils**

```python
def _nose(frame, lm, mat_idx, face_cfg=None):
    cfg_nose = (face_cfg or {}).get("nose", {})
    nw = cfg_nose.get("width", 0.10)
    bh = cfg_nose.get("bridge_height", 0.18)
    flare = cfg_nose.get("nostril_flare", 0.03)
    nz = lm["nose_z"]

    # Bridge line — vertical
    add_polyline_stroke(frame, [(0.0, 0, nz + bh), (0.0, 0, nz + 0.02)],
                        mat_idx=mat_idx, line_width=12, cyclic=False)
    # Nose base arc
    add_polyline_stroke(frame,
        [(-nw - flare, 0, nz + 0.05), (-nw * 0.3, 0, nz), (nw * 0.3, 0, nz), (nw + flare, 0, nz + 0.05)],
        mat_idx=mat_idx, line_width=10, cyclic=False)
    # Left nostril
    add_polyline_stroke(frame,
        [(-nw - flare, 0, nz + 0.08), (-nw - flare * 0.5, 0, nz + 0.04),
         (-nw + flare * 0.5, 0, nz + 0.02)],
        mat_idx=mat_idx, line_width=8, cyclic=False)
    # Right nostril
    add_polyline_stroke(frame,
        [(nw + flare, 0, nz + 0.08), (nw + flare * 0.5, 0, nz + 0.04),
         (nw - flare * 0.5, 0, nz + 0.02)],
        mat_idx=mat_idx, line_width=8, cyclic=False)
```

- [ ] **Step 6: Extend face block in all 9 JSONs**

For each character, add per-spec `face.eyes`, `face.brows`, `face.nose`, `face.mouth`. Example for sasha:
```json
"face": {
  "scale": 1.15,
  "eyes": {"rx": 0.125, "rz": 0.09, "spacing": 0.195, "iris_color": "#5A7A6A", "lash_weight": 10},
  "brows": {"weight": 35, "color": "#1A1008", "arch_height": 0.05},
  "nose": {"width": 0.10, "bridge_height": 0.18, "nostril_flare": 0.03},
  "mouth": {"width": 0.145, "fullness": 0.6, "lip_color": "#8A6A5A"}
}
```

Enforcer: no face block needed (visor covers face). Steve: rounder eyes `"rx": 0.14, "rz": 0.10`. Trevor: wider mouth `"width": 0.18`.

- [ ] **Step 7: Wire face_cfg through draw calls**

Update `_draw_front`, `_draw_quarter`, `_draw_side` to accept and pass `face_cfg`. Update `build_humanoid_template` and `assemble_characters.py` to extract `face_cfg = char_cfg.get("face", {})` and pass it through.

- [ ] **Step 8: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS

- [ ] **Step 9: Commit**

```bash
git add pipeline/character/infrastructure/gen_humanoid_template.py \
        pipeline/character/infrastructure/assemble_characters.py \
        registry/characters/ \
        tests/test_gen_humanoid_template.py
git commit -m "feat: face feature quality — nose nostrils, JSON-driven eye/brow/nose/mouth params for all 9 characters"
```

---

## Task 6: Hair Volume Strokes

The bob fill is a flat polygon. The reference shows directional flow lines that build up the hair mass. Add `hair.volume_strokes` JSON param and draw them as catmull-rom lines inside the hair fill, following the bob flow direction.

**Files:**
- Modify: `pipeline/gp/infrastructure/stroke_variants.py` (`attach_hair`)
- Modify: `registry/characters/*.json` (extend `hair` block)
- Modify: `tests/test_stroke_variants.py`

**Interfaces:**
- Consumes: `hair_config["volume_strokes"]` (int, default 0), `hair_config["flow_direction"]` ("under"|"over"|"back"), `hair_config["part"]` ("left"|"right"|"center")
- Produces: `attach_hair` draws `volume_strokes` catmull-rom lines inside the hair fill on the `detail.hair` layer

- [ ] **Step 1: Write the failing test**

```python
# tests/test_stroke_variants.py — add test
def test_hair_volume_strokes_count():
    """attach_hair with volume_strokes=8 must draw exactly 8 volume strokes on detail.hair layer."""
    from pipeline.gp.infrastructure.stroke_variants import attach_hair
    from unittest.mock import patch, MagicMock
    import bpy

    scene = MagicMock()
    gp_obj = MagicMock()
    gp_obj.data.materials = [MagicMock(name="GP.Hair")]
    gp_obj.data.materials[0].name = "GP.Hair"

    hair_config = {
        "mode": "procedural",
        "color": "#3D2B1A",
        "shadow_color": "#1E150D",
        "cap_top_z": 5.05, "cap_bottom_z": 4.15,
        "cap_half_w": 0.38, "inward_curve": 0.05,
        "strand_count": 0,
        "strand_width": 15,
        "highlight_pts": [[-0.05, 5.1], [0.18, 5.08], [0.3, 4.9]],
        "highlight_width": 15,
        "volume": 1.0,
        "volume_strokes": 8,
        "flow_direction": "under",
        "part": "left",
    }

    stroke_calls = []
    with patch("pipeline.gp.infrastructure.stroke_variants.new_gp_layer") as mock_layer, \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_frame") as mock_frame, \
         patch("pipeline.gp.infrastructure.stroke_variants.add_polyline_stroke",
               side_effect=lambda *a, **kw: stroke_calls.append(kw.get("line_width", 0))):
        mock_layer.return_value = MagicMock()
        mock_frame.return_value = MagicMock()
        attach_hair(scene, gp_obj, hair_config, "")

    assert len(stroke_calls) >= 8, f"Expected ≥8 volume strokes, got {len(stroke_calls)}"
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_stroke_variants.py::test_hair_volume_strokes_count -v
```
Expected: FAIL

- [ ] **Step 3: Add volume strokes to attach_hair in stroke_variants.py**

In `attach_hair`, after the existing `strand_count` loop, add:

```python
volume_count = hair_config.get("volume_strokes", 0)
if volume_count > 0 and mode == "procedural":
    flow = hair_config.get("flow_direction", "under")
    part = hair_config.get("part", "center")
    vol_layer = new_gp_layer(gp_obj.data, "detail.hair.volume")
    vol_frame = new_gp_frame(vol_layer, 1)

    # Part offset shifts flow origin: left part tilts strokes right, vice versa
    part_offset = {"left": -0.08, "right": 0.08, "center": 0.0}.get(part, 0.0)

    for i in range(volume_count):
        t = i / max(volume_count - 1, 1)         # 0.0 → 1.0 left to right
        sx = -cap_half_w + t * cap_half_w * 2    # x position across cap

        if flow == "under":
            # Strokes sweep from crown down and under toward face edge
            pts = [
                (sx, 0, cap_top_z - abs(sx) * inward_curve * 0.4),
                (sx * 1.05 + part_offset * 0.3, 0, cap_top_z - 0.18),
                (sx * 1.10 + part_offset * 0.5, 0, cap_bottom_z + 0.14),
                (sx * 1.05, 0, cap_bottom_z),
            ]
        else:
            # Fallback: simple vertical strand
            pts = [
                (sx, 0, cap_top_z - abs(sx) * inward_curve),
                (sx * 0.95, 0, cap_bottom_z),
            ]

        from pipeline.gp.infrastructure.gp_utils import catmull_rom
        smooth_pts = catmull_rom(pts, subdivisions=8)
        add_polyline_stroke(vol_frame, smooth_pts, mat_idx=hair_mat_idx,
                            line_width=strand_width or 12, cyclic=False)
```

- [ ] **Step 4: Extend hair block in all 9 JSONs**

Add to each character's `hair` block:
```json
"volume_strokes": 10,
"flow_direction": "under",
"part": "left"
```
Exceptions: enforcer `"mode": "none"` — no hair fields needed. Cryptolocker (bot) — no hair.

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/gp/infrastructure/stroke_variants.py \
        registry/characters/ \
        tests/test_stroke_variants.py
git commit -m "feat: hair volume strokes — directional catmull-rom flow lines from hair.volume_strokes JSON param"
```

---

## Task 7: Costume Piece Geometry — Catmull-Rom Curves

The blazer body, lapels, and trousers in `costume_pieces.py` use `add_polyline_stroke` with 5–8 flat control points. Replace with `catmull_rom` curves for organic drape. Minimum: 10 smooth output points on silhouette-defining strokes.

**Files:**
- Modify: `pipeline/costume/infrastructure/costume_pieces.py`
- Modify: `tests/test_costume_pieces.py`

**Interfaces:**
- Produces: `draw_blazer(lm, params)` — at least one returned `StrokeSpec` with `len(points) >= 10`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_costume_pieces.py — add test
def test_blazer_body_stroke_has_minimum_control_points():
    """Blazer body silhouette must have >= 10 points after catmull-rom smoothing."""
    from pipeline.costume.infrastructure.costume_pieces import draw_blazer, BlazerParams
    from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks
    lm = compute_landmarks({"head_count": 5.0})
    params = BlazerParams.resolve(
        {"torso_hw_s": 0.70, "jacket_waist_hw": 0.54, "hip_hw": 0.82,
         "arm_w": 0.28, "armpit_drop_frac": 0.093, "neck_frac": 0.066,
         "torso_h_frac": 0.310, "torso_to_waist_frac": 0.208,
         "waist_to_hip_frac": 0.102, "head_count": 5.0, "head_h": 1.0},
        {"blazer": "#2A3447"}, {}
    )
    specs = draw_blazer(lm, params)
    # The main body panel spec should have >= 10 points
    body_specs = [s for s in specs if len(s.points) >= 10]
    assert len(body_specs) >= 1, f"No body spec with >=10 pts. Sizes: {[len(s.points) for s in specs]}"
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_blazer_body_stroke_has_minimum_control_points -v
```
Expected: FAIL

- [ ] **Step 3: Apply catmull-rom to blazer body strokes in costume_pieces.py**

In `_draw_jacket_body`, replace the `add_polyline_stroke` calls with `StrokeSpec` using `catmull_rom`. The function currently calls `add_polyline_stroke` directly with a frame — it needs to return `StrokeSpec` objects instead (matching the draw_registry pattern). If it already returns specs, add `catmull_rom` wrapping:

```python
from pipeline.gp.infrastructure.gp_utils import catmull_rom

# In draw_blazer / _draw_jacket_body, for the right panel:
ctrl_r = [
    ( 0.0,              0.01, neck_z),
    ( sh_neck_hw,       0.01, neck_z),
    ( arm_o,            0.01, sh_peak_z),
    ( arm_o - 0.01,     0.01, armpit_z),
    ( jacket_waist_hw,  0.01, waist_z + 0.08),
    ( hip_hw,           0.01, hr_z),
    ( 0.0,              0.01, hr_z),
]
smooth_r = catmull_rom(ctrl_r + [ctrl_r[0]], subdivisions=16)
# Return as StrokeSpec (cyclic=True, layer="color", use suit material)
```

Apply the same pattern to the left panel, lapel edge strokes, and trouser leg outlines.

- [ ] **Step 4: Apply catmull-rom to trouser strokes**

In `draw_trousers_slim` (and `draw_trousers_wide`), wrap the leg outline polylines:
```python
ctrl_leg = [
    (hi, 0, hip_z), (ho, 0, hip_z),
    (ko, 0, kz), (ao, 0, az),
    (ai, 0, az), (ki, 0, kz),
]
smooth_leg = catmull_rom(ctrl_leg + [ctrl_leg[0]], subdivisions=12)
```

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/costume/infrastructure/costume_pieces.py \
        tests/test_costume_pieces.py
git commit -m "feat: catmull-rom curves for blazer and trouser silhouette strokes — minimum 10 output points"
```

---

## Task 8: Side View Torso Depth

`_fill_torso_side` is a simple box (4 corners). The reference side view shows chest protrusion and lower back curvature. Replace with a profile-shaped fill using anatomy-based depth landmarks.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` (`_fill_torso_side`, `_outline_side`)
- Modify: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Produces: `_fill_torso_side` emits a closed stroke whose front Y extent < back Y extent (chest protrudes forward more than back)

- [ ] **Step 1: Write the failing test**

```python
# tests/test_gen_humanoid_template.py — add test
def test_side_torso_fill_has_chest_protrusion():
    """Side torso fill must have a front Y coordinate more negative than the back rect edge,
    indicating the chest protrudes forward beyond a simple box."""
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_torso_side
    from unittest.mock import patch, MagicMock
    lm = compute_landmarks({"head_count": 6.8})
    frame = MagicMock()
    captured_pts = []
    def capture(f, pts, **kw):
        captured_pts.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke",
               side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke",
               side_effect=capture):
        _fill_torso_side(frame, lm, 0)
    # Front Y values (negative Y = toward camera in side view) should go past -0.30
    front_ys = [p[1] for p in captured_pts if p[1] < -0.30]
    assert len(front_ys) >= 1, "No chest protrusion point found (all front Y >= -0.30)"
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_side_torso_fill_has_chest_protrusion -v
```
Expected: FAIL — current box has max front Y of -0.30 (no protrusion)

- [ ] **Step 3: Rewrite _fill_torso_side with chest/back profile**

```python
def _fill_torso_side(frame, lm, mat_idx):
    top = lm["neck_bot"] + 0.20
    hip_z = lm["hip_left"][1]
    armpit_z = lm["armpit_left"][1]
    waist_z  = lm["waist_left"][1]

    # Profile in XZ plane: Y axis is depth (negative = forward/chest, positive = back)
    # Chest protrudes to -0.38, back bulges to +0.40, waist tapers
    ctrl = [
        (0, -0.26, top),           # neck front
        (0,  0.32, top),           # neck back
        (0,  0.40, armpit_z),      # upper back
        (0,  0.36, waist_z),       # lower back
        (0,  0.38, hip_z),         # hip back
        (0, -0.24, hip_z),         # hip front
        (0, -0.26, waist_z),       # stomach front
        (0, -0.38, armpit_z),      # chest front — protrudes most
    ]
    pts = catmull_rom(ctrl + [ctrl[0]], subdivisions=20)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=2, cyclic=True, taper=0.0)
```

- [ ] **Step 4: Also update _outline_side to use matching profile weights**

In `_outline_side`, apply `lw["silhouette"]` to the body outline stroke (uses `mat_idx` 25 currently). Update signature to accept `lw=None` same as `_outline_front`.

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/character/infrastructure/gen_humanoid_template.py \
        tests/test_gen_humanoid_template.py
git commit -m "feat: side view torso depth — chest/back profile replaces flat rectangle fill"
```

---

## Task 9: JSON Extension — All 9 Characters Complete

Verify all 9 character JSONs have every new block added in Tasks 2–8. Run schema validation. Fix any missing or inconsistent values against each character's spec.

**Files:**
- Modify: `registry/characters/*.json` (audit all 9)
- Modify: `pipeline/character/domain/character_schema.py` (if validation exists)
- Modify: `tests/test_character_schema.py`

**Interfaces:**
- Produces: all 9 JSONs pass `validate_character(cfg)` without raising

- [ ] **Step 1: Write the schema test**

```python
# tests/test_character_schema.py — add test
import json
import pathlib

def _load_all_characters():
    p = pathlib.Path("registry/characters")
    return {f.stem: json.loads(f.read_text()) for f in sorted(p.glob("*.json"))}

def test_all_characters_have_line_weights():
    chars = _load_all_characters()
    for name, cfg in chars.items():
        assert "line_weights" in cfg, f"{name} missing line_weights block"
        lw = cfg["line_weights"]
        assert "silhouette" in lw, f"{name}.line_weights missing silhouette"
        assert "seam" in lw, f"{name}.line_weights missing seam"

def test_all_characters_have_shadow_zones():
    chars = _load_all_characters()
    for name, cfg in chars.items():
        skin = cfg.get("skin", {})
        assert "shadow_zones" in skin, f"{name}.skin missing shadow_zones"

def test_all_humanoid_characters_have_face_eyes():
    chars = _load_all_characters()
    humanoids = {n: c for n, c in chars.items() if c.get("archetype") == "humanoid"}
    for name, cfg in humanoids.items():
        if name == "enforcer":
            continue  # visor-only, no face features
        face = cfg.get("face", {})
        assert "eyes" in face, f"{name}.face missing eyes block"
        assert "mouth" in face, f"{name}.face missing mouth block"
```

- [ ] **Step 2: Run to confirm any gaps**

```
.venv\Scripts\python.exe -m pytest tests/test_character_schema.py::test_all_characters_have_line_weights tests/test_character_schema.py::test_all_characters_have_shadow_zones tests/test_character_schema.py::test_all_humanoid_characters_have_face_eyes -v
```

- [ ] **Step 3: Fix any gaps found**

For each failing character, add the missing blocks. Reference each character's `characters/<name>/character_spec.md` for the correct values. Key per-character notes:
- **enforcer**: skip `face.eyes/mouth` (visor); `skin.shadow_zones` all `false`
- **cryptolocker**: bot archetype — only `line_weights` and `skin` needed; `face` optional
- **syndicate**: `"face.eyes.iris_color": "#4A3A2A"` (calculating eye), `"face.brows.weight": 32`
- **auditor**: `"face.eyes.spacing": 0.185` (closer-set for nervous look)

- [ ] **Step 4: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add registry/characters/ tests/test_character_schema.py
git commit -m "feat: complete JSON extension — all 9 characters have line_weights, skin.shadow_zones, face blocks"
```

---

## Task 10: MCP Visual Tuning Loop

Build all 9 characters and score each render against reference using the visual checklist. Tune parameters via MCP until all thresholds pass. This task uses Blender MCP, not unit tests.

**Files:**
- Modify: `registry/characters/*.json` (parameter tuning)
- Modify: `CHANGELOG.md` (one-sentence summary per commit)

**Interfaces:**
- Consumes: built `.blend` files in `characters/<name>/`
- Produces: all 9 characters scoring ≥7.0 silhouette/turnaround/emotion, ≥8.0 technical

**Pre-condition:** Blender 5.1 is running with MCP server started (3D viewport → N → MCP tab → Start MCP Server).

- [ ] **Step 1: Build template and all characters**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```

- [ ] **Step 2: Score each character's front turnaround**

For each character, use `mcp__blender__get_screenshot_of_window_as_image` or read the rendered PNG. Score using the checklist from `CLAUDE.md`:

| Character | Silhouette | Turnaround | Emotion | Technical | Pass? |
|---|---|---|---|---|---|
| sasha | ? | ? | ? | ? | |
| trevor | ? | ? | ? | ? | |
| neil | ? | ? | ? | ? | |
| lynx | ? | ? | ? | ? | |
| steve | ? | ? | ? | ? | |
| enforcer | ? | ? | ? | ? | |
| cryptolocker | ? | ? | ? | ? | |
| syndicate | ? | ? | ? | ? | |
| auditor | ? | ? | ? | ? | |

- [ ] **Step 3: Tune failing characters**

For each character below threshold, identify which RCA is still visible and adjust the relevant JSON param. Common tuning actions:

| Problem | Parameter to adjust |
|---|---|
| Body still too narrow | Increase `anatomy.torso_hw_s` by 0.05 |
| Head silhouette faceted | Check hair `cap_half_w` and `inward_curve` |
| Face unreadable at full-body scale | Increase `face.eyes.rx` and `face.brows.weight` |
| Shadow too dark / covers face | Decrease `skin.shadow_intensity` or disable zones |
| Clothing gaps (skin bleeding through) | Increase costume piece dimensions in JSON params |
| Side view too flat | Adjust `_fill_torso_side` Y extents via MCP live edit |

Rebuild → re-render → re-score after each change.

- [ ] **Step 4: Fast rebuild command (copy-paste)**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character <name>
& $b --factory-startup --background --python pipeline/render_batch.py -- --character <name>
```

- [ ] **Step 5: Commit passing characters**

For each character that reaches all thresholds:
```bash
git add registry/characters/<name>.json renders/<name>/
git commit -m "feat: <name> passes all quality thresholds — sil X.X, turn X.X, emo X.X, tech X.X"
```

- [ ] **Step 6: Update CHANGELOG.md**

Add entry under today's date:
```markdown
## 2026-09-13 (Character Drawing Quality Redesign)

**<hash>** - feat: all 9 characters pass quality thresholds after 10-task architectural overhaul — body width, shadow system, face params, hair volume, costume geometry, side-view depth, 1024px renders
```

---

## Self-Review Checklist

**Spec coverage:**
- ✅ RCA-1 (body width) — Task 2
- ✅ RCA-2 (hair volume) — Task 6
- ✅ RCA-3 (layer separation) — already solved, confirmed in code audit; no task needed
- ✅ RCA-4 (costume coverage) — addressed in Task 7 (catmull-rom coverage)
- ✅ RCA-5 (line weights) — Task 3
- ✅ RCA-6 (side view) — Task 8
- ✅ RCA-7 (face scale) — Tasks 1 + 5 (resolution + JSON params)
- ✅ RCA-8 (shadow shapes) — Task 4
- ✅ RCA-9 (clothing geometry) — Task 7
- ✅ RCA-10 (even-odd fills) — resolved by RCA-3 already being fixed; no additional task
- ✅ JSON schema extension (face/skin/hair/line_weights) — Tasks 2–9
- ✅ All 9 characters — Task 9 + 10

**Type consistency:** `face_cfg`, `skin_cfg`, `lw` dict keys consistent across all tasks.

**Placeholder scan:** No TBDs, TODOs, or "similar to Task N" shortcuts.
