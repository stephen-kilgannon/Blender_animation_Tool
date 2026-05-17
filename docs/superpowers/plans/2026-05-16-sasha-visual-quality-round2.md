# Sasha Visual Quality Round 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the remaining render-vs-reference gap on Sasha's front view: smooth the angular bob silhouette, add jacket lapels (V-shaped shirt opening), add a jacket waist nip, and fix sRGB-to-linear gamma conversion so all hex-specified colors (suit navy, skin tone, hair) render at their intended shades.

**Architecture:** Changes are in two files only: `pipeline/gen_humanoid_template.py` (bob smoothing, lapels, waist nip) and `pipeline/gp_utils.py` (gamma fix). No registry changes, no assembler changes. The gamma fix in `gp_utils.py` benefits all 9 characters — every `hex_to_rgba` call (skin tone, hair, suit, accessories) will render at the correct sRGB hex value after the fix.

**Tech Stack:** Python 3.11, fake-bpy-module, Blender 5.0 Grease Pencil v3

---

## Root Cause Notes

**Why the head looks hexagonal:** Not the head oval (n=24, smooth). The 8-point bob outline stroke has long straight segments at render scale (~100px head) that dominate the silhouette. Fix: 18-point smooth `_bob_pts` helper.

**Why the suit is medium blue, not dark navy:** `hex_to_rgba` divides by 255 with no gamma correction. `#2A3447` stores as linear (0.165, 0.204, 0.278). Blender saves the PNG as sRGB, lifting it to display (0.42, 0.47, 0.56) — medium steel-blue. After gamma fix, linear (0.022, 0.035, 0.062) saves as sRGB (0.165, 0.204, 0.278) — correct dark navy.

**Why lapels are missing:** `_fill_shirt_strip` draws a narrow (±0.12) vertical strip. Replace with a V-shaped polygon (±0.26 at lapel base) drawn over the suit fill, plus two diagonal lapel fold lines in `_outline_front`.

---

## Coordinate Reference (head_count = 6.8, Sasha)

| Landmark | Accessor | Z value |
|----------|----------|---------|
| Head top | `lm["top"]` | 6.80 |
| Chin | `lm["chin_z"]` | 5.80 |
| Neck bottom | `lm["neck_bot"]` | ≈5.35 |
| Waist | `lm["waist_left"][1]` | ≈3.90 |
| Torso bottom | `lm["torso_bot"]` | ≈3.55 |
| Wrist z | `lm["wrist_right"][1]` | ≈3.40 |

Constants in scope: `TORSO_HW_S = 0.55`, `TORSO_HW_W = 0.45`, `ARM_W = 0.22`, `LEG_W = 0.28`, `HEAD_W = 0.85`, `HEAD_H = 1.0`

---

## Files Changed

| File | Change |
|------|--------|
| `pipeline/gen_humanoid_template.py` | add `_bob_pts`, rewrite `_fill_hair_bob` + `_outline_hair_bob_front`, rename `_fill_shirt_strip` → `_fill_shirt_front` (V-shape), lapel fold lines in `_outline_front`, add `JACKET_WAIST_HW`, update `_fill_torso` + `_outline_front` torso stroke |
| `pipeline/gp_utils.py` | add `_srgb_to_linear`, update `hex_to_rgba` |
| `tests/test_gen_humanoid_template.py` | 4 new tests |
| `tests/test_gp_utils.py` | update `test_hex_to_rgba_charcoal`, add `test_hex_to_rgba_midgray_applies_gamma` |

---

## Task 1: Smooth bob polygon (18 points via shared helper)

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — add `_bob_pts`, replace `_fill_hair_bob` body, replace `_outline_hair_bob_front` body
- Test: `tests/test_gen_humanoid_template.py`

- [ ] **Step 1: Write failing test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_hair_bob_smooth_has_14_or_more_points():
    from pipeline.gen_humanoid_template import _fill_hair_bob, compute_landmarks
    lm = compute_landmarks(6.8)
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_hair_bob(MagicMock(), lm, mat_idx=0)
    assert len(captured) >= 14, f"Bob should have >=14 pts for smooth shape, got {len(captured)}"
```

- [ ] **Step 2: Run to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_hair_bob_smooth_has_14_or_more_points -v`

Expected: FAIL (current bob has 8 points)

- [ ] **Step 3: Add `_bob_pts` helper and rewrite both bob drawing functions**

In `pipeline/gen_humanoid_template.py`, add `_bob_pts` directly above `_fill_hair_bob` (around line 161):

```python
def _bob_pts(chin: float) -> list:
    return [
        (-0.06, 0, chin + 1.13),
        ( 0.08, 0, chin + 1.15),
        ( 0.24, 0, chin + 1.11),
        ( 0.44, 0, chin + 1.00),
        ( 0.60, 0, chin + 0.88),
        ( 0.64, 0, chin + 0.65),
        ( 0.62, 0, chin + 0.42),
        ( 0.56, 0, chin + 0.20),
        ( 0.40, 0, chin + 0.06),
        ( 0.18, 0, chin + 0.01),
        (-0.18, 0, chin + 0.01),
        (-0.40, 0, chin + 0.06),
        (-0.56, 0, chin + 0.20),
        (-0.62, 0, chin + 0.42),
        (-0.64, 0, chin + 0.65),
        (-0.60, 0, chin + 0.88),
        (-0.44, 0, chin + 1.00),
        (-0.24, 0, chin + 1.09),
    ]
```

Replace `_fill_hair_bob` body:

```python
def _fill_hair_bob(frame, lm, mat_idx):
    add_polyline_stroke(frame, _bob_pts(lm["chin_z"]), mat_idx=mat_idx, line_width=1, cyclic=True)
```

Replace `_outline_hair_bob_front` body (around line 339):

```python
def _outline_hair_bob_front(frame, lm, mat_idx):
    _stroke(frame, _bob_pts(lm["chin_z"]), mat_idx, 22, cyclic=True)
```

- [ ] **Step 4: Run all gen_humanoid_template tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v`

Expected: all pass. The existing `test_fill_hair_bob_wider_than_head` should still pass (new max_x is 0.64 > 0.525 threshold).

- [ ] **Step 5: Run full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v 2>&1 | Select-Object -Last 5`

Expected: all pass, 0 failures

- [ ] **Step 6: Commit**

```
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "fix: smooth bob polyline from 8 to 18 points via _bob_pts helper, eliminating visible angular facets"
```

---

## Task 2: Jacket lapels — V-shaped shirt + lapel fold lines

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — rename `_fill_shirt_strip` → `_fill_shirt_front` (V body), update call in `_draw_front`, add lapel fold line strokes at end of `_outline_front`
- Test: `tests/test_gen_humanoid_template.py`

**How it works:** The suit fill is already a dark trapezoid. The shirt is drawn on the same frame, on top. Widening the shirt to a V-shape (±0.26 at lapel base) leaves the dark suit visible on either side — creating the jacket-panel effect without separate jacket geometry. Two diagonal `cyclic=False` strokes in `_outline_front` draw the fold-line edges.

- [ ] **Step 1: Write failing tests**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_shirt_front_v_width_exceeds_collar():
    from pipeline.gen_humanoid_template import _fill_shirt_front, compute_landmarks
    lm = compute_landmarks(6.8)
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_shirt_front(MagicMock(), lm, mat_idx=0)
    max_x = max(abs(p[0]) for p in captured)
    assert max_x > 0.20, f"Shirt V max_x={max_x:.3f} must exceed 0.20 for visible lapels"


def test_outline_front_has_lapel_fold_lines():
    from pipeline.gen_humanoid_template import _outline_front, compute_landmarks
    lm = compute_landmarks(6.8)
    open_count = [0]
    def capture(frame, pts, **kw):
        if not kw.get("cyclic", True):
            open_count[0] += 1
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _outline_front(MagicMock(), lm, mat_idx=0)
    assert open_count[0] >= 2, f"Expected >=2 lapel fold lines (non-cyclic), got {open_count[0]}"
```

- [ ] **Step 2: Run to verify both fail**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_shirt_front_v_width_exceeds_collar tests/test_gen_humanoid_template.py::test_outline_front_has_lapel_fold_lines -v`

Expected: first test ERRORS (ImportError — `_fill_shirt_front` not yet defined); second test FAILS (no open strokes currently).

- [ ] **Step 3: Rename and rewrite `_fill_shirt_strip` → `_fill_shirt_front`**

In `pipeline/gen_humanoid_template.py`, replace the `_fill_shirt_strip` function (around line 211) with:

```python
def _fill_shirt_front(frame, lm, mat_idx):
    neck = lm["neck_bot"]
    bot = lm["torso_bot"]
    waist_z = lm["waist_left"][1]
    _stroke(frame, [
        (-0.08, 0, neck),
        ( 0.08, 0, neck),
        ( 0.26, 0, waist_z + 0.10),
        ( 0.14, 0, bot),
        (-0.14, 0, bot),
        (-0.26, 0, waist_z + 0.10),
    ], mat_idx, 1)
```

In `_draw_front` (around line 506), update the call from `_fill_shirt_strip` to `_fill_shirt_front`:

```python
    _fill_shirt_front(suit_f, lm, mi["GP.Shirt"])
```

- [ ] **Step 4: Add lapel fold lines at end of `_outline_front`**

At the very end of `_outline_front`, after the shoe strokes loop, add:

```python
    waist_z = lm["waist_left"][1]
    for side in (1, -1):
        _stroke(frame, [
            (side * 0.08, 0, top),
            (side * 0.26, 0, waist_z + 0.10),
        ], mat_idx, 18, cyclic=False)
```

(`top` is already defined as `lm["neck_bot"]` at the top of `_outline_front`.)

- [ ] **Step 5: Run all gen_humanoid_template tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v`

Expected: all pass

- [ ] **Step 6: Run full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v 2>&1 | Select-Object -Last 5`

Expected: all pass, 0 failures

- [ ] **Step 7: Commit**

```
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: jacket lapels — V-shaped shirt over suit fill + diagonal fold lines in _outline_front"
```

---

## Task 3: Jacket waist nip (6-point torso silhouette)

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — add `JACKET_WAIST_HW = 0.42` constant, rewrite `_fill_torso`, update torso stroke in `_outline_front`
- Test: `tests/test_gen_humanoid_template.py`

**Shape:** Shoulder 0.55 → waist 0.42 → hip 0.45 half-widths. A 6-point cyclic polygon replaces the current 4-point trapezoid.

- [ ] **Step 1: Write failing test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_torso_nips_at_waist():
    from pipeline.gen_humanoid_template import _fill_torso, compute_landmarks, TORSO_HW_S
    lm = compute_landmarks(6.8)
    waist_z = lm["waist_left"][1]
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_torso(MagicMock(), lm, mat_idx=0)
    waist_pts = [p for p in captured if abs(p[2] - waist_z) < 0.10]
    assert waist_pts, "No points at waist level — torso must have a waist nip vertex"
    max_waist_x = max(abs(p[0]) for p in waist_pts)
    assert max_waist_x < TORSO_HW_S, (
        f"Waist half-width {max_waist_x:.3f} must be narrower than shoulder {TORSO_HW_S}"
    )
```

- [ ] **Step 2: Run to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_torso_nips_at_waist -v`

Expected: FAIL — current `_fill_torso` has only 4 points (shoulder and hip, no waist vertex).

- [ ] **Step 3: Add `JACKET_WAIST_HW` constant**

Near the top of `pipeline/gen_humanoid_template.py`, after `ARM_W = 0.22`, add:

```python
JACKET_WAIST_HW = 0.42
```

- [ ] **Step 4: Rewrite `_fill_torso`**

Replace `_fill_torso` (around line 203):

```python
def _fill_torso(frame, lm, mat_idx):
    top, bot = lm["neck_bot"], lm["torso_bot"]
    waist_z = lm["waist_left"][1]
    _stroke(frame, [
        (-TORSO_HW_S, 0, top),           (TORSO_HW_S, 0, top),
        ( JACKET_WAIST_HW, 0, waist_z),  ( TORSO_HW_W, 0, bot),
        (-TORSO_HW_W, 0, bot),           (-JACKET_WAIST_HW, 0, waist_z),
    ], mat_idx, 1)
```

- [ ] **Step 5: Update torso stroke in `_outline_front`**

In `_outline_front`, the torso is currently drawn as a 4-point trapezoid right after the head oval. Replace it with the 6-point waist-nip version. Also move the `waist_z` lookup (added in Task 2 at the bottom of the function) up to just after `top, bot = ...` so it can be shared by both the torso stroke and the lapel lines.

The updated `_outline_front` function should look exactly like this after this task:

```python
def _outline_front(frame, lm, mat_idx):
    _stroke(frame, _oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=24), mat_idx, 25)
    top, bot = lm["neck_bot"], lm["torso_bot"]
    waist_z = lm["waist_left"][1]
    _stroke(frame, [
        (-TORSO_HW_S, 0, top),           (TORSO_HW_S, 0, top),
        ( JACKET_WAIST_HW, 0, waist_z),  ( TORSO_HW_W, 0, bot),
        (-TORSO_HW_W, 0, bot),           (-JACKET_WAIST_HW, 0, waist_z),
    ], mat_idx, 25)
    for side in (1, -1):
        wrist_z = lm["wrist_left" if side == -1 else "wrist_right"][1]
        ix = side * (TORSO_HW_S + 0.01)
        ox = side * (TORSO_HW_S + ARM_W + 0.01)
        _stroke(frame, [(ix, 0, top), (ox, 0, top),
            (ox * 0.85, 0, wrist_z), (ix * 0.85, 0, wrist_z)], mat_idx, 25)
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
    for side in (1, -1):
        _stroke(frame, [
            (side * 0.08, 0, top),
            (side * 0.26, 0, waist_z + 0.10),
        ], mat_idx, 18, cyclic=False)
```

- [ ] **Step 6: Run all gen_humanoid_template tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v`

Expected: all pass

- [ ] **Step 7: Run full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v 2>&1 | Select-Object -Last 5`

Expected: all pass, 0 failures

- [ ] **Step 8: Commit**

```
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "fix: jacket waist nip — 6-point torso polygon (shoulder 0.55→waist 0.42→hip 0.45) replaces 4-point trapezoid"
```

---

## Task 4: sRGB-to-linear gamma fix for `hex_to_rgba`

**Files:**
- Modify: `pipeline/gp_utils.py` — add `_srgb_to_linear`, update `hex_to_rgba`
- Test: `tests/test_gp_utils.py` — update `test_hex_to_rgba_charcoal`, add `test_hex_to_rgba_midgray_applies_gamma`

**Why:** Without gamma correction, `hex_to_rgba("#2A3447")` stores linear (0.165, 0.204, 0.278). When Blender writes the PNG in sRGB, the display value lifts to approximately (0.42, 0.47, 0.56) — medium blue-gray. With gamma correction, linear (0.022, 0.035, 0.062) converts back to display (0.165, 0.204, 0.278) — the intended dark navy. Same applies to all hex-specified colors: skin tone, hair, accessories.

- [ ] **Step 1: Update `test_hex_to_rgba_charcoal` (currently failing after fix)**

`test_hex_to_rgba_charcoal` asserts `r == pytest.approx(0x2C / 255)`. After the gamma fix, `#2C` sRGB (0.173) → linear ≈ 0.025. Update the test **before** implementing:

In `tests/test_gp_utils.py`, replace `test_hex_to_rgba_charcoal`:

```python
def test_hex_to_rgba_charcoal():
    r, g, b, a = hex_to_rgba("#2C2C2C")
    # #2C = 0.173 sRGB → ≈0.025 linear
    assert r == pytest.approx(0.025, abs=0.003)
    assert g == pytest.approx(0.025, abs=0.003)
    assert b == pytest.approx(0.025, abs=0.003)
```

- [ ] **Step 2: Add new gamma test**

Add to `tests/test_gp_utils.py`:

```python
def test_hex_to_rgba_midgray_applies_gamma():
    r, g, b, a = hex_to_rgba("#808080")
    # #80 = 0.502 sRGB → ≈0.216 linear (standard sRGB linearisation)
    assert r == pytest.approx(0.216, abs=0.005)
    assert g == pytest.approx(0.216, abs=0.005)
    assert b == pytest.approx(0.216, abs=0.005)
```

- [ ] **Step 3: Run to verify both tests fail (charcoal expects wrong value, midgray fails)**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py::test_hex_to_rgba_charcoal tests/test_gp_utils.py::test_hex_to_rgba_midgray_applies_gamma -v`

Expected: both FAIL (charcoal gets 0.173 not 0.025; midgray gets 0.502 not 0.216)

- [ ] **Step 4: Implement `_srgb_to_linear` and update `hex_to_rgba`**

In `pipeline/gp_utils.py`, replace the `hex_to_rgba` function (currently lines 3–9) with:

```python
def _srgb_to_linear(v: float) -> float:
    if v <= 0.04045:
        return v / 12.92
    return ((v + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_str: str) -> tuple:
    h = hex_str.lstrip("#")
    r = _srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = _srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = _srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, 1.0)
```

Black (#000000 → 0.0), white (#FFFFFF → 1.0), and cyan (#00FFFF → 0.0, 1.0, 1.0) pass through unchanged — those tests keep passing.

- [ ] **Step 5: Run all gp_utils tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py -v`

Expected: all pass

- [ ] **Step 6: Run full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v 2>&1 | Select-Object -Last 5`

Expected: all pass, 0 failures

- [ ] **Step 7: Commit**

```
git add pipeline/gp_utils.py tests/test_gp_utils.py
git commit -m "fix: add sRGB-to-linear gamma correction to hex_to_rgba so registry hex colors render at their intended values"
```

---

## Task 5: Build Sasha and visual comparison

**Files:** No code changes — build and render only.

- [ ] **Step 1: Fast Sasha rebuild**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 2: View and score `turnaround_office_front.png` vs `characters/sasha/front.jpeg`**

Open both with view_image. Score:

| Category | Threshold | Look for |
|----------|-----------|----------|
| Silhouette | ≥7.0 | Smooth bob curve, tapered jacket, arms full-length |
| Turnaround front | ≥7.0 | Dark navy suit, V-shirt visible, lapel fold lines, bob frames face |
| Technical | ≥8.0 | No artifacts, clean fills |

- [ ] **Step 3: Update CHANGELOG**

Add entry at the top of `## 2026-05-16 (Sasha visual quality)` in `CHANGELOG.md`:

```
**<hash>** - fix: smooth bob (18-pt), jacket lapels (V-shirt + fold lines), waist nip (6-pt torso), sRGB gamma fix in hex_to_rgba — suit renders dark navy as intended; <N> tests pass.
```

- [ ] **Step 4: Commit CHANGELOG**

```
git add CHANGELOG.md
git commit -m "docs: update CHANGELOG for visual quality round 2"
```

---

## Success Criteria

- Bob silhouette is a smooth oval curve, not an octagon
- Suit jacket shows a visible V-shaped shirt area between lapel fold lines
- Jacket silhouette nips at waist (narrower than shoulder and hip)
- Suit renders dark navy, not medium steel-blue
- All 480+ tests continue to pass
- No regressions on other characters' renders
