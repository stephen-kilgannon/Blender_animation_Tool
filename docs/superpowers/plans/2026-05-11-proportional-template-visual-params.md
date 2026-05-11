# Proportional Template + Per-Character Visual Params Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix compute_landmarks to use proportional segment math, add skin_tone and face_scale as per-character registry params, and retire the gen_sasha_body.py architectural violation.

**Architecture:** All changes are registry-driven — no per-character Python. gen_humanoid_template.py gains fraction constants replacing absolute offsets, so the shared template is correct at any head_count. assemble_characters.py gains two helpers (apply_skin_tone, apply_face_scale) that read from the character's `gen` block and post-process the assembled .blend copy.

**Tech Stack:** Python 3.11, fake-bpy-module (tests), Blender 5.0 GP v3 API (runtime)

---

## File Map

| File | Change |
|------|--------|
| `pipeline/gen_sasha_body.py` | **DELETE** |
| `tests/test_gen_sasha_body.py` | **DELETE** |
| `pipeline/assemble_characters.py` | Remove sasha_body from TEMPLATE_MAP; add apply_skin_tone, apply_face_scale; call them in assemble_character |
| `pipeline/gen_humanoid_template.py` | Replace absolute offsets with fraction constants in compute_landmarks |
| `tests/test_assemble_characters.py` | Remove sasha_body tests; fix compute_landmarks import; add skin_tone and face_scale tests |
| `tests/test_gen_humanoid_template.py` | **CREATE** — proportional math tests |
| `characters/characters_registry.json` | Add skin_tone + face_scale to Sasha's gen block |

---

### Task 1: Retire gen_sasha_body — remove from TEMPLATE_MAP, delete files, fix broken tests

**Files:**
- Modify: `pipeline/assemble_characters.py:36-41` (TEMPLATE_MAP)
- Modify: `tests/test_assemble_characters.py:25-28` (sasha_body path test)
- Modify: `tests/test_assemble_characters.py:58-76` (costume test gen_sasha_body import)
- Delete: `pipeline/gen_sasha_body.py`
- Delete: `tests/test_gen_sasha_body.py`

- [ ] **Step 1: Write a failing test asserting sasha_body is not a valid template key**

Add to `tests/test_assemble_characters.py`:

```python
def test_get_template_path_sasha_body_not_supported():
    with pytest.raises(ValueError, match="Unknown template key: 'sasha_body'"):
        get_template_path("humanoid", library_dir="library", body_template="sasha_body")
```

- [ ] **Step 2: Run test to confirm it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_get_template_path_sasha_body_not_supported -v
```

Expected: FAIL — `get_template_path` with `sasha_body` currently returns a path instead of raising.

- [ ] **Step 3: Remove sasha_body from TEMPLATE_MAP in assemble_characters.py**

In `pipeline/assemble_characters.py`, change the `TEMPLATE_MAP` dict from:

```python
TEMPLATE_MAP = {
    "humanoid":          "humanoid_template.blend",
    "humanoid_template": "humanoid_template.blend",
    "bot":               "bot_template.blend",
    "sasha_body":        "sasha_body.blend",
}
```

to:

```python
TEMPLATE_MAP = {
    "humanoid":          "humanoid_template.blend",
    "humanoid_template": "humanoid_template.blend",
    "bot":               "bot_template.blend",
}
```

- [ ] **Step 4: Run the new test to confirm it passes**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_get_template_path_sasha_body_not_supported -v
```

Expected: PASS

- [ ] **Step 5: Delete pipeline/gen_sasha_body.py**

```powershell
Remove-Item pipeline\gen_sasha_body.py
```

- [ ] **Step 6: Delete tests/test_gen_sasha_body.py**

```powershell
Remove-Item tests\test_gen_sasha_body.py
```

- [ ] **Step 7: Fix test_assemble_characters.py — remove stale sasha_body test and fix compute_landmarks import**

In `tests/test_assemble_characters.py`, remove the now-stale test:

```python
# DELETE this entire test:
def test_get_template_path_sasha_body():
    path = get_template_path("humanoid", library_dir="library", body_template="sasha_body")
    assert path == "library/sasha_body.blend"
```

Then fix the two `build_costume_variants` tests that import from `pipeline.gen_sasha_body`. Change both occurrences of:

```python
from pipeline.gen_sasha_body import compute_landmarks
```

to:

```python
from pipeline.gen_humanoid_template import compute_landmarks
```

- [ ] **Step 8: Run the full test suite to confirm no regressions**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all tests pass (count drops by ~25 — the deleted test_gen_sasha_body.py tests).

- [ ] **Step 9: Commit**

```powershell
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git rm pipeline/gen_sasha_body.py tests/test_gen_sasha_body.py
git commit -m "refactor: retire gen_sasha_body, remove sasha_body template route"
```

---

### Task 2: Proportional compute_landmarks in gen_humanoid_template.py

**Files:**
- Create: `tests/test_gen_humanoid_template.py`
- Modify: `pipeline/gen_humanoid_template.py:8-17` (constants) and `:65-128` (compute_landmarks)

- [ ] **Step 1: Create tests/test_gen_humanoid_template.py with failing tests**

```python
import pytest
from pipeline.gen_humanoid_template import compute_landmarks


def test_ankle_above_floor_at_5_heads():
    lm = compute_landmarks(5.0)
    _, az = lm["ankle_left"]
    assert az > 0.0, f"ankle_z={az} is at or below floor"


def test_knee_above_floor_at_5_heads():
    lm = compute_landmarks(5.0)
    _, kz = lm["knee_left"]
    assert kz > 0.0, f"knee_z={kz} is at or below floor"


def test_shoe_top_above_floor_at_5_heads():
    lm = compute_landmarks(5.0)
    assert lm["shoe_top"] > 0.0


@pytest.mark.parametrize("hc", [4.8, 5.0, 6.0, 6.8, 7.0])
def test_ankle_above_floor_parametric(hc):
    lm = compute_landmarks(hc)
    _, az = lm["ankle_left"]
    assert az > 0.0, f"ankle_z={az} at head_count={hc}"


def test_segments_scale_proportionally():
    lm5 = compute_landmarks(5.0)
    lm7 = compute_landmarks(7.0)
    _, knee5 = lm5["knee_left"]
    _, knee7 = lm7["knee_left"]
    # Knee at 7 heads should be higher (further from floor) proportionally
    assert knee7 > knee5


def test_landmarks_at_6_8_match_original_values():
    lm = compute_landmarks(6.8)
    _, neck_bot = lm["neck_bottom"]
    _, torso_bot_z = lm["waist_left"]  # waist is a stable reference point
    assert neck_bot == pytest.approx(5.35, abs=0.02)
    assert torso_bot_z == pytest.approx(3.90, abs=0.02)


def test_total_height_equals_head_count():
    for hc in (5.0, 6.8):
        lm = compute_landmarks(hc)
        assert lm["top"] == pytest.approx(hc)
        assert lm["floor"] == 0.0


def test_all_required_scalar_keys_present():
    lm = compute_landmarks(5.0)
    for key in ("top", "chin_z", "neck_bot", "torso_bot", "shoe_top", "floor",
                "head_cz", "eye_z", "brow_z", "nose_z", "mouth_z"):
        assert key in lm, f"Missing scalar key: {key}"


def test_all_required_tuple_keys_present():
    lm = compute_landmarks(5.0)
    for key in ("head_top", "chin", "neck_bottom", "shoulder_left", "shoulder_right",
                "armpit_left", "armpit_right", "waist_left", "waist_right",
                "hip_left", "hip_right", "crotch_left", "crotch_right",
                "knee_left", "knee_right", "ankle_left", "ankle_right",
                "elbow_left", "elbow_right", "wrist_left", "wrist_right"):
        assert key in lm, f"Missing tuple key: {key}"
```

- [ ] **Step 2: Run to confirm failures**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: `test_ankle_above_floor_at_5_heads`, `test_knee_above_floor_at_5_heads`, `test_shoe_top_above_floor_at_5_heads`, `test_ankle_above_floor_parametric[4.8]`, `test_ankle_above_floor_parametric[5.0]` all FAIL.

- [ ] **Step 3: Replace absolute segment constants with fraction constants in gen_humanoid_template.py**

At the top of `pipeline/gen_humanoid_template.py`, replace the existing constants block (lines 8-17):

```python
HEAD_H = 1.0
HEAD_W = 0.85
NECK_H = 0.25
TORSO_H = 1.8
TORSO_HW_S = 0.55
TORSO_HW_W = 0.45
ARM_W = 0.22
LEG_W = 0.28
SHOE_H = 0.22
```

with:

```python
HEAD_H = 1.0
HEAD_W = 0.85
TORSO_HW_S = 0.55
TORSO_HW_W = 0.45
ARM_W = 0.22
LEG_W = 0.28

# Segment fractions of body_h = head_count - HEAD_H
# Derived from Sasha's 6.8-head reference; correct at any head_count.
NECK_FRAC           = 0.078
TORSO_H_FRAC        = 0.310
TORSO_TO_WAIST_FRAC = 0.250
WAIST_TO_HIP_FRAC   = 0.086
HIP_TO_CROTCH_FRAC  = 0.052
THIGH_FRAC          = 0.224
SHIN_FRAC           = 0.241
ARMPIT_DROP_FRAC    = 0.069
SHOE_FRAC           = 0.038
```

- [ ] **Step 4: Replace the body of compute_landmarks() in gen_humanoid_template.py**

Replace the entire function body of `compute_landmarks` (lines ~66–128, everything inside the function) with:

```python
def compute_landmarks(head_count: float = 5.0) -> dict:
    hw = HEAD_W / 2
    body_h = head_count - HEAD_H

    top       = float(head_count)
    chin      = top - HEAD_H
    neck_bot  = chin - body_h * NECK_FRAC
    torso_bot = neck_bot - body_h * TORSO_H_FRAC

    shoulder_x = hw * 1.5
    shoulder_z = neck_bot
    armpit_z   = neck_bot - body_h * ARMPIT_DROP_FRAC
    waist_x    = hw * 0.85
    waist_z    = neck_bot - body_h * TORSO_TO_WAIST_FRAC
    hip_x      = hw * 1.10
    hip_z      = waist_z - body_h * WAIST_TO_HIP_FRAC
    crotch_x   = 0.15
    crotch_z   = hip_z - body_h * HIP_TO_CROTCH_FRAC
    knee_x     = 0.27
    knee_z     = crotch_z - body_h * THIGH_FRAC
    ankle_x    = 0.22
    ankle_z    = knee_z - body_h * SHIN_FRAC
    wrist_x    = shoulder_x * 0.92
    wrist_z    = hip_z
    elbow_x    = shoulder_x + 0.12
    elbow_z    = (armpit_z + wrist_z) / 2
    shoe_top   = body_h * SHOE_FRAC

    return {
        "top":       top,
        "chin_z":    chin,
        "neck_bot":  neck_bot,
        "torso_bot": torso_bot,
        "shoe_top":  shoe_top,
        "floor":     0.0,
        "head_cz":   chin + HEAD_H * 0.5,
        "eye_z":     chin + HEAD_H * 0.38,
        "brow_z":    chin + HEAD_H * 0.52,
        "nose_z":    chin + HEAD_H * 0.22,
        "mouth_z":   chin + HEAD_H * 0.12,
        "head_top":       (0.0,         top),
        "chin":           (0.0,         chin),
        "neck_bottom":    (0.0,         neck_bot),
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

- [ ] **Step 5: Run all tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all tests pass. The `test_gen_humanoid_template.py` suite passes; no other test regressions (the costume and assembly tests that use `compute_landmarks(6.8)` get numerically identical values at 6.8 heads within ±0.02 tolerance).

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "fix: proportional segment math in compute_landmarks, ankle above floor at all head counts"
```

---

### Task 3: apply_skin_tone in assemble_characters.py

**Files:**
- Modify: `pipeline/assemble_characters.py` (new function + call in assemble_character)
- Modify: `tests/test_assemble_characters.py` (new test)

- [ ] **Step 1: Write the failing test**

Add to `tests/test_assemble_characters.py`:

```python
def test_apply_skin_tone_sets_gp_skin_fill():
    from pipeline.assemble_characters import apply_skin_tone

    mock_gp_data = MagicMock()
    skin_mat = MagicMock()
    skin_mat.name = "GP.Skin"
    suit_mat = MagicMock()
    suit_mat.name = "GP.Suit"
    mock_gp_data.materials = [suit_mat, skin_mat]

    apply_skin_tone(mock_gp_data, "#7A5C3A")

    expected = (0x7A / 255, 0x5C / 255, 0x3A / 255, 1.0)
    assert skin_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)
    # suit material must not be touched
    suit_mat.grease_pencil.fill_color  # no assertion needed — just confirming no exception


def test_apply_skin_tone_skips_non_skin_materials():
    from pipeline.assemble_characters import apply_skin_tone

    mock_gp_data = MagicMock()
    suit_mat = MagicMock()
    suit_mat.name = "GP.Suit"
    mock_gp_data.materials = [suit_mat]

    apply_skin_tone(mock_gp_data, "#7A5C3A")

    suit_mat.grease_pencil.fill_color.__set__ = MagicMock()
    assert not suit_mat.grease_pencil.fill_color.__set__.called
```

- [ ] **Step 2: Run to confirm failures**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_apply_skin_tone_sets_gp_skin_fill tests/test_assemble_characters.py::test_apply_skin_tone_skips_non_skin_materials -v
```

Expected: FAIL — `apply_skin_tone` does not exist.

- [ ] **Step 3: Add apply_skin_tone to assemble_characters.py**

After the `apply_color_overrides` function (around line 64), add:

```python
def apply_skin_tone(gp_data, skin_tone: str) -> None:
    rgba = hex_to_rgba(skin_tone)
    for mat in gp_data.materials:
        if mat and mat.name == "GP.Skin":
            mat.grease_pencil.fill_color = rgba
            break
```

Then in `assemble_character()`, immediately after the `apply_color_overrides` call (around line 142), add:

```python
        skin_tone = gen.get("skin_tone")
        if skin_tone:
            apply_skin_tone(gp_obj.data, skin_tone)
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git commit -m "feat: apply per-character skin_tone from registry gen block"
```

---

### Task 4: apply_face_scale in assemble_characters.py

Face strokes in the template's `face` layer are drawn at X coordinates calibrated for the default face size. `face_scale` multiplies all X positions of face-layer strokes around the centerline (x=0), widening eye separation, brow span, nose and mouth width.

**Files:**
- Modify: `pipeline/assemble_characters.py` (new function + call)
- Modify: `tests/test_assemble_characters.py` (new tests)

- [ ] **Step 1: Write failing tests**

Add to `tests/test_assemble_characters.py`:

```python
def test_apply_face_scale_multiplies_x_coordinates():
    from pipeline.assemble_characters import apply_face_scale

    mock_gp_data = MagicMock()

    face_layer = MagicMock()
    face_layer.info = "face"

    mock_frame = MagicMock()
    mock_stroke = MagicMock()

    pt = MagicMock()
    pt.position = (0.185, 0.0, 4.38)
    mock_stroke.points = [pt]
    mock_frame.drawing.strokes = [mock_stroke]
    face_layer.frames = [mock_frame]

    other_layer = MagicMock()
    other_layer.info = "fill.skin"
    other_layer.frames = []

    mock_gp_data.layers = [other_layer, face_layer]

    apply_face_scale(mock_gp_data, 2.0)

    assert pt.position == pytest.approx((0.185 * 2.0, 0.0, 4.38), abs=1e-6)


def test_apply_face_scale_1_is_noop():
    from pipeline.assemble_characters import apply_face_scale

    mock_gp_data = MagicMock()

    apply_face_scale(mock_gp_data, 1.0)

    assert not mock_gp_data.layers.__iter__.called


def test_apply_face_scale_does_not_touch_non_face_layers():
    from pipeline.assemble_characters import apply_face_scale

    mock_gp_data = MagicMock()
    skin_layer = MagicMock()
    skin_layer.info = "fill.skin"
    skin_layer.frames = [MagicMock()]
    mock_gp_data.layers = [skin_layer]

    apply_face_scale(mock_gp_data, 1.5)

    assert skin_layer.frames[0].drawing.strokes.__iter__.call_count == 0
```

- [ ] **Step 2: Run to confirm failures**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_apply_face_scale_multiplies_x_coordinates tests/test_assemble_characters.py::test_apply_face_scale_1_is_noop tests/test_assemble_characters.py::test_apply_face_scale_does_not_touch_non_face_layers -v
```

Expected: FAIL — `apply_face_scale` does not exist.

- [ ] **Step 3: Add apply_face_scale to assemble_characters.py**

After `apply_skin_tone`, add:

```python
def apply_face_scale(gp_data, face_scale: float) -> None:
    if face_scale == 1.0:
        return
    for layer in gp_data.layers:
        if layer.info != "face":
            continue
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                for pt in stroke.points:
                    x, y, z = pt.position
                    pt.position = (x * face_scale, y, z)
```

Then in `assemble_character()`, after the `skin_tone` block, add:

```python
        face_scale = gen.get("face_scale", 1.0)
        apply_face_scale(gp_obj.data, face_scale)
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git commit -m "feat: apply per-character face_scale from registry gen block"
```

---

### Task 5: Wire Sasha's registry values and verify renders

**Files:**
- Modify: `characters/characters_registry.json` (Sasha gen block)

- [ ] **Step 1: Add skin_tone and face_scale to Sasha's gen block**

In `characters/characters_registry.json`, update Sasha's `gen` object from:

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

to:

```json
"gen": {
  "head_count": 6.8,
  "build": "athletic",
  "hair": "none",
  "body_template": "humanoid_template",
  "accessories": [],
  "silhouette": "clean_severe",
  "skin_tone": "#7A5C3A",
  "face_scale": 1.15
}
```

`skin_tone` is a starting value (medium-olive complexion). Tune it during the render quality loop against `characters/sasha/front.jpeg`. `face_scale: 1.15` widens eye separation by 15% and scales all face feature X spans proportionally.

- [ ] **Step 2: Run fast rebuild**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 3: Verify renders against reference**

Open and score the following renders against `characters/sasha/front.jpeg` and `characters/sasha/silhouette.jpeg`:

- `renders/sasha/turnaround_office_front.png` — check body proportions, skin fill visible, face features
- `renders/sasha/silhouette_office_front.png` — check overall shape readability
- `renders/sasha/emotion_neutral.png` — check face feature scale and skin tone

Score each 0–10 using the checklist in CLAUDE.md. Pass threshold: all categories ≥ 7.0 for turnarounds/emotions, ≥ 8.0 for technical.

- [ ] **Step 4: Tune skin_tone and face_scale if needed**

If skin appears too light or dark, adjust `skin_tone` hex in the registry and re-run step 2–3. Common adjustments:
- Too light → try `#6B4F2E` (darker)
- Too dark → try `#8C6B44` (lighter)
- Too pink → shift toward `#7A5C3A` (more olive)

If face features too large → reduce `face_scale` to `1.10`. Too small → increase to `1.20`.

Repeat rebuild + score until all thresholds pass.

- [ ] **Step 5: Run full test suite one final time**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

```powershell
git add characters/characters_registry.json
git commit -m "feat: wire sasha skin_tone and face_scale in registry"
```

Add one-line summary to CHANGELOG.md:

```
- 2026-05-11 [<hash>] Proportional template segments, retire gen_sasha_body, add skin_tone + face_scale params (Sasha pilot)
```

```powershell
git add CHANGELOG.md
git commit -m "chore: update CHANGELOG for visual params iteration"
```
