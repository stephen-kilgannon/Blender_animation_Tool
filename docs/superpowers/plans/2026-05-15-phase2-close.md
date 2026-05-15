# Phase 2 Close Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close Phase 2 by reimagining humanoid facial expressions with per-region GP layers, improving hair silhouettes, and deleting 20 exploration scripts.

**Architecture:** Replace the single `face` GP layer with four region layers (`face.base`, `face.brows`, `face.eyes`, `face.mouth`) keyed per emotion frame. Expression specs live as a data dict (`_EMOTION_SPECS`) in `gen_humanoid_template.py`; helper functions write to their respective layer frames. Hair drawers get more distinctive geometry so non-bob styles read clearly at 512px.

**Tech Stack:** Python 3.11, Blender 5.0 GP v3 API (`bpy`), pytest + fake-bpy-module (`.venv`), PowerShell build commands.

---

## File Map

| File | Action |
|---|---|
| `pipeline/gen_humanoid_template.py` | Modify — new LAYERS, EMOTION_FRAME_MAP, _EMOTION_SPECS, rewritten _brows/_eyes/_mouth/_draw_front/_draw_side/_draw_quarter, remove old _face_* and _EMOTION_FUNCS |
| `pipeline/render_batch.py` | Modify — update import of EMOTION_FRAME_MAP |
| `pipeline/assemble_characters.py` | Modify — remove emotion_frames import and guard call |
| `pipeline/emotion_frames.py` | Delete |
| `pipeline/gen_hair_library.py` | Modify — improve _draw_tousled, _draw_undercut, _draw_styled, _draw_braids |
| `pipeline/diag_*.py` (×20) | Delete |
| `tests/test_emotion_frames.py` | Delete |
| `tests/test_gen_humanoid_template.py` | Modify — add EMOTION_FRAME_MAP and _EMOTION_SPECS tests |
| `CHANGELOG.md` | Modify — add Phase 2 close entry |

---

## Task 1: Delete diagnostics and close Phase 2 in CHANGELOG

**Files:**
- Delete: all `pipeline/diag_*.py` (20 files — untracked, no git history to lose)
- Modify: `CHANGELOG.md`

- [ ] **Step 1: Delete all diag scripts**

```powershell
Remove-Item pipeline\diag_*.py
```

Verify nothing remains:
```powershell
Get-ChildItem pipeline\diag_*.py
```
Expected: no output (0 files).

- [ ] **Step 2: Run tests to confirm nothing depended on them**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```
Expected: same pass count as before (295 tests passing).

- [ ] **Step 3: Add CHANGELOG entry**

Add this block at the top of the entries section in `CHANGELOG.md` (below the `## Changelog` header):

```markdown
## 2026-05-15 (Phase 2 close)

**8b40a77** - docs: design spec for Phase 2 close — emotion reimagination, hair verification, diagnostic cleanup.  
Deleted 20 `diag_*.py` exploration scripts (Phase 2 fill/lighting debugging). Emotion expression system redesigned: per-region face layers (face.base/brows/eyes/mouth), dramatically stronger offsets, open-mouth shapes. Hair library improved for non-bob styles. Phase 2 complete.
```

- [ ] **Step 4: Commit**

```powershell
git add CHANGELOG.md
git commit -m "chore: delete 20 diag exploration scripts, close Phase 2 in CHANGELOG"
```

---

## Task 2: Move EMOTION_FRAME_MAP to gen_humanoid_template, update render_batch import

Right now `render_batch.py` imports `EMOTION_FRAME_MAP` from `emotion_frames.py`. That module is being deleted, so the constant moves to `gen_humanoid_template.py` first, in its own commit.

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` (add constant)
- Modify: `pipeline/render_batch.py` (update import)
- Modify: `tests/test_gen_humanoid_template.py` (add tests for the constant)

- [ ] **Step 1: Write failing tests for the constant's new location**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_emotion_frame_map_present_in_template_module():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    assert isinstance(EMOTION_FRAME_MAP, dict)


def test_emotion_frame_map_has_6_entries():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    assert len(EMOTION_FRAME_MAP) == 6


def test_emotion_frame_map_neutral_is_frame_1():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    assert EMOTION_FRAME_MAP["Neutral"] == 1


def test_emotion_frame_map_all_states_present():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    expected = {"Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"}
    assert set(EMOTION_FRAME_MAP.keys()) == expected
```

- [ ] **Step 2: Run tests to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -k "emotion_frame_map" -v
```
Expected: 4 FAILED (ImportError — EMOTION_FRAME_MAP not yet in gen_humanoid_template).

- [ ] **Step 3: Add EMOTION_FRAME_MAP to gen_humanoid_template.py**

In `pipeline/gen_humanoid_template.py`, add after the `LAYERS` constant (around line 47):

```python
EMOTION_FRAME_MAP = {
    "Neutral":  1,
    "Angry":    2,
    "Stressed": 3,
    "Happy":    4,
    "Focused":  5,
    "Defeated": 6,
}
```

- [ ] **Step 4: Update render_batch.py import**

In `pipeline/render_batch.py`, change line 7:
```python
# Before:
from pipeline.emotion_frames import EMOTION_FRAME_MAP

# After:
from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
```

- [ ] **Step 5: Run tests to verify they pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py tests/test_render_batch.py -v
```
Expected: all pass.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py pipeline/render_batch.py tests/test_gen_humanoid_template.py
git commit -m "refactor: move EMOTION_FRAME_MAP to gen_humanoid_template, update render_batch import"
```

---

## Task 3: Delete emotion_frames.py and remove its usage from assemble_characters

**Files:**
- Delete: `pipeline/emotion_frames.py`
- Delete: `tests/test_emotion_frames.py`
- Modify: `pipeline/assemble_characters.py`

- [ ] **Step 1: Remove emotion_frames import and guard call from assemble_characters.py**

In `pipeline/assemble_characters.py`:

Remove line 14:
```python
from pipeline.emotion_frames import write_emotion_frames
```

Remove lines 200–201:
```python
        if body_template != "humanoid_template":
            write_emotion_frames(gp_obj)
```

The block around them (`if gp_obj and archetype == "humanoid":`) continues unchanged; only those two lines are removed.

- [ ] **Step 2: Delete the old module and test file**

```powershell
Remove-Item pipeline\emotion_frames.py
Remove-Item tests\test_emotion_frames.py
```

- [ ] **Step 3: Run full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```
Expected: all remaining tests pass. The 7 deleted emotion_frames tests are gone; count drops by 7.

- [ ] **Step 4: Commit**

```powershell
git add pipeline/assemble_characters.py
git commit -m "refactor: remove emotion_frames module and its assembler guard — template draws expressions"
```

---

## Task 4: Add _EMOTION_SPECS and update LAYERS constant, add spec tests

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`
- Modify: `tests/test_gen_humanoid_template.py`

- [ ] **Step 1: Write failing tests for _EMOTION_SPECS**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_emotion_specs_has_all_emotions():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS, EMOTION_FRAME_MAP
    assert set(_EMOTION_SPECS.keys()) == set(EMOTION_FRAME_MAP.keys())


def test_emotion_specs_mouth_shapes_are_valid():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    valid = {"closed", "parted", "open_o", "grimace", "smile", "frown"}
    for name, spec in _EMOTION_SPECS.items():
        assert spec["mouth"] in valid, f"{name}: invalid mouth {spec['mouth']!r}"


def test_angry_brows_furrow_inward():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Angry"]["inner_dz"] < -0.10


def test_happy_brows_lift():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Happy"]["outer_dz"] > 0.08


def test_stressed_eyes_wide():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Stressed"]["openness"] > 1.2


def test_angry_eyes_narrow():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Angry"]["openness"] < 0.7


def test_defeated_brows_droop():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Defeated"]["outer_dz"] < -0.10
```

- [ ] **Step 2: Run to verify failures**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -k "emotion_specs or angry or happy or stressed or defeated" -v
```
Expected: 7 FAILED (ImportError — `_EMOTION_SPECS` not yet defined).

- [ ] **Step 3: Update LAYERS constant and add _EMOTION_SPECS in gen_humanoid_template.py**

Replace the `LAYERS` list (around line 44):

```python
# Before:
LAYERS = [
    "fill.suit", "fill.hair", "fill.skin", "fill.accent",
    "fill.glow", "detail", "outline", "face",
]

# After:
LAYERS = [
    "fill.suit", "fill.hair", "fill.skin", "fill.accent",
    "fill.glow", "detail", "outline",
    "face.base", "face.brows", "face.eyes", "face.mouth",
]
```

Add `_EMOTION_SPECS` immediately after `EMOTION_FRAME_MAP`:

```python
_EMOTION_SPECS = {
    "Neutral":  {"inner_dz":  0.00, "outer_dz":  0.00, "openness": 1.0, "mouth": "parted"},
    "Angry":    {"inner_dz": -0.18, "outer_dz":  0.10, "openness": 0.5, "mouth": "grimace"},
    "Stressed": {"inner_dz":  0.15, "outer_dz": -0.08, "openness": 1.4, "mouth": "open_o"},
    "Happy":    {"inner_dz":  0.06, "outer_dz":  0.12, "openness": 1.2, "mouth": "smile"},
    "Focused":  {"inner_dz": -0.08, "outer_dz":  0.04, "openness": 0.7, "mouth": "closed"},
    "Defeated": {"inner_dz": -0.04, "outer_dz": -0.14, "openness": 0.6, "mouth": "frown"},
}
```

- [ ] **Step 4: Run tests to verify they pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: add _EMOTION_SPECS data dict and update LAYERS to per-region face layers"
```

---

## Task 5: Rewrite _brows with larger, more dramatic offsets

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Replace the _brows function**

Find the current `_brows` function (~line 214) and replace it entirely:

```python
def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0):
    bz = lm["brow_z"]
    for side in (-1, 1):
        ex = side * 0.185
        mid_dz = (inner_dz + outer_dz) * 0.4
        pts = [
            (ex - side * 0.09, 0, bz + outer_dz),
            (ex,               0, bz + mid_dz),
            (ex + side * 0.09, 0, bz + inner_dz),
        ]
        add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=18, cyclic=False)
```

Key changes from old version:
- Brow width extended from ±0.07 to ±0.09 (wider, more readable)
- Line width increased from 15 → 18
- Middle point uses weighted blend of inner/outer offsets so the arc is naturalistic
- Offsets used by callers are now 3× larger (defined in `_EMOTION_SPECS`)

- [ ] **Step 2: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass (no bpy-dependent tests for `_brows`; spec tests validate indirectly).

- [ ] **Step 3: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: rewrite _brows with wider arcs, larger offsets for readability at 512px"
```

---

## Task 6: Rewrite _eyes with openness parameter and eyelid stroke

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Replace the _eyes function**

Find the current `_eyes` function (~line 207) and replace it:

```python
def _eyes(frame, lm, mat_idx, openness=1.0):
    ey = lm["eye_z"]
    rx, rz = 0.065, 0.035
    for ex in (-0.185, 0.185):
        _stroke(frame, _oval(ex, ey, rx, rz, n=12), mat_idx, 40)
        lid_z = ey + rz * openness
        _stroke(frame, [
            (ex - rx, 0, lid_z - rz * 0.4),
            (ex,      0, lid_z),
            (ex + rx, 0, lid_z - rz * 0.4),
        ], mat_idx, 20, cyclic=False)
```

Key changes:
- `squint` parameter replaced by `openness` (1.0 = neutral, >1 = wide, <1 = squinting)
- Eye vertical radius increased 0.032 → 0.035 (slightly larger)
- New eyelid stroke: arc across the top of the iris. When `openness=0.5`, lid_z sits halfway into the iris, visually cutting it in half. When `openness=1.4`, lid is raised above the iris top, showing more white.
- Eyelid line_width=20 is thicker than iris (40 is GP hairline; the eyelid at 20 draws as a bold upper lid)

- [ ] **Step 2: Add an openness-range test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_emotion_specs_openness_values_in_range():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    for name, spec in _EMOTION_SPECS.items():
        assert 0.3 <= spec["openness"] <= 1.6, \
            f"{name}: openness {spec['openness']} out of expected range"
```

- [ ] **Step 3: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass.

- [ ] **Step 4: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: rewrite _eyes with openness parameter and eyelid stroke"
```

---

## Task 7: Rewrite _mouth with shape enum

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Replace the _mouth function**

Find the current `_mouth` function (~line 233) and replace it entirely:

```python
def _mouth(frame, lm, mat_idx, shape="parted"):
    mz = lm["mouth_z"]
    hw = 0.085

    if shape == "closed":
        _stroke(frame, [
            (-hw, 0, mz), (0.0, 0, mz - 0.010), (hw, 0, mz),
        ], mat_idx, 14, cyclic=False)

    elif shape == "parted":
        _stroke(frame, [
            (-hw, 0, mz + 0.012), (0.0, 0, mz + 0.005), (hw, 0, mz + 0.012),
        ], mat_idx, 14, cyclic=False)
        _stroke(frame, [
            (-hw * 0.8, 0, mz - 0.018), (0.0, 0, mz - 0.025), (hw * 0.8, 0, mz - 0.018),
        ], mat_idx, 10, cyclic=False)

    elif shape == "open_o":
        _stroke(frame, _oval(0, mz - 0.015, 0.055, 0.040, n=12), mat_idx, 14)

    elif shape == "grimace":
        _stroke(frame, [
            (-hw,        0, mz - 0.025),
            (-hw * 0.5,  0, mz + 0.005),
            ( 0.0,       0, mz + 0.005),
            ( hw * 0.5,  0, mz + 0.005),
            ( hw,        0, mz - 0.025),
        ], mat_idx, 16, cyclic=False)

    elif shape == "smile":
        _stroke(frame, [
            (-hw,       0, mz + 0.030),
            (-hw * 0.4, 0, mz + 0.008),
            ( 0.0,      0, mz),
            ( hw * 0.4, 0, mz + 0.008),
            ( hw,       0, mz + 0.030),
        ], mat_idx, 14, cyclic=False)
        _stroke(frame, [
            (-hw * 0.6, 0, mz - 0.012),
            ( 0.0,      0, mz - 0.022),
            ( hw * 0.6, 0, mz - 0.012),
        ], mat_idx, 10, cyclic=False)

    elif shape == "frown":
        _stroke(frame, [
            (-hw,       0, mz + 0.010),
            (-hw * 0.4, 0, mz),
            ( 0.0,      0, mz - 0.022),
            ( hw * 0.4, 0, mz),
            ( hw,       0, mz + 0.010),
        ], mat_idx, 14, cyclic=False)
```

Shape reference:
- `parted` — two lip arcs, slight gap (Neutral resting face)
- `open_o` — full oval opening (Stressed — shock/anxiety)
- `grimace` — flat with downturned corners (Angry)
- `smile` — corners up + lower lip hint (Happy)
- `closed` — single thin arc (Focused — tight, controlled)
- `frown` — corners down arc (Defeated)

- [ ] **Step 2: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass.

- [ ] **Step 3: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: rewrite _mouth with 6 distinct shape variants (parted/open_o/grimace/smile/closed/frown)"
```

---

## Task 8: Rewrite _draw_front to write per-region face layers for all 6 emotions

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Replace the face-drawing section of _draw_front**

The `_draw_front` function currently has this block at the bottom (~line 460):

```python
    if frame_num == FRONT_FRAME:
        for emo_idx, face_fn in enumerate(_EMOTION_FUNCS):
            face_f = new_gp_frame(layers["face"], frame_number=FRONT_FRAME + emo_idx)
            face_fn(face_f, lm, mi["GP.Outline"])
    else:
        face_f = new_gp_frame(layers["face"], frame_number=frame_num)
        _face_neutral(face_f, lm, mi["GP.Outline"])
```

Replace it with:

```python
    if frame_num == FRONT_FRAME:
        for emotion, emo_frame in EMOTION_FRAME_MAP.items():
            spec = _EMOTION_SPECS[emotion]
            _brows(new_gp_frame(layers["face.brows"], frame_number=emo_frame), lm, mi["GP.Outline"],
                   inner_dz=spec["inner_dz"], outer_dz=spec["outer_dz"])
            _eyes(new_gp_frame(layers["face.eyes"], frame_number=emo_frame), lm, mi["GP.Outline"],
                  openness=spec["openness"])
            _nose(new_gp_frame(layers["face.base"], frame_number=emo_frame), lm, mi["GP.Outline"])
            _mouth(new_gp_frame(layers["face.mouth"], frame_number=emo_frame), lm, mi["GP.Outline"],
                   shape=spec["mouth"])
    else:
        _brows(new_gp_frame(layers["face.brows"], frame_number=frame_num), lm, mi["GP.Outline"])
        _eyes(new_gp_frame(layers["face.eyes"], frame_number=frame_num), lm, mi["GP.Outline"])
        _nose(new_gp_frame(layers["face.base"], frame_number=frame_num), lm, mi["GP.Outline"])
        _mouth(new_gp_frame(layers["face.mouth"], frame_number=frame_num), lm, mi["GP.Outline"])
```

- [ ] **Step 2: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass.

- [ ] **Step 3: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: _draw_front writes per-region face layers (face.brows/eyes/base/mouth) for all 6 emotions"
```

---

## Task 9: Update _draw_side and _draw_quarter for empty face region frames

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Update _draw_side**

In `_draw_side` (~line 489), replace:
```python
    new_gp_frame(layers["face"], frame_number=frame_num)
```
with:
```python
    for lname in ("face.base", "face.brows", "face.eyes", "face.mouth"):
        new_gp_frame(layers[lname], frame_number=frame_num)
```

- [ ] **Step 2: Update _draw_quarter**

In `_draw_quarter` (~line 514), replace:
```python
    face_f = new_gp_frame(layers["face"], frame_number=frame_num)
    _face_neutral(face_f, lm, mi["GP.Outline"])
```
with:
```python
    for lname in ("face.base", "face.brows", "face.eyes", "face.mouth"):
        new_gp_frame(layers[lname], frame_number=frame_num)
```

Empty frames at side/quarter frames prevent GP from holding the front-view face strokes across those frames. This matches the existing side-view behaviour (no face drawn from the side).

- [ ] **Step 3: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```
Expected: all pass.

- [ ] **Step 4: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: _draw_side and _draw_quarter create empty face region frames (no face from side/quarter)"
```

---

## Task 10: Remove old dead code and run full test suite

Remove `_face_neutral`, `_face_angry`, `_face_stressed`, `_face_happy`, `_face_focused`, `_face_defeated`, and `_EMOTION_FUNCS` — these are no longer called anywhere.

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Delete the 6 _face_* functions and _EMOTION_FUNCS list**

Delete these functions and the list from `pipeline/gen_humanoid_template.py` (~lines 243–281):

```python
def _face_neutral(frame, lm, mi): ...
def _face_angry(frame, lm, mi): ...
def _face_stressed(frame, lm, mi): ...
def _face_happy(frame, lm, mi): ...
def _face_focused(frame, lm, mi): ...
def _face_defeated(frame, lm, mi): ...

_EMOTION_FUNCS = [
    _face_neutral, _face_angry, _face_stressed,
    _face_happy, _face_focused, _face_defeated,
]
```

The `_nose` function is kept — it is still called from `_draw_front` via the per-region path.

- [ ] **Step 2: Run full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```
Expected: all tests pass. There should be no import errors or NameErrors from removed functions.

- [ ] **Step 3: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "refactor: remove dead _face_* functions and _EMOTION_FUNCS after per-region layer migration"
```

---

## Task 11: Rebuild template, assemble and render full cast — verify emotions

Run the full pipeline and visually inspect the 6 emotion renders.

**Prerequisites:** Tasks 1–10 complete.

- [ ] **Step 1: Rebuild the humanoid template**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
```
Expected: `[gen_humanoid_template] Saved: library/humanoid_template.blend`

- [ ] **Step 2: Assemble and render sasha (fast feedback)**

```powershell
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```
Expected: 6 `emotion_*.png` files appear in `renders/sasha/`.

- [ ] **Step 3: Verify renders are visually distinct**

Open and compare these six files:
- `renders/sasha/emotion_neutral.png` — parted lips, neutral brows, normal eyes
- `renders/sasha/emotion_angry.png` — heavy V-furrow brows, squinting eyes, grimace mouth
- `renders/sasha/emotion_stressed.png` — worried arched brows, wide open eyes, O-shaped mouth
- `renders/sasha/emotion_happy.png` — lifted brows, bright eyes, smile with lower lip
- `renders/sasha/emotion_focused.png` — slight furrow, intent squint, closed mouth
- `renders/sasha/emotion_defeated.png` — drooping outer brows, heavy lids, frown

All six must look clearly distinct from each other at 512px. If any two look similar, adjust the corresponding values in `_EMOTION_SPECS` and rebuild.

- [ ] **Step 4: Rebuild and render remaining humanoid cast**

```powershell
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```
Expected: all 9 characters render without errors.

- [ ] **Step 5: Commit renders (if tracked) or commit with note**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: reimagined facial expressions — per-region layers, dramatic offsets, distinct mouth shapes"
```

---

## Task 12: Improve hair library draw functions

Tousled, undercut, styled, and braids currently use simple rectangles that look like grey caps at 512px. This task makes each style silhouette-readable.

**Files:**
- Modify: `pipeline/gen_hair_library.py`

- [ ] **Step 1: Replace _draw_tousled**

```python
def _draw_tousled(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Wide crown mass — taller than bob
    add_rect_stroke(frame, -0.52, 4.20, 0.52, 5.20, mat_idx=mat_idx, line_width=25)
    # Swept crown — asymmetric, peaks right
    add_polyline_stroke(frame,
        [(-0.52, 0, 5.20), (-0.15, 0, 5.38), (0.30, 0, 5.25), (0.52, 0, 5.05)],
        mat_idx=mat_idx, line_width=20, cyclic=False)
    # Loose strand falling left
    add_polyline_stroke(frame,
        [(-0.28, 0, 5.10), (-0.35, 0, 4.80), (-0.30, 0, 4.50)],
        mat_idx=mat_idx, line_width=12, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.50, 4.22, 0.50, 5.18, mat_idx=mat_idx, line_width=1)
```

- [ ] **Step 2: Replace _draw_undercut**

```python
def _draw_undercut(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Faded sides — tight strip at temples only
    add_rect_stroke(frame, -0.44, 4.70, 0.44, 5.00, mat_idx=mat_idx, line_width=12)
    # Top section sweeps strongly right
    add_polyline_stroke(frame,
        [(-0.38, 0, 5.00), (-0.10, 0, 5.18), (0.25, 0, 5.12), (0.44, 0, 4.82)],
        mat_idx=mat_idx, line_width=22, cyclic=False)
    # Hard parting line — the defining undercut marker
    add_polyline_stroke(frame,
        [(-0.44, 0, 4.95), (0.44, 0, 4.95)],
        mat_idx=mat_idx, line_width=8, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.42, 4.72, 0.42, 4.98, mat_idx=mat_idx, line_width=1)
```

- [ ] **Step 3: Replace _draw_styled**

```python
def _draw_styled(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Neat symmetrical mass
    add_rect_stroke(frame, -0.43, 4.60, 0.43, 5.08, mat_idx=mat_idx, line_width=25)
    # Centre part
    add_polyline_stroke(frame,
        [(0.0, 0, 5.08), (0.0, 0, 4.80)],
        mat_idx=mat_idx, line_width=8, cyclic=False)
    # Symmetrical side combs
    add_polyline_stroke(frame,
        [(-0.10, 0, 4.95), (-0.30, 0, 4.85)],
        mat_idx=mat_idx, line_width=10, cyclic=False)
    add_polyline_stroke(frame,
        [(0.10, 0, 4.95), (0.30, 0, 4.85)],
        mat_idx=mat_idx, line_width=10, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.41, 4.62, 0.41, 5.06, mat_idx=mat_idx, line_width=1)
```

- [ ] **Step 4: Replace _draw_braids**

```python
def _draw_braids(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Crown band
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.00, mat_idx=mat_idx, line_width=25)
    # Left braid — longer, hangs to shoulder level
    add_polyline_stroke(frame,
        [(-0.18, 0, 4.65), (-0.28, 0, 4.10), (-0.24, 0, 3.20),
         (-0.12, 0, 3.20), (-0.08, 0, 4.10), (-0.18, 0, 4.65)],
        mat_idx=mat_idx, line_width=28, cyclic=True)
    for bz in (4.45, 4.20, 3.95, 3.70, 3.45):
        add_polyline_stroke(frame,
            [(-0.26, 0, bz), (-0.10, 0, bz)],
            mat_idx=mat_idx, line_width=6, cyclic=False)
    # Right braid
    add_polyline_stroke(frame,
        [(0.18, 0, 4.65), (0.28, 0, 4.10), (0.24, 0, 3.20),
         (0.12, 0, 3.20), (0.08, 0, 4.10), (0.18, 0, 4.65)],
        mat_idx=mat_idx, line_width=28, cyclic=True)
    for bz in (4.45, 4.20, 3.95, 3.70, 3.45):
        add_polyline_stroke(frame,
            [(0.26, 0, bz), (0.10, 0, bz)],
            mat_idx=mat_idx, line_width=6, cyclic=False)
```

- [ ] **Step 5: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_hair_library.py -v
```
Expected: all pass (existing tests check callability and drawer registration, not geometry).

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_hair_library.py
git commit -m "feat: improve hair silhouettes — tousled sweep, undercut parting line, styled comb, longer braids"
```

---

## Task 13: Rebuild hair library and re-render affected characters

**Files:**
- No code changes — run pipeline.

- [ ] **Step 1: Rebuild hair library**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_hair_library.py -- library/hair_library.blend
```
Expected: `[gen_hair_library] Saved: library/hair_library.blend`

- [ ] **Step 2: Re-assemble and re-render trevor (tousled)**

```powershell
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character trevor
& $b --factory-startup --background --python pipeline/render_batch.py -- --character trevor
```

- [ ] **Step 3: Re-assemble and re-render neil, lynx, syndicate**

```powershell
foreach ($c in @("neil", "lynx", "syndicate")) {
    & $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character $c
    & $b --factory-startup --background --python pipeline/render_batch.py -- --character $c
}
```

- [ ] **Step 4: Verify distinct hair silhouettes at 512px**

Compare the turnaround renders:
- `renders/trevor/turnaround_default_front.png` — tousled: wide crown, swept peak, loose strand
- `renders/neil/turnaround_default_front.png` — tousled: same style (consistent)
- `renders/lynx/turnaround_default_front.png` — undercut: tight sides, strong right sweep, parting line
- `renders/syndicate/turnaround_default_front.png` — styled: symmetrical, centre part visible

Each must be visually distinct from the others. If any look indistinct, increase stroke widths or extend geometry in `gen_hair_library.py` and re-run from Step 1.

- [ ] **Step 5: Commit final state**

```powershell
git add pipeline/gen_hair_library.py
git commit -m "feat: rebuild hair library with improved silhouettes for tousled/undercut/styled/braids"
```

---

## Completion Checklist

- [ ] 0 `diag_*.py` files in `pipeline/`
- [ ] CHANGELOG updated
- [ ] `emotion_frames.py` deleted
- [ ] `test_emotion_frames.py` deleted
- [ ] `gen_humanoid_template.py` has `EMOTION_FRAME_MAP`, `_EMOTION_SPECS`, per-region face layers
- [ ] All 6 emotion renders are visually distinct for sasha
- [ ] All 9 characters render without errors
- [ ] Non-bob hair styles have distinct silhouettes
- [ ] Full test suite passes
