# All 9 Characters to Reference Quality — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** All 9 characters render with correct fill colors, proportions matching reference JPEGs, and quality scoring silhouette/turnaround/emotion ≥ 7.0, technical ≥ 8.0.

**Architecture:** Fix the root cause of blue-gray rendering (`mat.use_nodes = False` → remove it), refactor to per-body-part GP layers, tune each human character's stroke geometry against its reference JPEG, then build dedicated generators for the two non-humanoid characters (Steve, Cryptolocker).

**Tech Stack:** Blender 5.1 Python API (`bpy`), Grease Pencil v3, EEVEE renderer, MCP live session for visual iteration, pytest + fake-bpy-module for unit tests.

---

## Prerequisites

- **Hacker character**: `characters/hacker/` has a reference JPEG but `registry/characters.json` has no `hacker` entry. Before starting, decide: is hacker a 10th character? If yes, add an entry to `registry/characters.json` modeled on neil/lynx (athletic male, tactical hoodie, cargo trousers, wrist devices, `head_count: 6.7`). If no, skip it.
- MCP server running: Blender 5.1 → 3D viewport → N → MCP tab → Start MCP Server (localhost:9876).
- Run baseline tests before any change: `.venv\Scripts\python.exe -m pytest tests/ -v` — all 621 should pass.

---

## File Map

| File | Change |
|------|--------|
| `pipeline/gp_utils.py` | Remove `mat.use_nodes = False`, remove `refresh_strokes_for_cdt`, remove `propagate_fill_colors` |
| `pipeline/render_batch.py` | Remove CDT calls; fix `override_all_fills_black` to override `gp.fill_color` not `stroke.fill_color` |
| `pipeline/assemble_characters.py` | Remove `refresh_strokes_for_cdt` call and import |
| `pipeline/gen_humanoid_template.py` | Remove `propagate_fill_colors` import; expand LAYERS to per-body-part; update fill function calls |
| `pipeline/gen_steve.py` | New — GP generator for Steve (TV robot) |
| `pipeline/gen_cryptolocker.py` | New — GP generator for Cryptolocker (server-cage-on-legs) |
| `tests/test_gp_utils.py` | Delete 3 `propagate_fill_colors` tests |
| `tests/test_assemble_characters.py` | Delete `test_propagate_fill_colors_called_before_save` |
| `registry/characters.json` | Add `head_count`/`build` tweaks per character as quality iterations reveal gaps |

---

## Task 1: Remove `use_nodes=False` and CDT workaround machinery

**Files:**
- Modify: `pipeline/gp_utils.py`
- Modify: `pipeline/render_batch.py`
- Modify: `pipeline/assemble_characters.py`
- Modify: `pipeline/gen_humanoid_template.py`
- Modify: `tests/test_gp_utils.py`
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 1: Remove `mat.use_nodes = False` from `make_gp_material`**

In `pipeline/gp_utils.py`, change `make_gp_material` from:
```python
def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    show_stroke: bool = True,
    show_fill: bool = False,
) -> object:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    mat.use_nodes = False  # Principled BSDF node tree overrides GP fill_color if True
    gp = mat.grease_pencil
```
to:
```python
def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    show_stroke: bool = True,
    show_fill: bool = False,
) -> object:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
```

- [ ] **Step 2: Delete `refresh_strokes_for_cdt` and `propagate_fill_colors` from `gp_utils.py`**

Remove the entire `refresh_strokes_for_cdt` function (lines ~165–193) and the entire `propagate_fill_colors` function (lines ~196–215). Both functions and their block comments are deleted entirely.

- [ ] **Step 3: Fix `override_all_fills_black` in `render_batch.py`**

The current implementation iterates `stroke.fill_id` to save/restore stroke-level fill colors. After removing the CDT approach, fills are driven by `mat.grease_pencil.fill_color`. The silhouette render must override and restore that instead.

Replace the `override_all_fills_black` and `restore_fills` functions with:
```python
def override_all_fills_black(gp_objects: list) -> list:
    saved = []
    for gp_obj in gp_objects:
        for mat_slot in gp_obj.material_slots:
            mat = mat_slot.material
            if mat is None:
                continue
            gp = getattr(mat, "grease_pencil", None)
            if gp is None:
                continue
            saved.append((gp, "stroke_color", tuple(gp.color)))
            gp.color = (0.0, 0.0, 0.0, 1.0)
            if gp.show_fill:
                saved.append((gp, "fill_color", tuple(gp.fill_color)))
                gp.fill_color = (0.0, 0.0, 0.0, 1.0)
    return saved


def restore_fills(saved: list) -> None:
    for gp, kind, colour in saved:
        if kind == "stroke_color":
            gp.color = colour
        else:
            gp.fill_color = colour
```

- [ ] **Step 4: Remove CDT calls from `render_batch.py`**

Remove the import line:
```python
from pipeline.gp_utils import propagate_fill_colors, refresh_strokes_for_cdt
```

And remove the block in `render_character` that calls them:
```python
    # Strokes loaded from file are stale — CDT won't fire for them.
    # Recreate every stroke in this session so fills triangulate correctly.
    for gp_obj in gp_objects:
        refresh_strokes_for_cdt(gp_obj.data)
        propagate_fill_colors(gp_obj.data)
```

- [ ] **Step 5: Remove CDT call and import from `assemble_characters.py`**

Find and remove the line `refresh_strokes_for_cdt(gp_obj.data)` (around line 223).

Remove `refresh_strokes_for_cdt` from its import. The import currently reads:
```python
from pipeline.gp_utils import (
    propagate_fill_colors,
    refresh_strokes_for_cdt,
    ...
)
```
Remove both `propagate_fill_colors` and `refresh_strokes_for_cdt` from that import.

- [ ] **Step 6: Remove `propagate_fill_colors` import from `gen_humanoid_template.py`**

The import line at the top reads:
```python
from pipeline.gp_utils import (
    make_gp_material, add_polyline_stroke, add_curve_stroke,
    bezier_oval, bezier_oval_side, catmull_rom,
    new_gp_layer, new_gp_frame, hex_to_rgba, darken, propagate_fill_colors,
)
```
Remove `propagate_fill_colors` from this import. If `propagate_fill_colors` is called anywhere in `gen_humanoid_template.py`, remove those calls too.

- [ ] **Step 7: Delete obsolete tests in `test_gp_utils.py`**

Delete these three test functions entirely (they test code that no longer exists):
- `test_propagate_fill_colors_sets_fill_id_and_color`
- `test_propagate_fill_colors_skips_transparent_materials`
- `test_propagate_fill_colors_skips_show_fill_false`

- [ ] **Step 8: Delete obsolete test in `test_assemble_characters.py`**

Delete the function `test_propagate_fill_colors_called_before_save` entirely.

- [ ] **Step 9: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all remaining tests pass. If any test imports `propagate_fill_colors` or `refresh_strokes_for_cdt`, delete or update it.

- [ ] **Step 10: Full rebuild Sasha and verify colors**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Read `renders/sasha/turnaround_office_front.png`. Expected: warm tan skin visually distinct from dark navy suit. If still blue-gray, open `sasha.blend` in MCP and run:
```python
import bpy
for mat in bpy.data.materials:
    gp = getattr(mat, "grease_pencil", None)
    if gp:
        print(mat.name, "use_nodes=", mat.use_nodes, "fill=", list(gp.fill_color), "show_fill=", gp.show_fill)
```
Verify `use_nodes=True` and `fill_color` values are non-zero for skin/suit/shirt materials.

- [ ] **Step 11: Commit**

```bash
git add pipeline/gp_utils.py pipeline/render_batch.py pipeline/assemble_characters.py pipeline/gen_humanoid_template.py tests/test_gp_utils.py tests/test_assemble_characters.py
git commit -m "fix: remove use_nodes=False and CDT workaround — GP fill_color now renders directly"
```

---

## Task 2: Per-body-part layer architecture in `gen_humanoid_template.py`

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`
- Modify: `tests/test_gen_humanoid_template.py` (if exists) or `tests/test_assemble_characters.py`

- [ ] **Step 1: Expand the LAYERS constant**

In `pipeline/gen_humanoid_template.py`, replace:
```python
LAYERS = [
    ("color",  "REGULAR", 1.0),
    ("shadow", "REGULAR", 1.0),
    ("line",   "REGULAR", 1.0),
    ("face",   "REGULAR", 1.0),
    ("fx",     "REGULAR", 1.0),
]
```
with:
```python
LAYERS = [
    ("head",   "REGULAR", 1.0),
    ("hair",   "REGULAR", 1.0),
    ("neck",   "REGULAR", 1.0),
    ("torso",  "REGULAR", 1.0),
    ("arm_l",  "REGULAR", 1.0),
    ("arm_r",  "REGULAR", 1.0),
    ("hand_l", "REGULAR", 1.0),
    ("hand_r", "REGULAR", 1.0),
    ("leg_l",  "REGULAR", 1.0),
    ("leg_r",  "REGULAR", 1.0),
    ("shoe_l", "REGULAR", 1.0),
    ("shoe_r", "REGULAR", 1.0),
    ("shadow", "REGULAR", 1.0),
    ("face",   "REGULAR", 1.0),
    ("line",   "REGULAR", 1.0),
    ("fx",     "REGULAR", 1.0),
]
```

- [ ] **Step 2: Update `build_front_view` to use per-part frames**

Find `build_front_view` (or equivalent). It currently creates frames like:
```python
color_f  = new_gp_frame(layers["color"],  frame_number=frame_num)
shadow_f = new_gp_frame(layers["shadow"], frame_number=frame_num)
line_f   = new_gp_frame(layers["line"],   frame_number=frame_num)
```

Replace with per-part frames:
```python
head_f   = new_gp_frame(layers["head"],   frame_number=frame_num)
hair_f   = new_gp_frame(layers["hair"],   frame_number=frame_num)
neck_f   = new_gp_frame(layers["neck"],   frame_number=frame_num)
torso_f  = new_gp_frame(layers["torso"],  frame_number=frame_num)
arm_l_f  = new_gp_frame(layers["arm_l"],  frame_number=frame_num)
arm_r_f  = new_gp_frame(layers["arm_r"],  frame_number=frame_num)
hand_l_f = new_gp_frame(layers["hand_l"], frame_number=frame_num)
hand_r_f = new_gp_frame(layers["hand_r"], frame_number=frame_num)
leg_l_f  = new_gp_frame(layers["leg_l"],  frame_number=frame_num)
leg_r_f  = new_gp_frame(layers["leg_r"],  frame_number=frame_num)
shoe_l_f = new_gp_frame(layers["shoe_l"], frame_number=frame_num)
shoe_r_f = new_gp_frame(layers["shoe_r"], frame_number=frame_num)
shadow_f = new_gp_frame(layers["shadow"], frame_number=frame_num)
face_f   = new_gp_frame(layers["face"],   frame_number=frame_num)
line_f   = new_gp_frame(layers["line"],   frame_number=frame_num)
```

Then route each fill call to the correct frame:
```python
_fill_head(head_f,          lm, mi["GP.Skin"])
_fill_hair_bob(hair_f,      lm, mi["GP.Hair"])
_fill_neck(neck_f,          lm, mi["GP.Skin"])
_fill_torso(torso_f,        lm, mi["GP.Suit"])
_fill_shirt_front(torso_f,  lm, mi["GP.Shirt"])
_fill_arm(arm_l_f,          lm, mi["GP.Suit"], -1)
_fill_arm(arm_r_f,          lm, mi["GP.Suit"],  1)
_fill_hand(hand_l_f,        lm, mi["GP.Skin"], -1)
_fill_hand(hand_r_f,        lm, mi["GP.Skin"],  1)
_fill_leg(leg_l_f,          lm, mi["GP.Suit"], -1)
_fill_leg(leg_r_f,          lm, mi["GP.Suit"],  1)
_fill_shoe(shoe_l_f,        lm, mi["GP.Suit"], -1)
_fill_shoe(shoe_r_f,        lm, mi["GP.Suit"],  1)
_fill_hair_highlight(hair_f, lm, mi["GP.Hair.Hi"])
_fill_suit_shadow(shadow_f,  lm, mi["GP.Suit.Shadow"])
_fill_skin_shadow(shadow_f,  lm, mi["GP.Skin.Shadow"])
_fill_hair_shadow(shadow_f,  lm, mi["GP.Hair.Shadow"])
_outline_front(line_f,       lm, mi["GP.Outline"])
_outline_hair_bob_front(line_f, lm, mi["GP.Outline"])
```

Apply the same pattern to `build_side_view` and `build_quarter_view`.

- [ ] **Step 3: Update any test that checks layer names**

Search for tests that reference `"color"` as a layer name:
```powershell
Select-String -Path "tests\*.py" -Pattern '"color"'
```
Update any such assertions to check for the new layer names (e.g. `"head"`, `"torso"`, `"line"`).

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all pass.

- [ ] **Step 5: Rebuild Sasha and verify layers in MCP**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
```

Then in MCP:
```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"characters/sasha/sasha.blend")
for obj in bpy.data.objects:
    if obj.type == "GREASEPENCIL":
        print([l.name for l in obj.data.layers])
```
Expected output includes: `['head', 'hair', 'neck', 'torso', 'arm_l', 'arm_r', 'hand_l', 'hand_r', 'leg_l', 'leg_r', 'shoe_l', 'shoe_r', 'shadow', 'face', 'line', 'fx']`

- [ ] **Step 6: Commit**

```bash
git add pipeline/gen_humanoid_template.py tests/
git commit -m "refactor: split color layer into per-body-part layers for clean fills and future animation"
```

---

## Task 3: Sasha quality pass

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `registry/characters.json`

Reference: `characters/sasha/front.jpeg` (warm tan skin, navy blazer, light blue shirt, bob hair, slender professional female)

- [ ] **Step 1: Render current Sasha via MCP and score**

In MCP:
```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\sasha\sasha.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.frame_set(1)
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\sasha\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Read `renders/sasha/qa_front.png`. Score 0–10 on: silhouette shape, color accuracy, costume detail, hair. If ≥ 7.0, skip to Step 5.

- [ ] **Step 2: Identify and fix the biggest gaps**

Compare render against `characters/sasha/front.jpeg`. Common gaps and where to fix:

| Gap | Fix location |
|-----|-------------|
| Hair bob too wide / wrong shape | `_bob_pts()` in `gen_humanoid_template.py` — adjust x coordinates at temple/cheek |
| Head oval not matching face shape | `_fill_head()` — adjust `HEAD_W / 2 * 0.88` factor and `face_rz` |
| Torso too wide / boxy | `registry/characters.json` → sasha `anatomy.torso_hw_s` (currently 0.44) |
| Shoulders too wide | `anatomy.shoulder_slope` or landmark `shoulder_x = hw * 1.4` factor |
| Blazer lapels not visible | `draw_blazer()` in `costume_pieces.py` — check `lapel_width` param (currently 0.14) |
| Leg width too thick | `registry/characters.json` → sasha `anatomy.leg_w` (currently 0.30, try 0.26) |

Make one change at a time, re-render in MCP, re-score.

- [ ] **Step 3: Verify shadow layer reads**

In MCP after rendering:
```python
import bpy
obj = bpy.data.objects.get("HUM.GP")
shadow_layer = next((l for l in obj.data.layers if l.name == "shadow"), None)
print("shadow frames:", len(shadow_layer.frames) if shadow_layer else "MISSING")
```
If shadow has 0 frames or shadow fills are invisible in the render, check that `_fill_suit_shadow` and `_fill_skin_shadow` write to `shadow_f` and that their materials have `fill_color` alpha between 0.35–0.5.

- [ ] **Step 4: Repeat until front view ≥ 7.0**

After each geometry change, rebuild template + assemble + render:
```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Read `renders/sasha/turnaround_office_front.png` and score. Repeat until ≥ 7.0.

- [ ] **Step 5: Side and quarter views**

Score `renders/sasha/turnaround_office_side.png` against `characters/sasha/side.jpeg`. Fix any side-specific geometry issues in `build_side_view`. Score `renders/sasha/turnaround_office_quarter.png`. Both must reach ≥ 7.0.

- [ ] **Step 6: Emotion frames**

Score `renders/sasha/emotion_neutral.png`, `emotion_angry.png`, `emotion_stressed.png`, `emotion_happy.png`, `emotion_focused.png`, `emotion_defeated.png` against `characters/sasha/expressions.jpeg`. Adjust `_EMOTION_SPECS` brow/mouth deltas if expressions don't read clearly. All must average ≥ 7.0.

- [ ] **Step 7: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py registry/characters.json
git commit -m "feat: sasha quality pass — proportions and costume match reference"
```

---

## Task 4: Trevor quality pass

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `registry/characters.json`

Reference: `characters/trevor/front.jpeg` (warm skin, dark leather jacket open over grey shirt, ripped blue jeans, combat boots, wide shoulders, tousled hair, stubble, hands on hips)

- [ ] **Step 1: Render current Trevor via MCP and score**

```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\trevor\trevor.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.frame_set(1)
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\trevor\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Read `renders/trevor/qa_front.png`. Score against `characters/trevor/front.jpeg`.

- [ ] **Step 2: Fix gaps**

Trevor registry has `"build": "broad_athletic"`, `"head_count": 7.0`. Key gaps:

| Gap | Fix |
|-----|-----|
| Shoulders not wide enough | `registry/characters.json` → trevor `anatomy` — increase `head_w` to ~0.95, add `torso_hw_s: 0.58` |
| Leather jacket not reading | `draw_leather_jacket()` in `costume_pieces.py` — check collar spread, lapel angle |
| Ripped jeans tears not visible | `draw_jeans_ripped()` in `costume_pieces.py` — check tear gap geometry |
| Combat boots too simple | `draw_boots_combat()` — check sole height and lace detail strokes |

- [ ] **Step 3: Iterate until front view ≥ 7.0**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character trevor
& $b --factory-startup --background --python pipeline/render_batch.py -- --character trevor
```

- [ ] **Step 4: Side and back views ≥ 7.0**

Score `renders/trevor/turnaround_default_side.png` against `characters/trevor/side.jpeg`. Fix side geometry in `build_side_view`.

- [ ] **Step 5: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py registry/characters.json
git commit -m "feat: trevor quality pass — broad shoulders and leather jacket match reference"
```

---

## Task 5: Neil quality pass

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `registry/characters.json`

Reference: `characters/neil/front.jpeg` (pale skin, dark grey hoodie with kangaroo pocket, dark slim jeans, white canvas shoes, thick black glasses, tousled dark hair, lanky lean build, wide anxious eyes)

- [ ] **Step 1: Render and score**

```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\neil\neil.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.frame_set(1)
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\neil\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Score against `characters/neil/front.jpeg`.

- [ ] **Step 2: Fix gaps**

Neil registry: `"build": "lean"`, `"head_count": 6.5`.

| Gap | Fix |
|-----|-----|
| Hoodie too flat / no volume | `draw_hoodie()` in `costume_pieces.py` — increase hood overhang, add drawstring strokes |
| Kangaroo pocket not visible | `draw_hoodie()` — check front pocket rectangle stroke |
| Glasses shape wrong | `draw_glasses_thick()` in `costume_pieces.py` — adjust frame width and bridge |
| Canvas shoes too simple | `draw_shoes_canvas()` — add toe cap line and sole stripe |

- [ ] **Step 3: Iterate until front view ≥ 7.0, then side ≥ 7.0**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character neil
& $b --factory-startup --background --python pipeline/render_batch.py -- --character neil
```

- [ ] **Step 4: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py registry/characters.json
git commit -m "feat: neil quality pass — lanky build, hoodie, glasses match reference"
```

---

## Task 6: Lynx quality pass

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `registry/characters.json`

Reference: `characters/lynx/front.jpeg` (olive/warm skin, black hoodie, dark grey cargo trousers with pockets, black tactical boots, undercut swept hair, lean athletic build, confident posture)

- [ ] **Step 1: Render and score**

```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\lynx\lynx.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.frame_set(1)
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\lynx\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Score against `characters/lynx/front.jpeg`.

- [ ] **Step 2: Fix gaps**

| Gap | Fix |
|-----|-----|
| Cargo pockets not visible | `draw_cargo_trousers()` — check side pocket rectangle positions |
| Hair undercut not reading | `gen_humanoid_template.py` `_fill_hair_bob` — Lynx uses `"hair.style": "undercut"`, needs a separate `_fill_hair_undercut()` function that creates a swept side fade |
| Tactical boots shape | `draw_boots_tactical()` — check ankle height and sole |

For the undercut hair, add to `gen_humanoid_template.py`:
```python
def _fill_hair_undercut(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Swept top with shaved sides — wide sweep from right to left crown
    pts = [
        ( 0.60, 0, chin + 0.92),  # right temple (shaved — low edge)
        ( 0.68, 0, chin + 0.78),  # right ear level
        ( 0.64, 0, chin + 0.60),  # right cheek (hair ends here)
        (-0.20, 0, chin + 0.60),  # left side (shaved — low edge)
        (-0.60, 0, chin + 0.78),  # left ear
        (-0.62, 0, chin + 0.92),  # left temple
        (-0.40, 0, chin + 1.00),  # crown left
        ( 0.00, 0, chin + 1.02),  # top peak (swept right)
        ( 0.40, 0, chin + 0.98),  # swept crest
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

In the build function that constructs the front view (search for `_fill_hair_bob` in `gen_humanoid_template.py` to find it), pass the hair style from the character config through and check it:
```python
# hair_style comes from cfg["hair"]["style"] passed into the build function
hair_style = hair_config.get("style", "bob") if hair_config else "bob"
if hair_style == "undercut":
    _fill_hair_undercut(hair_f, lm, mi["GP.Hair"])
else:
    _fill_hair_bob(hair_f, lm, mi["GP.Hair"])
```
The `hair_config` dict is already passed into the build function from `assemble_characters.py` as `gen["hair"]`.

- [ ] **Step 3: Iterate until front view ≥ 7.0, then side ≥ 7.0**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character lynx
& $b --factory-startup --background --python pipeline/render_batch.py -- --character lynx
```

- [ ] **Step 4: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py registry/characters.json
git commit -m "feat: lynx quality pass — undercut hair, cargo trousers, tactical boots"
```

---

## Task 7: Auditor quality pass

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `registry/characters.json`

Reference: `characters/auditor/front.jpeg` (pale/tired skin, grey dress shirt with chest pocket, dark grey tie, dark wide trousers, dark dress shoes, wire-rimmed glasses, receding short grey hair, slouched posture)

- [ ] **Step 1: Render and score**

```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\auditor\auditor.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.frame_set(1)
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\auditor\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Score against `characters/auditor/front.jpeg`.

- [ ] **Step 2: Fix gaps**

| Gap | Fix |
|-----|-----|
| Tie not reading | `draw_tie()` in `costume_pieces.py` — check knot triangle and shaft width |
| Wire glasses too thin | `draw_glasses_wire()` — increase stroke line_width to 2, widen frame slightly |
| Shirt pocket missing | `draw_dress_shirt()` — add small chest pocket rectangle stroke |
| Wide trousers too tapered | `draw_trousers_wide()` — check that leg width stays consistent from hip to ankle |

- [ ] **Step 3: Iterate until front view ≥ 7.0**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character auditor
& $b --factory-startup --background --python pipeline/render_batch.py -- --character auditor
```

- [ ] **Step 4: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py registry/characters.json
git commit -m "feat: auditor quality pass — dress shirt, tie, wire glasses match reference"
```

---

## Task 8: Syndicate quality pass

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `registry/characters.json`

Reference: `characters/syndicate/reference_mockup.jpeg` (lean female, all-black power suit, confident predatory posture, casual lean stance, dark styled hair)

- [ ] **Step 1: Render and score**

```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\syndicate\syndicate.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.frame_set(1)
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\syndicate\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Score against `characters/syndicate/reference_mockup.jpeg` (corp baddies model sheet — focus on the Syndicate figure).

- [ ] **Step 2: Fix gaps**

Syndicate is structurally similar to Sasha (blazer + slim trousers + heeled shoes) but all-black palette and styled (not bob) hair. The `"hair.style": "styled"` entry in the registry does not yet have a corresponding hair fill function — add one:

```python
def _fill_hair_styled(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Sleek back-swept short style — tight to skull, wider at crown
    pts = [
        ( 0.0,  0, chin + 1.01),  # crown peak (centre)
        ( 0.38, 0, chin + 0.99),  # right crown
        ( 0.62, 0, chin + 0.88),  # right temple
        ( 0.58, 0, chin + 0.72),  # right cheek-ear
        (-0.58, 0, chin + 0.72),  # left cheek-ear
        (-0.62, 0, chin + 0.88),  # left temple
        (-0.38, 0, chin + 0.99),  # left crown
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)
```

Route in the same hair-style dispatch block:
```python
elif hair_style == "styled":
    _fill_hair_styled(hair_f, lm, mi["GP.Hair"])
```

- [ ] **Step 3: Iterate until front view ≥ 7.0**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character syndicate
& $b --factory-startup --background --python pipeline/render_batch.py -- --character syndicate
```

- [ ] **Step 4: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py registry/characters.json
git commit -m "feat: syndicate quality pass — all-black power suit, styled hair match reference"
```

---

## Task 9: Enforcer quality pass

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`, `registry/characters.json`

Reference: `characters/enforcer/reference_mockup.jpeg` (corp baddies sheet — Enforcer is: all-red bodysuit, blank matte-black visor with red scan line, rigid perfect posture, no secondary motion, manufactured empty quality)

- [ ] **Step 1: Render and score**

```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\enforcer\enforcer.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.frame_set(1)
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\enforcer\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Score against the Enforcer figure in `characters/enforcer/reference_mockup.jpeg`.

- [ ] **Step 2: Fix gaps**

| Gap | Fix |
|-----|-----|
| Bodysuit not reading as seamless | `draw_bodysuit_seamless()` — ensure limb fill colors match torso fill exactly (`#DC143C` crimson red) |
| Visor not covering face | `draw_visor_head()` — visor rectangle must cover from brow_z to chin_z, full face width |
| No scan line visible | The red scan line is an FX effect — check `_add_gp_effects()` in `assemble_characters.py` for `scanning_line` type |

- [ ] **Step 3: Iterate until front view ≥ 7.0**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character enforcer
& $b --factory-startup --background --python pipeline/render_batch.py -- --character enforcer
```

- [ ] **Step 4: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py registry/characters.json
git commit -m "feat: enforcer quality pass — red bodysuit, black visor, scan line match reference"
```

---

## Task 10: Steve generator (`pipeline/gen_steve.py`)

**Files:**
- Create: `pipeline/gen_steve.py`
- Modify: `pipeline/assemble_characters.py` (route `archetype: "bot"` + `bot_class: "companion"` to gen_steve)

Reference: `characters/steve/front.jpeg` — retro boxy CRT TV head on a rectangular metal chassis body, dual bent antennae, pixel smiley face on screen, two segmented mechanical arms with claw hands, single large treaded wheel at base. Stickers on chest panel. Colors: beige/cream casing, cyan screen glow, grey chassis.

- [ ] **Step 1: Create `pipeline/gen_steve.py`**

```python
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame, hex_to_rgba

LAYERS = [
    ("wheel",   "REGULAR", 1.0),
    ("torso",   "REGULAR", 1.0),
    ("arm_l",   "REGULAR", 1.0),
    ("arm_r",   "REGULAR", 1.0),
    ("head",    "REGULAR", 1.0),
    ("screen",  "REGULAR", 1.0),
    ("antenna", "REGULAR", 1.0),
    ("face",    "REGULAR", 1.0),
    ("line",    "REGULAR", 1.0),
]


def _rect(frame, x0, z0, x1, z1, mat_idx, lw=1):
    pts = [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=lw, cyclic=True)


def build_steve(cfg: dict) -> None:
    colors = cfg.get("colors", {})
    casing  = hex_to_rgba(colors.get("head_casing", "#C8B89A"))
    chassis = hex_to_rgba(colors.get("torso_casing", "#606060"))
    display = hex_to_rgba(colors.get("display", "#00FFFF"))
    wheel   = hex_to_rgba(colors.get("wheel", "#2A2A2A"))
    outline = (0.0, 0.0, 0.0, 1.0)

    gp_data = bpy.data.grease_pencils.new("BOT.GP")
    gp_obj  = bpy.data.objects.new("BOT.GP", gp_data)
    bpy.context.collection.objects.link(gp_obj)

    mat_casing  = make_gp_material("BOT.Casing",  fill_color=casing,  stroke_color=(0,0,0,0), show_fill=True)
    mat_chassis = make_gp_material("BOT.Chassis", fill_color=chassis, stroke_color=(0,0,0,0), show_fill=True)
    mat_display = make_gp_material("BOT.Display", fill_color=display, stroke_color=(0,0,0,0), show_fill=True)
    mat_wheel   = make_gp_material("BOT.Wheel",   fill_color=wheel,   stroke_color=(0,0,0,0), show_fill=True)
    mat_outline = make_gp_material("BOT.Outline", fill_color=None,    stroke_color=outline,   show_stroke=True)
    for m in [mat_casing, mat_chassis, mat_display, mat_wheel, mat_outline]:
        gp_data.materials.append(m)
    mi = {m.name: i for i, m in enumerate(gp_data.materials)}

    layers = {}
    for name, blend, opacity in LAYERS:
        layers[name] = new_gp_layer(gp_data, name, blend_mode=blend, opacity=opacity)

    fn = 1
    wheel_f   = new_gp_frame(layers["wheel"],   fn)
    torso_f   = new_gp_frame(layers["torso"],   fn)
    arm_l_f   = new_gp_frame(layers["arm_l"],   fn)
    arm_r_f   = new_gp_frame(layers["arm_r"],   fn)
    head_f    = new_gp_frame(layers["head"],    fn)
    screen_f  = new_gp_frame(layers["screen"],  fn)
    antenna_f = new_gp_frame(layers["antenna"], fn)
    face_f    = new_gp_frame(layers["face"],    fn)
    line_f    = new_gp_frame(layers["line"],    fn)

    # Wheel (single large tread wheel centred at base)
    _rect(wheel_f, -0.80, 0.00,  0.80, 1.10, mi["BOT.Wheel"])

    # Torso (rectangular chassis box)
    _rect(torso_f, -0.70, 1.10,  0.70, 2.90, mi["BOT.Chassis"])

    # Arms (segmented — upper + lower + claw)
    # Left arm
    _rect(arm_l_f, -1.10, 1.80, -0.75, 2.40, mi["BOT.Casing"])  # upper
    _rect(arm_l_f, -1.20, 1.10, -0.75, 1.80, mi["BOT.Casing"])  # lower
    _rect(arm_l_f, -1.30, 0.80, -0.75, 1.15, mi["BOT.Casing"])  # claw

    # Right arm
    _rect(arm_r_f,  0.75, 1.80,  1.10, 2.40, mi["BOT.Casing"])
    _rect(arm_r_f,  0.75, 1.10,  1.20, 1.80, mi["BOT.Casing"])
    _rect(arm_r_f,  0.75, 0.80,  1.30, 1.15, mi["BOT.Casing"])

    # Head (boxy CRT TV)
    _rect(head_f, -0.65, 2.90,  0.65, 4.00, mi["BOT.Casing"])

    # Screen (inner display area)
    _rect(screen_f, -0.48, 3.05,  0.48, 3.88, mi["BOT.Display"])

    # Antennae (two thin lines from top of head)
    add_polyline_stroke(antenna_f,
        [(-0.20, 0, 4.00), (-0.30, 0, 4.50)],
        mat_idx=mi["BOT.Outline"], line_width=3, cyclic=False)
    add_polyline_stroke(antenna_f,
        [( 0.20, 0, 4.00), ( 0.35, 0, 4.45)],
        mat_idx=mi["BOT.Outline"], line_width=3, cyclic=False)

    # Pixel face on screen (eyes + smile as strokes)
    add_polyline_stroke(face_f,
        [(-0.22, 0, 3.60), (-0.10, 0, 3.60)],
        mat_idx=mi["BOT.Outline"], line_width=6, cyclic=False)
    add_polyline_stroke(face_f,
        [( 0.10, 0, 3.60), ( 0.22, 0, 3.60)],
        mat_idx=mi["BOT.Outline"], line_width=6, cyclic=False)
    add_polyline_stroke(face_f,
        [(-0.18, 0, 3.28), (-0.10, 0, 3.20), ( 0.10, 0, 3.20), ( 0.18, 0, 3.28)],
        mat_idx=mi["BOT.Outline"], line_width=5, cyclic=False)

    # Outline (bounding boxes of main parts)
    _rect(line_f, -0.80, 0.00,  0.80, 1.10, mi["BOT.Outline"], lw=3)
    _rect(line_f, -0.70, 1.10,  0.70, 2.90, mi["BOT.Outline"], lw=3)
    _rect(line_f, -0.65, 2.90,  0.65, 4.00, mi["BOT.Outline"], lw=3)
```

- [ ] **Step 2: Add `__main__` entry point to `gen_steve.py`**

`gen_steve.py` operates as a standalone Blender script (like `gen_humanoid_template.py`). Add this at the bottom of the file:
```python
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("output_path")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    import json
    registry = json.load(open("registry/characters.json"))
    cfg = registry["steve"]
    bpy.ops.wm.open_mainfile(filepath=args.output_path) if os.path.exists(args.output_path) else None
    build_steve(cfg)
    bpy.ops.wm.save_mainfile(filepath=args.output_path)
```

- [ ] **Step 3: Build and render Steve**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_steve.py -- characters/steve/steve.blend
```

Then render via MCP:
```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\steve\steve.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\steve\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Read render. Score against `characters/steve/front.jpeg`. Iterate geometry until ≥ 7.0.

- [ ] **Step 4: Commit**

```bash
git add pipeline/gen_steve.py
git commit -m "feat: add gen_steve.py — TV-robot character generator matching reference"
```

---

## Task 11: Cryptolocker generator (`pipeline/gen_cryptolocker.py`)

**Files:**
- Create: `pipeline/gen_cryptolocker.py`

Reference: `characters/cryptolocker/reference_mockup.jpeg` (corp baddies sheet — Cryptolocker is: large black safe/server box body, magenta `#FF00FF` encryption cage lattice over body, short mechanical safe-door legs, magenta glowing accents, physically heavy and squat)

- [ ] **Step 1: Create `pipeline/gen_cryptolocker.py`**

```python
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame, hex_to_rgba

LAYERS = [
    ("legs",   "REGULAR", 1.0),
    ("body",   "REGULAR", 1.0),
    ("cage",   "REGULAR", 1.0),
    ("glow",   "REGULAR", 1.0),
    ("line",   "REGULAR", 1.0),
]


def _rect(frame, x0, z0, x1, z1, mat_idx, lw=1):
    pts = [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=lw, cyclic=True)


def build_cryptolocker(cfg: dict) -> None:
    colors  = cfg.get("colors", {})
    chassis = hex_to_rgba(colors.get("chassis", "#1A1A1A"))
    cage    = hex_to_rgba(colors.get("cage", "#FF00FF"))
    outline = (0.0, 0.0, 0.0, 1.0)

    gp_data = bpy.data.grease_pencils.new("BOT.GP")
    gp_obj  = bpy.data.objects.new("BOT.GP", gp_data)
    bpy.context.collection.objects.link(gp_obj)

    mat_chassis = make_gp_material("CL.Chassis", fill_color=chassis, stroke_color=(0,0,0,0), show_fill=True)
    mat_cage    = make_gp_material("CL.Cage",    fill_color=None,    stroke_color=cage,       show_stroke=True)
    mat_outline = make_gp_material("CL.Outline", fill_color=None,    stroke_color=outline,    show_stroke=True)
    for m in [mat_chassis, mat_cage, mat_outline]:
        gp_data.materials.append(m)
    mi = {m.name: i for i, m in enumerate(gp_data.materials)}

    layers = {}
    for name, blend, opacity in LAYERS:
        layers[name] = new_gp_layer(gp_data, name, blend_mode=blend, opacity=opacity)

    fn = 1
    legs_f = new_gp_frame(layers["legs"], fn)
    body_f = new_gp_frame(layers["body"], fn)
    cage_f = new_gp_frame(layers["cage"], fn)
    line_f = new_gp_frame(layers["line"], fn)

    # Four stubby safe-door legs
    for lx in (-0.50, -0.18, 0.18, 0.50):
        _rect(legs_f, lx - 0.12, 0.0, lx + 0.12, 0.55, mi["CL.Chassis"])

    # Main body — large square safe
    _rect(body_f, -0.85, 0.55, 0.85, 2.90, mi["CL.Chassis"])

    # Cage lattice (horizontal bars across body)
    for z in (0.80, 1.10, 1.40, 1.70, 2.00, 2.30, 2.60):
        add_polyline_stroke(cage_f,
            [(-0.85, 0, z), (0.85, 0, z)],
            mat_idx=mi["CL.Cage"], line_width=4, cyclic=False)
    # Cage vertical bars
    for x in (-0.60, -0.30, 0.0, 0.30, 0.60):
        add_polyline_stroke(cage_f,
            [(x, 0, 0.55), (x, 0, 2.90)],
            mat_idx=mi["CL.Cage"], line_width=4, cyclic=False)

    # Outline
    _rect(line_f, -0.85, 0.55,  0.85, 2.90, mi["CL.Outline"], lw=4)
    for lx in (-0.50, -0.18, 0.18, 0.50):
        _rect(line_f, lx - 0.12, 0.0, lx + 0.12, 0.55, mi["CL.Outline"], lw=3)


if __name__ == "__main__":
    import argparse, json
    parser = argparse.ArgumentParser()
    parser.add_argument("output_path")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    registry = json.load(open("registry/characters.json"))
    cfg = registry["cryptolocker"]
    build_cryptolocker(cfg)
    bpy.ops.wm.save_mainfile(filepath=args.output_path)
```

- [ ] **Step 2: Build and render**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_cryptolocker.py -- characters/cryptolocker/cryptolocker.blend
```

Then in MCP:
```python
import bpy
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Stephen\Documents\DevSecOps_2\characters\cryptolocker\cryptolocker.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\cryptolocker\qa_front.png"
bpy.ops.render.render(write_still=True)
```

Score against `characters/cryptolocker/reference_mockup.jpeg`. Iterate body proportions and cage density until ≥ 7.0.

- [ ] **Step 3: Commit**

```bash
git add pipeline/gen_cryptolocker.py
git commit -m "feat: add gen_cryptolocker.py — safe-on-legs with magenta cage matching reference"
```

---

## Task 12: Line weight audit across all characters

**Files:** `pipeline/gen_humanoid_template.py`, `pipeline/costume_pieces.py`

The Walter example showed that outer silhouette strokes must be heavier than interior detail strokes. All our strokes currently use similar `line_width` values — this is why the output looks uniform and robotic.

- [ ] **Step 1: Audit current line widths in `gen_humanoid_template.py`**

Search for all `_outline_*` and `_stroke` calls in the file:
```powershell
Select-String -Path "pipeline\gen_humanoid_template.py" -Pattern "line_width|lw="
```

The outer body outline (head, torso, arms, legs as a continuous silhouette) should use `line_width=4` or higher. Interior details (collar notch, pocket lines, cuff edge) should use `line_width=1` or `2`.

- [ ] **Step 2: Update `_outline_front` for correct weights**

Find `_outline_front` in `gen_humanoid_template.py`. The main body silhouette stroke should use `lw=4`. Individual detail strokes inside (collar, lapel edge, shoe sole) should use `lw=2`.

Apply the same logic to `_outline_side` and `_outline_quarter`.

- [ ] **Step 3: Update costume_pieces.py outline strokes**

In `pipeline/costume_pieces.py`, any function that draws an outer shape boundary (blazer outline, hoodie silhouette, jacket edge) should use a higher `line_width` than interior detail lines. Search:
```powershell
Select-String -Path "pipeline\costume_pieces.py" -Pattern "line_width"
```
Outer boundary strokes: `line_width=3`. Interior detail strokes: `line_width=1`.

- [ ] **Step 4: Rebuild Sasha and check line weights visually**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Read `renders/sasha/turnaround_office_front.png`. The outer silhouette should read clearly heavier than interior costume lines.

- [ ] **Step 5: Commit**

```bash
git add pipeline/gen_humanoid_template.py pipeline/costume_pieces.py
git commit -m "fix: vary line weights — silhouette strokes heavier than interior detail"
```

---

## Task 13: Final quality pass — all characters

**Files:** `registry/characters.json`, any remaining pipeline files

- [ ] **Step 1: Full headless render of all characters**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```

- [ ] **Step 2: Score every character against its reference**

Read each front-view render and score 0–10 against reference JPEG:

| Character | Render file | Reference |
|-----------|-------------|-----------|
| Sasha | `renders/sasha/turnaround_office_front.png` | `characters/sasha/front.jpeg` |
| Trevor | `renders/trevor/turnaround_default_front.png` | `characters/trevor/front.jpeg` |
| Neil | `renders/neil/turnaround_default_front.png` | `characters/neil/front.jpeg` |
| Lynx | `renders/lynx/turnaround_default_front.png` | `characters/lynx/front.jpeg` |
| Auditor | `renders/auditor/turnaround_default_front.png` | `characters/auditor/front.jpeg` |
| Syndicate | `renders/syndicate/turnaround_default_front.png` | `characters/syndicate/reference_mockup.jpeg` |
| Enforcer | `renders/enforcer/turnaround_default_front.png` | `characters/enforcer/reference_mockup.jpeg` |
| Steve | `renders/steve/qa_front.png` | `characters/steve/front.jpeg` |
| Cryptolocker | `renders/cryptolocker/qa_front.png` | `characters/cryptolocker/reference_mockup.jpeg` |

Any character below 7.0 — go back to its quality task and fix remaining gaps.

- [ ] **Step 3: Score silhouettes and side views**

Read silhouette renders (`silhouette_*_front.png`) — should be solid black shapes with distinct readable outlines. Score ≥ 7.0.

Read side views (`turnaround_*_side.png`) for characters with side references. Score ≥ 7.0.

- [ ] **Step 4: Score Sasha emotion frames**

Read `renders/sasha/emotion_*.png` against `characters/sasha/expressions.jpeg`. All 6 emotions must average ≥ 7.0.

- [ ] **Step 5: Score technical quality across all renders**

Check for: stroke artifacts, fill holes, z-fighting between layers, stray strokes outside character bounds. Score technical ≥ 8.0. Report any issues found as bugs in `pipeline/gen_humanoid_template.py` or `pipeline/costume_pieces.py` and fix.

- [ ] **Step 6: Update `docs/next_session_prompt.md`**

Replace the contents with a summary of what was achieved and any remaining issues for the next session.

- [ ] **Step 7: Final commit**

```bash
git add -A
git commit -m "feat: all 9 characters pass reference quality thresholds"
```

---

## Running Tests Throughout

After every code change that touches Python files:
```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
All tests must pass before committing.
