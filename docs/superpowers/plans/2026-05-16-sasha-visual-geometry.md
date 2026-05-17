# Sasha Visual Geometry Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the render-vs-reference gap on Sasha's front view by fixing three root-cause geometry bugs: hair invisibility, arms that end at the waist, and a coarse head outline.

**Architecture:** All changes are in `pipeline/gen_humanoid_template.py`. Three drawing functions get new coordinate geometry; one outline function gets two fixes. No registry changes, no assembler changes. The layer ordering (`fill.hair` below `fill.skin`) is correct — the bug is that `_fill_head` draws a full oval covering the entire head, so only the top 0.12 units of hair peek above the skin. Fix: narrow `_fill_head` to face area only (chin → hairline) so the hair bob shows at the crown and sides.

**Tech Stack:** Python 3.11, fake-bpy-module, Blender 5.0 Grease Pencil v3 stroke API

---

## Coordinate Reference (6.8 head count)

| Landmark | Z value |
|----------|---------|
| Head top (top) | 6.80 |
| Chin (chin_z) | 5.80 |
| Hairline (chin + 0.82) | 6.62 |
| Crown bob (chin + 1.12) | 6.92 |
| Neck bottom (neck_bot) | ~5.35 |
| Torso bottom (torso_bot) | ~3.55 |
| Arm currently ends at (torso_bot+0.3) | ~3.85 |
| Wrist Z (= hip_z) | ~3.40 |

HEAD_W/2 = 0.425 (head half-width). Bob currently ±0.42 — barely wider than head.

---

## Files Changed

| File | Change |
|------|--------|
| `pipeline/gen_humanoid_template.py` | `_fill_head`: face-only oval; `_fill_hair_bob`: wider pts; `_fill_arm`: extend to wrist; `_outline_front`: arm reaches wrist + smoother head oval |
| `tests/test_gen_humanoid_template.py` | 4 new geometry assertions |

---

## Task 1: Fix hair — narrow head fill, widen bob

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_fill_head` and `_fill_hair_bob`
- Test: `tests/test_gen_humanoid_template.py`

**Why this matters:** `fill.skin` renders on top of `fill.hair`. `_fill_head` currently draws a full oval from chin (5.80) to crown (6.80), completely covering the hair fill underneath. The bob is also only ±0.42 wide vs the head's ±0.425 — almost no protrusion. Result: only a 0.12-unit sliver at the very top is visible. Fix: limit the face skin oval to chin→hairline (5.80→6.62), and widen the bob to ±0.60 so hair shows at the crown AND cheeks.

- [ ] **Step 1: Write failing tests**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_head_stops_below_crown():
    from pipeline.gen_humanoid_template import _fill_head, compute_landmarks, HEAD_H
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(6.8)
    captured = []
    def capture(frame, pts, **kw):
        captured.extend(pts)
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_head(MagicMock(), lm, mat_idx=0)
    max_z = max(p[2] for p in captured)
    # Face oval must stop at or below hairline (chin + 0.90); should NOT reach crown (chin + 1.0)
    assert max_z <= lm["chin_z"] + HEAD_H * 0.90, (
        f"Head fill reaches z={max_z:.3f}, should stop at hairline (≤{lm['chin_z'] + HEAD_H * 0.90:.3f})"
    )


def test_fill_hair_bob_wider_than_head():
    from pipeline.gen_humanoid_template import _fill_hair_bob, compute_landmarks, HEAD_W
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(6.8)
    captured = []
    def capture(frame, pts, **kw):
        captured.extend(pts)
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_hair_bob(MagicMock(), lm, mat_idx=0)
    max_x = max(abs(p[0]) for p in captured)
    assert max_x > HEAD_W / 2 + 0.10, (
        f"Bob max_x={max_x:.3f} must be > {HEAD_W/2 + 0.10:.3f} to visibly frame the face"
    )
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_head_stops_below_crown tests/test_gen_humanoid_template.py::test_fill_hair_bob_wider_than_head -v
```

Expected: both FAIL (current fill_head reaches z≈6.80, bob max_x≈0.42).

- [ ] **Step 3: Implement — narrow `_fill_head` and widen `_fill_hair_bob`**

In `pipeline/gen_humanoid_template.py`, replace `_fill_head` (line ~176):

```python
def _fill_head(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Face fill stops at hairline (82% of head height) — hair bob covers the crown
    face_rz = HEAD_H * 0.42
    face_cz = chin + face_rz          # centre is 42% up from chin
    _stroke(frame, _oval(0, face_cz, HEAD_W / 2, face_rz, n=20), mat_idx, 1)
```

This oval spans from `chin` (bottom) to `chin + 0.84` (top at hairline), leaving the crown for the hair.

Replace `_fill_hair_bob` (line ~161):

```python
def _fill_hair_bob(frame, lm, mat_idx):
    chin = lm["chin_z"]
    pts = [
        (-0.08, 0, chin + 1.12),   # crown left (asymmetric parting)
        ( 0.22, 0, chin + 1.10),   # crown right — more volume
        ( 0.60, 0, chin + 0.90),   # right cheek — wide bob frame
        ( 0.58, 0, chin + 0.18),   # right lower
        ( 0.32, 0, chin + 0.04),   # right chin — curves inward
        (-0.32, 0, chin + 0.04),   # left chin
        (-0.58, 0, chin + 0.18),   # left lower
        (-0.60, 0, chin + 0.90),   # left cheek
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

Bob now extends to ±0.60 (vs head ±0.425) — 0.175 units of visible hair on each side.

- [ ] **Step 4: Run to verify tests pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all pass including the two new tests.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "fix: narrow head fill to face area, widen bob so hair frames face"
```

---

## Task 2: Extend arms to wrist

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_fill_arm` and `_outline_front` arm section
- Test: `tests/test_gen_humanoid_template.py`

**Why this matters:** `_fill_arm` stops at `torso_bot + 0.3` ≈ z 3.85. The wrist is at z ≈ 3.40. Arms appear to end at waist level — the hand ovals we added float disconnected below the sleeve. Both the fill and the outline need extending.

- [ ] **Step 1: Write failing tests**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_arm_reaches_wrist():
    from pipeline.gen_humanoid_template import _fill_arm, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(6.8)
    wrist_z = lm["wrist_right"][1]
    captured = []
    def capture(frame, pts, **kw):
        captured.extend(pts)
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_arm(MagicMock(), lm, mat_idx=0, side=1)
    min_z = min(p[2] for p in captured)
    assert min_z <= wrist_z + 0.10, (
        f"Arm fill bottom z={min_z:.3f}, wrist is at {wrist_z:.3f} — arm must reach the wrist"
    )


def test_outline_front_arm_reaches_wrist():
    from pipeline.gen_humanoid_template import _outline_front, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(6.8)
    wrist_z = lm["wrist_right"][1]
    # Capture only arm-range strokes (those with top near neck_bot and bottom below torso_bot)
    captured_min_z = []
    def capture(frame, pts, **kw):
        zs = [p[2] for p in pts]
        if max(zs) > lm["neck_bot"] - 0.1 and min(zs) < lm["torso_bot"]:
            captured_min_z.append(min(zs))
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _outline_front(MagicMock(), lm, mat_idx=0)
    assert any(z <= wrist_z + 0.10 for z in captured_min_z), (
        f"No arm outline stroke reaches wrist z={wrist_z:.3f}; arm strokes bottomed at {captured_min_z}"
    )
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_arm_reaches_wrist tests/test_gen_humanoid_template.py::test_outline_front_arm_reaches_wrist -v
```

Expected: both FAIL (arm ends at ≈3.85, wrist at ≈3.40).

- [ ] **Step 3: Implement — extend arm fill and outline to wrist**

Replace `_fill_arm` (line ~215):

```python
def _fill_arm(frame, lm, mat_idx, side: int):
    shoulder_z = lm["neck_bot"]
    wrist_z = lm["wrist_left" if side == -1 else "wrist_right"][1]
    ix = side * (TORSO_HW_S + 0.01)
    ox = side * (TORSO_HW_S + ARM_W + 0.01)
    _stroke(frame, [
        (ix, 0, shoulder_z),
        (ox, 0, shoulder_z),
        (ox * 0.85, 0, wrist_z),
        (ix * 0.85, 0, wrist_z),
    ], mat_idx, 1)
```

In `_outline_front`, replace the arm loop (lines ~342–349):

```python
    for side in (1, -1):
        wrist_z = lm["wrist_left" if side == -1 else "wrist_right"][1]
        ix = side * (TORSO_HW_S + 0.01)
        ox = side * (TORSO_HW_S + ARM_W + 0.01)
        _stroke(frame, [
            (ix, 0, top), (ox, 0, top),
            (ox * 0.85, 0, wrist_z), (ix * 0.85, 0, wrist_z),
        ], mat_idx, 25)
        ix2, ox2 = side * 0.04, side * (0.04 + LEG_W)
        _stroke(frame, [
            (ix2, 0, bot), (ox2, 0, bot),
            (ox2 - side * 0.03, 0, lm["shoe_top"]),
            (ix2 + side * 0.03, 0, lm["shoe_top"]),
        ], mat_idx, 25)
        toe  = side * (0.04 + LEG_W + 0.07)
        heel = side * 0.0
        _stroke(frame, [
            (heel, 0, lm["shoe_top"]), (toe, 0, lm["shoe_top"]),
            (toe + side * 0.01, 0, lm["floor"]), (heel, 0, lm["floor"]),
        ], mat_idx, 25)
```

The key changes: `arm_bot = bot + 0.3` is gone; both fill and outline now use `wrist_z`. The taper factor `* 0.85` brings the arm in slightly at the wrist.

- [ ] **Step 4: Run to verify tests pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all pass.

- [ ] **Step 5: Full suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v 2>&1 | Select-Object -Last 5
```

Expected: all pass, no regressions.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "fix: extend arm fill and outline to wrist so arms reach full length"
```

---

## Task 3: Smoother head outline + hair bob silhouette outline

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_outline_front` head oval; add `_outline_hair_bob_front`
- Test: `tests/test_gen_humanoid_template.py`

**Why this matters:** The head outline uses n=16 polygon points — visible faceting. Increasing to n=24 removes the hexagonal look. Also, the bob fill now extends ±0.60 but the head outline is still a narrow oval at ±0.425. Adding a bob-shaped outline stroke on the `outline` layer makes the hair silhouette visible even without colour contrast.

- [ ] **Step 1: Write failing test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_outline_front_head_uses_at_least_20_points():
    from pipeline.gen_humanoid_template import _outline_front, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(6.8)
    head_cz = lm["head_cz"]
    point_counts = []
    def capture(frame, pts, **kw):
        zs = [p[2] for p in pts]
        # head oval is centred near head_cz — strokes with points spanning chin to crown
        if min(zs) > lm["chin_z"] - 0.05 and max(zs) < lm["top"] + 0.15:
            point_counts.append(len(pts))
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _outline_front(MagicMock(), lm, mat_idx=0)
    assert any(c >= 20 for c in point_counts), (
        f"Head outline should use ≥20 points for smooth oval; got counts={point_counts}"
    )
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_outline_front_head_uses_at_least_20_points -v
```

Expected: FAIL (current n=16).

- [ ] **Step 3: Implement — smoother head oval + bob outline**

In `_outline_front`, change the first line from `n=16` to `n=24`:

```python
def _outline_front(frame, lm, mat_idx):
    _stroke(frame, _oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=24), mat_idx, 25)
    top, bot = lm["neck_bot"], lm["torso_bot"]
    ...  # rest unchanged
```

Then add a new helper above `_outline_front`:

```python
def _outline_hair_bob_front(frame, lm, mat_idx):
    chin = lm["chin_z"]
    pts = [
        (-0.08, 0, chin + 1.12),
        ( 0.22, 0, chin + 1.10),
        ( 0.60, 0, chin + 0.90),
        ( 0.58, 0, chin + 0.18),
        ( 0.32, 0, chin + 0.04),
        (-0.32, 0, chin + 0.04),
        (-0.58, 0, chin + 0.18),
        (-0.60, 0, chin + 0.90),
    ]
    _stroke(frame, pts, mat_idx, 22, cyclic=True)
```

Note: the bob outline pts exactly match `_fill_hair_bob` pts — same shape, heavier stroke (22 vs 1).

Call it from `_draw_front` immediately after the `_outline_front` call (line ~509):

```python
    out_f = new_gp_frame(layers["outline"], frame_number=frame_num)
    _outline_front(out_f, lm, mi["GP.Outline"])
    _outline_hair_bob_front(out_f, lm, mi["GP.Outline"])
```

- [ ] **Step 4: Run to verify tests pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all pass.

- [ ] **Step 5: Full suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v 2>&1 | Select-Object -Last 5
```

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "fix: smoother head outline (n=24) and add bob hair silhouette outline stroke"
```

---

## Task 4: Build Sasha and visual comparison

**Files:** No code changes — build and render only.

- [ ] **Step 1: Fast Sasha rebuild**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 2: View and score**

Open `renders/sasha/turnaround_office_front.png` with view_image. Compare against `characters/sasha/front.jpeg`.

Score each category (0–10, threshold ≥ 7.0):
- Silhouette: hair visible framing face, arms reach wrist, full-length body
- Turnaround front: proportions, costume details, overall character read

- [ ] **Step 3: Update CHANGELOG**

Add entry under `## 2026-05-16 (Sasha visual geometry)`:

```
**<hash>** - fix: hair now frames face (narrow head fill + wide bob); arms extend to wrist; smoother head oval with bob silhouette outline
```

- [ ] **Step 4: Commit CHANGELOG**

```powershell
git add CHANGELOG.md
git commit -m "docs: update CHANGELOG for Sasha geometry fixes"
```

---

## Success Criteria

- `renders/sasha/turnaround_office_front.png`: hair visible as a dark shape framing the face on both sides, not a tiny cap
- Arms extend full length from shoulder to wrist (hand ovals connected to sleeves)
- Head outline is smooth (no visible faceting)
- Bob silhouette outline visible even at small render size
- All 475 tests continue to pass
- No other character's render changes
