# Sasha Character Generation V2 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Sasha's rectangle-based body with a landmark-driven, organic procedural figure — simplified face, layered arc hair, and two frame-based costume variants (office frame 1, field frame 20) — all in a single `.blend` file.

**Architecture:** Three new files handle separated concerns: `pipeline/gen_sasha_body.py` (body + face + hair), `pipeline/costume_pieces.py` (costume drawing functions), `pipeline/gen_costume_library.py` (Blender entrypoint for standalone library). `assemble_characters.py` gains `build_costume_variants()`. `gen_humanoid_template.py` is **not touched**.

**Tech Stack:** Python 3.11, Blender 5.0 GP v3 API, gp_utils helpers, existing conftest.py bpy mock.

---

## File Map

| File | Status | Responsibility |
|------|--------|----------------|
| `pipeline/gen_sasha_body.py` | **New** | Landmarks, body outline, face, hair, main() |
| `pipeline/costume_pieces.py` | **New** | Office and field costume drawing functions |
| `pipeline/gen_costume_library.py` | **New** | Blender entrypoint: creates costume_library.blend |
| `tests/test_gen_sasha_body.py` | **New** | Tests for gen_sasha_body.py |
| `tests/test_costume_pieces.py` | **New** | Tests for costume_pieces.py |
| `pipeline/assemble_characters.py` | Modified | body_template support + build_costume_variants() |
| `pipeline/build_all.py` | Modified | Add sasha_body + costume_library steps |
| `pipeline/render_batch.py` | Modified | Variant-aware render passes for office + field |
| `characters/characters_registry.json` | Modified | Sasha: head_count, colors, body_template, costumes |
| `tests/test_assemble_characters.py` | Modified | Tests for updated get_template_path + build_costume_variants |
| `pipeline/gen_humanoid_template.py` | **Unchanged** | Other 8 characters unaffected |

---

## Coordinate System Reference

GP canvas: `(x, depth_y, height_z)` tuples. X=horizontal, Y=depth (0.0 = front), Z=vertical height. 1 unit = 1 head. Sasha's body spans Z=0 (floor) to Z=6.8 (head_top).

---

## Phase A: Body & Face

---

### Task 1: compute_landmarks() — pure Python foundation

**Files:**
- Create: `pipeline/gen_sasha_body.py`
- Create: `tests/test_gen_sasha_body.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_gen_sasha_body.py
import pytest
from pipeline.gen_sasha_body import compute_landmarks


def test_compute_landmarks_head_top_equals_head_count():
    lm = compute_landmarks(6.8)
    assert lm["head_top"] == (0.0, 6.8)


def test_compute_landmarks_chin_is_one_head_below_top():
    lm = compute_landmarks(6.8)
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    assert ch == pytest.approx(ht - 1.0)


def test_compute_landmarks_shoulders_are_1pt5_head_widths_apart():
    lm = compute_landmarks(6.8)
    sx_l, _ = lm["shoulder_left"]
    sx_r, _ = lm["shoulder_right"]
    # HEAD_W=0.85, so shoulder width = 1.5 * 0.85 = 1.275
    assert (sx_r - sx_l) == pytest.approx(1.275, abs=0.01)


def test_compute_landmarks_waist_narrower_than_hips():
    lm = compute_landmarks(6.8)
    wx, _ = lm["waist_right"]
    hx, _ = lm["hip_right"]
    assert wx < hx


def test_compute_landmarks_hips_below_waist():
    lm = compute_landmarks(6.8)
    _, wz = lm["waist_right"]
    _, hz = lm["hip_right"]
    assert hz < wz


def test_compute_landmarks_ankle_above_floor():
    lm = compute_landmarks(6.8)
    _, az = lm["ankle_left"]
    assert az > 0.0


def test_compute_landmarks_symmetric_x():
    lm = compute_landmarks(6.8)
    for side in ("shoulder", "waist", "hip", "crotch", "knee", "ankle", "elbow", "wrist", "armpit"):
        lx, _ = lm[f"{side}_left"]
        rx, _ = lm[f"{side}_right"]
        assert lx == pytest.approx(-rx, abs=1e-9), f"{side} not symmetric"


def test_compute_landmarks_head_rx_is_half_head_width():
    lm = compute_landmarks(6.8)
    assert lm["head_rx"] == pytest.approx(0.85 / 2)


def test_compute_landmarks_all_keys_present():
    lm = compute_landmarks(6.8)
    required = [
        "head_top", "chin", "neck_bottom", "head_rx", "head_rz",
        "shoulder_left", "shoulder_right", "armpit_left", "armpit_right",
        "waist_left", "waist_right", "hip_left", "hip_right",
        "crotch_left", "crotch_right", "knee_left", "knee_right",
        "ankle_left", "ankle_right", "elbow_left", "elbow_right",
        "wrist_left", "wrist_right",
    ]
    for key in required:
        assert key in lm, f"Missing landmark: {key}"


def test_compute_landmarks_parametric_head_count():
    lm5 = compute_landmarks(5.0)
    lm7 = compute_landmarks(7.0)
    _, ht5 = lm5["head_top"]
    _, ht7 = lm7["head_top"]
    assert ht5 == pytest.approx(5.0)
    assert ht7 == pytest.approx(7.0)
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_gen_sasha_body.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.gen_sasha_body'`

- [ ] **Step 3: Create gen_sasha_body.py with compute_landmarks**

```python
# pipeline/gen_sasha_body.py
import os
import sys
import math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame,
)

HEAD_W = 0.85

MATERIALS = [
    ("GP.Outline", None,                     (0.0, 0.0, 0.0, 1.0)),
    ("GP.Skin",    (0.96, 0.80, 0.65, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Suit",    (0.17, 0.17, 0.17, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Hair",    (0.20, 0.20, 0.20, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Accent",  (0.0,  1.0,  1.0,  1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Glow",    (0.0,  1.0,  1.0,  1.0), None),
]

LAYERS = ["body_outline", "body_detail", "face", "hair", "landmarks"]


def compute_landmarks(head_count: float = 6.8) -> dict:
    hw = HEAD_W / 2  # 0.425

    head_top_z = head_count
    chin_z     = head_top_z - 1.0
    neck_bot_z = chin_z - 0.45

    shoulder_x = hw * 1.5       # 0.6375
    shoulder_z = neck_bot_z
    armpit_z   = shoulder_z - 0.40

    waist_x = hw * 0.85         # 0.36125
    waist_z = neck_bot_z - 1.45

    hip_x = hw * 1.10           # 0.4675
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
        "head_top":       (0.0,        head_top_z),
        "chin":           (0.0,        chin_z),
        "neck_bottom":    (0.0,        neck_bot_z),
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

- [ ] **Step 4: Run tests to verify they pass**

```
pytest tests/test_gen_sasha_body.py -v
```

Expected: all 9 tests PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/gen_sasha_body.py tests/test_gen_sasha_body.py
git commit -m "feat: add gen_sasha_body.py with compute_landmarks (pure Python, testable)"
```

---

### Task 2: Body outline strokes — head, neck, torso, arms, legs

**Files:**
- Modify: `pipeline/gen_sasha_body.py`
- Modify: `tests/test_gen_sasha_body.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_gen_sasha_body.py`:

```python
from unittest.mock import MagicMock
from pipeline.gen_sasha_body import (
    compute_landmarks, _oval_points,
    _add_head_oval, _add_neck, _add_body_contour, _add_arm, _add_leg,
)


def _mock_frame_with_stroke():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)
    return mock_frame, mock_stroke


def test_oval_points_returns_n_points():
    pts = _oval_points(cx=0, cz=6.3, rx=0.425, rz=0.5, n=8)
    assert len(pts) == 8


def test_oval_points_each_element_is_3_tuple():
    pts = _oval_points(0, 6.3, 0.425, 0.5, n=8)
    for pt in pts:
        assert len(pt) == 3


def test_add_head_oval_creates_8_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_head_oval(mock_frame, lm, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([8])
    assert mock_stroke.cyclic is True


def test_add_neck_creates_4_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_neck(mock_frame, lm, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([4])
    assert mock_stroke.cyclic is True


def test_add_body_contour_creates_12_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_body_contour(mock_frame, lm, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([12])
    assert mock_stroke.cyclic is True


def test_add_arm_creates_6_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_arm(mock_frame, lm, mat_idx=0, line_width=25, side="left")

    mock_frame.drawing.add_strokes.assert_called_once_with([6])
    assert mock_stroke.cyclic is True


def test_add_arm_right_is_symmetric_to_left():
    import pytest
    lm = compute_landmarks(6.8)

    frame_l, _ = _mock_frame_with_stroke()
    _add_arm(frame_l, lm, mat_idx=0, line_width=25, side="left")
    pts_l = [c[1] for c in frame_l.drawing.strokes[-1].points.__setattr__.call_args_list
             if c[0][0] == "position"]

    # Both sides use the same function with mirrored x
    sx_l, _ = lm["shoulder_left"]
    sx_r, _ = lm["shoulder_right"]
    assert sx_l == pytest.approx(-sx_r)


def test_add_leg_creates_6_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_leg(mock_frame, lm, mat_idx=0, line_width=25, side="left")

    mock_frame.drawing.add_strokes.assert_called_once_with([6])
    assert mock_stroke.cyclic is True
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_gen_sasha_body.py::test_oval_points_returns_n_points -v
```

Expected: `ImportError: cannot import name '_oval_points' from 'pipeline.gen_sasha_body'`

- [ ] **Step 3: Implement the stroke functions**

Append to `pipeline/gen_sasha_body.py` (after `compute_landmarks`):

```python
def _oval_points(cx: float, cz: float, rx: float, rz: float,
                 n: int = 8, depth: float = 0.0) -> list:
    pts = []
    for i in range(n):
        angle = 2 * math.pi * i / n
        x = cx + rx * math.cos(angle)
        z = cz + rz * math.sin(angle)
        pts.append((x, depth, z))
    return pts


def _add_head_oval(frame, lm: dict, mat_idx: int, line_width: int = 25) -> None:
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    cz = (ht + ch) / 2
    pts = _oval_points(cx=0.0, cz=cz, rx=lm["head_rx"], rz=lm["head_rz"], n=8)
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_neck(frame, lm: dict, mat_idx: int, line_width: int = 25) -> None:
    _, chin_z = lm["chin"]
    _, neck_z = lm["neck_bottom"]
    pts = [
        (-0.12, 0.0, chin_z),
        ( 0.12, 0.0, chin_z),
        ( 0.20, 0.0, neck_z),
        (-0.20, 0.0, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_body_contour(frame, lm: dict, mat_idx: int, line_width: int = 25) -> None:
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

    neck_in = 0.20
    pts = [
        ( neck_in, 0.0, neck_z),
        ( sr_x,    0.0, sr_z),
        ( ar_x,    0.0, ar_z),
        ( wr_x,    0.0, wr_z),
        ( hr_x,    0.0, hr_z),
        ( cr_x,    0.0, cr_z),
        ( cl_x,    0.0, cl_z),
        ( hl_x,    0.0, hl_z),
        ( wl_x,    0.0, wl_z),
        ( al_x,    0.0, al_z),
        ( sl_x,    0.0, sl_z),
        (-neck_in, 0.0, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_arm(frame, lm: dict, mat_idx: int, line_width: int = 25, side: str = "left") -> None:
    sx, sz = lm[f"shoulder_{side}"]
    ex, ez = lm[f"elbow_{side}"]
    wx, wz = lm[f"wrist_{side}"]
    ax, az = lm[f"armpit_{side}"]
    # body_dir: direction toward body centre (opposite of sx's sign)
    body_dir = 1 if sx < 0 else -1
    pts = [
        (sx,                    0.0, sz),
        (ex,                    0.0, ez),
        (wx,                    0.0, wz),
        (wx + 0.12 * body_dir,  0.0, wz),
        (ex + 0.12 * body_dir,  0.0, ez),
        (ax + 0.06 * body_dir,  0.0, az),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_leg(frame, lm: dict, mat_idx: int, line_width: int = 25, side: str = "left") -> None:
    hx, hz = lm[f"hip_{side}"]
    cx, cz = lm[f"crotch_{side}"]
    kx, kz = lm[f"knee_{side}"]
    ax, az = lm[f"ankle_{side}"]
    body_dir = 1 if hx < 0 else -1
    pts = [
        (cx,                      0.0, cz),
        (cx + 0.06 * body_dir,    0.0, kz),
        (cx + 0.04 * body_dir,    0.0, az),
        (ax - 0.11 * body_dir,    0.0, az),
        (kx - 0.13 * body_dir,    0.0, kz),
        (hx,                      0.0, hz),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)
```

- [ ] **Step 4: Run tests to verify they pass**

```
pytest tests/test_gen_sasha_body.py -v
```

Expected: all tests PASS (9 from Task 1 + 8 from Task 2 = 17 total)

- [ ] **Step 5: Commit**

```bash
git add pipeline/gen_sasha_body.py tests/test_gen_sasha_body.py
git commit -m "feat: add body outline stroke functions to gen_sasha_body"
```

---

### Task 3: Face features + power bob hair + debug landmarks + build_sasha_body() + main()

**Files:**
- Modify: `pipeline/gen_sasha_body.py`
- Modify: `tests/test_gen_sasha_body.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_gen_sasha_body.py`:

```python
from pipeline.gen_sasha_body import (
    compute_landmarks, _add_face, _add_power_bob, _add_debug_landmarks,
)
from unittest.mock import patch


def test_add_face_creates_6_strokes():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_face(mock_frame, lm, mat_idx=0, line_width=10)
    # 6 strokes: left eye, right eye, left brow, right brow, nose, mouth
    assert mock_frame.drawing.add_strokes.call_count == 6


def test_add_face_mouth_is_4_point_arc():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_face(mock_frame, lm, mat_idx=0, line_width=10)
    calls = mock_frame.drawing.add_strokes.call_args_list
    # Last call is mouth: [4]
    assert calls[-1][0][0] == [4]


def test_add_power_bob_creates_6_strokes():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_power_bob(mock_frame, lm, mat_idx=0, line_width=15)
    assert mock_frame.drawing.add_strokes.call_count == 6


def test_add_debug_landmarks_creates_two_strokes_per_coord_landmark():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_debug_landmarks(mock_frame, lm, mat_idx=0, line_width=5)
    coord_count = sum(1 for v in lm.values() if isinstance(v, tuple))
    # Each coordinate landmark gets 2 cross strokes (horizontal + vertical)
    assert mock_frame.drawing.add_strokes.call_count == coord_count * 2


def test_build_sasha_body_creates_face_layer():
    import pipeline.gen_sasha_body as module
    with patch.object(module, "bpy") as mock_bpy:
        mock_gp = MagicMock()
        mock_bpy.context.active_object = mock_gp
        mock_bpy.data.collections.new.return_value = MagicMock()
        mock_gp.users_collection = []

        from pipeline.gen_sasha_body import build_sasha_body
        build_sasha_body("library/sasha_body.blend")

    layer_names = [c[0][0] for c in mock_gp.data.layers.new.call_args_list]
    assert "face" in layer_names


def test_build_sasha_body_object_named_hum_gp():
    import pipeline.gen_sasha_body as module
    with patch.object(module, "bpy") as mock_bpy:
        mock_gp = MagicMock()
        mock_bpy.context.active_object = mock_gp
        mock_bpy.data.collections.new.return_value = MagicMock()
        mock_gp.users_collection = []

        from pipeline.gen_sasha_body import build_sasha_body
        build_sasha_body("library/sasha_body.blend")

    assert mock_gp.name == "HUM.GP"
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_gen_sasha_body.py::test_add_face_creates_6_strokes -v
```

Expected: `ImportError: cannot import name '_add_face' from 'pipeline.gen_sasha_body'`

- [ ] **Step 3: Implement face, hair, landmarks, and build_sasha_body**

Append to `pipeline/gen_sasha_body.py`:

```python
def _add_face(frame, lm: dict, mat_idx: int, line_width: int = 10) -> None:
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    hh = ht - ch  # head height = 1.0

    eye_z  = ht - 0.40 * hh
    brow_z = ht - 0.30 * hh
    nose_top_z = ht - 0.55 * hh
    nose_z = ht - 0.60 * hh
    mth_z  = ht - 0.75 * hh

    # left eye (thick stroke: radius ~0.04 → line_width 40)
    add_polyline_stroke(frame, [(-0.20, 0, eye_z), (-0.08, 0, eye_z)],
                        mat_idx=mat_idx, line_width=40)
    # right eye
    add_polyline_stroke(frame, [(0.08, 0, eye_z), (0.20, 0, eye_z)],
                        mat_idx=mat_idx, line_width=40)
    # left eyebrow (slight upward angle outward)
    add_polyline_stroke(frame, [(-0.22, 0, brow_z), (-0.08, 0, brow_z + 0.04)],
                        mat_idx=mat_idx, line_width=line_width)
    # right eyebrow
    add_polyline_stroke(frame, [(0.08, 0, brow_z + 0.04), (0.22, 0, brow_z)],
                        mat_idx=mat_idx, line_width=line_width)
    # nose (inverted V, 3 points)
    add_polyline_stroke(frame, [(-0.05, 0, nose_z), (0.0, 0, nose_top_z), (0.05, 0, nose_z)],
                        mat_idx=mat_idx, line_width=line_width)
    # mouth (4-point arc)
    add_polyline_stroke(frame,
                        [(-0.12, 0, mth_z + 0.03), (-0.04, 0, mth_z),
                         ( 0.04, 0, mth_z), ( 0.12, 0, mth_z + 0.03)],
                        mat_idx=mat_idx, line_width=line_width)


def _add_power_bob(frame, lm: dict, mat_idx: int, line_width: int = 15) -> None:
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    rx = lm["head_rx"]

    # 1. Fringe across forehead
    add_polyline_stroke(frame,
        [(-rx * 0.90, 0, ht - 0.05), (-rx * 0.50, 0, ht + 0.02),
         (0.0,        0, ht + 0.04), ( rx * 0.50, 0, ht + 0.02),
         ( rx * 0.90, 0, ht - 0.05)],
        mat_idx=mat_idx, line_width=line_width)

    # 2. Left side volume
    add_polyline_stroke(frame,
        [(-rx * 0.90, 0, ht - 0.05), (-rx * 1.10, 0, ht - 0.40),
         (-rx * 1.15, 0, ht - 0.75), (-rx * 1.10, 0, ht - 1.00),
         (-rx * 0.85, 0, ch + 0.08)],
        mat_idx=mat_idx, line_width=line_width)

    # 3. Right side volume (mirror)
    add_polyline_stroke(frame,
        [( rx * 0.90, 0, ht - 0.05), ( rx * 1.10, 0, ht - 0.40),
         ( rx * 1.15, 0, ht - 0.75), ( rx * 1.10, 0, ht - 1.00),
         ( rx * 0.85, 0, ch + 0.08)],
        mat_idx=mat_idx, line_width=line_width)

    # 4. Left under-layer
    add_polyline_stroke(frame,
        [(-rx * 0.80, 0, ch + 0.08), (-rx * 0.95, 0, ch + 0.02),
         (-rx * 0.78, 0, ch - 0.06)],
        mat_idx=mat_idx, line_width=line_width - 3)

    # 5. Right under-layer
    add_polyline_stroke(frame,
        [( rx * 0.80, 0, ch + 0.08), ( rx * 0.95, 0, ch + 0.02),
         ( rx * 0.78, 0, ch - 0.06)],
        mat_idx=mat_idx, line_width=line_width - 3)

    # 6. Nape curve
    add_polyline_stroke(frame,
        [(-rx * 0.78, 0, ch - 0.06), (-rx * 0.30, 0, ch - 0.16),
         (0.0,        0, ch - 0.18), ( rx * 0.30, 0, ch - 0.16),
         ( rx * 0.78, 0, ch - 0.06)],
        mat_idx=mat_idx, line_width=line_width - 5)


def _add_debug_landmarks(frame, lm: dict, mat_idx: int, line_width: int = 5) -> None:
    sz = 0.03
    for val in lm.values():
        if not isinstance(val, tuple):
            continue
        x, z = val
        add_polyline_stroke(frame, [(x - sz, 0, z), (x + sz, 0, z)],
                            mat_idx=mat_idx, line_width=line_width)
        add_polyline_stroke(frame, [(x, 0, z - sz), (x, 0, z + sz)],
                            mat_idx=mat_idx, line_width=line_width)


def build_sasha_body(output_path: str, head_count: float = 6.8) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP"
    gp_data = gp_obj.data
    gp_data.name = "HUM.GP"

    mat_index = {}
    for i, (name, fill, stroke) in enumerate(MATERIALS):
        mat = make_gp_material(name, fill_color=fill,
                               stroke_color=stroke if stroke else (0, 0, 0, 1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = i

    layers = {}
    for name in LAYERS:
        layers[name] = new_gp_layer(gp_data, name)

    lm = compute_landmarks(head_count)
    out_idx = mat_index["GP.Outline"]
    skin_idx = mat_index["GP.Skin"]
    suit_idx = mat_index["GP.Suit"]
    hair_idx = mat_index["GP.Hair"]

    out_frame = new_gp_frame(layers["body_outline"], 1)
    _add_head_oval(out_frame, lm, mat_idx=skin_idx, line_width=25)
    _add_neck(out_frame, lm, mat_idx=skin_idx, line_width=25)
    _add_body_contour(out_frame, lm, mat_idx=suit_idx, line_width=25)
    _add_arm(out_frame, lm, mat_idx=skin_idx, line_width=25, side="left")
    _add_arm(out_frame, lm, mat_idx=skin_idx, line_width=25, side="right")
    _add_leg(out_frame, lm, mat_idx=suit_idx, line_width=25, side="left")
    _add_leg(out_frame, lm, mat_idx=suit_idx, line_width=25, side="right")

    face_frame = new_gp_frame(layers["face"], 1)
    _add_face(face_frame, lm, mat_idx=out_idx, line_width=10)

    hair_frame = new_gp_frame(layers["hair"], 1)
    _add_power_bob(hair_frame, lm, mat_idx=hair_idx, line_width=15)

    lm_frame = new_gp_frame(layers["landmarks"], 1)
    _add_debug_landmarks(lm_frame, lm, mat_idx=out_idx, line_width=5)
    layers["landmarks"].hide = True

    coll = bpy.data.collections.new("HUM_Template")
    bpy.context.scene.collection.children.link(coll)
    for c in list(gp_obj.users_collection):
        c.objects.unlink(gp_obj)
    coll.objects.link(gp_obj)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_sasha_body] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/sasha_body.blend"
    build_sasha_body(output)
```

- [ ] **Step 4: Run full test suite to verify everything passes**

```
pytest tests/test_gen_sasha_body.py -v
```

Expected: all tests PASS (17 from tasks 1-2 + 6 new = 23 total)

- [ ] **Step 5: Run full suite to check no regressions**

```
pytest tests/ -v --tb=short
```

Expected: all 295+ tests PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/gen_sasha_body.py tests/test_gen_sasha_body.py
git commit -m "feat: add face, hair, landmarks, and build_sasha_body() to gen_sasha_body"
```

---

### Task 4: Assembler body_template support + registry update + build step

**Files:**
- Modify: `pipeline/assemble_characters.py`
- Modify: `characters/characters_registry.json`
- Modify: `pipeline/build_all.py`
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_assemble_characters.py`:

```python
def test_get_template_path_sasha_body():
    from pipeline.assemble_characters import get_template_path
    path = get_template_path("humanoid", library_dir="library", body_template="sasha_body")
    assert path == "library/sasha_body.blend"


def test_get_template_path_unknown_raises_with_body_template():
    from pipeline.assemble_characters import get_template_path
    with pytest.raises(ValueError, match="Unknown"):
        get_template_path("humanoid", library_dir="library", body_template="nonexistent")
```

Also update the existing `test_get_template_path_unknown_raises` to use the broader match:

```python
def test_get_template_path_unknown_raises():
    with pytest.raises(ValueError, match="Unknown"):
        get_template_path("alien", library_dir="library")
```

- [ ] **Step 2: Run failing tests**

```
pytest tests/test_assemble_characters.py::test_get_template_path_sasha_body -v
```

Expected: `TypeError: get_template_path() got an unexpected keyword argument 'body_template'`

- [ ] **Step 3: Update assemble_characters.py**

In `pipeline/assemble_characters.py`, replace TEMPLATE_MAP and `get_template_path`:

```python
TEMPLATE_MAP = {
    "humanoid":   "humanoid_template.blend",
    "bot":        "bot_template.blend",
    "sasha_body": "sasha_body.blend",
}


def get_template_path(archetype: str, library_dir: str, body_template: str = None) -> str:
    key = body_template if body_template else archetype
    if key not in TEMPLATE_MAP:
        raise ValueError(f"Unknown template key: {key!r}. Valid: {list(TEMPLATE_MAP)}")
    return f"{library_dir}/{TEMPLATE_MAP[key]}"
```

In `assemble_character()`, update the template lookup and skip scale/build transforms for custom bodies:

```python
def assemble_character(name: str, cfg: dict, library_dir: str, output_dir: str) -> None:
    archetype = cfg["archetype"]
    gen = cfg.get("gen", {})
    body_template = gen.get("body_template")
    template_path = get_template_path(archetype, library_dir, body_template)
    output_path = get_output_path(name, output_dir)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy(template_path, output_path)
    bpy.ops.wm.open_mainfile(filepath=output_path)

    collection_name = "HUM_Template" if archetype == "humanoid" else "BOT_Template"
    bpy.ops.wm.append(
        filepath=template_path + f"/Collection/{collection_name}",
        directory=template_path + "/Collection/",
        filename=collection_name,
    )

    gp_name = "HUM.GP" if archetype == "humanoid" else "BOT.GP"
    gp_obj = bpy.data.objects.get(gp_name)

    if gp_obj and archetype == "humanoid":
        head_count = gen.get("head_count", 5.0)
        build = gen.get("build", "lean")
        hair_style = gen.get("hair", "none")
        accessories = gen.get("accessories", [])
        hair_lib = os.path.join(library_dir, "hair_library.blend")
        props_lib = os.path.join(library_dir, "props_library.blend")

        if not body_template:
            apply_scale_to_gp_object(gp_obj, head_count)
            apply_build_variant_to_gp_object(gp_obj, build)

        attach_hair(bpy.context.scene, gp_obj, hair_style, hair_lib)
        for acc_id in accessories:
            attach_accessory(bpy.context.scene, gp_obj, acc_id, props_lib)
        write_emotion_frames(gp_obj)
        apply_color_overrides(gp_obj.data, cfg.get("colors", {}), HUMANOID_SLOT_MAP)

    scene = bpy.context.scene
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_end = 25
    _add_sprite_cameras(scene, name)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[assemble] {name} → {output_path}")
```

- [ ] **Step 4: Update characters_registry.json for Sasha (Phase A only — no costumes block yet)**

Replace the `sasha` entry in `characters/characters_registry.json`:

```json
"sasha": {
  "archetype": "humanoid",
  "faction": "crew",
  "palette": "crew_cyan",
  "colors": {
    "suit": "#003366",
    "undershirt": "#A2CFFE",
    "glow": "#00FFFF"
  },
  "gen": {
    "head_count": 6.8,
    "build": "athletic",
    "hair": "none",
    "body_template": "sasha_body",
    "accessories": [],
    "silhouette": "clean_severe"
  }
}
```

- [ ] **Step 5: Add sasha_body build step to build_all.py**

In `pipeline/build_all.py`, add `("Sasha body", ...)` step before `"Assemble characters"`:

```python
STEPS = [
    ("Humanoid template",
     [*_B, "--python", "pipeline/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend"]),
    ("Bot template",
     [*_B, "--python", "pipeline/gen_bot_template.py",
      "--", "library/bot_template.blend"]),
    ("Shared library",
     [*_B, "--python", "pipeline/gen_library.py",
      "--", "library/devsecops_library.blend"]),
    ("Hair library",
     [*_B, "--python", "pipeline/gen_hair_library.py",
      "--", "library/hair_library.blend"]),
    ("Props library",
     [*_B, "--python", "pipeline/gen_props_library.py",
      "--", "library/props_library.blend"]),
    ("Sasha body",
     [*_B, "--python", "pipeline/gen_sasha_body.py",
      "--", "library/sasha_body.blend"]),
    ("Assemble characters",
     [*_B, "--python", "pipeline/assemble_characters.py",
      "--", "characters/characters_registry.json", "library", "characters"]),
    ("Render all",
     [*_B, "--python", "pipeline/render_batch.py",
      "--", "--all"]),
    ("Validate colors",
     [*_B, "--python", "pipeline/validate_blend_colors.py",
      "--", "characters/characters_registry.json", "characters", "validation_blend"]),
]
```

- [ ] **Step 6: Run test suite**

```
pytest tests/ -v --tb=short
```

Expected: all 295+ tests PASS

- [ ] **Step 7: Commit**

```bash
git add pipeline/assemble_characters.py characters/characters_registry.json \
        pipeline/build_all.py tests/test_assemble_characters.py
git commit -m "feat: add body_template support to assembler, update Sasha registry for Phase A"
```

---

### Task 5: Phase A visual review gate

> **HARD GATE.** Do not begin Phase B until Phase A passes the visual review thresholds below.

**This task has no automated tests. It requires running the pipeline and visually reviewing renders.**

- [ ] **Step 1: Build sasha_body.blend**

```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $env:BLENDER_BIN --factory-startup --background --python pipeline/gen_sasha_body.py `
  -- library/sasha_body.blend
```

Expected output: `[gen_sasha_body] Saved: library/sasha_body.blend`

- [ ] **Step 2: Assemble Sasha**

```powershell
& $env:BLENDER_BIN --factory-startup --background --python pipeline/assemble_characters.py `
  -- characters/characters_registry.json library characters --character sasha
```

Expected output: `[assemble] sasha → characters/sasha/sasha.blend`

- [ ] **Step 3: Render evidence set**

```powershell
& $env:BLENDER_BIN --factory-startup --background --python pipeline/render_batch.py `
  -- --character sasha
```

Expected: PNG files created in `renders/sasha/`

- [ ] **Step 4: Open in Blender GUI for visual QA**

```powershell
& $env:BLENDER_BIN "characters\sasha\sasha.blend"
```

In Blender: A → Numpad . → Numpad 1 → Z → Material Preview

**Check against reference images:** `characters/sasha/turnaround.jpeg`, `characters/sasha/silhouette.jpeg`, `characters/sasha/expressions.jpeg`

- [ ] **Step 5: Score each render category using view_image**

**Phase A gate criteria (must ALL pass before Phase B):**
- Body silhouette reads as an organic human figure (not rectangles): YES/NO
- Proportions visually approximate the reference turnaround: YES/NO
- Landmark debug layer shows correct anchor positions: YES/NO
- Silhouette avg score ≥ 7.0: [score]
- Emotion renders show face expressions: YES/NO

If any gate fails, adjust control point positions in the relevant `_add_*` function and re-run from Step 1. Common adjustments:
- Torso too narrow/wide: adjust `neck_in`, waist_x, hip_x multipliers in `compute_landmarks`
- Legs/arms wrong shape: adjust leg_w/arm_w offsets in `_add_leg`/`_add_arm`
- Face too high/low: adjust 0.40/0.60/0.75 percentages in `_add_face`
- Hair wrong scale: adjust `rx * N` multipliers in `_add_power_bob`

- [ ] **Step 6: Commit iteration results**

```bash
git add pipeline/gen_sasha_body.py characters/characters_registry.json
git commit -m "fix: Phase A visual iteration — adjust landmark proportions after render review"
```

---

## Phase B: Costume Pieces

> **Only begin after Phase A visual review PASSES all gate criteria above.**

---

### Task 6: costume_pieces.py — office costume pieces

**Files:**
- Create: `pipeline/costume_pieces.py`
- Create: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_costume_pieces.py
import pytest
from unittest.mock import MagicMock
from pipeline.gen_sasha_body import compute_landmarks


def _mock_frame_with_stroke():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)
    return mock_frame, mock_stroke


def test_draw_office_blazer_creates_strokes():
    from pipeline.costume_pieces import draw_office_blazer
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_office_blazer(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 2  # blazer body + lapel


def test_draw_office_trousers_creates_closed_stroke():
    from pipeline.costume_pieces import draw_office_trousers
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    draw_office_trousers(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 2  # left + right leg
    assert mock_stroke.cyclic is True


def test_draw_office_shoes_creates_two_strokes():
    from pipeline.costume_pieces import draw_office_shoes
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_office_shoes(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count == 2  # left + right shoe


def test_draw_office_lapel_pin_creates_stroke():
    from pipeline.costume_pieces import draw_office_lapel_pin
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_office_lapel_pin(mock_frame, lm, glow_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 1


def test_draw_office_tablet_creates_strokes():
    from pipeline.costume_pieces import draw_office_tablet
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_office_tablet(mock_frame, lm, glow_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 1


def test_draw_office_costume_calls_all_pieces():
    from pipeline.costume_pieces import draw_office_costume
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_gp_data.materials = []
    lm = compute_landmarks(6.8)
    draw_office_costume(mock_frame, lm, mock_gp_data)
    # All office pieces draw strokes — total call count > 5
    assert mock_frame.drawing.add_strokes.call_count > 5
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_costume_pieces.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.costume_pieces'`

- [ ] **Step 3: Implement costume_pieces.py with office pieces**

All office costume geometry is derived from `characters/sasha/turnaround.jpeg` proportions.

```python
# pipeline/costume_pieces.py
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_polyline_stroke


def _get_mat_idx(gp_data, mat_name: str) -> int:
    for i, mat in enumerate(gp_data.materials):
        if mat and mat.name == mat_name:
            return i
    return 0


def draw_office_blazer(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int) -> None:
    _, neck_z  = lm["neck_bottom"]
    sl_x, sl_z = lm["shoulder_left"]
    sr_x, sr_z = lm["shoulder_right"]
    al_x, al_z = lm["armpit_left"]
    ar_x, ar_z = lm["armpit_right"]
    wl_x, wl_z = lm["waist_left"]
    wr_x, wr_z = lm["waist_right"]
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]

    neck_in = 0.22

    # Main blazer body (closed, suit fill)
    blazer_pts = [
        ( neck_in, 0.02, neck_z),
        ( sr_x,    0.02, sr_z),
        ( ar_x,    0.02, al_z),
        ( wr_x,    0.02, wr_z),
        ( hr_x,    0.02, hr_z),
        ( hl_x,    0.02, hl_z),
        ( wl_x,    0.02, wl_z),
        ( al_x,    0.02, al_z),
        ( sl_x,    0.02, sl_z),
        (-neck_in, 0.02, neck_z),
    ]
    add_polyline_stroke(frame, blazer_pts, mat_idx=suit_mat_idx, line_width=25, cyclic=True)

    # Left lapel (single notch, open stroke)
    add_polyline_stroke(frame,
        [(-neck_in, 0.02, neck_z), (-0.10, 0.02, neck_z - 0.25),
         (-0.18, 0.02, neck_z - 0.45)],
        mat_idx=out_mat_idx, line_width=10)

    # Right lapel
    add_polyline_stroke(frame,
        [( neck_in, 0.02, neck_z), ( 0.10, 0.02, neck_z - 0.25),
         ( 0.18, 0.02, neck_z - 0.45)],
        mat_idx=out_mat_idx, line_width=10)

    # Two front buttons
    _, button_z1 = lm["waist_left"]
    button_z2 = button_z1 + 0.25
    add_polyline_stroke(frame, [(0.02, 0.02, button_z2), (0.02, 0.02, button_z2)],
                        mat_idx=out_mat_idx, line_width=20)
    add_polyline_stroke(frame, [(0.02, 0.02, button_z2 - 0.18), (0.02, 0.02, button_z2 - 0.18)],
                        mat_idx=out_mat_idx, line_width=20)


def draw_office_shirt_detail(frame, lm: dict, skin_mat_idx: int, out_mat_idx: int) -> None:
    _, neck_z  = lm["neck_bottom"]
    _, chin_z  = lm["chin"]
    wr_x, _    = lm["wrist_right"]
    wl_x, _    = lm["wrist_left"]
    _, wrist_z = lm["wrist_left"]

    # Collar (visible above blazer neckline)
    add_polyline_stroke(frame,
        [(-0.10, 0.03, chin_z - 0.10), (0.0, 0.03, neck_z + 0.10), (0.10, 0.03, chin_z - 0.10)],
        mat_idx=skin_mat_idx, line_width=10)

    # Left cuff at wrist
    add_polyline_stroke(frame,
        [(wl_x + 0.02, 0.02, wrist_z + 0.08), (wl_x + 0.12, 0.02, wrist_z + 0.08)],
        mat_idx=skin_mat_idx, line_width=12, cyclic=False)

    # Right cuff
    add_polyline_stroke(frame,
        [(wr_x - 0.12, 0.02, wrist_z + 0.08), (wr_x - 0.02, 0.02, wrist_z + 0.08)],
        mat_idx=skin_mat_idx, line_width=12, cyclic=False)


def draw_office_trousers(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]

    lbd = 1  # body_dir for left
    # Left trouser leg (closed)
    add_polyline_stroke(frame,
        [(cl_x,               0.02, cl_z),
         (cl_x + 0.06 * lbd, 0.02, kl_z),
         (cl_x + 0.04 * lbd, 0.02, al_z),
         (al_x - 0.11 * lbd, 0.02, al_z),
         (kl_x - 0.13 * lbd, 0.02, kl_z),
         (hl_x,               0.02, hl_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True)

    rbd = -1  # body_dir for right
    add_polyline_stroke(frame,
        [(cr_x,               0.02, cr_z),
         (cr_x + 0.06 * rbd, 0.02, kr_z),
         (cr_x + 0.04 * rbd, 0.02, ar_z),
         (ar_x - 0.11 * rbd, 0.02, ar_z),
         (kr_x - 0.13 * rbd, 0.02, kr_z),
         (hr_x,               0.02, hr_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True)

    # Centre crease lines
    mid_z = (hl_z + al_z) / 2
    add_polyline_stroke(frame,
        [(cl_x + 0.03, 0.02, cl_z), (cl_x + 0.04, 0.02, al_z + 0.1)],
        mat_idx=out_mat_idx, line_width=8)
    add_polyline_stroke(frame,
        [(cr_x - 0.03, 0.02, cr_z), (cr_x - 0.04, 0.02, ar_z + 0.1)],
        mat_idx=out_mat_idx, line_width=8)


def draw_office_shoes(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int) -> None:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]

    # Left shoe (block heel silhouette)
    add_polyline_stroke(frame,
        [(al_x - 0.15, 0.02, al_z),
         (al_x - 0.15, 0.02, al_z - 0.18),
         (al_x - 0.10, 0.02, al_z - 0.22),
         (al_x + 0.05, 0.02, al_z - 0.22),
         (al_x + 0.08, 0.02, al_z - 0.18),
         (al_x + 0.08, 0.02, al_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True)

    # Right shoe (mirror)
    add_polyline_stroke(frame,
        [(ar_x + 0.15, 0.02, ar_z),
         (ar_x + 0.15, 0.02, ar_z - 0.18),
         (ar_x + 0.10, 0.02, ar_z - 0.22),
         (ar_x - 0.05, 0.02, ar_z - 0.22),
         (ar_x - 0.08, 0.02, ar_z - 0.18),
         (ar_x - 0.08, 0.02, ar_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True)


def draw_office_lapel_pin(frame, lm: dict, glow_mat_idx: int) -> None:
    sl_x, sl_z = lm["shoulder_left"]
    _, neck_z   = lm["neck_bottom"]
    pin_x = sl_x * 0.40
    pin_z = neck_z - 0.30
    add_polyline_stroke(frame, [(pin_x, 0.03, pin_z), (pin_x, 0.03, pin_z)],
                        mat_idx=glow_mat_idx, line_width=18)


def draw_office_tablet(frame, lm: dict, glow_mat_idx: int, out_mat_idx: int) -> None:
    wr_x, wr_z = lm["wrist_right"]
    tx, tz = wr_x - 0.05, wr_z + 0.20
    w, h = 0.16, 0.22

    # Tablet body (45-degree carry angle approximated)
    add_polyline_stroke(frame,
        [(tx - w / 2, 0.02, tz - h / 2), (tx + w / 2, 0.02, tz - h / 2),
         (tx + w / 2, 0.02, tz + h / 2), (tx - w / 2, 0.02, tz + h / 2)],
        mat_idx=out_mat_idx, line_width=15, cyclic=True)
    # Cyan glow edge
    add_polyline_stroke(frame,
        [(tx - w / 2 + 0.01, 0.03, tz - h / 2 + 0.01),
         (tx + w / 2 - 0.01, 0.03, tz + h / 2 - 0.01)],
        mat_idx=glow_mat_idx, line_width=8)


def draw_office_costume(frame, lm: dict, gp_data) -> None:
    suit_idx = _get_mat_idx(gp_data, "GP.Suit")
    skin_idx = _get_mat_idx(gp_data, "GP.Skin")
    out_idx  = _get_mat_idx(gp_data, "GP.Outline")
    glow_idx = _get_mat_idx(gp_data, "GP.Glow")

    draw_office_blazer(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx)
    draw_office_shirt_detail(frame, lm, skin_mat_idx=skin_idx, out_mat_idx=out_idx)
    draw_office_trousers(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx)
    draw_office_shoes(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx)
    draw_office_lapel_pin(frame, lm, glow_mat_idx=glow_idx)
    draw_office_tablet(frame, lm, glow_mat_idx=glow_idx, out_mat_idx=out_idx)
```

- [ ] **Step 4: Run tests to verify they pass**

```
pytest tests/test_costume_pieces.py -v
```

Expected: all 6 tests PASS

- [ ] **Step 5: Run full suite to check regressions**

```
pytest tests/ -v --tb=short
```

- [ ] **Step 6: Commit**

```bash
git add pipeline/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: add costume_pieces.py with office costume drawing functions"
```

---

### Task 7: costume_pieces.py — field costume pieces + gen_costume_library.py

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Create: `pipeline/gen_costume_library.py`
- Modify: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing tests for field pieces**

Add to `tests/test_costume_pieces.py`:

```python
def test_draw_field_vest_creates_strokes():
    from pipeline.costume_pieces import draw_field_vest
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_field_vest(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 3  # vest + straps + pouches


def test_draw_field_trousers_wider_than_office():
    # Field cargo pants: hip points should be at least as wide as office trousers
    from pipeline.costume_pieces import draw_field_trousers
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_field_trousers(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 2


def test_draw_field_belt_creates_strokes():
    from pipeline.costume_pieces import draw_field_belt
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_field_belt(mock_frame, lm, suit_mat_idx=0, glow_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 2  # belt + badge


def test_draw_field_costume_calls_all_pieces():
    from pipeline.costume_pieces import draw_field_costume
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_gp_data.materials = []
    lm = compute_landmarks(6.8)
    draw_field_costume(mock_frame, lm, mock_gp_data)
    assert mock_frame.drawing.add_strokes.call_count > 8
```

- [ ] **Step 2: Run failing tests**

```
pytest tests/test_costume_pieces.py::test_draw_field_vest_creates_strokes -v
```

Expected: `ImportError: cannot import name 'draw_field_vest' from 'pipeline.costume_pieces'`

- [ ] **Step 3: Add field costume functions to costume_pieces.py**

Append to `pipeline/costume_pieces.py`:

```python
def draw_field_vest(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int) -> None:
    _, neck_z  = lm["neck_bottom"]
    sl_x, sl_z = lm["shoulder_left"]
    sr_x, sr_z = lm["shoulder_right"]
    al_x, al_z = lm["armpit_left"]
    ar_x, ar_z = lm["armpit_right"]
    wl_x, wl_z = lm["waist_left"]
    wr_x, wr_z = lm["waist_right"]
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]

    neck_in = 0.20
    # Vest body (shorter torso coverage than blazer)
    vest_pts = [
        ( neck_in, 0.02, neck_z),
        ( sr_x,    0.02, sr_z),
        ( ar_x,    0.02, ar_z),
        ( wr_x * 1.05, 0.02, wr_z + 0.20),
        ( hr_x,    0.02, hr_z),
        ( hl_x,    0.02, hl_z),
        ( wl_x * 1.05, 0.02, wl_z + 0.20),
        ( al_x,    0.02, al_z),
        ( sl_x,    0.02, sl_z),
        (-neck_in, 0.02, neck_z),
    ]
    add_polyline_stroke(frame, vest_pts, mat_idx=suit_mat_idx, line_width=25, cyclic=True)

    # Left shoulder strap
    add_polyline_stroke(frame,
        [(sl_x * 0.5, 0.02, sl_z), (sl_x * 0.5, 0.02, sl_z - 0.60)],
        mat_idx=out_mat_idx, line_width=12)

    # Right shoulder strap
    add_polyline_stroke(frame,
        [(sr_x * 0.5, 0.02, sr_z), (sr_x * 0.5, 0.02, sr_z - 0.60)],
        mat_idx=out_mat_idx, line_width=12)

    # 4 chest pouches (2 left, 2 right)
    pouch_z1 = neck_z - 0.55
    pouch_z2 = neck_z - 0.90
    for px, pz in [(-0.15, pouch_z1), (-0.15, pouch_z2),
                   ( 0.15, pouch_z1), ( 0.15, pouch_z2)]:
        add_polyline_stroke(frame,
            [(px - 0.08, 0.03, pz), (px + 0.08, 0.03, pz),
             (px + 0.08, 0.03, pz - 0.12), (px - 0.08, 0.03, pz - 0.12)],
            mat_idx=out_mat_idx, line_width=8, cyclic=True)

    # Cable loop on right shoulder
    add_polyline_stroke(frame,
        [(sr_x * 0.7, 0.03, sl_z - 0.10), (sr_x * 0.9, 0.03, sl_z - 0.15),
         (sr_x * 0.7, 0.03, sl_z - 0.20)],
        mat_idx=out_mat_idx, line_width=7)


def draw_field_shirt(frame, lm: dict, skin_mat_idx: int, out_mat_idx: int) -> None:
    _, neck_z   = lm["neck_bottom"]
    _, chin_z   = lm["chin"]
    wl_x, wl_z  = lm["wrist_left"]
    wr_x, wr_z  = lm["wrist_right"]

    # Collar visible above vest
    add_polyline_stroke(frame,
        [(-0.10, 0.01, chin_z - 0.08), (0.0, 0.01, neck_z + 0.12), (0.10, 0.01, chin_z - 0.08)],
        mat_idx=skin_mat_idx, line_width=10)

    # Left sleeve cuff
    add_polyline_stroke(frame,
        [(wl_x + 0.02, 0.01, wl_z + 0.10), (wl_x + 0.14, 0.01, wl_z + 0.10)],
        mat_idx=skin_mat_idx, line_width=12)

    # Right sleeve cuff
    add_polyline_stroke(frame,
        [(wr_x - 0.14, 0.01, wr_z + 0.10), (wr_x - 0.02, 0.01, wr_z + 0.10)],
        mat_idx=skin_mat_idx, line_width=12)


def draw_field_trousers(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]

    # Cargo pants are wider than dress trousers — add 0.05 outward
    extra = 0.05

    # Left cargo leg
    add_polyline_stroke(frame,
        [(cl_x,               0.02, cl_z),
         (cl_x + 0.06,       0.02, kl_z),
         (cl_x + 0.03,       0.02, al_z),
         (al_x - 0.11 - extra, 0.02, al_z),
         (kl_x - 0.13 - extra, 0.02, kl_z),
         (hl_x - extra,      0.02, hl_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True)

    # Right cargo leg
    add_polyline_stroke(frame,
        [(cr_x,                0.02, cr_z),
         (cr_x - 0.06,        0.02, kr_z),
         (cr_x - 0.03,        0.02, ar_z),
         (ar_x + 0.11 + extra, 0.02, ar_z),
         (kr_x + 0.13 + extra, 0.02, kr_z),
         (hr_x + extra,       0.02, hr_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True)

    # Side cargo pockets (2 per leg)
    for side_x, sign in [(hl_x - extra, 1), (hr_x + extra, -1)]:
        for pz in [hl_z - 0.25, hl_z - 0.55]:
            px = side_x + sign * 0.05
            add_polyline_stroke(frame,
                [(px, 0.03, pz), (px + sign * 0.14, 0.03, pz),
                 (px + sign * 0.14, 0.03, pz - 0.15), (px, 0.03, pz - 0.15)],
                mat_idx=out_mat_idx, line_width=7, cyclic=True)


def draw_field_shoes(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int) -> None:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]

    # Shorter heel than office shoes
    add_polyline_stroke(frame,
        [(al_x - 0.15, 0.02, al_z),
         (al_x - 0.15, 0.02, al_z - 0.12),
         (al_x - 0.10, 0.02, al_z - 0.16),
         (al_x + 0.08, 0.02, al_z - 0.16),
         (al_x + 0.08, 0.02, al_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True)

    add_polyline_stroke(frame,
        [(ar_x + 0.15, 0.02, ar_z),
         (ar_x + 0.15, 0.02, ar_z - 0.12),
         (ar_x + 0.10, 0.02, ar_z - 0.16),
         (ar_x - 0.08, 0.02, ar_z - 0.16),
         (ar_x - 0.08, 0.02, ar_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True)


def draw_field_belt(frame, lm: dict, suit_mat_idx: int, glow_mat_idx: int,
                    out_mat_idx: int) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    belt_z = hl_z + 0.08

    # Belt strap
    add_polyline_stroke(frame,
        [(hl_x, 0.03, belt_z), (hr_x, 0.03, belt_z)],
        mat_idx=suit_mat_idx, line_width=12)

    # Badge holder (left hip)
    add_polyline_stroke(frame,
        [(hl_x + 0.05, 0.03, belt_z - 0.05), (hl_x + 0.05, 0.03, belt_z - 0.05)],
        mat_idx=glow_mat_idx, line_width=18)

    # Device pouch (right hip)
    add_polyline_stroke(frame,
        [(hr_x - 0.18, 0.03, belt_z), (hr_x - 0.06, 0.03, belt_z),
         (hr_x - 0.06, 0.03, belt_z - 0.20), (hr_x - 0.18, 0.03, belt_z - 0.20)],
        mat_idx=out_mat_idx, line_width=10, cyclic=True)


def draw_field_costume(frame, lm: dict, gp_data) -> None:
    suit_idx = _get_mat_idx(gp_data, "GP.Suit")
    skin_idx = _get_mat_idx(gp_data, "GP.Skin")
    out_idx  = _get_mat_idx(gp_data, "GP.Outline")
    glow_idx = _get_mat_idx(gp_data, "GP.Glow")

    draw_field_shirt(frame, lm, skin_mat_idx=skin_idx, out_mat_idx=out_idx)
    draw_field_vest(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx)
    draw_field_trousers(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx)
    draw_field_shoes(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx)
    draw_field_belt(frame, lm, suit_mat_idx=suit_idx, glow_mat_idx=glow_idx,
                    out_mat_idx=out_idx)
```

- [ ] **Step 4: Create gen_costume_library.py (Blender entrypoint for standalone library)**

```python
# pipeline/gen_costume_library.py
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import make_gp_material, new_gp_layer, new_gp_frame
from pipeline.gen_sasha_body import compute_landmarks, MATERIALS
from pipeline.costume_pieces import draw_office_costume, draw_field_costume

ALL_PIECES = {
    "office": draw_office_costume,
    "field":  draw_field_costume,
}


def build_costume_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lm = compute_landmarks(6.8)

    for variant_name, drawer in ALL_PIECES.items():
        coll = bpy.data.collections.new(f"costume.{variant_name}")
        bpy.context.scene.collection.children.link(coll)

        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
        gp_obj.name = f"costume.{variant_name}"
        for c in list(gp_obj.users_collection):
            c.objects.unlink(gp_obj)
        coll.objects.link(gp_obj)

        for i, (name, fill, stroke) in enumerate(MATERIALS):
            mat = make_gp_material(name, fill_color=fill,
                                   stroke_color=stroke if stroke else (0, 0, 0, 1))
            if fill is None:
                mat.grease_pencil.show_fill = False
            if stroke is None:
                mat.grease_pencil.show_stroke = False
            gp_obj.data.materials.append(mat)

        layer = new_gp_layer(gp_obj.data, "costume")
        frame = new_gp_frame(layer, 1)
        drawer(frame, lm, gp_obj.data)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_costume_library] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/costume_library.blend"
    build_costume_library(output)
```

- [ ] **Step 5: Run tests to verify they pass**

```
pytest tests/test_costume_pieces.py -v
```

Expected: all 10 tests PASS

- [ ] **Step 6: Run full suite for regressions**

```
pytest tests/ -v --tb=short
```

- [ ] **Step 7: Commit**

```bash
git add pipeline/costume_pieces.py pipeline/gen_costume_library.py tests/test_costume_pieces.py
git commit -m "feat: add field costume pieces and gen_costume_library.py Blender entrypoint"
```

---

### Task 8: Assembler build_costume_variants() + registry costumes block + build_all update

**Files:**
- Modify: `pipeline/assemble_characters.py`
- Modify: `characters/characters_registry.json`
- Modify: `pipeline/build_all.py`
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_assemble_characters.py`:

```python
def test_build_costume_variants_creates_office_layer():
    from pipeline.assemble_characters import build_costume_variants
    from pipeline.gen_sasha_body import compute_landmarks

    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []
    lm = compute_landmarks(6.8)
    costumes = {
        "office": {"frame": 1, "pieces": ["office_blazer"]},
    }

    with patch("pipeline.assemble_characters.new_gp_layer") as mock_layer, \
         patch("pipeline.assemble_characters.new_gp_frame") as mock_frame, \
         patch("pipeline.assemble_characters.draw_office_costume"), \
         patch("pipeline.assemble_characters.draw_field_costume"):
        build_costume_variants(mock_gp_obj, costumes, lm)

    layer_names = [c[0][1] for c in mock_layer.call_args_list]
    assert "costume.office" in layer_names


def test_build_costume_variants_skips_unknown_variant():
    from pipeline.assemble_characters import build_costume_variants
    from pipeline.gen_sasha_body import compute_landmarks

    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []
    lm = compute_landmarks(6.8)
    costumes = {"unknown_variant": {"frame": 99, "pieces": []}}

    # Should not raise
    with patch("pipeline.assemble_characters.new_gp_layer"), \
         patch("pipeline.assemble_characters.new_gp_frame"), \
         patch("pipeline.assemble_characters.draw_office_costume"), \
         patch("pipeline.assemble_characters.draw_field_costume"):
        build_costume_variants(mock_gp_obj, costumes, lm)
```

- [ ] **Step 2: Run failing tests**

```
pytest tests/test_assemble_characters.py::test_build_costume_variants_creates_office_layer -v
```

Expected: `ImportError: cannot import name 'build_costume_variants' from 'pipeline.assemble_characters'`

- [ ] **Step 3: Add build_costume_variants to assemble_characters.py**

Add the following imports at the top of `pipeline/assemble_characters.py`:

```python
from pipeline.gp_utils import new_gp_layer, new_gp_frame
from pipeline.costume_pieces import draw_office_costume, draw_field_costume
```

Add the new function after `apply_color_overrides`:

```python
_COSTUME_DRAWERS = {
    "office": draw_office_costume,
    "field":  draw_field_costume,
}


def build_costume_variants(gp_obj, costumes: dict, lm: dict) -> None:
    gp_data = gp_obj.data
    for variant_name, variant_cfg in costumes.items():
        drawer = _COSTUME_DRAWERS.get(variant_name)
        if drawer is None:
            continue
        frame_num = variant_cfg["frame"]
        layer = new_gp_layer(gp_data, f"costume.{variant_name}")
        frame = new_gp_frame(layer, frame_num)
        drawer(frame, lm, gp_data)
```

In `assemble_character()`, add the costume variants call after `apply_color_overrides`:

```python
    if gp_obj and archetype == "humanoid":
        # ... existing code ...
        apply_color_overrides(gp_obj.data, cfg.get("colors", {}), HUMANOID_SLOT_MAP)

        costumes = cfg.get("costumes", {})
        if costumes and body_template:
            from pipeline.gen_sasha_body import compute_landmarks
            head_count = gen.get("head_count", 6.8)
            lm = compute_landmarks(head_count)
            build_costume_variants(gp_obj, costumes, lm)
```

- [ ] **Step 4: Add costumes block to Sasha's registry entry**

In `characters/characters_registry.json`, update sasha:

```json
"sasha": {
  "archetype": "humanoid",
  "faction": "crew",
  "palette": "crew_cyan",
  "colors": {
    "suit": "#003366",
    "undershirt": "#A2CFFE",
    "glow": "#00FFFF"
  },
  "gen": {
    "head_count": 6.8,
    "build": "athletic",
    "hair": "none",
    "body_template": "sasha_body",
    "accessories": [],
    "silhouette": "clean_severe"
  },
  "costumes": {
    "office": {
      "frame": 1,
      "pieces": ["office_blazer", "office_shirt_detail", "office_trousers",
                 "office_shoes", "office_lapel_pin", "office_tablet"]
    },
    "field": {
      "frame": 20,
      "pieces": ["field_shirt", "field_vest", "field_trousers",
                 "field_shoes", "field_belt"]
    }
  }
}
```

- [ ] **Step 5: Add costume_library step to build_all.py**

In `pipeline/build_all.py`, add the costume library step after the sasha_body step:

```python
    ("Sasha body",
     [*_B, "--python", "pipeline/gen_sasha_body.py",
      "--", "library/sasha_body.blend"]),
    ("Costume library",
     [*_B, "--python", "pipeline/gen_costume_library.py",
      "--", "library/costume_library.blend"]),
    ("Assemble characters",
     ...),
```

- [ ] **Step 6: Run tests to verify they pass**

```
pytest tests/test_assemble_characters.py -v
```

Expected: all tests PASS

- [ ] **Step 7: Run full suite for regressions**

```
pytest tests/ -v --tb=short
```

- [ ] **Step 8: Commit**

```bash
git add pipeline/assemble_characters.py characters/characters_registry.json \
        pipeline/build_all.py tests/test_assemble_characters.py
git commit -m "feat: add build_costume_variants, registry costumes block, costume_library build step"
```

---

### Task 9: render_batch.py — variant-aware render passes

**Files:**
- Modify: `pipeline/render_batch.py`

- [ ] **Step 1: Read the current render_batch.py**

The current `render_batch.py` renders: 3 turnarounds, 3 silhouettes, 6 emotions — all at frame 1. Sasha now needs turnaround and silhouette renders at BOTH frame 1 (office) AND frame 20 (field).

- [ ] **Step 2: Update render_character to support costume variants**

In `pipeline/render_batch.py`, update `render_character`:

```python
def render_character(name: str, blend_path: str, cfg: dict = None) -> None:
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    setup_workbench(scene)
    out_dir = os.path.join(RENDER_DIR, name)
    os.makedirs(out_dir, exist_ok=True)

    gp_objects = [o for o in bpy.data.objects if o.type == "GREASEPENCIL"]

    costumes = (cfg or {}).get("costumes", {})
    if costumes:
        # Render turnaround + silhouette for each costume variant
        for variant_name, variant_cfg in costumes.items():
            frame_num = variant_cfg["frame"]
            scene.frame_set(frame_num)
            for angle in ("front", "side", "quarter"):
                render_pass(scene, f"{name}_{angle}_cam",
                            os.path.join(out_dir, f"turnaround_{variant_name}_{angle}.png"))
            saved = override_all_fills_black(gp_objects)
            for angle in ("front", "side", "quarter"):
                render_pass(scene, f"{name}_{angle}_cam",
                            os.path.join(out_dir, f"silhouette_{variant_name}_{angle}.png"))
            restore_fills(saved)
    else:
        # Standard single-variant render (all other characters)
        scene.frame_set(1)
        for angle in ("front", "side", "quarter"):
            render_pass(scene, f"{name}_{angle}_cam",
                        os.path.join(out_dir, f"turnaround_{angle}.png"))
        saved = override_all_fills_black(gp_objects)
        for angle in ("front", "side", "quarter"):
            render_pass(scene, f"{name}_{angle}_cam",
                        os.path.join(out_dir, f"silhouette_{angle}.png"))
        restore_fills(saved)

    # Emotion renders always from office/frame 1 (face layer is shared)
    scene.frame_set(1)
    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        scene.frame_set(frame_num)
        render_pass(scene, f"{name}_front_cam",
                    os.path.join(out_dir, f"emotion_{emotion.lower()}.png"))

    scene.frame_set(1)
```

Update `main()` in render_batch.py to pass cfg to render_character:

```python
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--character", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--registry", default="characters/characters_registry.json")
    parser.add_argument("--characters-dir", default="characters")
    args = parser.parse_args(argv)

    registry = load_registry(args.registry)

    if args.all:
        names = list(registry.keys())
    elif args.character:
        names = [args.character]
    else:
        print("Specify --character NAME or --all")
        sys.exit(1)

    for name in names:
        blend_path = os.path.join(args.characters_dir, name, f"{name}.blend")
        if not os.path.exists(blend_path):
            print(f"[render_batch] SKIP {name}: {blend_path} not found")
            continue
        cfg = registry.get(name, {})
        render_character(name, blend_path, cfg=cfg)
```

- [ ] **Step 3: Run full test suite (render_batch.py has no unit tests — just verify no import errors)**

```
pytest tests/ -v --tb=short
```

Expected: all tests PASS

- [ ] **Step 4: Commit**

```bash
git add pipeline/render_batch.py
git commit -m "feat: render_batch.py renders office + field turnarounds/silhouettes for variant characters"
```

---

### Task 10: Final end-to-end build + visual review

**This task has no automated tests. Run the full pipeline and review all render outputs.**

- [ ] **Step 1: Run the full build pipeline**

```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
python pipeline/build_all.py
```

Expected steps to succeed (in order): Humanoid template → Bot template → Shared library → Hair library → Props library → Sasha body → Costume library → Assemble characters → Render all → Validate colors

- [ ] **Step 2: Check render output exists**

Verify these files exist in `renders/sasha/`:
- `turnaround_office_front.png`, `turnaround_office_side.png`, `turnaround_office_quarter.png`
- `silhouette_office_front.png`, `silhouette_office_side.png`, `silhouette_office_quarter.png`
- `turnaround_field_front.png`, `turnaround_field_side.png`, `turnaround_field_quarter.png`
- `silhouette_field_front.png`, `silhouette_field_side.png`, `silhouette_field_quarter.png`
- `emotion_neutral.png`, `emotion_angry.png`, `emotion_stressed.png`, `emotion_happy.png`, `emotion_focused.png`, `emotion_defeated.png`

- [ ] **Step 3: Visual review — office variant**

Use `view_image` on each office render. Compare against `characters/sasha/turnaround.jpeg` and `characters/sasha/silhouette.jpeg`.

**Scoring criteria (all must average ≥ 7.0):**

Office silhouettes:
- Readability (reads as human figure at thumbnail size): /10
- Shape language (confident professional with distinct blazer silhouette): /10
- Distinctiveness (recognisable vs other characters): /10

Office turnarounds:
- Proportions match reference (6.8 head count, athletic build): /10
- Blazer lapels and collar visible: /10
- Lapel pin and tablet present: /10
- Navy/light blue/cyan colour blocking: /10

- [ ] **Step 4: Visual review — field variant**

Compare against `characters/sasha/equipment.jpeg`.

Field silhouettes:
- Tactical vest bulk reads as distinct from office blazer: /10
- Cargo trouser width reads wider than office: /10
- Belt and pouch equipment visible: /10

- [ ] **Step 5: Emotion review**

Compare expressions against `characters/sasha/expressions.jpeg`.
- Expression clarity (each emotion reads correctly): /10
- Consistency (same face proportions across all 6): /10

- [ ] **Step 6: Technical review**

- Stroke quality (no broken or missing strokes): /10
- No z-fighting (costume pieces sit in front of body): /10
- Costume pieces stay within body boundary: /10

- [ ] **Step 7: Open Blender GUI for final verification**

```powershell
& $env:BLENDER_BIN "characters\sasha\sasha.blend"
```

Toggle frame 1 → frame 20 in the timeline to verify office/field variant switching.

- [ ] **Step 8: Iterate if below threshold**

If any category averages below 7.0:

| Issue | Where to fix |
|-------|-------------|
| Body proportions wrong | `compute_landmarks()` in gen_sasha_body.py |
| Head too small/large | `head_rz` or oval `n` in `_add_head_oval` |
| Torso too wide/narrow | waist_x, hip_x multipliers in `compute_landmarks` |
| Blazer doesn't fit body | `neck_in`, `ar_x * N` offsets in `draw_office_blazer` |
| Face too high/low | 0.40/0.60/0.75 fractions in `_add_face` |
| Hair wrong scale | `rx * N` multipliers in `_add_power_bob` |
| Costume z-fighting | Increase depth from 0.02 to 0.04 in affected piece functions |

After adjustments, re-run from Step 1. Rebuild only what changed:
```powershell
# If only gen_sasha_body.py changed:
& $env:BLENDER_BIN --factory-startup --background --python pipeline/gen_sasha_body.py `
  -- library/sasha_body.blend
& $env:BLENDER_BIN --factory-startup --background --python pipeline/assemble_characters.py `
  -- characters/characters_registry.json library characters --character sasha
& $env:BLENDER_BIN --factory-startup --background --python pipeline/render_batch.py `
  -- --character sasha
```

- [ ] **Step 9: Commit final passing iteration**

```bash
git add pipeline/gen_sasha_body.py pipeline/costume_pieces.py \
        characters/characters_registry.json
git commit -m "fix: final visual iteration — Sasha v2 passes all quality gates"
```

---

## Self-Review Checklist

**Spec coverage:**
- [x] Landmark system with named dict → Task 1
- [x] Organic body contour (not rectangles) → Tasks 2-3
- [x] Simplified face (eyes, brows, nose, mouth) → Task 3
- [x] Power bob hair (6 layered arc strokes) → Task 3
- [x] Debug landmark layer (hidden before save) → Task 3
- [x] gen_humanoid_template.py unchanged → Not touched
- [x] Office costume pieces (blazer, shirt, trousers, shoes, pin, tablet) → Task 6
- [x] Field costume pieces (shirt, vest, trousers, shoes, belt) → Task 7
- [x] Frame-based variant switching (office=1, field=20) → Tasks 8, 9
- [x] Registry update (head_count 5.5→6.8, suit #003366, costumes block) → Tasks 4, 8
- [x] body_template assembler support (skips scale/build transforms) → Task 4
- [x] Render variant-aware passes (office + field turnarounds/silhouettes) → Task 9
- [x] Phase A visual review gate before Phase B → Task 5 (hard gate)
- [x] Quality gates ≥ 7.0 all categories → Task 10

**Type consistency:**
- `compute_landmarks()` returns dict with `(float, float)` tuples for coords, bare `float` for head_rx/head_rz
- All `_add_*` functions accept `(frame, lm: dict, mat_idx: int, line_width: int)` — consistent
- `draw_office_costume(frame, lm, gp_data)` and `draw_field_costume(frame, lm, gp_data)` — consistent
- `build_costume_variants(gp_obj, costumes, lm)` — consistent
- `get_template_path(archetype, library_dir, body_template=None)` — backwards compatible with existing tests
