# Sasha Visual Quality — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `renders/sasha/turnaround_office_front.png` visually match `characters/sasha/front.jpeg` — the reference image is the only quality bar that matters.

**Architecture:** Replace all 4-point rectangular body polygons with organic 10–16 point curves; redesign the jacket as a 3-layer composited system (body → shirt V → lapels); add a hard-edge cel shadow pass; upgrade hair with highlight strip and volume; strengthen face features. A mandatory quality-gate iteration loop at the end re-runs the full build+render cycle until the render visually matches the reference — there is no "declare done" without that match.

**Tech Stack:** Blender 5.0 Grease Pencil v3, Python 3.11, `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `pipeline/assemble_characters.py`

**Reference image (the only truth):** `characters/sasha/front.jpeg`

**Build command (copy-paste, run from repo root after each change):**
```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

**View command (compare renders against reference):**
```powershell
# View these two images side by side after every build:
# renders/sasha/turnaround_office_front.png   ← what we generated
# characters/sasha/front.jpeg                  ← ground truth
```

---

## File Map

| File | What changes |
|------|-------------|
| `pipeline/gen_humanoid_template.py` | Organic body geometry (torso/arm/leg/shoe), shadow materials + layers, hair volume, face features, camera scale, background colour |
| `pipeline/costume_pieces.py` | Jacket lapel architecture (3-layer system), line weight hierarchy on costume strokes |
| `pipeline/assemble_characters.py` | Background world colour set at render time |

---

## Task 1: Fix Camera Scale + Grey Background

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_add_sprite_cameras` function (line ~232 in assemble_characters.py) and world setup
- Modify: `pipeline/assemble_characters.py` — set background before saving

**Why:** The character currently fills ~40% of the 512×512 frame and renders on white. The reference has a neutral grey background (#737373) and the character fills ~80% of the frame.

- [ ] **Step 1: Fix ortho_scale in `_add_sprite_cameras`**

In `pipeline/assemble_characters.py`, find `_add_sprite_cameras` and change `ortho_scale`:

```python
def _add_sprite_cameras(scene, char_name: str) -> None:
    center_z = 2.5
    positions_rots = {
        "front":   ((0.0,   -6.0, center_z), (1.5708, 0.0, 0.0)),
        "side":    ((6.0,    0.0, center_z), (1.5708, 0.0, 1.5708)),
        "quarter": ((4.243, -4.243, center_z), (1.5708, 0.0, 0.7854)),
    }
    for angle_name, (loc, rot) in positions_rots.items():
        bpy.ops.object.camera_add(rotation=rot, location=loc)
        cam = bpy.context.active_object
        cam.name = f"{char_name}_{angle_name}_cam"
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 4.5   # was 7.0 — fills frame better
```

- [ ] **Step 2: Set world background to grey in `assemble_character`**

In `pipeline/assemble_characters.py`, add background setup inside `assemble_character`, just before the `bpy.ops.wm.save_as_mainfile` call:

```python
    # Grey background matching reference (#737373)
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    world.use_nodes = False
    world.color = (0.200, 0.200, 0.200)  # linear ~#737373
```

- [ ] **Step 3: Build and render, view result**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_front.png`. Expected: character is larger in frame, grey background visible.

- [ ] **Step 4: Commit**

```powershell
git add pipeline/assemble_characters.py
git commit -m "fix: camera ortho_scale 7.0→4.5, add grey world background to match reference"
```

---

## Task 2: Organic Torso Geometry

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_fill_torso`, `_fill_shirt_front`, `_outline_front`

**Why:** The torso is currently a 4-point trapezoid. The reference shows clear shoulder roundness, armpit concavity, waist nip, and hip flare — all lost with 4 points.

- [ ] **Step 1: Add `hip_hw` constant and update `_fill_torso` to 10 points**

Replace the entire `_fill_torso` function:

```python
HIP_HW = 0.47   # add this constant near TORSO_HW_S at top of file

def _fill_torso(frame, lm, mat_idx):
    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    armpit_z = top - (top - waist_z) * 0.18   # ~18% down from shoulder

    _stroke(frame, [
        (-TORSO_HW_S,        0, top),            # left shoulder
        (-TORSO_HW_S - 0.05, 0, top - 0.10),    # shoulder round
        (-TORSO_HW_S - 0.04, 0, armpit_z),      # armpit concave
        (-JACKET_WAIST_HW,   0, waist_z + 0.08),# waist nip left
        (-HIP_HW,            0, hip_z),          # hip flare left
        ( HIP_HW,            0, hip_z),          # hip flare right
        ( JACKET_WAIST_HW,   0, waist_z + 0.08),# waist nip right
        ( TORSO_HW_S + 0.04, 0, armpit_z),      # armpit concave right
        ( TORSO_HW_S + 0.05, 0, top - 0.10),    # shoulder round right
        ( TORSO_HW_S,        0, top),            # right shoulder
    ], mat_idx, 1)
```

- [ ] **Step 2: Update `_fill_shirt_front` to V-shape**

Replace `_fill_shirt_front` to match the V-opening shape visible in the reference:

```python
def _fill_shirt_front(frame, lm, mat_idx):
    neck = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]

    # Shirt exposed region: narrow at collar, wider at buttons, closes at bottom
    _stroke(frame, [
        (-0.07, 0, neck),
        ( 0.07, 0, neck),
        ( 0.29, 0, waist_z + 0.14),
        ( 0.0,  0, waist_z - 0.08),   # narrows below buttons
        (-0.29, 0, waist_z + 0.14),
    ], mat_idx, 1)
```

- [ ] **Step 3: Update `_outline_front` torso section to match organic shape**

In `_outline_front`, replace the torso outline block:

```python
def _outline_front(frame, lm, mat_idx):
    _stroke(frame, _oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=24), mat_idx, 25)

    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    armpit_z = top - (top - waist_z) * 0.18

    # Organic torso outline — matches _fill_torso exactly
    _stroke(frame, [
        (-TORSO_HW_S,        0, top),
        (-TORSO_HW_S - 0.05, 0, top - 0.10),
        (-TORSO_HW_S - 0.04, 0, armpit_z),
        (-JACKET_WAIST_HW,   0, waist_z + 0.08),
        (-HIP_HW,            0, hip_z),
        ( HIP_HW,            0, hip_z),
        ( JACKET_WAIST_HW,   0, waist_z + 0.08),
        ( TORSO_HW_S + 0.04, 0, armpit_z),
        ( TORSO_HW_S + 0.05, 0, top - 0.10),
        ( TORSO_HW_S,        0, top),
    ], mat_idx, 30)   # heavier weight for silhouette

    # Arms (updated in Task 3)
    for side in (1, -1):
        wrist_z = lm["wrist_left" if side == -1 else "wrist_right"][1]
        ix = side * (TORSO_HW_S + 0.01)
        ox = side * (TORSO_HW_S + ARM_W + 0.01)
        _stroke(frame, [(ix, 0, top), (ox, 0, top),
            (ox * 0.85, 0, wrist_z), (ix * 0.85, 0, wrist_z)], mat_idx, 25)
        ix2, ox2 = side * 0.04, side * (0.04 + LEG_W)
        _stroke(frame, [
            (ix2, 0, hip_z), (ox2, 0, hip_z),
            (ox2 - side * 0.03, 0, lm["shoe_top"]),
            (ix2 + side * 0.03, 0, lm["shoe_top"]),
        ], mat_idx, 30)
        toe  = side * (0.04 + LEG_W + 0.07)
        heel = side * 0.0
        _stroke(frame, [
            (heel, 0, lm["shoe_top"]), (toe, 0, lm["shoe_top"]),
            (toe + side * 0.01, 0, lm["floor"]), (heel, 0, lm["floor"]),
        ], mat_idx, 30)
    for side in (1, -1):
        _stroke(frame, [
            (side * 0.08, 0, top),
            (side * 0.26, 0, waist_z + 0.10),
        ], mat_idx, 18, cyclic=False)
```

- [ ] **Step 4: Build and render, view**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_front.png`. Expected: torso has visible shoulder roundness, waist nip, hip flare. Still blocky arms/legs — that is Task 3.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: organic torso geometry — 10-point polygon with shoulder curve, waist nip, hip flare"
```

---

## Task 3: Organic Arms, Legs, Shoes

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_fill_arm`, `_fill_leg`, `_fill_shoe`, `_outline_front` arm/leg sections

**Why:** Arms and legs are currently 4-point rectangles. The reference shows arms with shoulder roundness and elbow taper, legs with slight knee definition.

- [ ] **Step 1: Update `_fill_arm` to 6-point organic shape**

```python
def _fill_arm(frame, lm, mat_idx, side: int):
    top = lm["neck_bot"]
    ex, ez = lm["elbow_left" if side == -1 else "elbow_right"]
    wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]

    # Inner edge (closer to body), outer edge (away from body)
    si = side * (TORSO_HW_S + 0.01)         # inner at shoulder
    so = side * (TORSO_HW_S + ARM_W + 0.01) # outer at shoulder
    ei = side * (abs(ex) - 0.03)             # inner at elbow
    eo = side * (abs(ex) + 0.09)             # outer at elbow (slight bulge)
    wi = side * (abs(wx) - 0.02)             # inner at wrist
    wo = side * (abs(wx) + 0.07)             # outer at wrist (tapers)

    _stroke(frame, [
        (si, 0, top),
        (so, 0, top),
        (eo, 0, ez),
        (wo, 0, wz + 0.05),
        (wi, 0, wz + 0.05),
        (ei, 0, ez),
    ], mat_idx, 1)
```

- [ ] **Step 2: Update `_fill_leg` to 6-point organic shape**

```python
def _fill_leg(frame, lm, mat_idx, side: int):
    hip_z = lm["hip_left"][1]
    kx, kz = lm["knee_left" if side == -1 else "knee_right"]
    ax, az = lm["ankle_left" if side == -1 else "ankle_right"]

    hi = side * 0.05                    # inner at hip (crotch region)
    ho = side * (0.05 + LEG_W)          # outer at hip
    ki = side * (abs(kx) - 0.04)        # inner at knee (slight inward taper)
    ko = side * (abs(kx) + 0.12)        # outer at knee
    ai = side * (abs(ax) - 0.03)        # inner at ankle (slim)
    ao = side * (abs(ax) + 0.09)        # outer at ankle

    _stroke(frame, [
        (hi, 0, hip_z),
        (ho, 0, hip_z),
        (ko, 0, kz),
        (ao, 0, az),
        (ai, 0, az),
        (ki, 0, kz),
    ], mat_idx, 1)
```

- [ ] **Step 3: Update `_fill_shoe` to match reference (closed-toe pump with heel)**

```python
def _fill_shoe(frame, lm, mat_idx, side: int):
    ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
    floor = lm["floor"]
    shoe_top = lm["shoe_top"]

    # Shoe sole — slim, slightly pointed
    toe_x  = side * (abs(ax) + 0.13)
    heel_x = side * (abs(ax) - 0.12)

    _stroke(frame, [
        (heel_x, 0, az),              # heel top
        (heel_x, 0, floor + 0.03),   # heel base
        (heel_x + side * 0.02, 0, floor),  # heel-sole join
        (toe_x - side * 0.02, 0, floor),   # sole bottom
        (toe_x,  0, floor + 0.04),    # toe tip
        (toe_x,  0, az - 0.02),       # toe top
    ], mat_idx, 1)

    # Heel block — separate small polygon behind ankle
    heel_block_x = heel_x + side * 0.01
    _stroke(frame, [
        (heel_block_x,              0, az - 0.06),
        (heel_block_x + side * 0.03, 0, az - 0.06),
        (heel_block_x + side * 0.03, 0, floor),
        (heel_block_x,              0, floor),
    ], mat_idx, 1)
```

- [ ] **Step 4: Update arm and leg outline sections in `_outline_front`**

In `_outline_front`, replace the arm loop and leg loop:

```python
    # Arms — match _fill_arm organic shape
    for side in (1, -1):
        ex, ez = lm["elbow_left" if side == -1 else "elbow_right"]
        wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
        si = side * (TORSO_HW_S + 0.01)
        so = side * (TORSO_HW_S + ARM_W + 0.01)
        ei = side * (abs(ex) - 0.03)
        eo = side * (abs(ex) + 0.09)
        wi = side * (abs(wx) - 0.02)
        wo = side * (abs(wx) + 0.07)
        _stroke(frame, [
            (si, 0, top), (so, 0, top),
            (eo, 0, ez), (wo, 0, wz + 0.05),
            (wi, 0, wz + 0.05), (ei, 0, ez),
        ], mat_idx, 28)

    # Legs — match _fill_leg organic shape
    for side in (1, -1):
        kx, kz = lm["knee_left" if side == -1 else "knee_right"]
        ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
        hi = side * 0.05
        ho = side * (0.05 + LEG_W)
        ki = side * (abs(kx) - 0.04)
        ko = side * (abs(kx) + 0.12)
        ai = side * (abs(ax) - 0.03)
        ao = side * (abs(ax) + 0.09)
        _stroke(frame, [
            (hi, 0, hip_z), (ho, 0, hip_z),
            (ko, 0, kz), (ao, 0, az),
            (ai, 0, az), (ki, 0, kz),
        ], mat_idx, 28)

    # Shoes — match _fill_shoe
    for side in (1, -1):
        ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
        toe_x  = side * (abs(ax) + 0.13)
        heel_x = side * (abs(ax) - 0.12)
        heel_block_x = heel_x + side * 0.01
        _stroke(frame, [
            (heel_x, 0, az), (heel_x, 0, floor + 0.03),
            (heel_x + side * 0.02, 0, floor),
            (toe_x - side * 0.02, 0, floor),
            (toe_x, 0, floor + 0.04), (toe_x, 0, az - 0.02),
        ], mat_idx, 28)
        _stroke(frame, [
            (heel_block_x, 0, az - 0.06),
            (heel_block_x + side * 0.03, 0, az - 0.06),
            (heel_block_x + side * 0.03, 0, floor),
            (heel_block_x, 0, floor),
        ], mat_idx, 22)
```

- [ ] **Step 5: Build and render, view**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_front.png`. Expected: arms taper, elbow bulge visible, legs slim at ankle, shoe has distinct heel block.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: organic arms, legs, shoes — 6-point polygons with elbow, knee taper, heel block"
```

---

## Task 4: Jacket Lapel Architecture

**Files:**
- Modify: `pipeline/costume_pieces.py` — replace `draw_office_blazer` and `draw_office_shirt_detail` with a 3-layer composited jacket system

**Why:** The current jacket draws two side panels with a shirt rectangle between them. There are no visible lapels. The reference shows prominent notched lapels forming a V-collar — this is the defining feature of Sasha's silhouette.

**Architecture:** Within a single GP frame, strokes are composited in the order they are added — later strokes render on top. The new draw order is:
1. Full jacket body fill (navy, base)
2. Shirt V fill (pale blue, on top — creates the visible shirt region)
3. Right lapel fill (navy, on top of shirt — covers right side of V)
4. Left lapel fill (navy, on top of shirt — covers left side of V)
5. Collar notch detail (outline stroke)
6. Buttons, pocket flaps, cuffs, outline strokes

- [ ] **Step 1: Replace `draw_office_blazer` with the 3-layer jacket system**

Remove the existing `draw_office_blazer` function entirely and replace with three new functions:

```python
def _draw_jacket_body(frame, lm, suit_mat_idx, suit_fill=None):
    """Full jacket body fill — covers torso from shoulder to hip."""
    _, neck_z  = lm["neck_bottom"]
    sl_x, _   = lm["shoulder_left"]
    sr_x, _   = lm["shoulder_right"]
    _, waist_z = lm["waist_left"]
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    armpit_z   = neck_z - (neck_z - waist_z) * 0.18

    # Left panel (viewer's left = character's right)
    add_polyline_stroke(frame, [
        ( 0.0,           0.01, neck_z),
        ( sr_x + 0.05,   0.01, neck_z - 0.10),
        ( sr_x + 0.04,   0.01, armpit_z),
        ( 0.36,          0.01, waist_z + 0.08),
        ( hr_x,          0.01, hr_z),
        ( 0.0,           0.01, hr_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)

    # Right panel (viewer's right = character's left)
    add_polyline_stroke(frame, [
        ( 0.0,            0.01, neck_z),
        ( sl_x - 0.05,    0.01, neck_z - 0.10),
        ( sl_x - 0.04,    0.01, armpit_z),
        (-0.36,           0.01, waist_z + 0.08),
        ( hl_x,           0.01, hl_z),
        ( 0.0,            0.01, hl_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)


def _draw_shirt_v(frame, lm, shirt_mat_idx, shirt_fill=None):
    """Pale blue shirt V — the visible shirt region between lapels."""
    _, neck_z  = lm["neck_bottom"]
    _, waist_z = lm["waist_left"]
    _, hl_z    = lm["hip_left"]

    button_z = waist_z + 0.10

    add_polyline_stroke(frame, [
        (-0.08, 0.02, neck_z),
        ( 0.08, 0.02, neck_z),
        ( 0.29, 0.02, button_z + 0.12),   # opens wide at chest level
        ( 0.26, 0.02, button_z),           # narrows near buttons
        ( 0.0,  0.02, button_z - 0.10),   # closes at bottom
        (-0.26, 0.02, button_z),
        (-0.29, 0.02, button_z + 0.12),
    ], mat_idx=shirt_mat_idx, line_width=1, cyclic=True, fill_color=shirt_fill)


def _draw_left_lapel(frame, lm, suit_mat_idx, out_mat_idx, suit_fill=None):
    """Left lapel (viewer's left). Overlaps shirt V, revealing the V-collar shape."""
    _, neck_z   = lm["neck_bottom"]
    sr_x, _     = lm["shoulder_right"]
    _, waist_z  = lm["waist_left"]

    button_z = waist_z + 0.10

    # The lapel: top follows jacket shoulder, inner edge cuts diagonally to button
    add_polyline_stroke(frame, [
        ( 0.08,          0.03, neck_z),           # inner top (collar notch point)
        ( sr_x * 0.60,   0.03, neck_z - 0.04),   # angling to shoulder
        ( sr_x * 0.62,   0.03, neck_z - 0.36),   # shoulder descent
        ( 0.30,          0.03, button_z + 0.12),  # outer bottom
        ( 0.27,          0.03, button_z + 0.02),  # inner bottom
    ], mat_idx=suit_mat_idx, line_width=2, cyclic=True, fill_color=suit_fill)

    # Lapel inner edge — visible crease line
    add_polyline_stroke(frame, [
        ( 0.08,  -0.03, neck_z),
        ( 0.27,  -0.03, button_z + 0.02),
    ], mat_idx=out_mat_idx, line_width=14, cyclic=False)


def _draw_right_lapel(frame, lm, suit_mat_idx, out_mat_idx, suit_fill=None):
    """Right lapel (viewer's right). Mirror of left lapel."""
    _, neck_z   = lm["neck_bottom"]
    sl_x, _     = lm["shoulder_left"]
    _, waist_z  = lm["waist_left"]

    button_z = waist_z + 0.10

    add_polyline_stroke(frame, [
        (-0.08,          0.03, neck_z),
        ( sl_x * 0.60,   0.03, neck_z - 0.04),
        ( sl_x * 0.62,   0.03, neck_z - 0.36),
        (-0.30,          0.03, button_z + 0.12),
        (-0.27,          0.03, button_z + 0.02),
    ], mat_idx=suit_mat_idx, line_width=2, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame, [
        (-0.08, -0.03, neck_z),
        (-0.27, -0.03, button_z + 0.02),
    ], mat_idx=out_mat_idx, line_width=14, cyclic=False)
```

- [ ] **Step 2: Replace `draw_office_shirt_detail` — cuffs only, shirt body removed (now handled by `_draw_shirt_v`)**

```python
def draw_office_cuffs(frame, lm, shirt_mat_idx, shirt_fill=None):
    """Shirt cuffs visible at jacket sleeve hem."""
    wl_x, wl_z = lm["wrist_left"]
    wr_x, wr_z = lm["wrist_right"]
    cuff_h = 0.08

    add_polyline_stroke(frame,
        [(wl_x + 0.02, -0.01, wl_z + cuff_h),
         (wl_x + 0.16, -0.01, wl_z + cuff_h),
         (wl_x + 0.16, -0.01, wl_z),
         (wl_x + 0.02, -0.01, wl_z)],
        mat_idx=shirt_mat_idx, line_width=15, cyclic=True, fill_color=shirt_fill)

    add_polyline_stroke(frame,
        [(wr_x - 0.16, -0.01, wr_z + cuff_h),
         (wr_x - 0.02, -0.01, wr_z + cuff_h),
         (wr_x - 0.02, -0.01, wr_z),
         (wr_x - 0.16, -0.01, wr_z)],
        mat_idx=shirt_mat_idx, line_width=15, cyclic=True, fill_color=shirt_fill)
```

- [ ] **Step 3: Update `draw_office_shirt_buttons` to use bigger, clearer buttons**

```python
def draw_office_shirt_buttons(frame, lm, out_mat_idx):
    _, waist_z = lm["waist_left"]
    button_z_top = waist_z + 0.14
    button_z_bot = waist_z - 0.02
    # Two clearly sized buttons on jacket (not shirt)
    for bz in (button_z_top, button_z_bot):
        add_polyline_stroke(frame, [(0.01, -0.01, bz), (0.01, -0.01, bz)],
                            mat_idx=out_mat_idx, line_width=28)
```

- [ ] **Step 4: Rewrite `draw_office_costume` to use new layered system**

```python
def draw_office_costume(frame, lm, gp_data):
    suit_idx   = _get_mat_idx(gp_data, "GP.Suit")
    shirt_idx  = _get_mat_idx(gp_data, "GP.Shirt")
    out_idx    = _get_mat_idx(gp_data, "GP.Outline")
    glow_idx   = _get_mat_idx(gp_data, "GP.Glow")
    suit_fill  = _get_fill_color(gp_data, "GP.Suit")
    shirt_fill = _get_fill_color(gp_data, "GP.Shirt")

    # Draw order within frame = front-to-back compositing (last drawn = on top)
    _draw_jacket_body(frame, lm, suit_idx, suit_fill)   # 1. base jacket
    _draw_shirt_v(frame, lm, shirt_idx, shirt_fill)      # 2. shirt V on top
    _draw_left_lapel(frame, lm, suit_idx, out_idx, suit_fill)   # 3. lapels over shirt
    _draw_right_lapel(frame, lm, suit_idx, out_idx, suit_fill)
    draw_office_collar_points(frame, lm, shirt_idx)       # 4. collar tips
    draw_office_hip_pockets(frame, lm, out_idx)           # 5. pocket flaps
    draw_office_cuffs(frame, lm, shirt_idx, shirt_fill)   # 6. cuffs
    draw_office_shirt_buttons(frame, lm, out_idx)         # 7. buttons
    draw_office_trousers(frame, lm, suit_idx, out_idx, suit_fill)
    draw_office_shoes(frame, lm, suit_idx, out_idx, suit_fill)
    draw_office_lapel_pin(frame, lm, glow_idx)
```

- [ ] **Step 5: Build and render, view**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_front.png`. Expected: **clear V-collar visible** — pale blue shirt in the center V-shape, navy lapels framing it, two lapel fills visible as separate shapes. This is the biggest visual upgrade in the plan.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/costume_pieces.py
git commit -m "feat: jacket lapel architecture — 3-layer composited system (body/shirt-V/lapels)"
```

---

## Task 5: Hard-Edge Cel Shadow System

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `MATERIALS`, `LAYERS`, add shadow fill functions, call them in `_draw_front`

**Why:** The reference has hard-edge 2-tone shading throughout (jacket fold shadows, skin cheekbone/jaw shadows, hair underside shadow). Without any shadow pass, the render looks completely flat — like a sticker, not a character.

- [ ] **Step 1: Add shadow materials to `MATERIALS` list**

In `gen_humanoid_template.py`, expand `MATERIALS`:

```python
MATERIALS = [
    ("GP.Outline",      None,                       (0.0,  0.0,  0.0,  1.0)),
    ("GP.Skin",         (0.769, 0.604, 0.424, 1.0), (0.0,  0.0,  0.0,  1.0)),
    ("GP.Skin.Shadow",  (0.490, 0.353, 0.216, 1.0), (0.0,  0.0,  0.0,  1.0)),  # #7D5A37
    ("GP.Shirt",        (0.635, 0.812, 0.996, 1.0), (0.0,  0.0,  0.0,  1.0)),
    ("GP.Suit",         (0.102, 0.204, 0.400, 1.0), (0.0,  0.0,  0.0,  1.0)),
    ("GP.Suit.Shadow",  (0.055, 0.110, 0.216, 1.0), (0.0,  0.0,  0.0,  1.0)),  # #1B2C57
    ("GP.Hair",         (0.239, 0.137, 0.078, 1.0), (0.0,  0.0,  0.0,  1.0)),
    ("GP.Hair.Shadow",  (0.102, 0.055, 0.024, 1.0), (0.0,  0.0,  0.0,  1.0)),  # #1A0E06
    ("GP.Hair.Hi",      (0.149, 0.071, 0.024, 1.0), (0.0,  0.0,  0.0,  1.0)),  # #260F06 — highlight
    ("GP.Accent",       (0.0,   1.0,   1.0,   1.0), (0.0,  0.0,  0.0,  1.0)),
    ("GP.Glow",         (0.0,   1.0,   1.0,   1.0), None),
]
```

Note: All RGB values above are already in linear space (Blender expects linear). The hex comments are sRGB approximations for reference.

- [ ] **Step 2: Add shadow layers to `LAYERS` list**

```python
LAYERS = [
    "fill.suit", "fill.suit.shadow",
    "fill.hair", "fill.hair.shadow", "fill.hair.hi",
    "fill.skin", "fill.skin.shadow",
    "fill.shirt", "fill.accent", "fill.glow",
    "detail", "outline",
    "face.base", "face.brows", "face.eyes", "face.mouth",
]
```

- [ ] **Step 3: Add shadow fill functions**

Add these new functions to `gen_humanoid_template.py` (after the existing fill functions):

```python
def _fill_suit_shadow(frame, lm, mat_idx):
    """Hard-edge suit shadow — right side of torso and trouser inner leg."""
    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    armpit_z = top - (top - waist_z) * 0.18

    # Right side torso shadow (cast by body depth)
    _stroke(frame, [
        ( 0.0,               0, top),
        ( TORSO_HW_S + 0.04, 0, armpit_z),
        ( JACKET_WAIST_HW,   0, waist_z + 0.08),
        ( HIP_HW,            0, hip_z),
        ( 0.0,               0, hip_z),
    ], mat_idx, 1)

    # Right arm shadow strip (outer half of right arm)
    ex, ez = lm["elbow_right"]
    wx, wz = lm["wrist_right"]
    eo = (TORSO_HW_S + ARM_W + 0.01)
    mid_o = eo * 0.92
    _stroke(frame, [
        (mid_o, 0, top),
        (eo, 0, top),
        (ex + 0.09, 0, ez),
        (wx + 0.07, 0, wz + 0.05),
        (wx, 0, wz + 0.05),
        (ex + 0.02, 0, ez),
    ], mat_idx, 1)


def _fill_skin_shadow(frame, lm, mat_idx):
    """Cheekbone shadow + jaw shadow — hard-edge."""
    chin = lm["chin_z"]
    face_cz = chin + HEAD_H * 0.42

    # Jaw shadow — crescent under chin
    jaw_pts = []
    for i in range(10):
        a = math.pi + math.pi * i / 9   # bottom half of oval
        jaw_pts.append((
            HEAD_W / 2 * 0.7 * math.cos(a),
            0,
            face_cz + HEAD_H * 0.42 * 0.2 * math.sin(a) - HEAD_H * 0.38
        ))
    # Just draw jaw shadow as a simple arc strip
    _stroke(frame, [
        (-0.22, 0, chin + 0.08),
        ( 0.0,  0, chin + 0.02),
        ( 0.22, 0, chin + 0.08),
        ( 0.18, 0, chin + 0.15),
        ( 0.0,  0, chin + 0.11),
        (-0.18, 0, chin + 0.15),
    ], mat_idx, 1)

    # Left cheek shadow (viewer's left)
    brow_z = lm["brow_z"]
    _stroke(frame, [
        ( 0.28, 0, brow_z - 0.10),
        ( 0.42, 0, brow_z - 0.20),
        ( 0.38, 0, brow_z - 0.50),
        ( 0.22, 0, brow_z - 0.45),
    ], mat_idx, 1)


def _fill_hair_shadow(frame, lm, mat_idx):
    """Dark underside strip of bob hair."""
    chin = lm["chin_z"]
    # Bottom crescent of hair — darker strip
    _stroke(frame, [
        (-0.55, 0, chin + 0.16),
        (-0.40, 0, chin + 0.04),
        ( 0.0,  0, chin + 0.02),
        ( 0.40, 0, chin + 0.04),
        ( 0.55, 0, chin + 0.16),
        ( 0.60, 0, chin + 0.38),
        ( 0.55, 0, chin + 0.60),
        (-0.55, 0, chin + 0.60),
        (-0.60, 0, chin + 0.38),
    ], mat_idx, 1)


def _fill_hair_highlight(frame, lm, mat_idx):
    """Lighter crown strip — gives hair volume."""
    chin = lm["chin_z"]
    _stroke(frame, [
        (-0.10, 0, chin + 1.12),
        ( 0.12, 0, chin + 1.14),
        ( 0.38, 0, chin + 1.04),
        ( 0.54, 0, chin + 0.88),
        ( 0.50, 0, chin + 0.72),
        ( 0.10, 0, chin + 0.80),
        (-0.10, 0, chin + 0.80),
    ], mat_idx, 1)
```

- [ ] **Step 4: Call shadow fills in `_draw_front`**

In `_draw_front`, add shadow fill calls using the new layers. Add immediately after the existing fill blocks:

```python
def _draw_front(layers, mi, lm, frame_num=FRONT_FRAME):
    suit_f = new_gp_frame(layers["fill.suit"], frame_number=frame_num)
    _fill_torso(suit_f, lm, mi["GP.Suit"])
    _fill_shirt_front(suit_f, lm, mi["GP.Shirt"])
    for s in (1, -1):
        _fill_arm(suit_f, lm, mi["GP.Suit"], s)
        _fill_leg(suit_f, lm, mi["GP.Suit"], s)
        _fill_shoe(suit_f, lm, mi["GP.Suit"], s)

    # ── Suit shadow ──────────────────────────────────────────────────────────
    suit_sh_f = new_gp_frame(layers["fill.suit.shadow"], frame_number=frame_num)
    _fill_suit_shadow(suit_sh_f, lm, mi["GP.Suit.Shadow"])

    skin_f = new_gp_frame(layers["fill.skin"], frame_number=frame_num)
    _fill_head(skin_f, lm, mi["GP.Skin"])
    _fill_neck(skin_f, lm, mi["GP.Skin"])
    for s in (1, -1):
        _fill_hand(skin_f, lm, mi["GP.Skin"], s)

    # ── Skin shadow ──────────────────────────────────────────────────────────
    skin_sh_f = new_gp_frame(layers["fill.skin.shadow"], frame_number=frame_num)
    _fill_skin_shadow(skin_sh_f, lm, mi["GP.Skin.Shadow"])

    hair_f = new_gp_frame(layers["fill.hair"], frame_number=frame_num)
    _fill_hair_bob(hair_f, lm, mi["GP.Hair"])

    # ── Hair shadow + highlight ───────────────────────────────────────────────
    hair_sh_f = new_gp_frame(layers["fill.hair.shadow"], frame_number=frame_num)
    _fill_hair_shadow(hair_sh_f, lm, mi["GP.Hair.Shadow"])
    hair_hi_f = new_gp_frame(layers["fill.hair.hi"], frame_number=frame_num)
    _fill_hair_highlight(hair_hi_f, lm, mi["GP.Hair.Hi"])

    # Shirt layer (for fill.shirt layer — not in original, reuse fill.skin)
    new_gp_frame(layers["fill.shirt"], frame_number=frame_num)
    new_gp_frame(layers["fill.accent"], frame_number=frame_num)
    new_gp_frame(layers["fill.glow"], frame_number=frame_num)
    new_gp_frame(layers["detail"], frame_number=frame_num)

    out_f = new_gp_frame(layers["outline"], frame_number=frame_num)
    _outline_front(out_f, lm, mi["GP.Outline"])
    _outline_hair_bob_front(out_f, lm, mi["GP.Outline"])

    # … (face code unchanged)
```

Note: `"GP.Suit.Shadow"`, `"GP.Skin.Shadow"`, `"GP.Hair.Shadow"`, `"GP.Hair.Hi"` must all exist in `mi`. Update the `mi` population loop in `build_humanoid_template` — it already iterates `MATERIALS` so no change needed there, it auto-populates.

- [ ] **Step 5: Build and render, view**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_front.png`. Expected: figure has visible depth — darker strip on right side of jacket, jaw/cheek shadow on face, darker hair underside, lighter hair crown.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: hard-edge cel shadow pass — suit/skin/hair shadow layers matching reference"
```

---

## Task 6: Hair Volume

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_bob_pts`, `_fill_hair_side`

**Why:** The bob shape is currently too symmetrical and round. The reference shows the characteristic inward curl at the jawline (front view) and a strong C-curve at the chin (side view). The highlight strip from Task 5 helps, but the shape itself needs fixing.

- [ ] **Step 1: Refine `_bob_pts` for the inward-curl shape**

```python
def _bob_pts(chin: float) -> list:
    """Front-view bob hair outline — asymmetric, chin-length with inward curl."""
    return [
        (-0.08, 0, chin + 1.13),   # top left — slight left of centre (side parting)
        ( 0.10, 0, chin + 1.15),   # top right peak
        ( 0.28, 0, chin + 1.10),   # right crown
        ( 0.50, 0, chin + 0.96),   # right ear level
        ( 0.62, 0, chin + 0.72),   # right side widest
        ( 0.60, 0, chin + 0.48),   # right side lower
        ( 0.48, 0, chin + 0.22),   # right curl-in starts
        ( 0.30, 0, chin + 0.06),   # right chin-curl
        ( 0.14, 0, chin + 0.02),   # centre-right jaw
        (-0.14, 0, chin + 0.02),   # centre-left jaw
        (-0.30, 0, chin + 0.06),   # left chin-curl
        (-0.48, 0, chin + 0.22),   # left curl-in starts
        (-0.60, 0, chin + 0.48),   # left side lower
        (-0.62, 0, chin + 0.72),   # left side widest
        (-0.50, 0, chin + 0.96),   # left ear level
        (-0.28, 0, chin + 1.09),   # left crown
    ]
```

- [ ] **Step 2: Refine `_fill_hair_side` for the C-curve inward at chin**

```python
def _fill_hair_side(frame, lm, mat_idx):
    """Side-view hair — prominent C-curve inward at chin level."""
    chin = lm["chin_z"]
    top = chin + HEAD_H * 1.0    # crown
    back_y = 0.38                # how far back hair extends
    curl_y = -0.05               # hair curls inward at chin (toward front)

    _stroke(frame, [
        (0, -0.05,  top),            # crown front
        (0,  back_y, top - 0.05),    # crown back
        (0,  back_y + 0.04, chin + 0.55),  # back of hair, mid level
        (0,  back_y - 0.06, chin + 0.12),  # back lower — C-curve starts
        (0,  curl_y, chin + 0.02),    # chin level — curl inward
        (0, -0.10,   chin + 0.20),    # front lower
        (0, -0.14,   chin + 0.60),    # front mid
        (0, -0.12,   chin + 0.90),    # front upper
    ], mat_idx, 1)
```

- [ ] **Step 3: Build and render side view too**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View both `turnaround_office_front.png` and `turnaround_office_side.png`. Compare to `front.jpeg` and `side.jpeg`. Expected: front bob has clear inward curl at jaw, side view shows C-curve hair falling toward chin.

- [ ] **Step 4: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: hair volume — bob C-curve inward curl, improved side-view hair shape"
```

---

## Task 7: Face Features — Almond Eyes, Strong Brows, Lip Definition

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_eyes`, `_brows`, `_nose`, `_mouth`, add `_iris`

**Why:** Face is the most emotionally critical part. Eyes in the reference are large, almond-shaped, with clearly readable iris. Brows are strong, thick, arched. Without these the character has no presence.

- [ ] **Step 1: Rewrite `_eyes` with almond shape + iris**

```python
def _eyes(frame, lm, mat_idx, openness=1.0):
    ey = lm["eye_z"]
    for side, ex in ((-1, -0.185), (1, 0.185)):
        rx, rz = 0.075, 0.038   # slightly wider/taller than before

        # Eyeball white fill — almond shape (wider at outer corner)
        pts = []
        for i in range(16):
            a = 2 * math.pi * i / 16
            # Squish inner half slightly for almond shape
            rx_mod = rx * (1.0 if math.cos(a) * side < 0 else 0.88)
            pts.append((ex + rx_mod * math.cos(a), 0, ey + rz * math.sin(a)))
        _stroke(frame, pts, mat_idx, 1)  # white fill — use GP.Skin material (reuse) or GP.Outline

        # Iris — filled circle, slightly off-center toward nose bridge
        iris_x = ex - side * 0.010
        iris_pts = _oval(iris_x, ey - 0.004, 0.040, 0.030, n=12)
        _stroke(frame, iris_pts, mat_idx, 1)

        # Pupil dot
        add_polyline_stroke(frame, [(iris_x, 0, ey - 0.004), (iris_x, 0, ey - 0.004)],
                            mat_idx=mat_idx, line_width=22, cyclic=False)

        # Upper lid — thick, with slight upturn at outer corner
        lid_z = ey + rz * openness
        outer_lift = 0.012 * openness
        _stroke(frame, [
            (ex - rx, 0, lid_z - rz * 0.5),
            (ex - rx * 0.3, 0, lid_z + 0.006),
            (ex, 0, lid_z + 0.008),
            (ex + rx * side * 0.6, 0, lid_z + outer_lift),
            (ex + rx * side * 1.0, 0, lid_z - rz * 0.3),
        ], mat_idx, 28, cyclic=False)

        # Lower lid — thin
        _stroke(frame, [
            (ex - rx, 0, ey - rz * 0.8),
            (ex, 0, ey - rz * 1.0),
            (ex + rx * side, 0, ey - rz * 0.6),
        ], mat_idx, 10, cyclic=False)
```

Note: The iris and eyeball fill both use `mat_idx` (GP.Outline material, which has show_fill=False by default). For the iris to be filled, we need a separate skin-toned material. Use `mi["GP.Skin"]` for the white/skin area and `mi["GP.Outline"]` for the dark iris. Pass both to `_eyes`:

```python
def _eyes(frame, lm, mat_idx, skin_mat_idx=None, openness=1.0):
    ey = lm["eye_z"]
    if skin_mat_idx is None:
        skin_mat_idx = mat_idx
    # ... (use skin_mat_idx for eyeball fill, mat_idx for outlines and iris)
```

Update both call sites in `_draw_front` to pass `skin_mat_idx`:

```python
# Call site 1 — inside the emotion loop (for FRONT_FRAME):
_eyes(new_gp_frame(layers["face.eyes"], frame_number=emo_frame), lm, mi["GP.Outline"],
      skin_mat_idx=mi["GP.Skin"], openness=spec["openness"])

# Call site 2 — outside the emotion loop (for other frames):
_eyes(new_gp_frame(layers["face.eyes"], frame_number=frame_num), lm, mi["GP.Outline"],
      skin_mat_idx=mi["GP.Skin"])
```

- [ ] **Step 2: Rewrite `_brows` — heavier, stronger arch**

```python
def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0):
    bz = lm["brow_z"]
    for side in (-1, 1):
        ex = side * 0.185
        mid_dz = (inner_dz + outer_dz) * 0.4
        pts = [
            (ex - side * 0.10, 0, bz + outer_dz),
            (ex - side * 0.04, 0, bz + outer_dz + mid_dz * 0.5),
            (ex,               0, bz + mid_dz),
            (ex + side * 0.07, 0, bz + inner_dz),
        ]
        # Draw brow twice — heavy stroke creates thick brow
        add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=26, cyclic=False)
        # Second offset stroke for thickness (arch underside)
        pts2 = [(x, y, z - 0.014) for x, y, z in pts]
        add_polyline_stroke(frame, pts2, mat_idx=mat_idx, line_width=14, cyclic=False)
```

- [ ] **Step 3: Strengthen `_nose`**

```python
def _nose(frame, lm, mat_idx):
    nz = lm["nose_z"]
    # Bridge shadow line
    add_polyline_stroke(frame,
        [(-0.02, 0, nz + 0.10), (0.0, 0, nz + 0.04), (0.0, 0, nz)],
        mat_idx=mat_idx, line_width=12, cyclic=False)
    # Nostril hints
    for side in (-1, 1):
        add_polyline_stroke(frame,
            [(side * 0.05, 0, nz + 0.04), (side * 0.07, 0, nz + 0.01)],
            mat_idx=mat_idx, line_width=10, cyclic=False)
```

- [ ] **Step 4: Update `_mouth` — `parted` shape to have lip volume**

```python
    elif shape == "parted":
        hw = 0.095
        # Upper lip — cupid's bow curve
        _stroke(frame, [
            (-hw,      0, mz + 0.018),
            (-hw * 0.5, 0, mz + 0.008),
            ( 0.0,     0, mz + 0.016),  # cupid's bow peak
            ( hw * 0.5, 0, mz + 0.008),
            ( hw,      0, mz + 0.018),
        ], mat_idx, 16, cyclic=False)
        # Lower lip — fuller curve
        _stroke(frame, [
            (-hw * 0.85, 0, mz - 0.016),
            ( 0.0,       0, mz - 0.028),
            ( hw * 0.85, 0, mz - 0.016),
        ], mat_idx, 14, cyclic=False)
        # Lip line separation
        _stroke(frame, [
            (-hw * 0.7, 0, mz + 0.002),
            ( 0.0,      0, mz - 0.006),
            ( hw * 0.7, 0, mz + 0.002),
        ], mat_idx, 10, cyclic=False)
```

- [ ] **Step 5: Build and render, view emotion renders**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/emotion_neutral.png`. Compare to `characters/sasha/expressions.jpeg` (Row 1, Col 1). Expected: eyes have almond shape with visible iris, eyebrows are clearly defined thick arches, lips have upper/lower distinction.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: face features — almond eyes with iris, strong brows (double-stroke), lip volume"
```

---

## Task 8: Side View Quality

**Files:**
- Modify: `pipeline/gen_humanoid_template.py` — `_fill_torso_side`, `_fill_arm_side`, `_fill_leg_side`, `_outline_side`

**Why:** The side view currently looks like stacked boxes — the torso is a thin rectangle, the arm is barely visible, the shoe has no heel. The reference side view shows a clear S-curve profile with jacket depth, visible hand, and distinct heel.

- [ ] **Step 1: Update `_fill_torso_side` to show jacket depth and S-curve**

```python
def _fill_torso_side(frame, lm, mat_idx):
    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]

    # Side profile: front at negative Y (toward camera), back at positive Y
    # S-curve: chest pushes forward slightly, small of back pulls back
    _stroke(frame, [
        (0, -0.18, top),              # front shoulder
        (0,  0.36, top),              # back shoulder
        (0,  0.32, top - 0.25),       # upper back
        (0,  0.28, waist_z + 0.15),   # small of back (inward)
        (0,  0.30, hip_z),            # back hip
        (0, -0.16, hip_z),            # front hip
        (0, -0.22, waist_z + 0.15),   # front waist (slightly forward)
        (0, -0.20, top - 0.25),       # chest (slightly forward)
    ], mat_idx, 1)
```

- [ ] **Step 2: Update `_fill_arm_side` — wider, clearly visible arm**

```python
def _fill_arm_side(frame, lm, mat_idx):
    top = lm["neck_bot"] - 0.02
    bot = lm["wrist_left"][1] + 0.08

    _stroke(frame, [
        (0, -0.30, top),
        (0, -0.10, top),
        (0, -0.10, top - 0.30),
        (0, -0.08, bot),
        (0, -0.24, bot),
        (0, -0.32, top - 0.30),
    ], mat_idx, 1)
```

- [ ] **Step 3: Update `_fill_shoe_side` — heel geometry**

```python
def _fill_shoe_side(frame, lm, mat_idx):
    floor = lm["floor"]
    shoe_top = lm["shoe_top"]

    # Sole — flat platform at floor
    _stroke(frame, [
        (0, -0.16, shoe_top),
        (0,  0.32, shoe_top),
        (0,  0.32, floor + 0.02),
        (0, -0.04, floor + 0.02),
        (0, -0.04, floor),
        (0, -0.16, floor),
    ], mat_idx, 1)

    # Heel block — back of shoe with elevation
    _stroke(frame, [
        (0, -0.16, shoe_top),
        (0, -0.06, shoe_top),
        (0, -0.06, floor + 0.18),   # heel height ~0.18 units
        (0, -0.16, floor + 0.18),
        (0, -0.16, floor),
        (0, -0.16, floor),
    ], mat_idx, 1)
```

- [ ] **Step 4: Update `_outline_side` to match new fills**

```python
def _outline_side(frame, lm, mat_idx):
    _stroke(frame, _oval_side(0.05, lm["head_cz"], 0.38, HEAD_H / 2, n=16), mat_idx, 25)

    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    shoe_top = lm["shoe_top"]
    floor = lm["floor"]

    # Torso — S-curve profile outline
    _stroke(frame, [
        (0, -0.18, top), (0,  0.36, top),
        (0,  0.32, top - 0.25), (0,  0.28, waist_z + 0.15),
        (0,  0.30, hip_z), (0, -0.16, hip_z),
        (0, -0.22, waist_z + 0.15), (0, -0.20, top - 0.25),
    ], mat_idx, 28)

    # Leg
    _stroke(frame, [
        (0, -0.14, hip_z), (0, 0.14, hip_z),
        (0, 0.12, shoe_top), (0, -0.14, shoe_top),
    ], mat_idx, 28)

    # Shoe
    _stroke(frame, [
        (0, -0.16, shoe_top), (0, 0.32, shoe_top),
        (0, 0.32, floor + 0.02), (0, -0.04, floor + 0.02),
        (0, -0.04, floor), (0, -0.16, floor),
    ], mat_idx, 28)
    _stroke(frame, [
        (0, -0.16, shoe_top), (0, -0.06, shoe_top),
        (0, -0.06, floor + 0.18), (0, -0.16, floor + 0.18),
    ], mat_idx, 22)
```

- [ ] **Step 5: Build and render side, view**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View `renders/sasha/turnaround_office_side.png`. Compare to `characters/sasha/side.jpeg`. Expected: S-curve profile visible, arm clearly separate from body, heel block distinct.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/gen_humanoid_template.py
git commit -m "feat: side view quality — S-curve torso, visible arm, heel geometry"
```

---

## Task 9: QUALITY GATE — Iterate Until Reference Match

**This task does not end until `renders/sasha/turnaround_office_front.png` is a close visual match to `characters/sasha/front.jpeg`.**

There is no score that declares success. The question is: does it look like the reference? The reference is the judge.

- [ ] **Step 1: Full build and render all views**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 2: View and score ALL renders against reference**

Compare each render to the corresponding reference:

| Render | Reference | Check |
|--------|-----------|-------|
| `renders/sasha/turnaround_office_front.png` | `characters/sasha/front.jpeg` | PRIMARY |
| `renders/sasha/turnaround_office_side.png` | `characters/sasha/side.jpeg` | |
| `renders/sasha/silhouette_office_front.png` | `characters/sasha/silhouette.jpeg` | |
| `renders/sasha/emotion_neutral.png` | `expressions.jpeg` R1C1 | |

For the front view, check every element explicitly:
- [ ] Lapels visible as distinct V-collar? (Yes/No)
- [ ] Shirt pale blue visible in V? (Yes/No)
- [ ] Shoulder has roundness — not square blocks? (Yes/No)
- [ ] Waist nips in, hip flares out? (Yes/No)
- [ ] Arms taper from shoulder to wrist? (Yes/No)
- [ ] Legs slim at ankle? (Yes/No)
- [ ] Shoes have distinct heel? (Yes/No)
- [ ] Hair has volume — not flat cap? (Yes/No)
- [ ] Eyes are almond-shaped with iris? (Yes/No)
- [ ] Brows are strong, clearly visible? (Yes/No)
- [ ] Face has shadow depth (cheek/jaw)? (Yes/No)
- [ ] Jacket has shadow on right side? (Yes/No)
- [ ] Character fills ~80% of frame? (Yes/No)
- [ ] Background is grey? (Yes/No)

- [ ] **Step 3: For each "No" — identify exact fix, change code, rebuild**

For each failed check, locate the exact function responsible (refer to File Map above), fix the geometry or material, and rebuild. Do not move to Step 4 until all 14 checks above are "Yes".

Common iteration fixes:

**Lapels not visible / V not reading:**
- In `_draw_left_lapel` / `_draw_right_lapel`: increase the x-coordinate of `sr_x * 0.60` toward shoulder
- Verify the y-depth offset (0.03) is higher than the shirt V (0.02) — lapel must be on top

**Waist nip not visible:**
- In `_fill_torso`, reduce `JACKET_WAIST_HW` from 0.42 to 0.38 or lower
- In `costume_pieces.py` `_draw_jacket_body`, reduce the waist x-coordinate similarly

**Arms look detached:**
- Reduce gap between `si` (inner arm) and torso edge: `si = side * TORSO_HW_S` (remove the +0.01 gap)
- Or connect them by matching the torso shoulder x exactly

**Hair flat:**
- In `_fill_hair_highlight`, widen the highlight strip in x
- Check `GP.Hair.Hi` material has `show_fill = True` and is not being culled

**Shadow not visible:**
- Check layer ordering in `LAYERS` list — shadow layers must come AFTER their base fill layers in the list, as GP renders layers in order: first layer in list = rendered first (bottom)
- Confirm the shadow material has `show_fill = True`

**Face too small:**
- Increase `face_scale` in `characters/characters_registry.json` for sasha: try `1.25` or `1.30`

- [ ] **Step 4: When all 14 checks are Yes — compare holistically**

Open both images side by side. Ask: does the render read as the same character? Not a perfect trace — but same silhouette language, same style, same presence?

If yes: continue to Step 5.

If no: identify what's off holistically (e.g., "too tall/short", "jacket too dark", "hair wrong shape") and make targeted fixes. Rebuild. Repeat Step 3–4.

- [ ] **Step 5: Run full render suite (all emotions + all views)**

```powershell
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

View all 18 renders in `renders/sasha/`. Check emotions grid against `characters/sasha/expressions.jpeg`. All 6 emotions should show readable expression changes.

- [ ] **Step 6: Final commit**

```powershell
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py pipeline/assemble_characters.py
git commit -m "feat: Sasha visual quality pass complete — renders match reference front.jpeg"
```

Update `CHANGELOG.md` with a summary entry including today's date and commit hash.

---

## Iteration Protocol (for Task 9)

If after Task 9 Step 3 you have rebuilt 3+ times and specific issues persist:

1. **Lapel geometry**: If the lapel fills are not compositing correctly, check that `add_polyline_stroke` is called with `cyclic=True` and `fill_color` is explicitly passed (not None). GP v3 requires explicit fill to render filled strokes.

2. **Shadow layers invisible**: Open `characters/sasha/sasha.blend` in Blender GUI. Check the GP layers panel — confirm shadow layers exist and are visible. If not, the layer name in `_draw_front` doesn't match `LAYERS`.

3. **Wrong proportions persist**: Adjust `ortho_scale` in `_add_sprite_cameras` — lower = more zoom. Also check `center_z` — this is the vertical centre point of the ortho camera.

4. **Colors wrong after rebuild**: Run the color validation tool:
   ```powershell
   $b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
   & $b --factory-startup --background --python pipeline/validate_blend_colors.py -- characters/characters_registry.json characters validation_blend --character sasha
   ```

5. **GP fill not rendering**: In Blender GP v3, `stroke.fill_opacity` must be `1.0` and the material must have `show_fill = True`. The `add_polyline_stroke` function in `gp_utils.py` sets `stroke.fill_opacity = 1.0` already. But also confirm the material's `gp.show_fill = True` in `make_gp_material`.
