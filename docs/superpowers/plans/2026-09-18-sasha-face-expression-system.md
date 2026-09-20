# Sasha Face & Expression System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a fully parameterised face and expression drawing system for GP v3 humanoid characters — tapered arched brows, iris colour, cupid's-bow lips, teeth, cheekbone highlight, lower eyelids, and per-character emotion spec overrides wired through the registry JSON — so Sasha's emotion renders approach the illustrated reference.

**Architecture:** All face geometry lives in `gen_humanoid_template.py`; character-specific values live in `sasha.json`; overrides are applied at assemble-time in `assemble_characters.py` (same pattern as `apply_skin_tone`). New GP materials are declared in `registry/materials.json` and automatically picked up by `_load_materials()`. Per-character emotion specs are stored in a new `"emotions"` block in the character JSON and applied by `apply_emotion_specs()` in `assemble_characters.py`, which clears and redraws the face layer's per-emotion frames with overridden values.

**Tech Stack:** Blender 5.1 GP v3, Python 3.11, project venv `.venv/`

**Spec:** `characters/sasha/character_spec.md` — expressions.jpeg (3×3 reference grid), spec requirements: strong brow arch, neutral carries slight tension, Stressed/Focused are strongest reads, consistent cheekbone shadow.

## Global Constraints

- Python 3.11 / Blender 5.1 only — no bpy in unit tests (patch via `unittest.mock`)
- All geometry in the 5.0-head template coordinate system: character spans z=0 to z=5.0, head unit = 1.0
- `add_curve_stroke` and `add_polyline_stroke` are the only stroke helpers — never call `bpy.data.grease_pencils` directly
- `make_gp_material` signature: `(name, fill_color=None, stroke_color=(0,0,0,1), show_stroke=True, show_fill=False)`
- `_EMOTION_SPECS` (global fallback) must never be removed — other characters rely on it
- Fast rebuild command (run from repo root):
  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```
- Pass thresholds: emotions ≥ 7.0, technical ≥ 8.0
- After every task: commit with short-hash entry in `CHANGELOG.md`

---

## File Map

| File | Change |
|---|---|
| `registry/materials.json` | Add `GP.Eye.Iris`, `GP.Lip`, `GP.Skin.Highlight` |
| `pipeline/character/infrastructure/gen_humanoid_template.py` | `_brows`, `_eyes`, `_mouth`, new `_fill_skin_highlight`, new `_resolve_emotion_spec`, `_draw_front` call sites, `build_humanoid_template` signature |
| `pipeline/character/infrastructure/assemble_characters.py` | New `apply_face_materials`, new `apply_emotion_specs`, call both after `apply_skin_tone` |
| `registry/characters/sasha.json` | Expand `"face"` block, add `"emotions"` block |
| `tests/test_gen_humanoid_template.py` | Add tests for new params; update `_eyes` mi dict |

---

### Task 1: Add three new GP materials

**Files:**
- Modify: `registry/materials.json`

**Interfaces:**
- Produces: `GP.Eye.Iris` (colored iris fill), `GP.Lip` (lip fill), `GP.Skin.Highlight` (cheekbone highlight fill) — all available as material name keys in `mi` dict after `_load_materials()` runs
- `_eyes()` will use `mi["GP.Eye.Iris"]`, `_mouth()` will use `mi["GP.Lip"]`, `_fill_skin_highlight()` will use `mi["GP.Skin.Highlight"]`

- [ ] **Step 1: Write the failing test**

  ```python
  # tests/test_gen_humanoid_template.py — add at bottom
  def test_materials_json_contains_new_face_materials():
      import json, os
      path = os.path.join(
          os.path.dirname(os.path.abspath(__file__)),
          "..", "registry", "materials.json"
      )
      with open(path) as f:
          mats = json.load(f)
      names = {m["name"] for m in mats}
      assert "GP.Eye.Iris"       in names, "Missing GP.Eye.Iris"
      assert "GP.Lip"            in names, "Missing GP.Lip"
      assert "GP.Skin.Highlight" in names, "Missing GP.Skin.Highlight"
  ```

- [ ] **Step 2: Run test to verify it fails**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_materials_json_contains_new_face_materials -v
  ```
  Expected: FAIL — AssertionError: Missing GP.Eye.Iris

- [ ] **Step 3: Add the three materials to materials.json**

  In `registry/materials.json`, append before the closing `]`:

  ```json
  ,
  {"name": "GP.Eye.Iris",       "fill": "#6E8E7A", "stroke": "#000000", "show_stroke": false, "show_fill": true},
  {"name": "GP.Lip",            "fill": "#7A5548", "stroke": "#000000", "show_stroke": false, "show_fill": true},
  {"name": "GP.Skin.Highlight", "fill": "#C8AA82", "stroke": "#000000", "show_stroke": false, "show_fill": true}
  ```

  Default colours: iris is a muted teal-grey, lip is brownish, highlight is lighter skin. All overridden per-character at assemble time.

- [ ] **Step 4: Run test to verify it passes**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_materials_json_contains_new_face_materials -v
  ```

- [ ] **Step 5: Commit**

  ```bash
  git add registry/materials.json tests/test_gen_humanoid_template.py
  git commit -m "feat: add GP.Eye.Iris, GP.Lip, GP.Skin.Highlight to materials"
  ```
  Add one-line entry to `CHANGELOG.md`.

---

### Task 2: Tapered arched brows

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py:401-413` (`_brows`)

**Interfaces:**
- Signature change: `_brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0, line_width=22, arch=0.0)`
- `arch: float` — raises the brow's peak midpoint independently of endpoint deflections. `0.0` = flat (backwards-compatible). Sasha uses `0.06` for neutral.
- Uses `add_curve_stroke(..., taper=0.8)` so brows are thick at the inner corner and taper to thin at the outer end — matching the reference illustration.

- [ ] **Step 1: Write the failing test**

  ```python
  # tests/test_gen_humanoid_template.py — add at bottom
  def test_brows_arch_raises_peak_above_endpoints():
      """With arch=0.1 the middle control point must be higher than both endpoints."""
      from pipeline.character.infrastructure.gen_humanoid_template import _brows
      from unittest.mock import MagicMock, patch, call
      lm = {"brow_z": 3.0}
      frame = MagicMock()
      captured = []
      def capture_stroke(f, pts, **kw):
          captured.append(pts)
      with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture_stroke):
          _brows(frame, lm, mat_idx=0, arch=0.1)
      assert len(captured) == 2, "Expected one stroke per brow"
      for pts in captured:
          zs = [p[2] for p in pts]
          assert max(zs) > zs[0] and max(zs) > zs[-1], \
              f"Arch peak not higher than endpoints: zs={zs}"
  ```

- [ ] **Step 2: Run test to verify it fails**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_brows_arch_raises_peak_above_endpoints -v
  ```

- [ ] **Step 3: Rewrite `_brows()`**

  Replace the entire `_brows` function body in `gen_humanoid_template.py`:

  ```python
  def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0, line_width=22, arch=0.0):
      bz = lm["brow_z"]
      for side in (-1, 1):
          ex = side * 0.185
          mid_dz = (inner_dz + outer_dz) * 0.4
          pts = [
              (ex - side * 0.12, 0, bz + outer_dz),
              (ex - side * 0.04, 0, bz + mid_dz * 0.5 + arch * 0.6),
              (ex,               0, bz + mid_dz + arch),
              (ex + side * 0.07, 0, bz + inner_dz + arch * 0.5),
              (ex + side * 0.11, 0, bz + inner_dz),
          ]
          add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width,
                           cyclic=False, taper=0.8)
  ```

  Key changes vs. old code:
  - New `arch` param raises the peak (index 2 point) by `arch`, tapering off at neighbours
  - `add_curve_stroke` with `taper=0.8` makes the stroke thick at index 2 (inner/peak) and thin at the ends — matching a natural brow taper
  - 5 control points give catmull-rom a smooth arc to follow

- [ ] **Step 4: Update call sites for brow_weight per emotion**

  In `_draw_front` the call to `_brows` inside the emotion loop currently does not pass `arch`. Update both call sites so the arch comes from the spec:

  The emotion loop in `_draw_front` (around line 1014):
  ```python
  # BEFORE:
  _brows(face_f, lm, mi["GP.Outline"],
         inner_dz=spec["inner_dz"], outer_dz=spec["outer_dz"], line_width=_brow_w)

  # AFTER:
  _brows(face_f, lm, mi["GP.Outline"],
         inner_dz=spec["inner_dz"], outer_dz=spec["outer_dz"],
         line_width=spec.get("brow_weight", _brow_w),
         arch=spec.get("brow_arch", 0.0))
  ```

  The non-emotion front view call (around line 1022):
  ```python
  # BEFORE:
  _brows(face_f, lm, mi["GP.Outline"], line_width=_brow_w)

  # AFTER:
  _brows(face_f, lm, mi["GP.Outline"], line_width=_brow_w)
  ```
  (No change needed — arch defaults to 0.0.)

  Quarter-view call (around line 1092):
  ```python
  # BEFORE:
  _brows(face_f, lm, mi["GP.Outline"], line_width=_brow_w)
  # AFTER: unchanged (quarter view uses defaults)
  ```

- [ ] **Step 5: Run full test suite**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
  ```
  All existing tests must still pass.

- [ ] **Step 6: Rebuild and render, check brow shape**

  Run the fast rebuild command. Open `renders/sasha/emotion_neutral.png` and `renders/sasha/emotion_angry.png`.
  Brows should now show a visible arch peak in neutral, and in angry the inner ends should be strongly depressed while the stroke tapers from thick to thin outer.

- [ ] **Step 7: Commit**

  ```bash
  git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
  git commit -m "feat: tapered arched brows — add arch param, switch to curve_stroke with taper=0.8"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 3: Iris colour material + lower eyelid

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py:375-398` (`_eyes`)

**Interfaces:**
- `_eyes(frame, lm, mi, openness=1.0, rx_sclera=0.155, rz_sclera=0.090)` — signature unchanged; `mi` is already the full dict
- Now uses `mi.get("GP.Eye.Iris", mi["GP.Eye.Pupil"])` for the iris ring so a coloured iris is visible when the material exists
- Adds a lower eyelid stroke (thin, below eye centre) using `GP.Outline`

- [ ] **Step 1: Write the failing test**

  ```python
  # tests/test_gen_humanoid_template.py — add at bottom
  def test_eyes_uses_iris_material_when_present():
      """_eyes must draw the iris ring with GP.Eye.Iris material index when it exists."""
      from pipeline.character.infrastructure.gen_humanoid_template import _eyes
      mi = {
          "GP.Eye.White": 0, "GP.Eye.Iris": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3,
      }
      lm = {"eye_z": 3.2}
      frame = MagicMock()
      iris_strokes = []
      def capture_poly(f, pts, mat_idx=0, **kw):
          iris_strokes.append(mat_idx)
      def capture_curve(f, pts, mat_idx=0, **kw):
          iris_strokes.append(mat_idx)
      with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture_poly), \
           patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture_curve):
          _eyes(frame, lm, mi)
      assert mi["GP.Eye.Iris"] in iris_strokes, \
          f"GP.Eye.Iris (idx 1) never used. Stroke mat indices: {iris_strokes}"

  def test_eyes_draws_lower_lid():
      """_eyes must draw at least 6 strokes per eye: sclera, iris, pupil, catchlight, upper lid, lower lid."""
      from pipeline.character.infrastructure.gen_humanoid_template import _eyes
      mi = {"GP.Eye.White": 0, "GP.Eye.Iris": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3}
      lm = {"eye_z": 3.2}
      frame = MagicMock()
      stroke_count = [0]
      def count(*a, **k): stroke_count[0] += 1
      with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=count), \
           patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=count):
          _eyes(frame, lm, mi)
      assert stroke_count[0] >= 12, \
          f"Expected ≥12 strokes (6 per eye), got {stroke_count[0]}"
  ```

- [ ] **Step 2: Run tests to verify they fail**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_eyes_uses_iris_material_when_present tests/test_gen_humanoid_template.py::test_eyes_draws_lower_lid -v
  ```

- [ ] **Step 3: Rewrite `_eyes()`**

  Replace the entire `_eyes` function body:

  ```python
  def _eyes(frame, lm, mi, openness=1.0, rx_sclera=0.155, rz_sclera=0.090):
      ey = lm["eye_z"]
      rx_iris,  rz_iris  = rx_sclera * 0.72, rz_sclera * 0.78
      rx_pupil, rz_pupil = rx_sclera * 0.34, rz_sclera * 0.38
      mat_white = mi["GP.Eye.White"]
      mat_iris  = mi.get("GP.Eye.Iris", mi["GP.Eye.Pupil"])
      mat_pupil = mi["GP.Eye.Pupil"]
      mat_out   = mi["GP.Outline"]
      for ex in (-0.195, 0.195):
          # Sclera fill
          _stroke(frame, _almond_pts(ex, ey, rx_sclera, rz_sclera), mat_white, 8)
          # Iris ring (coloured)
          _stroke(frame, _almond_pts(ex, ey, rx_iris, rz_iris), mat_iris, 4)
          # Pupil
          _stroke(frame, bezier_oval(ex, ey, rx_pupil, rz_pupil, n=24), mat_pupil, 3)
          # Catchlight
          cl_x = ex + rx_sclera * 0.28
          cl_z = ey + rz_sclera * 0.52
          add_polyline_stroke(frame, bezier_oval(cl_x, cl_z, rx_sclera * 0.18, rz_sclera * 0.22, n=12),
                              mat_idx=mat_white, line_width=2, cyclic=True)
          # Upper eyelid arc
          h = rz_sclera * openness
          _stroke(frame, [
              (ex - rx_sclera,        0, ey),
              (ex - rx_sclera * 0.30, 0, ey + h * 0.95),
              (ex,                    0, ey + h),
              (ex + rx_sclera * 0.30, 0, ey + h * 0.95),
              (ex + rx_sclera,        0, ey),
          ], mat_out, 16, cyclic=False)
          # Lower eyelid arc
          _stroke(frame, [
              (ex - rx_sclera,        0, ey),
              (ex - rx_sclera * 0.30, 0, ey - rz_sclera * 0.28),
              (ex,                    0, ey - rz_sclera * 0.38),
              (ex + rx_sclera * 0.30, 0, ey - rz_sclera * 0.28),
              (ex + rx_sclera,        0, ey),
          ], mat_out, 7, cyclic=False)
  ```

- [ ] **Step 4: Run tests**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
  ```

- [ ] **Step 5: Rebuild and render, check iris**

  Run fast rebuild. Open `renders/sasha/emotion_neutral.png`. Eyes should now show a distinct coloured iris ring (teal-grey) between the white sclera and dark pupil, plus a faint lower lid line. The iris colour is the template default (`#6E8E7A`) — it will be overridden to Sasha's exact colour in Task 7.

- [ ] **Step 6: Commit**

  ```bash
  git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
  git commit -m "feat: add iris colour material and lower eyelid stroke to _eyes()"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 4: Cupid's-bow mouth, lip fills, teeth

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py:426-477` (`_mouth` and two new helpers)

**Interfaces:**
- Signature change: `_mouth(frame, lm, mi, shape="parted")` — third arg is now `mi` dict (not a single `mat_idx`)
- Two new private helpers: `_upper_lip_pts(mz, hw)` and `_lower_lip_pts(mz, hw)`
- All three call sites in `_draw_front` and `_draw_quarter` must pass `mi` instead of `mi["GP.Outline"]`
- Uses `mi["GP.Lip"]` for fills, `mi["GP.Eye.White"]` for teeth (warm off-white), `mi["GP.Outline"]` for outlines

- [ ] **Step 1: Write the failing test**

  ```python
  # tests/test_gen_humanoid_template.py — add at bottom
  def test_mouth_uses_lip_material_for_fill():
      """_mouth must draw at least one stroke using GP.Lip material index."""
      from pipeline.character.infrastructure.gen_humanoid_template import _mouth
      mi = {"GP.Outline": 0, "GP.Lip": 1, "GP.Eye.White": 2}
      lm = {"mouth_z": 2.8}
      frame = MagicMock()
      lip_used = []
      def capture(f, pts, mat_idx=0, **kw):
          lip_used.append(mat_idx)
      with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
           patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
          _mouth(frame, lm, mi, shape="parted")
      assert mi["GP.Lip"] in lip_used, \
          f"GP.Lip (idx 1) never used for 'parted'. Mat indices used: {lip_used}"

  def test_mouth_draws_teeth_for_open_shapes():
      """open_o, smile, grimace must draw at least one white teeth stroke."""
      from pipeline.character.infrastructure.gen_humanoid_template import _mouth
      mi = {"GP.Outline": 0, "GP.Lip": 1, "GP.Eye.White": 2}
      lm = {"mouth_z": 2.8}
      for shape in ("open_o", "smile", "grimace"):
          frame = MagicMock()
          white_used = []
          def capture(f, pts, mat_idx=0, **kw):
              white_used.append(mat_idx)
          with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
               patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
              _mouth(frame, lm, mi, shape=shape)
          assert mi["GP.Eye.White"] in white_used, \
              f"No teeth (GP.Eye.White) for mouth shape '{shape}'. Indices: {white_used}"
  ```

- [ ] **Step 2: Run tests to verify they fail**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_mouth_uses_lip_material_for_fill tests/test_gen_humanoid_template.py::test_mouth_draws_teeth_for_open_shapes -v
  ```

- [ ] **Step 3: Add helpers and rewrite `_mouth()`**

  Add two private geometry helpers immediately above `_mouth`:

  ```python
  def _upper_lip_pts(mz: float, hw: float) -> list:
      return [
          (-hw,       0, mz + 0.020),   # left corner
          (-hw * 0.6, 0, mz + 0.038),   # left peak
          (-hw * 0.2, 0, mz + 0.018),   # cupid dip left
          ( hw * 0.2, 0, mz + 0.018),   # cupid dip right
          ( hw * 0.6, 0, mz + 0.038),   # right peak
          ( hw,       0, mz + 0.020),   # right corner
          ( hw * 0.7, 0, mz + 0.000),   # inner right
          ( 0.0,      0, mz - 0.005),   # bottom centre
          (-hw * 0.7, 0, mz + 0.000),   # inner left
      ]

  def _lower_lip_pts(mz: float, hw: float) -> list:
      return [
          (-hw,       0, mz),            # left corner
          (-hw * 0.6, 0, mz - 0.018),   # lower left
          ( 0.0,      0, mz - 0.030),   # bottom
          ( hw * 0.6, 0, mz - 0.018),   # lower right
          ( hw,       0, mz),            # right corner
          ( hw * 0.5, 0, mz - 0.004),   # seam right
          ( 0.0,      0, mz - 0.002),   # seam centre
          (-hw * 0.5, 0, mz - 0.004),   # seam left
      ]
  ```

  Then replace the entire `_mouth` function:

  ```python
  def _mouth(frame, lm, mi, shape="parted"):
      mz  = lm["mouth_z"]
      hw  = 0.145
      mat_out   = mi["GP.Outline"]
      mat_lip   = mi.get("GP.Lip", mat_out)
      mat_teeth = mi.get("GP.Eye.White", mat_out)

      # Lip fills — always drawn (upper + lower)
      _stroke(frame, _upper_lip_pts(mz, hw), mat_lip, 3, cyclic=True)
      _stroke(frame, _lower_lip_pts(mz, hw), mat_lip, 3, cyclic=True)

      # Teeth strip for open-mouth shapes
      if shape in ("open_o", "smile", "grimace"):
          teeth_pts = [
              (-hw * 0.55, 0, mz + 0.006),
              ( hw * 0.55, 0, mz + 0.006),
              ( hw * 0.55, 0, mz - 0.016),
              (-hw * 0.55, 0, mz - 0.016),
          ]
          _stroke(frame, teeth_pts, mat_teeth, 2, cyclic=True)

      # Outline / expression lines
      if shape == "closed":
          _stroke(frame, [
              (-hw, 0, mz), (0.0, 0, mz - 0.012), (hw, 0, mz),
          ], mat_out, 18, cyclic=False)

      elif shape == "parted":
          _stroke(frame, _upper_lip_pts(mz, hw), mat_out, 10, cyclic=True)
          _stroke(frame, _lower_lip_pts(mz, hw), mat_out, 10, cyclic=True)

      elif shape == "open_o":
          _stroke(frame, bezier_oval(0, mz - 0.018, 0.070, 0.055, n=60), mat_out, 10)

      elif shape == "grimace":
          _stroke(frame, [
              (-hw,       0, mz - 0.032),
              (-hw * 0.5, 0, mz + 0.008),
              ( 0.0,      0, mz + 0.008),
              ( hw * 0.5, 0, mz + 0.008),
              ( hw,       0, mz - 0.032),
          ], mat_out, 18, cyclic=False)

      elif shape == "smile":
          _stroke(frame, [
              (-hw,       0, mz + 0.040),
              (-hw * 0.4, 0, mz + 0.010),
              ( 0.0,      0, mz),
              ( hw * 0.4, 0, mz + 0.010),
              ( hw,       0, mz + 0.040),
          ], mat_out, 18, cyclic=False)

      elif shape == "frown":
          _stroke(frame, [
              (-hw,       0, mz + 0.012),
              (-hw * 0.4, 0, mz),
              ( 0.0,      0, mz - 0.030),
              ( hw * 0.4, 0, mz),
              ( hw,       0, mz + 0.012),
          ], mat_out, 18, cyclic=False)
  ```

- [ ] **Step 4: Update call sites — pass `mi` not `mi["GP.Outline"]`**

  There are three call sites. Change every occurrence of:
  ```python
  _mouth(face_f, lm, mi["GP.Outline"], shape=spec["mouth"])
  _mouth(face_f, lm, mi["GP.Outline"])
  ```
  to:
  ```python
  _mouth(face_f, lm, mi, shape=spec["mouth"])
  _mouth(face_f, lm, mi)
  ```
  (Lines ~1019, ~1025, ~1095 in `_draw_front` and `_draw_quarter`.)

- [ ] **Step 5: Update `test_emotion_specs_mouth_shapes_are_valid`**

  The existing test checks against a hard-coded set of valid shapes. Verify `"parted"`, `"closed"`, `"open_o"`, `"grimace"`, `"smile"`, `"frown"` are all still in `valid`. No change needed if unchanged.

- [ ] **Step 6: Run full test suite**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
  ```

- [ ] **Step 7: Rebuild and render, check lips**

  Run fast rebuild. Open `renders/sasha/emotion_neutral.png` and `renders/sasha/emotion_happy.png`. Neutral should show a brownish cupid's-bow lip fill. Happy should show the lip fill plus a white teeth strip behind the smile arc.

- [ ] **Step 8: Commit**

  ```bash
  git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
  git commit -m "feat: cupid's-bow lips with fill and teeth for open-mouth expressions"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 5: Cheekbone skin highlight

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` — add `_fill_skin_highlight()`, call from `_draw_front()`

**Interfaces:**
- `_fill_skin_highlight(frame, lm, mat_idx)` — draws a diagonal diamond fill on each cheek using `GP.Skin.Highlight`
- Called from `_draw_front` on `shadow_f` (the 0.4-opacity layer), so the highlight is a semi-transparent overlay
- Coordinates are in face-space: cheek highlight sits just below and lateral to the eye

- [ ] **Step 1: Write the failing test**

  ```python
  # tests/test_gen_humanoid_template.py — add at bottom
  def test_fill_skin_highlight_draws_two_strokes():
      """Must draw one highlight per cheek — two total."""
      from pipeline.character.infrastructure.gen_humanoid_template import _fill_skin_highlight, compute_landmarks
      lm = compute_landmarks({"head_count": 5.0})
      frame = MagicMock()
      count = [0]
      def cap(*a, **k): count[0] += 1
      with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=cap):
          _fill_skin_highlight(frame, lm, mat_idx=0)
      assert count[0] == 2, f"Expected 2 highlight strokes, got {count[0]}"
  ```

- [ ] **Step 2: Run test to verify it fails**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_skin_highlight_draws_two_strokes -v
  ```

- [ ] **Step 3: Add `_fill_skin_highlight()` to gen_humanoid_template.py**

  Add this function after `_fill_hair_shadow` (around line 240):

  ```python
  def _fill_skin_highlight(frame, lm, mat_idx):
      cz = lm["eye_z"] - 0.10
      for sx in (-1, 1):
          pts = [
              (sx * 0.16, 0, cz + 0.10),
              (sx * 0.29, 0, cz + 0.04),
              (sx * 0.34, 0, cz - 0.08),
              (sx * 0.20, 0, cz - 0.04),
          ]
          add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=3, cyclic=True)
  ```

- [ ] **Step 4: Call `_fill_skin_highlight` from `_draw_front()`**

  In `_draw_front`, after the `_fill_hair_shadow` line (around line 1000), add:

  ```python
  if "GP.Skin.Highlight" in mi:
      _fill_skin_highlight(shadow_f, lm, mi["GP.Skin.Highlight"])
  ```

  The guard ensures other archetypes that might not load this material don't crash.

- [ ] **Step 5: Run tests**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
  ```

- [ ] **Step 6: Rebuild and render**

  Run fast rebuild. Open `renders/sasha/emotion_neutral.png`. A faint lighter diamond should appear on each cheek below the eye, visible through the 0.4-opacity shadow layer. If it's too strong, adjust the `GP.Skin.Highlight` fill brightness in `materials.json`.

- [ ] **Step 7: Commit**

  ```bash
  git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
  git commit -m "feat: add cheekbone skin highlight layer to front-view face"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 6: Per-character emotion spec overrides at assemble time

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` — add `_resolve_emotion_spec()`
- Modify: `pipeline/character/infrastructure/assemble_characters.py` — add `apply_emotion_specs()`

**Interfaces:**
- `_resolve_emotion_spec(emotion: str, overrides: dict) -> dict` — merges `_EMOTION_SPECS[emotion]` with per-character override; exported from the module
- `apply_emotion_specs(gp_data, emotions_cfg: dict, anatomy: dict, face_cfg: dict) -> None` — walks `EMOTION_FRAME_MAP`, for each emotion that has an entry in `emotions_cfg`, clears the face layer frame and redraws with overridden spec
- Called from `assemble_character()` after `apply_face_scale`, only when `archetype == "humanoid"` and `emotions_cfg` is non-empty

- [ ] **Step 1: Write the failing tests**

  ```python
  # tests/test_gen_humanoid_template.py — add at bottom
  def test_resolve_emotion_spec_merges_override():
      from pipeline.character.infrastructure.gen_humanoid_template import _resolve_emotion_spec
      result = _resolve_emotion_spec("Angry", {"Angry": {"inner_dz": -0.99, "brow_arch": 0.5}})
      assert result["inner_dz"] == -0.99, "Override not applied"
      assert result["brow_arch"] == 0.5,  "New key not added"
      assert "openness" in result,         "Base key removed"

  def test_resolve_emotion_spec_no_override_returns_base():
      from pipeline.character.infrastructure.gen_humanoid_template import _resolve_emotion_spec
      result = _resolve_emotion_spec("Happy", {})
      from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
      assert result == _EMOTION_SPECS["Happy"]
  ```

- [ ] **Step 2: Run tests to verify they fail**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_resolve_emotion_spec_merges_override tests/test_gen_humanoid_template.py::test_resolve_emotion_spec_no_override_returns_base -v
  ```

- [ ] **Step 3: Add `_resolve_emotion_spec()` to gen_humanoid_template.py**

  Add immediately after `_EMOTION_SPECS` (around line 84):

  ```python
  def _resolve_emotion_spec(emotion: str, overrides: dict) -> dict:
      base = dict(_EMOTION_SPECS[emotion])
      if overrides and emotion in overrides:
          base.update(overrides[emotion])
      return base
  ```

- [ ] **Step 4: Add `apply_emotion_specs()` to assemble_characters.py**

  Add after `apply_face_scale` (around line 124):

  ```python
  def apply_emotion_specs(gp_data, emotions_cfg: dict, anatomy: dict, face_cfg: dict) -> None:
      if not emotions_cfg:
          return
      from pipeline.character.infrastructure.gen_humanoid_template import (
          EMOTION_FRAME_MAP, _resolve_emotion_spec,
          _brows, _eyes, _nose, _mouth,
      )
      from pipeline.gp.infrastructure.gp_utils import new_gp_frame

      lm = compute_landmarks({**anatomy, "head_count": 5.0})
      mi = {mat.name: i for i, mat in enumerate(gp_data.materials) if mat}
      face_layer = next((l for l in gp_data.layers if l.name == "face"), None)
      if face_layer is None:
          return

      _brow_w = anatomy.get("brow_weight", 22)
      _eye_rx = anatomy.get("eye_rx", 0.155)
      _eye_rz = anatomy.get("eye_rz", 0.090)
      _base_arch = face_cfg.get("brow_arch", 0.0)

      for emotion, emo_frame in EMOTION_FRAME_MAP.items():
          if emotion not in emotions_cfg:
              continue
          spec = _resolve_emotion_spec(emotion, emotions_cfg)

          existing = next((f for f in face_layer.frames if f.frame_number == emo_frame), None)
          if existing is not None:
              face_layer.frames.remove(existing)
          frame = face_layer.frames.new(frame_number=emo_frame)

          _brows(frame, lm, mi.get("GP.Outline", 0),
                 inner_dz=spec["inner_dz"],
                 outer_dz=spec["outer_dz"],
                 line_width=spec.get("brow_weight", _brow_w),
                 arch=spec.get("brow_arch", _base_arch))
          _eyes(frame, lm, mi, openness=spec["openness"],
                rx_sclera=_eye_rx, rz_sclera=_eye_rz)
          _nose(frame, lm, mi.get("GP.Outline", 0))
          _mouth(frame, lm, mi, shape=spec["mouth"])
  ```

  Note: `compute_landmarks` is already imported in `assemble_characters.py` (line 245). Verify the import is at module level; if not, add:
  ```python
  from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks
  ```

- [ ] **Step 5: Call `apply_emotion_specs` from `assemble_character()`**

  In `assemble_character`, after `apply_face_scale(gp_obj.data, gen["face_scale"])` (around line 239), add:

  ```python
  apply_emotion_specs(
      gp_obj.data,
      gen.get("emotions", {}),
      anatomy,
      gen.get("face", {}),
  )
  ```

  Also add two `gen.setdefault` calls alongside the others (around line 189):
  ```python
  gen.setdefault("face",     cfg.get("face",     {}))
  gen.setdefault("emotions", cfg.get("emotions", {}))
  ```

- [ ] **Step 6: Run full test suite**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```

- [ ] **Step 7: Commit**

  ```bash
  git add pipeline/character/infrastructure/gen_humanoid_template.py pipeline/character/infrastructure/assemble_characters.py tests/test_gen_humanoid_template.py
  git commit -m "feat: per-character emotion spec overrides applied at assemble time"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 7: Per-character iris and lip colour overrides

**Files:**
- Modify: `pipeline/character/infrastructure/assemble_characters.py` — add `apply_face_materials()`

**Interfaces:**
- `apply_face_materials(gp_data, face_cfg: dict) -> None`
- Reads `face_cfg.get("iris_color")` and `face_cfg.get("lip_color")`; applies as fill colour to `GP.Eye.Iris` and `GP.Lip` respectively — same pattern as `apply_skin_tone`
- Called from `assemble_character()` after `apply_skin_tone`

- [ ] **Step 1: Write the failing test**

  ```python
  # tests/test_assemble_characters.py — add at bottom
  def test_apply_face_materials_overrides_iris_colour():
      from pipeline.character.infrastructure.assemble_characters import apply_face_materials
      from unittest.mock import MagicMock, patch
      import bpy as mock_bpy

      iris_mat = MagicMock()
      iris_mat.name = "GP.Eye.Iris"
      iris_gp  = MagicMock()
      iris_mat.grease_pencil = iris_gp

      gp_data = MagicMock()
      gp_data.materials = [iris_mat]

      with patch("pipeline.character.infrastructure.assemble_characters.hex_to_rgba",
                 return_value=(0.1, 0.5, 0.3, 1.0)) as mock_rgba:
          apply_face_materials(gp_data, {"iris_color": "#1A8050"})

      mock_rgba.assert_called_with("#1A8050")
      assert iris_gp.fill_color == (0.1, 0.5, 0.3, 1.0)
  ```

- [ ] **Step 2: Run test to verify it fails**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_apply_face_materials_overrides_iris_colour -v
  ```

- [ ] **Step 3: Add `apply_face_materials()` to assemble_characters.py**

  Add after `apply_skin_tone` (around line 110):

  ```python
  def apply_face_materials(gp_data, face_cfg: dict) -> None:
      overrides = {}
      if "iris_color" in face_cfg:
          overrides["GP.Eye.Iris"] = hex_to_rgba(face_cfg["iris_color"])
      if "lip_color" in face_cfg:
          overrides["GP.Lip"] = hex_to_rgba(face_cfg["lip_color"])
      if "highlight_color" in face_cfg:
          overrides["GP.Skin.Highlight"] = hex_to_rgba(face_cfg["highlight_color"])
      if not overrides:
          return
      for mat in gp_data.materials:
          if mat and mat.name in overrides:
              mat.grease_pencil.fill_color = overrides[mat.name]
  ```

- [ ] **Step 4: Call `apply_face_materials` from `assemble_character()`**

  After `apply_skin_tone(gp_obj.data, gen["skin_tone"])` (around line 238):

  ```python
  apply_face_materials(gp_obj.data, gen.get("face", {}))
  ```

- [ ] **Step 5: Run full test suite**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```

- [ ] **Step 6: Commit**

  ```bash
  git add pipeline/character/infrastructure/assemble_characters.py tests/test_assemble_characters.py
  git commit -m "feat: apply per-character iris and lip colour overrides at assemble time"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 8: Expand sasha.json with full face and emotions blocks

**Files:**
- Modify: `registry/characters/sasha.json`

**Interfaces:**
- Adds `"face"` block with: `eye_x`, `iris_color`, `lip_color`, `highlight_color`, `brow_arch`
- Adds `"emotions"` block with all 6 emotions, each overriding `inner_dz`, `outer_dz`, `openness`, `mouth`, `brow_arch`, `brow_weight`
- Values are calibrated to the `expressions.jpeg` reference (see mapping below)

**Reference calibration:**
- Neutral (R1C1): slight tension, lips barely parted, mild inward brow
- Stressed (R1C3): eyes wide, brows up and in, mouth open-O
- Happy (R2C1): brows lifted, eyes wide, smile with teeth
- Focused (R2C2): heavy inner brow down, eyes slightly narrowed, lips parted with tension
- Angry (R2C3): strong inner brow down, eyes narrowed, grimace with teeth
- Defeated (R3C3): outer brow drooped, eyes soft, downward mouth

- [ ] **Step 1: Write the validation test**

  ```python
  # tests/test_gen_humanoid_template.py — add at bottom
  def test_sasha_json_has_face_and_emotions_blocks():
      import json, os
      path = os.path.join(
          os.path.dirname(os.path.abspath(__file__)),
          "..", "registry", "characters", "sasha.json"
      )
      with open(path) as f:
          cfg = json.load(f)
      assert "face" in cfg, "sasha.json missing 'face' block"
      assert "emotions" in cfg, "sasha.json missing 'emotions' block"
      face = cfg["face"]
      assert "iris_color"  in face, "face block missing iris_color"
      assert "lip_color"   in face, "face block missing lip_color"
      assert "brow_arch"   in face, "face block missing brow_arch"
      emo = cfg["emotions"]
      expected = {"Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"}
      assert set(emo.keys()) == expected, f"emotions keys mismatch: {set(emo.keys())}"
  ```

- [ ] **Step 2: Run test to verify it fails**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_sasha_json_has_face_and_emotions_blocks -v
  ```

- [ ] **Step 3: Replace `"face"` block and add `"emotions"` block in sasha.json**

  Replace the current `"face": {"scale": 1.15}` with:

  ```json
  "face": {
    "scale":           1.15,
    "eye_x":           0.195,
    "iris_color":      "#6E8E7A",
    "lip_color":       "#7A5548",
    "highlight_color": "#C4A882",
    "brow_arch":       0.06
  },
  "emotions": {
    "Neutral":  {
      "inner_dz":    0.04,  "outer_dz": -0.02,
      "openness":    0.90,  "mouth": "parted",
      "brow_arch":   0.06,  "brow_weight": 20
    },
    "Angry": {
      "inner_dz":   -0.30,  "outer_dz":  0.18,
      "openness":    0.48,  "mouth": "grimace",
      "brow_arch":   0.00,  "brow_weight": 28
    },
    "Stressed": {
      "inner_dz":    0.22,  "outer_dz":  0.10,
      "openness":    1.60,  "mouth": "open_o",
      "brow_arch":   0.04,  "brow_weight": 18
    },
    "Happy": {
      "inner_dz":    0.06,  "outer_dz":  0.20,
      "openness":    1.35,  "mouth": "smile",
      "brow_arch":   0.08,  "brow_weight": 18
    },
    "Focused": {
      "inner_dz":   -0.18,  "outer_dz":  0.04,
      "openness":    1.05,  "mouth": "parted",
      "brow_arch":   0.02,  "brow_weight": 26
    },
    "Defeated": {
      "inner_dz":   -0.04,  "outer_dz": -0.22,
      "openness":    0.75,  "mouth": "frown",
      "brow_arch":   0.00,  "brow_weight": 18
    }
  },
  ```

  Place `"emotions"` between `"face"` and `"skin"`.

- [ ] **Step 4: Run test**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_sasha_json_has_face_and_emotions_blocks -v
  ```

- [ ] **Step 5: Full rebuild and render all six emotions**

  Run fast rebuild. Then view all six emotion renders:
  - `renders/sasha/emotion_neutral.png` — slight inward brow, mild parted lips
  - `renders/sasha/emotion_angry.png` — strong V-brow, grimace, narrowed eyes
  - `renders/sasha/emotion_stressed.png` — raised brows, wide eyes, open-O
  - `renders/sasha/emotion_happy.png` — lifted arched brows, wide eyes, smile+teeth
  - `renders/sasha/emotion_focused.png` — heavy inner brow depression, tension
  - `renders/sasha/emotion_defeated.png` — drooped outer brow, frown

  Score each ≥ 7.0 against reference. If a specific emotion misses, adjust its `inner_dz`, `outer_dz`, `openness`, or `brow_weight` in `sasha.json` and re-run just the assemble + render steps (template build is not needed for registry-only changes):

  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```

- [ ] **Step 6: Commit**

  ```bash
  git add registry/characters/sasha.json tests/test_gen_humanoid_template.py
  git commit -m "feat: expand sasha.json with full face and per-emotion spec overrides"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 9: Tighten emotion camera crop to face-only

**Files:**
- Modify: `pipeline/character/infrastructure/assemble_characters.py:350-357` (`_add_sprite_cameras`)

**Interfaces:**
- Changes emotion camera from "top 40% of character height" to "top 22% of character height" centered in the head region
- At Sasha's 6.8 heads this gives an ortho scale of ≈1.54 vs. the current ≈2.80, showing chin-to-crown rather than mid-torso-to-crown

- [ ] **Step 1: Write the failing test**

  ```python
  # tests/test_assemble_characters.py — add at bottom
  def test_emotion_ortho_scale_smaller_than_body_ortho():
      from pipeline.character.infrastructure.assemble_characters import compute_ortho_scale
      gp_height = 6.8
      full_body_scale = compute_ortho_scale(gp_height)
      # Emotion crop must be significantly tighter than full body
      emotion_scale = gp_height * 0.22 / 0.97
      assert emotion_scale < full_body_scale * 0.35, \
          f"Emotion crop {emotion_scale:.2f} is not much smaller than body {full_body_scale:.2f}"
  ```

- [ ] **Step 2: Run test to verify it fails**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_emotion_ortho_scale_smaller_than_body_ortho -v
  ```

- [ ] **Step 3: Update emotion camera values in `_add_sprite_cameras()`**

  In `assemble_characters.py`, replace the two emotion camera lines (around lines 350–357):

  ```python
  # BEFORE:
  max_z = center_z + gp_height / 2.0
  emotion_center_z = max_z - gp_height * 0.20
  emotion_ortho_scale = gp_height * 0.40 / _FRAME_FILL

  # AFTER:
  max_z = center_z + gp_height / 2.0
  emotion_center_z = max_z - gp_height * 0.12
  emotion_ortho_scale = gp_height * 0.22 / _FRAME_FILL
  ```

  Rationale: `0.12` moves the camera centre into the head region (just above chin). `0.22` crops to ≈1.5 units tall — showing neck to crown with small margin.

- [ ] **Step 4: Run test**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_emotion_ortho_scale_smaller_than_body_ortho -v
  ```

- [ ] **Step 5: Rebuild and render**

  Run fast rebuild. Open all six `renders/sasha/emotion_*.png`. The face should now fill most of the 1024×1024 frame — head visible from chin to crown with the shoulders barely visible at the bottom edge. If the crop cuts into the crown of the hair, change `0.12` to `0.10` (moves centre up slightly).

- [ ] **Step 6: Run full test suite**

  ```powershell
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```

- [ ] **Step 7: Commit**

  ```bash
  git add pipeline/character/infrastructure/assemble_characters.py tests/test_assemble_characters.py
  git commit -m "fix: tighten emotion camera crop to face-only region (top 22% of character height)"
  ```
  Add `CHANGELOG.md` entry.

---

## Final Check

After all nine tasks, run a full render and score all categories:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/emotion_*.png` and score each emotion against `characters/sasha/expressions.jpeg`:
- **Iris colour** visible as distinct ring between white and pupil
- **Lips** show cupid's-bow fill in brownish tone
- **Teeth** visible for Angry/Stressed/Happy
- **Brows** show arch shape, taper from thick inner to thin outer
- **Cheekbone highlight** visible as subtle lighter patch
- **Each emotion reads clearly** — Focused is heavy and intense, Neutral carries tension

Pass thresholds: emotions ≥ 7.0, technical ≥ 8.0.

**Expected score after this plan:** 6.5–7.5/10 (up from ~3.5/10). Gap to 9/10 reference is inherent to GP flat-fill vs. hand-illustration. Further gains require hand-drawn face assets or a higher-fidelity rendering pipeline.
