# Humanoid Pipeline Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the broken `gen_sasha_body.py` prototype with a proper `gen_humanoid_template.py`, fix four critical rendering bugs, and get Sasha's front/side/quarter renders showing correct colour blocking and readable features.

**Architecture:** The template generator creates a layered GP object with separate front/side/quarter frame geometry. The assembler applies colours and build variants from the registry. The renderer scrubs to the correct frame per camera angle.

**Tech Stack:** Blender 5.0 GP v3, Python 3.11, `bpy`, `pipeline/gp_utils.py`, `fake-bpy-module` for tests.

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `pipeline/render_batch.py` | Modify | Fix renderer (EEVEE→Workbench), add per-angle frame scrub |
| `pipeline/gp_utils.py` | Modify | Remove `stroke.fill_color` — fills come from material |
| `pipeline/gen_humanoid_template.py` | Rewrite | Proper 8-layer structure, front+side+quarter geometry |
| `pipeline/costume_pieces.py` | Modify | Remove fill_color param, add side-view costume pieces |
| `pipeline/assemble_characters.py` | Modify | Remove gen_sasha_body import, fix costume frame numbers |
| `characters/characters_registry.json` | Modify | Point Sasha to `humanoid_template` instead of `sasha_body` |
| `CLAUDE.md` | Modify | Update fast rebuild shortcut |
| `pipeline/gen_sasha_body.py` | Delete | Retired — replaced by gen_humanoid_template |
| `tests/test_gen_humanoid_template.py` | Create | Tests for pure-Python functions |

---

## Task 1: Fix renderer in render_batch.py

**Files:**
- Modify: `pipeline/render_batch.py:12-25`

- [ ] **Step 1: Read the current setup_workbench function**

```powershell
# Confirm line 14 is the EEVEE line
Select-String "EEVEE" pipeline/render_batch.py
```

Expected: one match at line ~14.

- [ ] **Step 2: Replace the function body**

Replace the entire `setup_workbench` function with:

```python
def setup_workbench(scene) -> None:
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "FLAT"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (0.75, 0.75, 0.75, 1.0)
        bg_node.inputs[1].default_value = 1.0
    scene.world = world
```

- [ ] **Step 3: Run existing tests to confirm no breakage**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v -x
```

Expected: all tests pass (render tests don't run headlessly so no change).

- [ ] **Step 4: Commit**

```powershell
git add pipeline/render_batch.py
git commit -m "fix: render_batch uses BLENDER_WORKBENCH for correct GP fill rendering"
```

---

## Task 2: Fix fill colour pipeline in gp_utils.py

**Files:**
- Modify: `pipeline/gp_utils.py:49-63`

The `stroke.fill_color` assignment in `add_polyline_stroke` and `add_rect_stroke` overrides GP v3 material fills. Remove it — fills must come from `mat.grease_pencil.fill_color` set on the material.

- [ ] **Step 1: Write the test first**

Create `tests/test_gp_utils_fill.py`:

```python
from unittest.mock import MagicMock, patch


def _make_mock_stroke(n_points=4):
    stroke = MagicMock()
    stroke.points = [MagicMock() for _ in range(n_points)]
    stroke.fill_color = (0.0, 0.0, 0.0, 1.0)
    stroke.fill_opacity = 0.0
    return stroke


def _make_mock_frame(stroke):
    drawing = MagicMock()
    drawing.add_strokes = MagicMock()
    drawing.strokes = [stroke]
    frame = MagicMock()
    frame.drawing = drawing
    return frame


def test_add_polyline_stroke_does_not_set_fill_color():
    """fill_color must come from the material, not the stroke."""
    from pipeline.gp_utils import add_polyline_stroke

    stroke = _make_mock_stroke(3)
    frame = _make_mock_frame(stroke)
    original_fill = stroke.fill_color

    add_polyline_stroke(frame, [(0, 0, 0), (1, 0, 0), (0, 0, 1)],
                        mat_idx=0, line_width=10, cyclic=True,
                        fill_color=(1.0, 0.0, 0.0, 1.0))

    assert stroke.fill_color == original_fill, (
        "stroke.fill_color must not be set — fill comes from material"
    )
```

- [ ] **Step 2: Run test to confirm it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gp_utils_fill.py -v
```

Expected: FAIL — `AssertionError: stroke.fill_color must not be set`.

- [ ] **Step 3: Remove stroke.fill_color assignments from gp_utils.py**

In `add_polyline_stroke`, remove:
```python
    if fill_color is not None and cyclic:
        stroke.fill_color = fill_color
        stroke.fill_opacity = 1.0
```

In `add_rect_stroke`, remove:
```python
    if fill_color is not None:
        stroke.fill_color = fill_color
        stroke.fill_opacity = 1.0
```

Keep the `fill_color` parameter in both signatures (callers pass it; silently ignored now).

- [ ] **Step 4: Run test to confirm pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gp_utils_fill.py tests/ -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gp_utils.py tests/test_gp_utils_fill.py
git commit -m "fix: remove stroke.fill_color — GP v3 fills must come from material"
```

---

## Task 3: Rewrite gen_humanoid_template.py — structure, materials, landmarks

**Files:**
- Rewrite: `pipeline/gen_humanoid_template.py`
- Create: `tests/test_gen_humanoid_template.py`

This task defines the constants, materials, layer names, and `compute_landmarks` — all pure Python.

- [ ] **Step 1: Write tests for compute_landmarks**

Create `tests/test_gen_humanoid_template.py`:

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gen_humanoid_template import compute_landmarks, LAYERS, MATERIALS


def test_compute_landmarks_returns_expected_keys():
    lm = compute_landmarks(6.8)
    required = [
        "head_top", "chin", "neck_bottom", "head_rx", "head_rz",
        "shoulder_left", "shoulder_right",
        "armpit_left", "armpit_right",
        "waist_left", "waist_right",
        "hip_left", "hip_right",
        "crotch_left", "crotch_right",
        "knee_left", "knee_right",
        "ankle_left", "ankle_right",
        "elbow_left", "elbow_right",
        "wrist_left", "wrist_right",
    ]
    for key in required:
        assert key in lm, f"Missing landmark: {key}"


def test_compute_landmarks_head_count_scales_height():
    lm_68 = compute_landmarks(6.8)
    lm_50 = compute_landmarks(5.0)
    _, top_68 = lm_68["head_top"]
    _, top_50 = lm_50["head_top"]
    assert top_68 > top_50, "Taller head_count should produce taller character"


def test_compute_landmarks_symmetry():
    lm = compute_landmarks(6.8)
    for side in ("shoulder", "armpit", "waist", "hip", "knee", "ankle", "elbow", "wrist"):
        lx, lz = lm[f"{side}_left"]
        rx, rz = lm[f"{side}_right"]
        assert abs(lx + rx) < 1e-9, f"{side} not symmetric in X"
        assert abs(lz - rz) < 1e-9, f"{side} not at same Z height"


def test_layers_has_eight_entries():
    assert len(LAYERS) == 8


def test_materials_has_seven_entries():
    assert len(MATERIALS) == 7


def test_layer_names_match_spec():
    expected = {"fill.suit", "fill.skin", "fill.hair", "fill.accent",
                "fill.glow", "detail", "outline", "face"}
    assert set(LAYERS) == expected
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: ImportError or AttributeError (file doesn't have correct structure yet).

- [ ] **Step 3: Write the new gen_humanoid_template.py — constants and compute_landmarks**

Replace the entire file with:

```python
import os
import sys
import math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame,
)
from pipeline.emotion_frames import EMOTION_FRAME_MAP

HEAD_W = 0.85

# (name, fill_rgba, stroke_rgba)
MATERIALS = [
    ("GP.Outline", None,                          (0.0,  0.0,  0.0,  1.0)),
    ("GP.Skin",    (0.769, 0.604, 0.424, 1.0),   (0.0,  0.0,  0.0,  1.0)),
    ("GP.Shirt",   (0.635, 0.812, 0.996, 1.0),   (0.0,  0.0,  0.0,  1.0)),
    ("GP.Suit",    (0.0,   0.033, 0.133, 1.0),   (0.0,  0.0,  0.0,  1.0)),
    ("GP.Hair",    (0.239, 0.137, 0.078, 1.0),   (0.0,  0.0,  0.0,  1.0)),
    ("GP.Accent",  (0.0,   1.0,   1.0,   1.0),   (0.0,  0.0,  0.0,  1.0)),
    ("GP.Glow",    (0.0,   1.0,   1.0,   1.0),   None),
]

LAYERS = [
    "fill.suit", "fill.skin", "fill.hair", "fill.accent",
    "fill.glow", "detail", "outline", "face",
]

_EMOTION_FACE = {
    "Angry":    dict(brow_inner_lift=-0.12, brow_outer_lift=0.05,  mouth="frown"),
    "Stressed": dict(brow_inner_lift=0.12,  brow_outer_lift=0.10,  mouth="open"),
    "Happy":    dict(brow_inner_lift=0.06,  brow_outer_lift=0.09,  mouth="smile"),
    "Focused":  dict(brow_inner_lift=-0.07, brow_outer_lift=0.01,  mouth="flat"),
    "Defeated": dict(brow_inner_lift=0.10,  brow_outer_lift=-0.05, mouth="frown"),
}

# Front-view emotion frames: Neutral=1, Angry=2, Stressed=3, Happy=4, Focused=5, Defeated=6
# Side-view neutral: frame 10
# Quarter-view neutral: frame 20
FRONT_NEUTRAL_FRAME = 1
SIDE_NEUTRAL_FRAME  = 10
QUARTER_NEUTRAL_FRAME = 20


def compute_landmarks(head_count: float = 6.8) -> dict:
    hw = HEAD_W / 2

    head_top_z = head_count
    chin_z     = head_top_z - 1.0
    neck_bot_z = chin_z - 0.45

    shoulder_x = hw * 1.5
    shoulder_z = neck_bot_z
    armpit_z   = shoulder_z - 0.40

    waist_x = hw * 0.85
    waist_z = neck_bot_z - 1.45

    hip_x = hw * 1.10
    hip_z = waist_z - 0.50

    crotch_z = hip_z - 0.30
    crotch_x = 0.15

    knee_z = crotch_z - 1.30
    knee_x = 0.27

    ankle_z = knee_z - 1.40
    ankle_x = 0.22

    wrist_z = hip_z
    wrist_x = shoulder_x * 0.92

    elbow_z = (armpit_z + wrist_z) / 2
    elbow_x = shoulder_x + 0.12

    return {
        "head_top":       (0.0,         head_top_z),
        "chin":           (0.0,         chin_z),
        "neck_bottom":    (0.0,         neck_bot_z),
        "head_rx":        hw,
        "head_rz":        0.5,
        "shoulder_left":  (-shoulder_x, shoulder_z),
        "shoulder_right": ( shoulder_x, shoulder_z),
        "armpit_left":    (-shoulder_x, armpit_z),
        "armpit_right":   ( shoulder_x, armpit_z),
        "waist_left":     (-waist_x,    waist_z),
        "waist_right":    ( waist_x,    waist_z),
        "hip_left":       (-hip_x,      hip_z),
        "hip_right":      ( hip_x,      hip_z),
        "crotch_left":    (-crotch_x,   crotch_z),
        "crotch_right":   ( crotch_x,   crotch_z),
        "knee_left":      (-knee_x,     knee_z),
        "knee_right":     ( knee_x,     knee_z),
        "ankle_left":     (-ankle_x,    ankle_z),
        "ankle_right":    ( ankle_x,    ankle_z),
        "elbow_left":     (-elbow_x,    elbow_z),
        "elbow_right":    ( elbow_x,    elbow_z),
        "wrist_left":     (-wrist_x,    wrist_z),
        "wrist_right":    ( wrist_x,    wrist_z),
    }
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all 6 tests pass.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: gen_humanoid_template constants, materials, 8-layer structure, compute_landmarks"
```

---

## Task 4: Add front-view fill strokes to gen_humanoid_template.py

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — add front-fill helper functions

- [ ] **Step 1: Add oval helper and front skin fills (head, neck, hands)**

Append to `gen_humanoid_template.py` after `compute_landmarks`:

```python
def _oval_pts(cx, cz, rx, rz, n=16, depth=0.0):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), depth, cz + rz * math.sin(a)))
    return pts


def _add_head_fill(frame, lm, mat_idx, depth=0.0):
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    cz = (ht + ch) / 2
    pts = _oval_pts(0.0, cz, lm["head_rx"], lm["head_rz"], n=16, depth=depth)
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_neck_fill(frame, lm, mat_idx, depth=0.0):
    _, chin_z = lm["chin"]
    _, neck_z = lm["neck_bottom"]
    pts = [
        (-0.13, depth, chin_z),
        ( 0.13, depth, chin_z),
        ( 0.21, depth, neck_z),
        (-0.21, depth, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_hand_fill(frame, lm, mat_idx, side="left", depth=0.0):
    wx, wz = lm[f"wrist_{side}"]
    d = -1 if side == "left" else 1
    pts = [
        (wx,              depth, wz),
        (wx + 0.08 * d,   depth, wz - 0.04),
        (wx + 0.14 * d,   depth, wz - 0.10),
        (wx + 0.10 * d,   depth, wz - 0.18),
        (wx - 0.04 * d,   depth, wz - 0.18),
        (wx - 0.08 * d,   depth, wz - 0.10),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

- [ ] **Step 2: Add front suit fills (body shell, arms, legs)**

Append:

```python
def _add_body_shell_fill(frame, lm, mat_idx, depth=0.0):
    _, neck_z   = lm["neck_bottom"]
    sr_x, sr_z = lm["shoulder_right"]
    ar_x, ar_z = lm["armpit_right"]
    wr_x, wr_z = lm["waist_right"]
    hr_x, hr_z = lm["hip_right"]
    cr_x, cr_z = lm["crotch_right"]
    cl_x, cl_z = lm["crotch_left"]
    hl_x, hl_z = lm["hip_left"]
    wl_x, wl_z = lm["waist_left"]
    al_x, al_z = lm["armpit_left"]
    sl_x, sl_z = lm["shoulder_left"]
    bow = 0.04
    neck_in = 0.22
    rm1_x = ar_x + (wr_x - ar_x) * 0.35 - bow
    rm1_z = ar_z + (wr_z - ar_z) * 0.35
    rm2_x = ar_x + (wr_x - ar_x) * 0.70 - bow
    rm2_z = ar_z + (wr_z - ar_z) * 0.70
    rh1_x = (wr_x + hr_x) * 0.5 + 0.02
    rh1_z = (wr_z + hr_z) * 0.5
    lm2_x = al_x + (wl_x - al_x) * 0.70 + bow
    lm2_z = rm2_z
    lm1_x = al_x + (wl_x - al_x) * 0.35 + bow
    lm1_z = rm1_z
    lh1_x = (wl_x + hl_x) * 0.5 - 0.02
    lh1_z = rh1_z
    pts = [
        ( neck_in, depth, neck_z),
        ( sr_x,    depth, sr_z),
        ( ar_x,    depth, ar_z),
        ( rm1_x,   depth, rm1_z),
        ( rm2_x,   depth, rm2_z),
        ( wr_x,    depth, wr_z),
        ( rh1_x,   depth, rh1_z),
        ( hr_x,    depth, hr_z),
        ( cr_x,    depth, cr_z),
        ( cl_x,    depth, cl_z),
        ( hl_x,    depth, hl_z),
        ( lh1_x,   depth, lh1_z),
        ( wl_x,    depth, wl_z),
        ( lm2_x,   depth, lm2_z),
        ( lm1_x,   depth, lm1_z),
        ( al_x,    depth, al_z),
        ( sl_x,    depth, sl_z),
        (-neck_in, depth, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_arm_fill(frame, lm, mat_idx, side="left", depth=0.0):
    sx, sz = lm[f"shoulder_{side}"]
    ex, ez = lm[f"elbow_{side}"]
    wx, wz = lm[f"wrist_{side}"]
    ax, az = lm[f"armpit_{side}"]
    d = 1 if sx < 0 else -1
    hw = 0.09
    pts = [
        (sx,              depth, sz),
        (ex,              depth, ez),
        (wx,              depth, wz),
        (wx + hw * d,     depth, wz),
        (ex + hw * d,     depth, ez),
        (ax,              depth, az),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_leg_fill(frame, lm, mat_idx, side="left", depth=0.0):
    hx, hz = lm[f"hip_{side}"]
    cx, cz = lm[f"crotch_{side}"]
    kx, kz = lm[f"knee_{side}"]
    ax, az = lm[f"ankle_{side}"]
    d = 1 if hx < 0 else -1
    pts = [
        (cx,                depth, cz),
        (cx + 0.06 * d,     depth, kz),
        (cx + 0.04 * d,     depth, az),
        (ax - 0.13 * d,     depth, az),
        (kx - 0.15 * d,     depth, kz),
        (hx,                depth, hz),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_shoe_fill(frame, lm, mat_idx, side="left", depth=0.0):
    ax, az = lm[f"ankle_{side}"]
    d = 1 if ax < 0 else -1
    pts = [
        (ax,                 depth, az),
        (ax - 0.06 * d,      depth, az - 0.06),
        (ax - 0.18 * d,      depth, az - 0.08),
        (ax - 0.22 * d,      depth, az - 0.06),
        (ax - 0.20 * d,      depth, az + 0.04),
        (ax - 0.06 * d,      depth, az + 0.06),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_hair_bob_fill(frame, lm, mat_idx, depth=0.0):
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    rx = lm["head_rx"]
    pts = [
        (-rx * 0.90, depth, ht - 0.05),
        (-rx * 1.12, depth, ht - 0.42),
        (-rx * 1.18, depth, ht - 0.80),
        (-rx * 1.10, depth, ch + 0.10),
        (-rx * 0.82, depth, ch - 0.08),
        (-rx * 0.30, depth, ch - 0.20),
        ( 0.0,       depth, ch - 0.22),
        ( rx * 0.30, depth, ch - 0.20),
        ( rx * 0.82, depth, ch - 0.08),
        ( rx * 1.10, depth, ch + 0.10),
        ( rx * 1.18, depth, ht - 0.80),
        ( rx * 1.12, depth, ht - 0.42),
        ( rx * 0.90, depth, ht - 0.05),
        ( rx * 0.50, depth, ht + 0.02),
        ( 0.0,       depth, ht + 0.04),
        (-rx * 0.50, depth, ht + 0.02),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

- [ ] **Step 3: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all pass (these functions are bpy-dependent, not directly tested — tests verify the pure-Python parts).

- [ ] **Step 4: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: add front-view fill stroke helpers to gen_humanoid_template"
```

---

## Task 5: Add front-view face layer and outline to gen_humanoid_template.py

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Add face feature helpers**

Append to `gen_humanoid_template.py`:

```python
def _add_eye_almond(frame, cx, cz, mat_idx, w=0.13, h=0.045, depth=0.0):
    pts = [
        (cx - w,          depth, cz),
        (cx - w * 0.4,    depth, cz + h),
        (cx + w * 0.4,    depth, cz + h),
        (cx + w,          depth, cz),
        (cx + w * 0.4,    depth, cz - h * 0.6),
        (cx - w * 0.4,    depth, cz - h * 0.6),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=40, cyclic=True)


def _add_face_front(frame, lm, mat_idx, brow_inner_lift=0.0,
                    brow_outer_lift=0.0, mouth="flat", depth=0.0):
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    hh = ht - ch
    eye_z      = ht - 0.38 * hh
    brow_z     = ht - 0.27 * hh
    nose_top_z = ht - 0.50 * hh
    nose_tip_z = ht - 0.60 * hh
    mth_z      = ht - 0.75 * hh

    _add_eye_almond(frame, -0.22, eye_z, mat_idx, depth=depth)
    _add_eye_almond(frame,  0.22, eye_z, mat_idx, depth=depth)

    bl_i = brow_z + brow_inner_lift
    bl_o = brow_z + brow_outer_lift
    add_polyline_stroke(frame,
        [(-0.34, depth, bl_o), (-0.20, depth, bl_i + 0.02), (-0.10, depth, bl_i + 0.05)],
        mat_idx=mat_idx, line_width=15)
    add_polyline_stroke(frame,
        [( 0.10, depth, bl_i + 0.05), ( 0.20, depth, bl_i + 0.02), ( 0.34, depth, bl_o)],
        mat_idx=mat_idx, line_width=15)

    add_polyline_stroke(frame,
        [(-0.06, depth, nose_top_z), (0.0, depth, nose_tip_z + 0.04), (0.06, depth, nose_top_z)],
        mat_idx=mat_idx, line_width=10)
    add_polyline_stroke(frame,
        [(-0.09, depth, nose_tip_z), (0.0, depth, nose_tip_z - 0.02), (0.09, depth, nose_tip_z)],
        mat_idx=mat_idx, line_width=8)

    if mouth == "smile":
        pts = [(-0.12, depth, mth_z), (-0.04, depth, mth_z + 0.04),
               ( 0.04, depth, mth_z + 0.04), (0.12, depth, mth_z)]
    elif mouth == "frown":
        pts = [(-0.12, depth, mth_z + 0.05), (-0.04, depth, mth_z),
               ( 0.04, depth, mth_z), (0.12, depth, mth_z + 0.05)]
    elif mouth == "open":
        pts = [(-0.11, depth, mth_z + 0.04), (-0.04, depth, mth_z - 0.02),
               ( 0.04, depth, mth_z - 0.02), (0.11, depth, mth_z + 0.04)]
    else:
        pts = [(-0.12, depth, mth_z + 0.02), (0.0, depth, mth_z), (0.12, depth, mth_z + 0.02)]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=14)


def _add_outline_contour(frame, lm, mat_idx, depth=0.0):
    """Outer silhouette stroke — 2.5pt equivalent (line_width=60)."""
    _, neck_z   = lm["neck_bottom"]
    sr_x, sr_z = lm["shoulder_right"]
    ar_x, ar_z = lm["armpit_right"]
    wr_x, wr_z = lm["waist_right"]
    hr_x, hr_z = lm["hip_right"]
    cr_x, cr_z = lm["crotch_right"]
    cl_x, cl_z = lm["crotch_left"]
    hl_x, hl_z = lm["hip_left"]
    wl_x, wl_z = lm["waist_left"]
    al_x, al_z = lm["armpit_left"]
    sl_x, sl_z = lm["shoulder_left"]
    bow = 0.04
    neck_in = 0.22
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    cz_head = (ht + ch) / 2
    rx = lm["head_rx"]
    rz = lm["head_rz"]

    head_pts = _oval_pts(0.0, cz_head, rx, rz, n=16, depth=depth)
    add_polyline_stroke(frame, head_pts, mat_idx=mat_idx, line_width=60, cyclic=True)

    rm1_x = ar_x + (wr_x - ar_x) * 0.35 - bow
    rm1_z = ar_z + (wr_z - ar_z) * 0.35
    rm2_x = ar_x + (wr_x - ar_x) * 0.70 - bow
    rm2_z = ar_z + (wr_z - ar_z) * 0.70
    rh1_x = (wr_x + hr_x) * 0.5 + 0.02
    rh1_z = (wr_z + hr_z) * 0.5
    lm2_x = al_x + (wl_x - al_x) * 0.70 + bow
    lm2_z = rm2_z
    lm1_x = al_x + (wl_x - al_x) * 0.35 + bow
    lm1_z = rm1_z
    lh1_x = (wl_x + hl_x) * 0.5 - 0.02
    lh1_z = rh1_z
    body_pts = [
        ( neck_in, depth, neck_z), ( sr_x, depth, sr_z), ( ar_x, depth, ar_z),
        ( rm1_x, depth, rm1_z), ( rm2_x, depth, rm2_z), ( wr_x, depth, wr_z),
        ( rh1_x, depth, rh1_z), ( hr_x, depth, hr_z), ( cr_x, depth, cr_z),
        ( cl_x, depth, cl_z), ( hl_x, depth, hl_z), ( lh1_x, depth, lh1_z),
        ( wl_x, depth, wl_z), ( lm2_x, depth, lm2_z), ( lm1_x, depth, lm1_z),
        ( al_x, depth, al_z), ( sl_x, depth, sl_z), (-neck_in, depth, neck_z),
    ]
    add_polyline_stroke(frame, body_pts, mat_idx=mat_idx, line_width=60, cyclic=True)
```

- [ ] **Step 2: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all pass.

- [ ] **Step 3: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: add face almond eyes, brow arcs, nose, mouth, and outline contour helpers"
```

---

## Task 6: Add side-view geometry helpers to gen_humanoid_template.py

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

Side camera sits at `(6, 0, center_z)` looking in the `-X` direction. It sees `Y` as horizontal and `Z` as vertical. All side-view strokes use `x=0.0` and vary `Y` for width, `Z` for height.

- [ ] **Step 1: Add side-view oval helper and head profile**

Append:

```python
def _oval_pts_side(cy, cz, ry, rz, n=12, depth_x=0.0):
    """Points for an oval in the Y-Z plane (seen from side camera)."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((depth_x, cy + ry * math.cos(a), cz + rz * math.sin(a)))
    return pts


def _add_head_fill_side(frame, lm, mat_idx):
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    cz = (ht + ch) / 2
    # Profile shifted slightly forward (-Y) to simulate face direction
    pts = _oval_pts_side(cy=-0.05, cz=cz, ry=lm["head_rx"] * 1.05,
                         rz=lm["head_rz"], n=12)
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_body_side_fill(frame, lm, mat_idx):
    _, neck_z   = lm["neck_bottom"]
    _, sr_z     = lm["shoulder_right"]
    _, ar_z     = lm["armpit_right"]
    _, wr_z     = lm["waist_right"]
    _, hr_z     = lm["hip_right"]
    _, cr_z     = lm["crotch_right"]

    # Side body: front edge (face side = -Y), back edge (+Y)
    chest_front = -0.28
    chest_back  =  0.20
    waist_front = -0.22
    waist_back  =  0.18
    hip_front   = -0.24
    hip_back    =  0.22
    pts = [
        (0.0, chest_front, neck_z),
        (0.0, chest_back,  neck_z),
        (0.0, chest_back,  ar_z),
        (0.0, waist_back,  wr_z),
        (0.0, hip_back,    hr_z),
        (0.0, hip_back,    cr_z),
        (0.0, hip_front,   cr_z),
        (0.0, hip_front,   hr_z),
        (0.0, waist_front, wr_z),
        (0.0, chest_front, ar_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_leg_side_fill(frame, lm, mat_idx, near=True):
    _, cz = lm["crotch_right"]
    _, kz = lm["knee_right"]
    _, az = lm["ankle_right"]
    # near leg slightly forward, far leg slightly back
    y_offset = -0.06 if near else 0.10
    hw = 0.12
    pts = [
        (0.0, y_offset - hw, cz),
        (0.0, y_offset + hw, cz),
        (0.0, y_offset + hw, kz),
        (0.0, y_offset - hw, kz),
        (0.0, y_offset - hw, az),
        (0.0, y_offset + hw, az),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_shoe_side_fill(frame, lm, mat_idx, near=True):
    _, az = lm["ankle_right"]
    y_offset = -0.06 if near else 0.10
    pts = [
        (0.0, y_offset - 0.10, az),
        (0.0, y_offset + 0.24, az),
        (0.0, y_offset + 0.24, az - 0.04),
        (0.0, y_offset + 0.06, az - 0.12),
        (0.0, y_offset - 0.14, az - 0.08),
        (0.0, y_offset - 0.12, az - 0.02),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_hair_bob_side_fill(frame, lm, mat_idx):
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    rx = lm["head_rx"]
    # Bob curves inward at collar on side view
    pts = [
        (0.0, -rx * 0.90, ht - 0.05),
        (0.0,  rx * 0.20, ht + 0.04),
        (0.0,  rx * 1.10, ht - 0.40),
        (0.0,  rx * 1.15, ht - 0.80),
        (0.0,  rx * 1.05, ch + 0.10),
        (0.0,  rx * 0.60, ch - 0.12),
        (0.0,  rx * 0.10, ch - 0.18),
        (0.0, -rx * 0.80, ch + 0.10),
        (0.0, -rx * 0.90, ht - 0.05),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _add_outline_side(frame, lm, mat_idx):
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    cz_head = (ht + ch) / 2
    rx = lm["head_rx"]
    head_pts = _oval_pts_side(cy=-0.05, cz=cz_head, ry=rx * 1.05, rz=lm["head_rz"], n=12)
    add_polyline_stroke(frame, head_pts, mat_idx=mat_idx, line_width=60, cyclic=True)

    _, neck_z = lm["neck_bottom"]
    _, cr_z   = lm["crotch_right"]
    body_pts = [
        (0.0, -0.28, neck_z), (0.0,  0.20, neck_z), (0.0,  0.20, cr_z),
        (0.0, -0.24, cr_z),   (0.0, -0.24, neck_z),
    ]
    add_polyline_stroke(frame, body_pts, mat_idx=mat_idx, line_width=60, cyclic=True)
```

- [ ] **Step 2: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all pass.

- [ ] **Step 3: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: add side-view geometry helpers (Y-Z plane) for side camera"
```

---

## Task 7: Wire up build_humanoid_template() and emit the .blend file

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — add `build_humanoid_template()` entry point

- [ ] **Step 1: Add the main build function**

Append to `gen_humanoid_template.py`:

```python
def build_humanoid_template(output_path: str, head_count: float = 5.5) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP"
    gp_data = gp_obj.data
    gp_data.name = "HUM.GP"

    while gp_data.materials:
        gp_data.materials.pop(index=0)

    mat_index = {}
    for name, fill, stroke in MATERIALS:
        mat = make_gp_material(name,
                               fill_color=fill,
                               stroke_color=stroke if stroke else (0, 0, 0, 1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = len(gp_data.materials) - 1

    layers = {}
    for name in LAYERS:
        layers[name] = new_gp_layer(gp_data, name)

    lm = compute_landmarks(head_count)

    skin_idx    = mat_index["GP.Skin"]
    suit_idx    = mat_index["GP.Suit"]
    hair_idx    = mat_index["GP.Hair"]
    glow_idx    = mat_index["GP.Glow"]
    outline_idx = mat_index["GP.Outline"]

    # ── Front view — frame 1 (neutral) ────────────────────────────────────
    fs_skin = new_gp_frame(layers["fill.skin"],  FRONT_NEUTRAL_FRAME)
    _add_head_fill(fs_skin, lm, skin_idx)
    _add_neck_fill(fs_skin, lm, skin_idx)
    _add_hand_fill(fs_skin, lm, skin_idx, "left")
    _add_hand_fill(fs_skin, lm, skin_idx, "right")

    fs_suit = new_gp_frame(layers["fill.suit"],  FRONT_NEUTRAL_FRAME)
    _add_body_shell_fill(fs_suit, lm, suit_idx)
    _add_arm_fill(fs_suit, lm, suit_idx, "left")
    _add_arm_fill(fs_suit, lm, suit_idx, "right")
    _add_leg_fill(fs_suit, lm, suit_idx, "left")
    _add_leg_fill(fs_suit, lm, suit_idx, "right")
    _add_shoe_fill(fs_suit, lm, suit_idx, "left")
    _add_shoe_fill(fs_suit, lm, suit_idx, "right")

    fh = new_gp_frame(layers["fill.hair"], FRONT_NEUTRAL_FRAME)
    _add_hair_bob_fill(fh, lm, hair_idx)

    fo = new_gp_frame(layers["outline"], FRONT_NEUTRAL_FRAME)
    _add_outline_contour(fo, lm, outline_idx)

    ff = new_gp_frame(layers["face"], FRONT_NEUTRAL_FRAME)
    _add_face_front(ff, lm, outline_idx)

    # Emotion frames 2-6
    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        if emotion == "Neutral":
            continue
        emo_cfg = _EMOTION_FACE.get(emotion, {})
        # Duplicate body fills for emotion frames
        for layer_name in ("fill.skin", "fill.suit", "fill.hair", "outline"):
            new_gp_frame(layers[layer_name], frame_num)
        emo_ff = new_gp_frame(layers["face"], frame_num)
        _add_face_front(emo_ff, lm, outline_idx, **emo_cfg)

    # ── Side view — frame 10 ───────────────────────────────────────────────
    ss_skin = new_gp_frame(layers["fill.skin"], SIDE_NEUTRAL_FRAME)
    _add_head_fill_side(ss_skin, lm, skin_idx)

    ss_suit = new_gp_frame(layers["fill.suit"], SIDE_NEUTRAL_FRAME)
    _add_body_side_fill(ss_suit, lm, suit_idx)
    _add_leg_side_fill(ss_suit, lm, suit_idx, near=True)
    _add_leg_side_fill(ss_suit, lm, suit_idx, near=False)
    _add_shoe_side_fill(ss_suit, lm, suit_idx, near=True)
    _add_shoe_side_fill(ss_suit, lm, suit_idx, near=False)

    sh = new_gp_frame(layers["fill.hair"], SIDE_NEUTRAL_FRAME)
    _add_hair_bob_side_fill(sh, lm, hair_idx)

    so = new_gp_frame(layers["outline"], SIDE_NEUTRAL_FRAME)
    _add_outline_side(so, lm, outline_idx)

    # Quarter view — frame 20: reuse front helpers at slight Y offset
    # (front-camera geometry with Y offset reads as "turned" at ortho quarter angle)
    qs_depth = 0.15
    qs_skin = new_gp_frame(layers["fill.skin"],  QUARTER_NEUTRAL_FRAME)
    _add_head_fill(qs_skin, lm, skin_idx, depth=qs_depth)
    _add_neck_fill(qs_skin, lm, skin_idx, depth=qs_depth)
    _add_hand_fill(qs_skin, lm, skin_idx, "left",  depth=qs_depth)
    _add_hand_fill(qs_skin, lm, skin_idx, "right", depth=qs_depth)

    qs_suit = new_gp_frame(layers["fill.suit"],  QUARTER_NEUTRAL_FRAME)
    _add_body_shell_fill(qs_suit, lm, suit_idx, depth=qs_depth)
    _add_arm_fill(qs_suit, lm, suit_idx, "left",  depth=qs_depth)
    _add_arm_fill(qs_suit, lm, suit_idx, "right", depth=qs_depth)
    _add_leg_fill(qs_suit, lm, suit_idx, "left",  depth=qs_depth)
    _add_leg_fill(qs_suit, lm, suit_idx, "right", depth=qs_depth)
    _add_shoe_fill(qs_suit, lm, suit_idx, "left",  depth=qs_depth)
    _add_shoe_fill(qs_suit, lm, suit_idx, "right", depth=qs_depth)

    qh = new_gp_frame(layers["fill.hair"], QUARTER_NEUTRAL_FRAME)
    _add_hair_bob_fill(qh, lm, hair_idx, depth=qs_depth)

    qo = new_gp_frame(layers["outline"], QUARTER_NEUTRAL_FRAME)
    _add_outline_contour(qo, lm, outline_idx, depth=qs_depth)

    qf = new_gp_frame(layers["face"], QUARTER_NEUTRAL_FRAME)
    _add_face_front(qf, lm, outline_idx, depth=qs_depth)

    coll = bpy.data.collections.new("HUM_Template")
    bpy.context.scene.collection.children.link(coll)
    for c in list(gp_obj.users_collection):
        c.objects.unlink(gp_obj)
    coll.objects.link(gp_obj)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_humanoid_template] Saved: {output_path}")


if __name__ == "__main__":
    output = (sys.argv[sys.argv.index("--") + 1]
              if "--" in sys.argv else "library/humanoid_template.blend")
    build_humanoid_template(output)
```

- [ ] **Step 2: Test build runs without error**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
```

Expected: exits with code 0, prints `[gen_humanoid_template] Saved: library/humanoid_template.blend`.

- [ ] **Step 3: Run all tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all pass.

- [ ] **Step 4: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: build_humanoid_template() — front/side/quarter frames, emotion frames, saves blend"
```

---

## Task 8: Update render_batch.py — per-angle frame scrubbing

**Files:**
- Modify: `pipeline/render_batch.py`

The renderer must set the correct frame before firing each camera angle.

- [ ] **Step 1: Read the current render_character function**

Look at lines around `render_pass` calls in `render_batch.py` to understand current flow.

- [ ] **Step 2: Add ANGLE_FRAMES constant and update render_character**

Add after the imports at the top of `render_batch.py`:

```python
# Frame numbers per angle — matches gen_humanoid_template constants
# Field costume frames are out of scope for this plan (office only)
OFFICE_ANGLE_FRAMES = {"front": 1, "side": 10, "quarter": 20}
```

In `render_character`, replace the existing turnaround loop with one that scrubs the correct frame before each angle. Find the block that fires `render_pass` for each angle and update it to:

```python
for angle in ("front", "side", "quarter"):
    scene.frame_set(OFFICE_ANGLE_FRAMES[angle])
    render_pass(scene, f"{name}_{angle}_cam",
                os.path.join(out_dir, f"turnaround_office_{angle}.png"))

saved = override_all_fills_black(gp_objects)
for angle in ("front", "side", "quarter"):
    scene.frame_set(OFFICE_ANGLE_FRAMES[angle])
    render_pass(scene, f"{name}_{angle}_cam",
                os.path.join(out_dir, f"silhouette_office_{angle}.png"))
restore_fills(saved)
```

- [ ] **Step 3: Update emotion renders — set frame before each emotion shot**

Emotion renders always use the front camera. Frames 1–6 map to Neutral–Defeated (from `EMOTION_FRAME_MAP`). The emotion render loop already calls `scene.frame_set(frame_num)` via the existing costumes logic or needs to be added. Ensure it looks like:

```python
from pipeline.emotion_frames import EMOTION_FRAME_MAP
for emotion, frame_num in EMOTION_FRAME_MAP.items():
    scene.frame_set(frame_num)
    emotion_name = emotion.lower()
    render_pass(scene, f"{name}_front_cam",
                os.path.join(out_dir, f"emotion_{emotion_name}.png"))
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/render_batch.py
git commit -m "feat: render_batch scrubs to correct frame per camera angle"
```

---

## Task 9: Update registry and assembler to use humanoid_template for Sasha

**Files:**
- Modify: `characters/characters_registry.json`
- Modify: `pipeline/assemble_characters.py`

- [ ] **Step 1: Fix HUMANOID_SLOT_MAP — undershirt maps to GP.Shirt not GP.Skin**

In `assemble_characters.py`, the current mapping incorrectly sends the cerulean shirt colour to the skin material:

```python
# WRONG — overwrites face colour with shirt colour:
"undershirt": "GP.Skin",

# CORRECT — shirt colour goes to the shirt material:
"undershirt": "GP.Shirt",
```

Find and fix that line in `HUMANOID_SLOT_MAP`.

- [ ] **Step 2: Skip write_emotion_frames for humanoid_template**

`write_emotion_frames` clones neutral frame 1 and applies offset tables onto frames 2–6. The new template already bakes emotion faces directly onto those frames — running `write_emotion_frames` on top would overwrite them.

In `assemble_characters.py`, guard the call:

```python
# Only apply emotion frame offsets for the legacy sasha_body template.
# humanoid_template bakes all emotion faces directly.
if body_template != "humanoid_template":
    write_emotion_frames(gp_obj)
```

- [ ] **Step 3: Remove gen_sasha_body dependency from assemble_characters.py**

Find and remove:
```python
from pipeline.gen_sasha_body import compute_landmarks
```

Replace the `if costumes and body_template:` block with:

```python
if costumes:
    from pipeline.gen_humanoid_template import compute_landmarks
    head_count_val = gen.get("head_count", 5.5)
    lm = compute_landmarks(head_count_val)
    build_costume_variants(gp_obj, costumes, lm)
```

Also add `"humanoid_template"` to `TEMPLATE_MAP`:
```python
TEMPLATE_MAP = {
    "humanoid":          "humanoid_template.blend",
    "bot":               "bot_template.blend",
    "humanoid_template": "humanoid_template.blend",
    "sasha_body":        "sasha_body.blend",
}
```

- [ ] **Step 4: Update Sasha's registry entry**

In `characters/characters_registry.json`, change Sasha's `gen` block:

```json
"gen": {
  "head_count": 6.8,
  "build": "athletic",
  "hair": "none",
  "body_template": "humanoid_template",
  "accessories": [],
  "silhouette": "clean_severe"
}
```

(Keep `body_template: "humanoid_template"` so costume_pieces still runs. Change from `"sasha_body"` to `"humanoid_template"`.)

- [ ] **Step 5: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all pass.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/assemble_characters.py characters/characters_registry.json
git commit -m "feat: assembler uses humanoid_template for Sasha, fixes slot map and emotion frame guard"
```

---

## Task 10: Full Sasha build and visual QA

- [ ] **Step 1: Run the full fast rebuild for Sasha**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Expected: exits 0, all render PNGs written to `renders/sasha/`.

- [ ] **Step 2: Review front render against reference**

Compare `renders/sasha/turnaround_office_front.png` to `characters/sasha/front.jpeg`.

Score against the checklist (from CLAUDE.md):
- Colour blocking correct (navy suit, cerulean shirt, skin tone face)? Score /10
- Hair reads as dark filled bob? Score /10
- Face features visible (eyes, brows)? Score /10
- Proportions approximately correct? Score /10

**If any score < 6:** Adjust the corresponding fill function coordinates or material colors in `gen_humanoid_template.py` and rebuild. Common adjustments:
- Colors too dark: increase the RGB values in `MATERIALS` (navy: try `(0.0, 0.10, 0.25, 1.0)`)
- Face too small: increase `w` and `h` parameters in `_add_eye_almond` calls
- Head too small/large: adjust `head_count` parameter

- [ ] **Step 3: Review side render**

Compare `renders/sasha/turnaround_office_side.png` to `characters/sasha/side.jpeg`.

Check: Is there a recognizable profile (not a line)? If still a line, verify the side camera is named correctly (`sasha_side_cam`) and `SIDE_NEUTRAL_FRAME=10` geometry is present in the blend file.

- [ ] **Step 4: Review silhouette renders**

Compare `renders/sasha/silhouette_office_front.png` to `characters/sasha/silhouette.jpeg`.

Check: Is the silhouette shape readable and roughly correct? Bob hair silhouette distinct?

- [ ] **Step 5: Commit any coordinate/colour adjustments**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "fix: adjust material colors and shape coordinates from visual QA"
```

---

## Task 11: Cleanup — retire gen_sasha_body.py, update CLAUDE.md

**Files:**
- Delete: `pipeline/gen_sasha_body.py`
- Modify: `CLAUDE.md`

Only do this task once Task 10 visual QA passes (renders are better than the previous output).

- [ ] **Step 1: Delete gen_sasha_body.py**

```powershell
Remove-Item pipeline/gen_sasha_body.py
```

- [ ] **Step 2: Run tests to confirm no test imports it**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all pass. If any test imports `gen_sasha_body`, update it to import from `gen_humanoid_template` instead.

- [ ] **Step 3: Update CLAUDE.md fast rebuild shortcut**

Find the fast rebuild block and replace `gen_sasha_body.py` line with `gen_humanoid_template.py`:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 4: Update CHANGELOG.md**

Add one line:
```
- Replace gen_sasha_body.py with gen_humanoid_template.py; fix EEVEE→Workbench renderer; fix GP v3 fill pipeline; add side/quarter view geometry [<commit-hash>] 2026-05-06
```

- [ ] **Step 5: Final test suite run**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all pass.

- [ ] **Step 6: Commit**

```powershell
git add -A
git commit -m "chore: retire gen_sasha_body.py, update CLAUDE.md and CHANGELOG for pipeline redesign"
```
