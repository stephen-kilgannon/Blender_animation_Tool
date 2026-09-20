# Sasha Visual Quality Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix four visual defects in Sasha's rendered character: ballooning arm fills (wings), blazer hem peplum flare, always-visible prop objects (cyan badge/tablet), and angular/boxy hair.

**Architecture:** All fixes are in three files — `gen_humanoid_template.py` (arm fills + hair), `costume_pieces.py` (blazer hem), and `stroke_variants.py` (prop visibility). Each task is independently testable via headless render + visual inspection. No new files; no new abstractions.

**Tech Stack:** Blender 5.1 GP v3, Python 3.11, project venv at `.venv/`

**Spec:** Diagnosed via Blender MCP session 2026-09-18 — `HUM.GP` layer structure confirmed correct frame isolation; visual defects are geometry/visibility bugs, not frame-bleed.

## Global Constraints

- Python 3.11 / Blender 5.1 only — no bpy in unit tests (use venv mock)
- All geometry uses the 5.0-head coordinate system: character spans z=0 to z=5, head unit = 1.0
- `TORSO_HW_S = 0.75`, `HIP_HW = 0.82`, `JACKET_WAIST_HW = 0.54` — current constants in `gen_humanoid_template.py`
- Sasha anatomy: `torso_hw_s=0.75`, `arm_w=0.26`, `hip_hw=0.82`, `jacket_waist_hw=0.54`
- Fast rebuild command (copy-paste, run from repo root):
  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```
- Pass thresholds: silhouette/turnaround ≥7.0, technical ≥8.0
- After every task: commit with short-hash entry in `CHANGELOG.md`

---

### Task 1: Fix arm fill geometry (wings)

**Root cause:** `_fill_arm` in `gen_humanoid_template.py` uses catmull_rom with two control points at the same z-height at the armpit (`ao=0.80` and `ai=0.62` both at `az`). Catmull_rom overshoots the outer control point, creating a balloon/wing shape. Additionally `arm_o_b = torso_hw_s + 0.05 = 0.80` then `ai = arm_o_b - 0.18 = 0.62` hard-codes arm width to 0.18 regardless of the character's `arm_w` anatomy param.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py:292-313` (`_fill_arm`)

**Interfaces:**
- Consumes: `lm["arm_o"]` (= `torso_hw_s + 0.05`), `lm["arm_w_anat"]` (= anatomy `arm_w`), `lm["armpit_left/right"]`, `lm["elbow_left/right"]`, `lm["wrist_left/right"]`
- Produces: polyline arm tube stroke on `frame`; must align outer edge with torso body edge at armpit

- [ ] **Step 1: Understand current shape**

  Open `pipeline/character/infrastructure/gen_humanoid_template.py` and read `_fill_arm` (lines 292–313). Note:
  - `arm_o_b = lm.get("torso_hw_s", TORSO_HW_S) + 0.05` → 0.80
  - `ao = side * 0.80`, `ai = side * 0.62` — both at `az` (same height)
  - 6-point catmull_rom cyclic: the overshoot at the armpit top causes wings

- [ ] **Step 2: Replace with trapezoid polyline**

  Replace the entire `_fill_arm` function body with:

  ```python
  def _fill_arm(frame, lm, mat_idx, side: int):
      _, az = lm["armpit_left" if side == -1 else "armpit_right"]
      wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
      arm_o_b = lm["arm_o"]                    # torso_hw_s + 0.05
      aw      = lm["arm_w_anat"]               # anatomy arm_w
      ao = side * arm_o_b
      ai = side * (arm_o_b - aw)
      wo = side * (abs(wx) + aw * 0.40)
      wi = side * (abs(wx) - aw * 0.40)
      pts = [
          (ai, 0, az),
          (ao, 0, az),
          (wo, 0, wz + 0.05),
          (wi, 0, wz + 0.05),
      ]
      add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=2, cyclic=True)
  ```

  Key changes:
  - 4-point trapezoid instead of 6-point catmull_rom — no overshoot possible
  - Uses `lm["arm_w_anat"]` (0.26 for Sasha) instead of hard-coded 0.18
  - No elbow control point — the sleeve is a clean straight taper

- [ ] **Step 3: Rebuild template and render**

  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```

- [ ] **Step 4: View and score renders**

  Open `renders/sasha/turnaround_office_front.png` and `renders/sasha/silhouette_office_front.png`.

  Check: arm fills should now taper cleanly from armpit to wrist without any outward balloon. Score silhouette ≥7.0. If wing still visible, check that `lm["arm_o"]` is correct by logging it at build time — it should be 0.80.

- [ ] **Step 5: Commit**

  ```bash
  git add pipeline/character/infrastructure/gen_humanoid_template.py
  git commit -m "fix: replace catmull_rom arm fill with trapezoid — eliminates shoulder wings"
  ```
  Add one-line entry to `CHANGELOG.md` under today's header.

---

### Task 2: Fix blazer hem peplum flare

**Root cause:** `draw_blazer` in `costume_pieces.py` draws two half-shapes (right + left) each going from neck → shoulder → armpit → waist → **hip (wide at 0.82)** → **center (0.0)**. The catmull_rom sweep from `waist_hw=0.42` out to `hip_hw=0.82` and back to `0.0` creates a pronounced peplum/skirt flare at the hem. A professional blazer has a straight or slightly curved hem — it does NOT flare.

**Files:**
- Modify: `pipeline/costume/infrastructure/costume_pieces.py:519-538` (`draw_blazer`, right_ctrl and left_ctrl arrays)

**Interfaces:**
- Consumes: `lm["neck_bot"]`, `lm["armpit_left"]`, `lm["waist_left"]`, `lm["hip_left"]`, `lm["arm_o"]`, `lm["sh_neck"]`, `lm["sh_peak_z"]`, `params.hip_hw`, `params.jacket_waist_hw`, `params.waist_suppression`
- Produces: two cyclic fill strokes on `"GP.Suit"` material, `"color"` layer

- [ ] **Step 1: Change blazer control points to straight-sided hem**

  In `draw_blazer` (line ~519), replace the `right_ctrl` and `left_ctrl` arrays. The fix: remove the wide hip point and close at `waist_hw` width, running straight down to the hem at `hip_z`. This gives a clean box-bottom blazer silhouette.

  ```python
  # BEFORE (lines 519-538):
  right_ctrl = [
      ( 0.0,            0.01, neck_z),
      ( sh_neck,        0.01, neck_z),
      ( arm_o,          0.01, sh_peak_z),
      ( arm_o - 0.01,   0.01, armpit_z),
      ( waist_hw,       0.01, waist_z + 0.08),
      ( params.hip_hw,  0.01, hip_z),
      ( 0.0,            0.01, hip_z),
  ]
  left_ctrl = [
      ( 0.0,            0.01, neck_z),
      (-sh_neck,        0.01, neck_z),
      (-arm_o,          0.01, sh_peak_z),
      (-(arm_o - 0.01), 0.01, armpit_z),
      (-waist_hw,       0.01, waist_z + 0.08),
      (-params.hip_hw,  0.01, hip_z),
      ( 0.0,            0.01, hip_z),
  ]

  # AFTER:
  right_ctrl = [
      ( 0.0,            0.01, neck_z),
      ( sh_neck,        0.01, neck_z),
      ( arm_o,          0.01, sh_peak_z),
      ( arm_o - 0.01,   0.01, armpit_z),
      ( waist_hw,       0.01, waist_z + 0.08),
      ( waist_hw,       0.01, hip_z),
      ( 0.0,            0.01, hip_z),
  ]
  left_ctrl = [
      ( 0.0,            0.01, neck_z),
      (-sh_neck,        0.01, neck_z),
      (-arm_o,          0.01, sh_peak_z),
      (-(arm_o - 0.01), 0.01, armpit_z),
      (-waist_hw,       0.01, waist_z + 0.08),
      (-waist_hw,       0.01, hip_z),
      ( 0.0,            0.01, hip_z),
  ]
  ```

  The single change: replace `params.hip_hw` with `waist_hw` in the penultimate control point. This keeps the blazer side at waist width (`0.42`) all the way down to the hem at `hip_z`, eliminating the peplum.

- [ ] **Step 2: Rebuild template and render**

  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```

- [ ] **Step 3: View and score**

  Open `renders/sasha/turnaround_office_front.png`. The blazer bottom should now fall straight from waist to hem with no flare. Score turnaround ≥7.0. If the blazer looks too boxy, try adding a slight outward curve by replacing `(waist_hw, hip_z)` with `(waist_hw + 0.04, hip_z)`.

- [ ] **Step 4: Commit**

  ```bash
  git add pipeline/costume/infrastructure/costume_pieces.py
  git commit -m "fix: remove blazer peplum flare — keep waist_hw width down to hem"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 3: Hide prop objects (cyan badge, tablet always-on)

**Root cause:** `attach_accessory` in `stroke_variants.py` appends `prop.lapel_pin` and `prop.tablet` as separate Blender mesh objects with no visibility keyframes. These objects are always visible at every frame. The lapel pin visual is already handled by the `"lapel_pin"` GP stroke piece in Sasha's office look — the mesh prop is redundant and produces the cyan square artifact.

**Files:**
- Modify: `pipeline/gp/infrastructure/stroke_variants.py:155-176` (`attach_accessory`)

**Interfaces:**
- Consumes: `acc_config` dict with keys `type`, `color`, `attach`; `gp_obj`
- Produces: prop object attached to armature (or hidden from render)

- [ ] **Step 1: Set all appended props to hide_render by default**

  In `attach_accessory`, after line 174 (`_override_first_material_fill(prop_obj, color)`), set the prop hidden from render:

  ```python
  # CURRENT code (lines 155-176):
  def attach_accessory(scene, gp_obj, acc_config: dict, props_library_path: str) -> None:
      acc_type = acc_config["type"]
      color = acc_config["color"]
      attach = acc_config["attach"]
      bone_name = get_attach_bone(attach)

      bpy.ops.wm.append(
          filepath=props_library_path + "/Collection/" + acc_type,
          directory=props_library_path + "/Collection/",
          filename=acc_type,
      )
      prop_name = f"prop.{acc_type}"
      if prop_name in bpy.data.objects:
          prop_obj = bpy.data.objects[prop_name]
          arm_obj = _get_armature(gp_obj)
          if arm_obj and bone_name in arm_obj.data.bones:
              prop_obj.parent = arm_obj
              prop_obj.parent_type = "BONE"
              prop_obj.parent_bone = bone_name
              _override_first_material_fill(prop_obj, color)
          else:
              prop_obj.hide_render = True

  # AFTER — add hide_render=True unconditionally after parenting:
  def attach_accessory(scene, gp_obj, acc_config: dict, props_library_path: str) -> None:
      acc_type = acc_config["type"]
      color = acc_config["color"]
      attach = acc_config["attach"]
      bone_name = get_attach_bone(attach)

      bpy.ops.wm.append(
          filepath=props_library_path + "/Collection/" + acc_type,
          directory=props_library_path + "/Collection/",
          filename=acc_type,
      )
      prop_name = f"prop.{acc_type}"
      if prop_name in bpy.data.objects:
          prop_obj = bpy.data.objects[prop_name]
          arm_obj = _get_armature(gp_obj)
          if arm_obj and bone_name in arm_obj.data.bones:
              prop_obj.parent = arm_obj
              prop_obj.parent_type = "BONE"
              prop_obj.parent_bone = bone_name
              _override_first_material_fill(prop_obj, color)
          prop_obj.hide_render = True
          prop_obj.hide_viewport = True
  ```

  The `lapel_pin` visual is drawn as a GP stroke by the `"lapel_pin"` piece in the office look — no separate mesh object needed. Same for `tablet` — if needed later, it can be drawn as GP strokes.

- [ ] **Step 2: Rebuild and render**

  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```

- [ ] **Step 3: View and verify**

  Open `renders/sasha/turnaround_office_front.png` and `renders/sasha/turnaround_field_front.png`. The cyan square badge and tablet outline should be gone. The `lapel_pin` GP stroke piece (small cyan circle on the chest) should still appear in the office turnaround — verify it's drawn by the look, not the mesh.

- [ ] **Step 4: Commit**

  ```bash
  git add pipeline/gp/infrastructure/stroke_variants.py
  git commit -m "fix: hide prop mesh objects from render — lapel_pin/tablet drawn via GP look pieces"
  ```
  Add `CHANGELOG.md` entry.

---

### Task 4: Smooth hair bob shape

**Root cause:** `_fill_hair_bob` uses `add_polyline_stroke`, which connects 18 control points with straight line segments. The crown area has only 2 points (`(-0.08, chin+1.00)` and `(0.08, chin+1.00)`) creating a visible flat horizontal notch at the top. Switching to `add_curve_stroke` applies catmull_rom smoothing, rounding the crown and all temple/jaw angles.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py:129-130` (`_fill_hair_bob`)

**Interfaces:**
- Consumes: `_bob_pts(lm["chin_z"])` — list of 18 (x, y, z) tuples
- Produces: single cyclic hair fill stroke on `frame`

- [ ] **Step 1: Switch polyline to curve stroke**

  Replace line 130 in `_fill_hair_bob`:

  ```python
  # BEFORE:
  def _fill_hair_bob(frame, lm, mat_idx):
      add_polyline_stroke(frame, _bob_pts(lm["chin_z"]), mat_idx=mat_idx, line_width=1, cyclic=True)

  # AFTER:
  def _fill_hair_bob(frame, lm, mat_idx):
      add_curve_stroke(frame, _bob_pts(lm["chin_z"]), mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)
  ```

  `add_curve_stroke` uses catmull_rom subdivision (default `subdivisions=12`) on the 18 control points, producing a smooth rounded shape instead of 18 straight segments.

- [ ] **Step 2: Rebuild template and render**

  ```powershell
  $b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
  & $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
  & $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
  & $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
  ```

- [ ] **Step 3: View and score emotions**

  Open `renders/sasha/emotion_neutral.png` (head close-up). Hair crown should now be a smooth rounded cap with no angular facets. Score emotion quality ≥7.0.

  If the crown now spikes or creates an unexpected bump, the catmull_rom may overshoot the flat-top control points. Fix: replace `( 0.08, 0, chin + 1.00)` and `(-0.08, 0, chin + 1.00)` with a single crown point `( 0.0, 0, chin + 1.02)` to give catmull_rom a smooth arc to follow.

- [ ] **Step 4: Commit**

  ```bash
  git add pipeline/character/infrastructure/gen_humanoid_template.py
  git commit -m "fix: smooth hair bob — switch from polyline to curve_stroke for rounded crown"
  ```
  Add `CHANGELOG.md` entry.

---

## Final Check

After all four tasks, run a full render and score all categories:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/`:
- `turnaround_office_front.png` — no wings, straight blazer hem, no cyan badge
- `turnaround_field_front.png` — no wings, no cyan badge, no tablet outline
- `silhouette_office_front.png` — clean silhouette, no peplum bump
- `emotion_neutral.png` — smooth rounded hair crown

Scores to hit:
- Turnarounds: ≥7.0
- Silhouettes: ≥7.0
- Emotions: ≥7.0
- Technical (no artifacts): ≥8.0

If any score misses, return to the relevant task and iterate.
