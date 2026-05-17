# Sasha Character Quality Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the visual gap between Sasha renders and the `characters/sasha/front.jpeg` reference by improving costume geometry, bob hair shape, and adding hands — all config-driven, backward-compatible.

**Architecture:** Six Python files change; registry and schema add two optional hair fields. Bob hair visual improvement requires updating both `_fill_hair_bob` in the humanoid template (the actual front-view rendering path) AND `_draw_bob` in the hair library (consistency). `strand_count` / `highlight_color` are drawn at assembly time by extending `attach_hair` in `stroke_variants.py`. The assembler entry-point (`assemble_characters.py`) is unchanged.

**Tech Stack:** Python 3.11, fake-bpy-module for tests, Blender 5.0 Grease Pencil v3 stroke API

---

## Rendering Path Clarification

The bob hair shape that actually appears in renders comes from `_fill_hair_bob` in `gen_humanoid_template.py`, not from `gen_hair_library.py`. The `attach_hair` function has a special case for `bob` that only colors `GP.Hair` without loading from the library. Both files are updated for consistency, but `_fill_hair_bob` is the change that affects renders.

---

## Files Changed

| File | Change |
|------|--------|
| `pipeline/character_schema.py` | Allow `highlight_color` and `strand_count` in hair dict |
| `pipeline/gen_params.py` | Add `get_hair_defaults()` for optional hair config |
| `characters/characters_registry.json` | Sasha: add `highlight_color`, `strand_count` |
| `pipeline/costume_pieces.py` | Wider gap, collar points, hip pockets, button positions, shirt buttons, cuff bands |
| `pipeline/gen_humanoid_template.py` | `_fill_hair_bob` → curved polyline; new `_fill_hand` |
| `pipeline/gen_hair_library.py` | `_draw_bob` → curved polyline + strand strokes |
| `pipeline/stroke_variants.py` | `attach_hair` → bob strand + highlight overlays |

---

## Task 1: Schema — allow optional hair fields

**Files:**
- Modify: `pipeline/character_schema.py`
- Test: `tests/test_character_schema.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_character_schema.py`:

```python
def test_hair_with_highlight_color_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A", "highlight_color": "#6B4A2A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    validate_character("sasha", cfg)  # must not raise


def test_hair_with_strand_count_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A", "strand_count": 3},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    validate_character("sasha", cfg)  # must not raise


def test_hair_invalid_strand_count_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A", "strand_count": -1},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*strand_count"):
        validate_character("sasha", cfg)
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_character_schema.py::test_hair_with_highlight_color_passes tests/test_character_schema.py::test_hair_with_strand_count_passes tests/test_character_schema.py::test_hair_invalid_strand_count_raises -v
```

Expected: first two PASS (schema silently ignores extra keys currently), third FAIL (no validation yet).

- [ ] **Step 3: Add validation in `_validate_humanoid`**

In `pipeline/character_schema.py`, after the `hair["style"] not in VALID_HAIR_STYLES` check, add:

```python
    strand_count = hair.get("strand_count")
    if strand_count is not None and (not isinstance(strand_count, int) or strand_count < 1):
        raise ValueError(f"{name}: hair.strand_count must be a positive int")
    highlight_color = hair.get("highlight_color")
    if highlight_color is not None and not isinstance(highlight_color, str):
        raise ValueError(f"{name}: hair.highlight_color must be a hex string or null")
```

- [ ] **Step 4: Run to verify all three pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_character_schema.py -v
```

Expected: all PASS (7 original + 3 new = 10 tests).

- [ ] **Step 5: Commit**

```powershell
git add pipeline/character_schema.py tests/test_character_schema.py
git commit -m "feat: allow optional highlight_color and strand_count in hair schema"
```

---

## Task 2: gen_params — hair defaults

**Files:**
- Modify: `pipeline/gen_params.py`
- Test: `tests/test_gen_params.py`

- [ ] **Step 1: Write failing test**

Add to `tests/test_gen_params.py`:

```python
def test_get_hair_defaults_returns_strand_count_and_highlight():
    from pipeline.gen_params import get_hair_defaults
    defaults = get_hair_defaults()
    assert defaults["strand_count"] == 2
    assert defaults["highlight_color"] is None
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_params.py::test_get_hair_defaults_returns_strand_count_and_highlight -v
```

Expected: FAIL with `ImportError` (function does not exist yet).

- [ ] **Step 3: Add `get_hair_defaults` to gen_params.py**

Add at the bottom of `pipeline/gen_params.py`:

```python
_HAIR_DEFAULTS = {
    "strand_count":    2,
    "highlight_color": None,
}


def get_hair_defaults() -> dict:
    return dict(_HAIR_DEFAULTS)
```

- [ ] **Step 4: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_params.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_params.py tests/test_gen_params.py
git commit -m "feat: add get_hair_defaults with strand_count and highlight_color"
```

---

## Task 3: Registry — update Sasha hair entry

**Files:**
- Modify: `characters/characters_registry.json`
- Test: `tests/test_character_registry.py` (existing `test_all_characters_pass_schema_validation` covers this)

- [ ] **Step 1: Verify current registry test passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_character_registry.py -v
```

Expected: all PASS.

- [ ] **Step 2: Update Sasha's hair entry in the registry**

In `characters/characters_registry.json`, find the `sasha` → `gen` → `hair` block and change it from:

```json
"hair": {
  "style": "bob",
  "color": "#3D2B1A"
}
```

to:

```json
"hair": {
  "style": "bob",
  "color": "#3D2B1A",
  "highlight_color": "#6B4A2A",
  "strand_count": 3
}
```

- [ ] **Step 3: Run registry + schema tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_character_registry.py tests/test_character_schema.py -v
```

Expected: all PASS.

- [ ] **Step 4: Commit**

```powershell
git add characters/characters_registry.json
git commit -m "feat: add highlight_color and strand_count to Sasha hair registry entry"
```

---

## Task 4: Costume — wider lapel gap + collar points

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Test: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_costume_pieces.py`:

```python
def test_draw_office_collar_points_creates_two_strokes():
    from pipeline.costume_pieces import draw_office_collar_points
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_office_collar_points(mock_frame, lm, shirt_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count == 2


def test_draw_office_costume_includes_collar_points():
    from pipeline.costume_pieces import draw_office_costume
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_gp_data.materials = []
    lm = compute_landmarks(6.8)
    draw_office_costume(mock_frame, lm, mock_gp_data)
    # existing test expects >5; collar points add 2 more strokes, so >7 now
    assert mock_frame.drawing.add_strokes.call_count > 7
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_draw_office_collar_points_creates_two_strokes tests/test_costume_pieces.py::test_draw_office_costume_includes_collar_points -v
```

Expected: `test_draw_office_collar_points_creates_two_strokes` FAIL (function not defined), `test_draw_office_costume_includes_collar_points` PASS currently (it checks >5, still passes).

- [ ] **Step 3: Widen gap and add collar points**

In `pipeline/costume_pieces.py`:

**3a.** Change `gap = 0.28` to `gap = 0.40` inside `draw_office_blazer`.

**3b.** Add `draw_office_collar_points` function after `draw_office_blazer`:

```python
def draw_office_collar_points(frame, lm: dict, shirt_mat_idx: int) -> None:
    _, neck_z = lm["neck_bottom"]
    gap = 0.40
    tip_dz = 0.12
    w = 0.07
    for side in (-1, 1):
        cx = side * (gap - 0.04)
        pts = [
            (cx - side * w, 0, neck_z),
            (cx,            0, neck_z - tip_dz),
            (cx + side * w, 0, neck_z),
        ]
        add_polyline_stroke(frame, pts, mat_idx=shirt_mat_idx, line_width=10, cyclic=True)
```

**3c.** In `draw_office_costume`, add a call after `draw_office_blazer`:

```python
    draw_office_collar_points(frame, lm, shirt_mat_idx=shirt_idx)
```

- [ ] **Step 4: Run to verify they pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py -v
```

Expected: all PASS. Check that existing `test_draw_office_blazer_creates_strokes` still passes (gap change doesn't affect stroke count, only geometry).

- [ ] **Step 5: Commit**

```powershell
git add pipeline/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: widen office blazer lapel gap to 0.40 and add shirt collar points"
```

---

## Task 5: Costume — hip welt pockets

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Test: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing test**

Add to `tests/test_costume_pieces.py`:

```python
def test_draw_office_hip_pockets_creates_four_strokes():
    from pipeline.costume_pieces import draw_office_hip_pockets
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_office_hip_pockets(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    # 2 slits + 2 flaps = 4 strokes
    assert mock_frame.drawing.add_strokes.call_count == 4
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_draw_office_hip_pockets_creates_four_strokes -v
```

Expected: FAIL with `ImportError`.

- [ ] **Step 3: Add `draw_office_hip_pockets` and call from `draw_office_costume`**

Add after `draw_office_collar_points`:

```python
def draw_office_hip_pockets(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    pocket_w = 0.14
    flap_h   = 0.05
    slit_z   = hl_z + 0.10
    for side, hx in ((-1, hl_x), (1, hr_x)):
        px = side * (abs(hx) * 0.65)
        add_polyline_stroke(frame,
            [(px - pocket_w, 0.03, slit_z),
             (px + pocket_w, 0.03, slit_z)],
            mat_idx=out_mat_idx, line_width=10, cyclic=False)
        add_polyline_stroke(frame,
            [(px - pocket_w, 0.03, slit_z + flap_h),
             (px + pocket_w, 0.03, slit_z + flap_h),
             (px + pocket_w, 0.03, slit_z),
             (px - pocket_w, 0.03, slit_z)],
            mat_idx=out_mat_idx, line_width=8, cyclic=True)
```

In `draw_office_costume`, add after `draw_office_collar_points`:

```python
    draw_office_hip_pockets(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx)
```

- [ ] **Step 4: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: add office blazer hip welt pockets with flaps"
```

---

## Task 6: Costume — button repositioning + shirt buttons

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Test: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing test**

Add to `tests/test_costume_pieces.py`:

```python
def test_draw_office_shirt_buttons_creates_four_strokes():
    from pipeline.costume_pieces import draw_office_shirt_buttons
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    draw_office_shirt_buttons(mock_frame, lm, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count == 4
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_draw_office_shirt_buttons_creates_four_strokes -v
```

Expected: FAIL with `ImportError`.

- [ ] **Step 3: Reposition blazer buttons and add `draw_office_shirt_buttons`**

**3a.** In `draw_office_blazer`, replace the current button block:

```python
    _, button_z1 = lm["waist_left"]
    button_z2 = button_z1 + 0.25
    add_polyline_stroke(frame, [(0.02, -0.01, button_z2), (0.02, -0.01, button_z2)],
                        mat_idx=out_mat_idx, line_width=20)
    add_polyline_stroke(frame, [(0.02, -0.01, button_z2 - 0.18), (0.02, -0.01, button_z2 - 0.18)],
                        mat_idx=out_mat_idx, line_width=20)
```

with:

```python
    _, waist_z = lm["waist_left"]
    button_z_top = waist_z + 0.15
    button_z_bot = waist_z - 0.05
    add_polyline_stroke(frame, [(0.02, -0.01, button_z_top), (0.02, -0.01, button_z_top)],
                        mat_idx=out_mat_idx, line_width=20)
    add_polyline_stroke(frame, [(0.02, -0.01, button_z_bot), (0.02, -0.01, button_z_bot)],
                        mat_idx=out_mat_idx, line_width=20)
```

**3b.** Add `draw_office_shirt_buttons` function after `draw_office_hip_pockets`:

```python
def draw_office_shirt_buttons(frame, lm: dict, out_mat_idx: int) -> None:
    _, chin_z  = lm["chin"]
    _, waist_z = lm["waist_left"]
    n = 4
    for i in range(n):
        bz = chin_z - 0.10 - i * ((chin_z - 0.10 - waist_z) / (n - 1))
        add_polyline_stroke(frame, [(0.0, -0.01, bz), (0.0, -0.01, bz)],
                            mat_idx=out_mat_idx, line_width=14)
```

**3c.** In `draw_office_shirt_detail`, add a call at the end:

```python
    draw_office_shirt_buttons(frame, lm, out_mat_idx)
```

(Note: `draw_office_shirt_detail` must call `draw_office_shirt_buttons`, so `draw_office_shirt_buttons` must be defined before it in the file, or forward-ref via the costume orchestrator. Since both are in the same file, define `draw_office_shirt_buttons` before `draw_office_shirt_detail`.)

- [ ] **Step 4: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py -v
```

Expected: all PASS. `test_draw_office_costume_calls_all_pieces` checks `> 5` — will still pass with more strokes.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: reposition blazer buttons and add 4 shirt centre-front buttons"
```

---

## Task 7: Costume — shirt cuff bands

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Test: `tests/test_costume_pieces.py`

- [ ] **Step 1: Write failing test**

Add to `tests/test_costume_pieces.py`:

```python
def test_draw_office_shirt_detail_cuffs_are_filled_rectangles():
    from pipeline.costume_pieces import draw_office_shirt_detail
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    # shirt detail now draws shirt body + left cuff + right cuff + 4 buttons = 7 strokes
    draw_office_shirt_detail(mock_frame, lm, shirt_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 7
```

- [ ] **Step 2: Run to verify current count**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py::test_draw_office_shirt_detail_cuffs_are_filled_rectangles -v
```

Expected: FAIL — current `draw_office_shirt_detail` creates 3 strokes (shirt body + 2 cuff lines), 4 added by shirt buttons in Task 6 = 7 total if shirt buttons are called from shirt_detail, so this may pass after Task 6. Verify the count.

If it passes, the test is already satisfied. If not, proceed to Step 3.

- [ ] **Step 3: Replace single cuff lines with filled rectangle bands**

In `draw_office_shirt_detail`, replace:

```python
    add_polyline_stroke(frame,
        [(wl_x + 0.02, -0.01, wl_z + 0.12), (wl_x + 0.14, -0.01, wl_z + 0.12)],
        mat_idx=shirt_mat_idx, line_width=18)

    add_polyline_stroke(frame,
        [(wr_x - 0.14, -0.01, wr_z + 0.12), (wr_x - 0.02, -0.01, wr_z + 0.12)],
        mat_idx=shirt_mat_idx, line_width=18)
```

with:

```python
    cuff_h = 0.08
    # left cuff band
    add_polyline_stroke(frame,
        [(wl_x + 0.02, -0.01, wl_z + cuff_h),
         (wl_x + 0.16, -0.01, wl_z + cuff_h),
         (wl_x + 0.16, -0.01, wl_z),
         (wl_x + 0.02, -0.01, wl_z)],
        mat_idx=shirt_mat_idx, line_width=12, cyclic=True, fill_color=shirt_fill)
    # right cuff band
    add_polyline_stroke(frame,
        [(wr_x - 0.16, -0.01, wr_z + cuff_h),
         (wr_x - 0.02, -0.01, wr_z + cuff_h),
         (wr_x - 0.02, -0.01, wr_z),
         (wr_x - 0.16, -0.01, wr_z)],
        mat_idx=shirt_mat_idx, line_width=12, cyclic=True, fill_color=shirt_fill)
```

Note: `shirt_fill` must be passed to `draw_office_shirt_detail`. Its current signature already includes `shirt_fill=None`, so this is a usage change only — the parameter is already accepted. Verify the cuff fill_color uses `shirt_fill`.

- [ ] **Step 4: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_costume_pieces.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/costume_pieces.py tests/test_costume_pieces.py
git commit -m "feat: replace single cuff lines with filled rectangle cuff bands"
```

---

## Task 8: Hair — curved bob shape in template

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`
- Test: `tests/test_gen_humanoid_template.py`

- [ ] **Step 1: Write failing test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_hair_bob_uses_polyline_not_oval():
    from pipeline.gen_humanoid_template import _fill_hair_bob, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(5.0)
    frame = MagicMock()
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke") as mock_poly, \
         patch("pipeline.gen_humanoid_template._oval") as mock_oval:
        _fill_hair_bob(frame, lm, mat_idx=0)
        assert mock_poly.call_count >= 1, "Expected at least one polyline stroke"
        assert mock_oval.call_count == 0, "_oval (round shape) should not be used for bob"
```

- [ ] **Step 2: Run to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest "tests/test_gen_humanoid_template.py::test_fill_hair_bob_uses_polyline_not_oval" -v
```

Expected: FAIL (current implementation calls `_oval`).

- [ ] **Step 3: Replace `_fill_hair_bob` with curved polyline shape**

In `pipeline/gen_humanoid_template.py`, replace:

```python
def _fill_hair_bob(frame, lm, mat_idx):
    # Bob centre sits above the head centre; lower extent stops at chin so face stays visible
    cy = lm["chin_z"] + HEAD_H * 0.72
    _stroke(frame, _oval(0, cy, HEAD_W / 2 + 0.06, HEAD_H * 0.42, n=20), mat_idx, 1)
```

with:

```python
def _fill_hair_bob(frame, lm, mat_idx):
    chin = lm["chin_z"]
    pts = [
        (-0.10, 0, chin + 1.12),
        ( 0.18, 0, chin + 1.10),
        ( 0.42, 0, chin + 0.95),
        ( 0.40, 0, chin + 0.18),
        ( 0.22, 0, chin + 0.05),
        (-0.22, 0, chin + 0.05),
        (-0.40, 0, chin + 0.18),
        (-0.42, 0, chin + 0.95),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

Note: `add_polyline_stroke` is already imported at the top of `gen_humanoid_template.py`.

- [ ] **Step 4: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: replace oval bob hair with curved asymmetric polyline shape in template"
```

---

## Task 9: Hair library — update `_draw_bob` with polyline + strands

**Files:**
- Modify: `pipeline/gen_hair_library.py`
- Test: `tests/test_gen_hair_library.py`

Note: `_draw_bob` in the hair library is not currently used for Sasha renders (see rendering path note at top). This task updates it for consistency and future-proofing.

- [ ] **Step 1: Update the existing `test_bob_drawer_calls_add_rect_stroke` test**

The existing test asserts `add_rect_stroke` is called. After this change, `add_rect_stroke` is no longer used. Update the test in `tests/test_gen_hair_library.py`:

Replace:

```python
def test_bob_drawer_calls_add_rect_stroke():
    from pipeline.gen_hair_library import _draw_bob
    with patch("pipeline.gen_hair_library.add_rect_stroke") as mock_rect, \
         patch("pipeline.gen_hair_library.new_gp_layer") as mock_layer, \
         patch("pipeline.gen_hair_library.new_gp_frame") as mock_frame:
        mock_layer.return_value = MagicMock()
        mock_frame.return_value = MagicMock()
        gp = MagicMock()
        _draw_bob(gp, mat_idx=0)
        assert mock_rect.call_count >= 1
```

with:

```python
def test_bob_drawer_uses_polyline_stroke():
    from pipeline.gen_hair_library import _draw_bob
    with patch("pipeline.gen_hair_library.add_polyline_stroke") as mock_poly, \
         patch("pipeline.gen_hair_library.new_gp_layer") as mock_layer, \
         patch("pipeline.gen_hair_library.new_gp_frame") as mock_frame:
        mock_layer.return_value = MagicMock()
        mock_frame.return_value = MagicMock()
        gp = MagicMock()
        _draw_bob(gp, mat_idx=0)
        assert mock_poly.call_count >= 3  # fill + outline + parting + strands


def test_bob_drawer_strand_count_controls_strand_strokes():
    from pipeline.gen_hair_library import _draw_bob
    with patch("pipeline.gen_hair_library.add_polyline_stroke") as mock_poly, \
         patch("pipeline.gen_hair_library.new_gp_layer") as mock_layer, \
         patch("pipeline.gen_hair_library.new_gp_frame") as mock_frame:
        mock_layer.return_value = MagicMock()
        mock_frame.return_value = MagicMock()
        gp = MagicMock()
        _draw_bob(gp, mat_idx=0, strand_count=4)
        # fill + outline + parting + 4 strands + highlight = 8
        assert mock_poly.call_count >= 8
```

- [ ] **Step 2: Run to verify one test fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_hair_library.py -v
```

Expected: `test_bob_drawer_uses_polyline_stroke` FAIL (still uses rect), `test_bob_drawer_strand_count_controls_strand_strokes` FAIL.

- [ ] **Step 3: Rewrite `_draw_bob` in gen_hair_library.py**

Replace the existing `_draw_bob`:

```python
def _draw_bob(gp_data, mat_idx: int, strand_count: int = 2) -> None:
    outline_layer = new_gp_layer(gp_data, "outline")
    outline_frame = new_gp_frame(outline_layer, 1)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)

    pts = [
        (-0.10, 0, 5.12),
        ( 0.18, 0, 5.10),
        ( 0.42, 0, 4.95),
        ( 0.40, 0, 4.18),
        ( 0.22, 0, 4.05),
        (-0.22, 0, 4.05),
        (-0.40, 0, 4.18),
        (-0.42, 0, 4.95),
    ]
    add_polyline_stroke(fill_frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
    add_polyline_stroke(outline_frame, pts, mat_idx=mat_idx, line_width=25, cyclic=True)

    # left parting stroke
    add_polyline_stroke(outline_frame,
        [(-0.08, 0, 5.12), (-0.05, 0, 4.85)],
        mat_idx=mat_idx, line_width=10, cyclic=False)

    # volume (strand) lines
    for i in range(strand_count):
        t = (i + 1) / (strand_count + 1)
        sx = -0.38 + t * 0.76
        add_polyline_stroke(outline_frame,
            [(sx, 0, 5.05 - abs(sx) * 0.05),
             (sx * 0.95, 0, 4.15)],
            mat_idx=mat_idx, line_width=8, cyclic=False)

    # highlight stroke across crown
    add_polyline_stroke(outline_frame,
        [(-0.05, 0, 5.10), (0.18, 0, 5.08), (0.30, 0, 4.90)],
        mat_idx=mat_idx, line_width=10, cyclic=False)
```

- [ ] **Step 4: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_hair_library.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_hair_library.py tests/test_gen_hair_library.py
git commit -m "feat: rewrite _draw_bob with curved polyline, parting stroke, strands, and highlight"
```

---

## Task 10: Assembly — strand + highlight overlays in `attach_hair`

**Files:**
- Modify: `pipeline/stroke_variants.py`
- Test: `tests/test_stroke_variants.py`

- [ ] **Step 1: Check existing stroke_variants tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_stroke_variants.py -v
```

Note the current test names and counts as a baseline.

- [ ] **Step 2: Write failing tests**

Add to `tests/test_stroke_variants.py`:

```python
def test_attach_hair_bob_with_strands_draws_extra_strokes():
    from pipeline.stroke_variants import attach_hair
    import bpy as bpy_mod
    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = [MagicMock(name="GP.Hair", grease_pencil=MagicMock())]
    mock_gp_obj.data.materials[0].name = "GP.Hair"
    mock_gp_obj.data.layers = []

    hair_config = {
        "style": "bob",
        "color": "#3D2B1A",
        "strand_count": 2,
        "highlight_color": "#6B4A2A",
    }
    with patch("pipeline.stroke_variants.bpy") as mock_bpy, \
         patch("pipeline.stroke_variants.new_gp_layer") as mock_layer, \
         patch("pipeline.stroke_variants.new_gp_frame") as mock_frame_fn, \
         patch("pipeline.stroke_variants.add_polyline_stroke") as mock_poly:
        mock_layer.return_value = MagicMock()
        mock_frame_fn.return_value = MagicMock()
        attach_hair(mock_scene, mock_gp_obj, hair_config, "dummy/path.blend")
        # strand_count=2 → 2 strand strokes + 1 highlight stroke = 3 overlay strokes
        assert mock_poly.call_count == 3


def test_attach_hair_bob_without_strands_skips_overlay():
    from pipeline.stroke_variants import attach_hair
    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = [MagicMock()]
    mock_gp_obj.data.materials[0].name = "GP.Hair"
    mock_gp_obj.data.layers = []

    hair_config = {"style": "bob", "color": "#3D2B1A"}
    with patch("pipeline.stroke_variants.bpy"), \
         patch("pipeline.stroke_variants.new_gp_layer") as mock_layer, \
         patch("pipeline.stroke_variants.new_gp_frame") as mock_frame_fn, \
         patch("pipeline.stroke_variants.add_polyline_stroke") as mock_poly:
        mock_layer.return_value = MagicMock()
        mock_frame_fn.return_value = MagicMock()
        attach_hair(mock_scene, mock_gp_obj, hair_config, "dummy/path.blend")
        assert mock_poly.call_count == 0
```

- [ ] **Step 3: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_stroke_variants.py::test_attach_hair_bob_with_strands_draws_extra_strokes tests/test_stroke_variants.py::test_attach_hair_bob_without_strands_skips_overlay -v
```

Expected: both FAIL (`new_gp_layer` not imported, overlay not implemented).

- [ ] **Step 4: Update `stroke_variants.py` imports and `attach_hair` bob branch**

**4a.** Add imports at the top of `pipeline/stroke_variants.py`:

```python
from pipeline.gp_utils import hex_to_rgba, new_gp_layer, new_gp_frame, add_polyline_stroke
```

(Replace the existing `from pipeline.gp_utils import hex_to_rgba` line.)

**4b.** Replace the `if style == "bob":` block in `attach_hair`:

```python
    if style == "bob":
        rgba = hex_to_rgba(color)
        for mat in gp_obj.data.materials:
            if mat and mat.name == "GP.Hair":
                mat.grease_pencil.fill_color = rgba

        strand_count = hair_config.get("strand_count", 0)
        highlight_hex = hair_config.get("highlight_color")

        if strand_count or highlight_hex:
            overlay_layer = new_gp_layer(gp_obj.data, "detail.hair")
            overlay_frame = new_gp_frame(overlay_layer, 1)
            hair_mat_idx = next(
                (i for i, m in enumerate(gp_obj.data.materials) if m and m.name == "GP.Hair"),
                0,
            )
            for i in range(strand_count):
                t = (i + 1) / (strand_count + 1)
                sx = -0.38 + t * 0.76
                add_polyline_stroke(overlay_frame,
                    [(sx, 0, 5.05 - abs(sx) * 0.05),
                     (sx * 0.95, 0, 4.15)],
                    mat_idx=hair_mat_idx, line_width=8, cyclic=False)
            if highlight_hex:
                h_rgba = hex_to_rgba(highlight_hex)
                from pipeline.gp_utils import make_gp_material
                hl_mat = make_gp_material("GP.Hair.Highlight",
                                          fill_color=h_rgba, stroke_color=h_rgba)
                hl_mat.grease_pencil.show_fill = False
                gp_obj.data.materials.append(hl_mat)
                hl_idx = len(gp_obj.data.materials) - 1
                add_polyline_stroke(overlay_frame,
                    [(-0.05, 0, 5.10), (0.18, 0, 5.08), (0.30, 0, 4.90)],
                    mat_idx=hl_idx, line_width=10, cyclic=False)
        return
```

- [ ] **Step 5: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_stroke_variants.py -v
```

Expected: all PASS.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/stroke_variants.py tests/test_stroke_variants.py
git commit -m "feat: draw strand and highlight overlays for bob hair in attach_hair"
```

---

## Task 11: Template — add `_fill_hand` for skin-tone hands

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`
- Test: `tests/test_gen_humanoid_template.py`

- [ ] **Step 1: Write failing test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_hand_creates_cyclic_oval():
    from pipeline.gen_humanoid_template import _fill_hand, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(5.0)
    frame = MagicMock()
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke") as mock_poly:
        _fill_hand(frame, lm, mat_idx=0, side=1)
        assert mock_poly.call_count == 1
        call_kwargs = mock_poly.call_args[1]
        assert call_kwargs.get("cyclic") is True


def test_fill_hand_both_sides_called_in_draw_front():
    from pipeline.gen_humanoid_template import compute_landmarks
    from unittest.mock import MagicMock, patch, call
    import pipeline.gen_humanoid_template as mod

    lm = compute_landmarks(5.0)
    layers = {name: MagicMock() for name in mod.LAYERS}
    for layer in layers.values():
        layer.frames = []
    mi = {name: i for i, name in enumerate(
        ["GP.Outline", "GP.Skin", "GP.Shirt", "GP.Suit", "GP.Hair", "GP.Accent", "GP.Glow"]
    )}

    with patch("pipeline.gen_humanoid_template.new_gp_frame") as mock_frame, \
         patch("pipeline.gen_humanoid_template._fill_hand") as mock_hand, \
         patch("pipeline.gen_humanoid_template._fill_head"), \
         patch("pipeline.gen_humanoid_template._fill_neck"), \
         patch("pipeline.gen_humanoid_template._fill_hair_bob"), \
         patch("pipeline.gen_humanoid_template._outline_front"), \
         patch("pipeline.gen_humanoid_template._fill_torso"), \
         patch("pipeline.gen_humanoid_template._fill_shirt_strip"), \
         patch("pipeline.gen_humanoid_template._fill_arm"), \
         patch("pipeline.gen_humanoid_template._fill_leg"), \
         patch("pipeline.gen_humanoid_template._fill_shoe"), \
         patch("pipeline.gen_humanoid_template._brows"), \
         patch("pipeline.gen_humanoid_template._eyes"), \
         patch("pipeline.gen_humanoid_template._nose"), \
         patch("pipeline.gen_humanoid_template._mouth"):
        mock_frame.return_value = MagicMock()
        mod._draw_front(layers, mi, lm)
        assert mock_hand.call_count == 2  # left (side=-1) and right (side=1)
```

- [ ] **Step 2: Run to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest "tests/test_gen_humanoid_template.py::test_fill_hand_creates_cyclic_oval" "tests/test_gen_humanoid_template.py::test_fill_hand_both_sides_called_in_draw_front" -v
```

Expected: `test_fill_hand_creates_cyclic_oval` FAIL (`_fill_hand` not defined), second FAIL.

- [ ] **Step 3: Add `_fill_hand` and call it from `_draw_front`**

**3a.** Add `_fill_hand` after `_fill_neck` in `gen_humanoid_template.py`:

```python
def _fill_hand(frame, lm, mat_idx, side: int):
    wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
    hw_hand, hh_hand = 0.07, 0.12
    n = 10
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((wx + hw_hand * math.cos(a), 0, wz - 0.06 + hh_hand * math.sin(a)))
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

**3b.** In `_draw_front`, after `_fill_neck(skin_f, lm, mi["GP.Skin"])`, add:

```python
    for s in (1, -1):
        _fill_hand(skin_f, lm, mi["GP.Skin"], s)
```

- [ ] **Step 4: Run to verify it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all PASS.

- [ ] **Step 5: Run full test suite to confirm no regressions**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v 2>&1 | Select-Object -Last 10
```

Expected: total tests ≥ 461 (all original pass), new tests added across tasks.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: add skin-tone hand ovals at both wrists in humanoid template"
```

---

## Task 12: Build and visual verification

- [ ] **Step 1: Run the fast Sasha rebuild**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 2: View the front render and score it**

Open `renders/sasha/turnaround_office_front.png` and compare against `characters/sasha/front.jpeg`.

Score each item from the spec:
- Wide lapel V visible: yes/no
- Shirt collar points visible above lapel V: yes/no
- Hip welt pocket flaps visible on both sides: yes/no
- Shirt cuff bands visible at both wrists: yes/no
- Bob hair reads as curved shape (not rectangle): yes/no
- Highlight visible on hair crown: yes/no
- Skin-tone hand shapes visible at both wrists: yes/no

- [ ] **Step 3: If score ≥ 7.0, update CHANGELOG.md**

Add an entry under today's date following the existing format:

```
## 2026-05-16 (sasha-quality)

**<hash>** - Improve Sasha character quality: wider lapel, collar points, hip pockets, cuff bands, curved bob hair, hands.
```

- [ ] **Step 4: If any element scores below threshold, diagnose and fix**

Common adjustments:
- Collar points not visible → increase `tip_dz` from 0.12 to 0.16
- Pockets not visible → increase `pocket_w` from 0.14 to 0.18
- Hands not visible → increase `hw_hand` or `hh_hand` by 0.02

Commit any geometry tweaks with descriptive messages.

---

## Self-Review

**Spec coverage check:**

| Spec Section | Task | Covered |
|---|---|---|
| 1a Wider lapel gap | Task 4 | ✅ |
| 1b Shirt collar points | Task 4 | ✅ |
| 1c Hip welt pockets | Task 5 | ✅ |
| 1d Blazer button positions | Task 6 | ✅ |
| 1e Shirt buttons | Task 6 | ✅ |
| 1f Shirt cuff bands | Task 7 | ✅ |
| 2 `_draw_bob` curved shape | Task 9 | ✅ |
| 2 `_draw_bob` left parting | Task 9 | ✅ |
| 2 `_draw_bob` strand_count | Task 9 | ✅ |
| 2 `_draw_bob` highlight | Tasks 9 + 10 | ✅ |
| 3 `_fill_hand` | Task 11 | ✅ |
| 4 gen_params defaults | Task 2 | ✅ |
| 4 character_schema allow new fields | Task 1 | ✅ |
| 4 registry Sasha entry | Task 3 | ✅ |
| Front render `_fill_hair_bob` (actual render path) | Task 8 | ✅ |
| Build + visual validation | Task 12 | ✅ |

**Spec discrepancy noted:** The spec targets `gen_hair_library.py:_draw_bob` for the hair shape change. The actual front-view rendering path uses `_fill_hair_bob` in `gen_humanoid_template.py` (because `attach_hair` has a special case for `bob` that bypasses the hair library). Task 8 addresses the rendering path; Task 9 updates the library for consistency.
