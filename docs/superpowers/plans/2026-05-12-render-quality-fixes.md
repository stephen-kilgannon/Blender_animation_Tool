# Render Quality Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the three critical render quality bugs blocking honest visual assessment: fill colours rendering near-black (all 9 characters), Steve appearing out of frame, and Cryptolocker appearing out of frame with wrong colour. Also fix the corp colour palette gaps that prevent enforcer's crimson visor from appearing.

**Architecture:** All changes are isolated to two files — `pipeline/render_batch.py` (renderer setup and camera framing) and `pipeline/assemble_characters.py` (colour slot maps and top-level colour application). Each task is self-contained and produces a passing test suite before the next task begins.

**Tech Stack:** Python 3.11, Blender 5.0 bpy (patched in tests via `conftest.py` global mock + `unittest.mock.patch`), pytest

---

## File Map

| File | What changes |
|------|-------------|
| `pipeline/render_batch.py` | Rename `setup_workbench` → `setup_render`; switch to `BLENDER_EEVEE_NEXT`; increase world strength; add `_BOT_CAMERA_PARAMS`, `_bot_camera_params()`, `_adjust_cameras_for_bot()`; call camera adjust in `render_character()` |
| `pipeline/assemble_characters.py` | Extract inline bot dict to `BOT_SLOT_MAP` with `cage` entry; add `chassis` to `HUMANOID_SLOT_MAP`; apply top-level `cfg["colors"]` for humanoid archetype |
| `tests/test_render_batch.py` | Create — tests for `setup_render` world strength, `_bot_camera_params`, `_adjust_cameras_for_bot`, dispatch in `render_character` |
| `tests/test_assemble_characters.py` | Add — tests for `BOT_SLOT_MAP` cage entry, `HUMANOID_SLOT_MAP` chassis entry, top-level colours applied for humanoids |

---

## Task 1: Fix fill-colour darkness — switch to EEVEE and increase world strength

**Root cause:** `setup_workbench` uses `BLENDER_WORKBENCH` with `FLAT` shading. Workbench's FLAT mode renders GP objects using the object viewport-display colour (a dark grey default), not the GP material's `fill_color`. Switching to `BLENDER_EEVEE_NEXT` uses the proper GP render engine. The world ambient strength of 1.0 is also too dim; 3.0 produces visible fills.

**Files:**
- Modify: `pipeline/render_batch.py:12-27`
- Create: `tests/test_render_batch.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_render_batch.py`:

```python
from unittest.mock import MagicMock, patch
import pipeline.render_batch as rb


def _make_scene_and_bg():
    bg_node = MagicMock()
    world_mock = MagicMock()
    world_mock.node_tree.nodes.get.return_value = bg_node
    scene = MagicMock()
    return scene, world_mock, bg_node


def test_setup_render_uses_eevee_next():
    scene, world_mock, _ = _make_scene_and_bg()
    with patch.object(rb.bpy.data.worlds, "new", return_value=world_mock):
        rb.setup_render(scene)
    assert scene.render.engine == "BLENDER_EEVEE_NEXT"


def test_setup_render_sets_world_strength_to_3():
    scene, world_mock, bg_node = _make_scene_and_bg()
    with patch.object(rb.bpy.data.worlds, "new", return_value=world_mock):
        rb.setup_render(scene)
    assert bg_node.inputs[1].default_value == 3.0


def test_setup_render_sets_white_world_colour():
    scene, world_mock, bg_node = _make_scene_and_bg()
    with patch.object(rb.bpy.data.worlds, "new", return_value=world_mock):
        rb.setup_render(scene)
    assert bg_node.inputs[0].default_value == (1.0, 1.0, 1.0, 1.0)


def test_setup_render_sets_png_format():
    scene, world_mock, _ = _make_scene_and_bg()
    with patch.object(rb.bpy.data.worlds, "new", return_value=world_mock):
        rb.setup_render(scene)
    assert scene.render.image_settings.file_format == "PNG"
```

- [ ] **Step 2: Run tests to verify they fail**

```
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py -v
```

Expected: 4 failures — `AttributeError: module 'pipeline.render_batch' has no attribute 'setup_render'`

- [ ] **Step 3: Replace `setup_workbench` with `setup_render` in `render_batch.py`**

Replace the entire `setup_workbench` function (lines 12–27) with:

```python
def setup_render(scene) -> None:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg_node.inputs[1].default_value = 3.0
    scene.world = world
```

Then update the one call site inside `render_character` (line 73):

```python
    setup_render(scene)   # was: setup_workbench(scene)
```

- [ ] **Step 4: Run tests to verify they pass**

```
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py -v
```

Expected: 4 PASSED

- [ ] **Step 5: Run full suite to confirm no regressions**

```
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```

Expected: all previously-passing tests still pass.

- [ ] **Step 6: Do a test render of Sasha and inspect the output**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Open `renders/sasha/turnaround_office_front.png`. The navy blazer should be visibly blue, skin should be warm tan, shirt should be light blue. If fills still appear dark, try increasing `bg_node.inputs[1].default_value` to `5.0` and re-render.

- [ ] **Step 7: Commit**

```bash
git add pipeline/render_batch.py tests/test_render_batch.py
git commit -m "fix: switch GP render to EEVEE_NEXT with full-strength world light"
```

---

## Task 2: Fix bot camera framing — Steve (companion) and Cryptolocker (heavy mech)

**Root cause:** `_add_sprite_cameras` in `assemble_characters.py` hard-codes `center_z = 2.5` and `ortho_scale = 7.0` for all archetypes. Steve's wheel-base geometry sits lower and smaller; Cryptolocker's safe-body geometry is much taller. The renderer needs to override these per bot_class before rendering.

**Files:**
- Modify: `pipeline/render_batch.py` — add `_BOT_CAMERA_PARAMS`, `_bot_camera_params()`, `_adjust_cameras_for_bot()`, update `render_character()`
- Modify: `tests/test_render_batch.py`

> **Note on camera values:** The ortho_scale and center_z values below are reasonable starting points derived from the geometry descriptions. After Task 6 (visual verification), tune them if a character is still clipped or too small in frame. Typical tuning increments: ±0.5 for center_z, ±1.0 for ortho_scale.

- [ ] **Step 1: Write failing tests for the pure-Python camera params lookup**

Append to `tests/test_render_batch.py`:

```python
def test_bot_camera_params_companion():
    params = rb._bot_camera_params("companion")
    assert params is not None
    assert params["ortho_scale"] == 5.0
    assert params["center_z"] == 1.5


def test_bot_camera_params_heavy_mech():
    params = rb._bot_camera_params("heavy_mech")
    assert params is not None
    assert params["ortho_scale"] == 12.0
    assert params["center_z"] == 3.0


def test_bot_camera_params_unknown_returns_none():
    assert rb._bot_camera_params("unknown_class") is None
```

- [ ] **Step 2: Run tests to verify they fail**

```
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py::test_bot_camera_params_companion -v
```

Expected: `AttributeError: module 'pipeline.render_batch' has no attribute '_bot_camera_params'`

- [ ] **Step 3: Add camera params constant and lookup to `render_batch.py`**

Add after the `_ANGLE_OFFSETS` dict (currently line 63):

```python
_BOT_CAMERA_PARAMS = {
    "companion":  {"ortho_scale": 5.0,  "center_z": 1.5},
    "heavy_mech": {"ortho_scale": 12.0, "center_z": 3.0},
}


def _bot_camera_params(bot_class: str) -> dict | None:
    return _BOT_CAMERA_PARAMS.get(bot_class)


def _adjust_cameras_for_bot(char_name: str, bot_class: str) -> None:
    params = _bot_camera_params(bot_class)
    if params is None:
        return
    for angle in ("front", "side", "quarter"):
        cam = bpy.data.objects.get(f"{char_name}_{angle}_cam")
        if cam is not None:
            cam.data.ortho_scale = params["ortho_scale"]
            cam.location.z = params["center_z"]
```

- [ ] **Step 4: Run the pure-Python tests to confirm they pass**

```
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py -k "bot_camera_params" -v
```

Expected: 3 PASSED

- [ ] **Step 5: Write test verifying `render_character` calls `_adjust_cameras_for_bot` for bots**

Append to `tests/test_render_batch.py`:

```python
def test_render_character_adjusts_cameras_for_companion_bot():
    with patch("pipeline.render_batch.bpy") as mock_bpy, \
         patch("pipeline.render_batch.setup_render"), \
         patch("pipeline.render_batch._adjust_cameras_for_bot") as mock_adj, \
         patch("pipeline.render_batch.render_pass"), \
         patch("os.makedirs"):
        mock_bpy.context.scene = MagicMock()
        mock_bpy.data.objects.__iter__ = MagicMock(return_value=iter([]))
        rb.render_character(
            "steve",
            "characters/steve/steve.blend",
            cfg={"gen": {"bot_class": "companion"}, "costumes": {}},
        )
    mock_adj.assert_called_once_with("steve", "companion")


def test_render_character_skips_camera_adjust_for_humanoid():
    with patch("pipeline.render_batch.bpy") as mock_bpy, \
         patch("pipeline.render_batch.setup_render"), \
         patch("pipeline.render_batch._adjust_cameras_for_bot") as mock_adj, \
         patch("pipeline.render_batch.render_pass"), \
         patch("os.makedirs"):
        mock_bpy.context.scene = MagicMock()
        mock_bpy.data.objects.__iter__ = MagicMock(return_value=iter([]))
        rb.render_character(
            "sasha",
            "characters/sasha/sasha.blend",
            cfg={"gen": {}, "costumes": {"office": {"frame": 1, "colors": {}}}},
        )
    mock_adj.assert_not_called()
```

- [ ] **Step 6: Run new tests to verify they fail**

```
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py -k "adjusts_cameras or skips_camera" -v
```

Expected: 2 FAILED — `render_character` does not yet call `_adjust_cameras_for_bot`

- [ ] **Step 7: Wire `_adjust_cameras_for_bot` into `render_character`**

In `render_batch.py`, update `render_character` — add these two lines immediately after the `setup_render(scene)` call:

```python
    bot_class = (cfg or {}).get("gen", {}).get("bot_class")
    if bot_class:
        _adjust_cameras_for_bot(name, bot_class)
```

- [ ] **Step 8: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```

Expected: all tests pass.

- [ ] **Step 9: Test-render Steve and Cryptolocker**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_bot_template.py -- library/bot_template.blend
& $b --factory-startup --background --python pipeline/gen_heavy_mech_template.py -- library/heavy_mech_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character steve
& $b --factory-startup --background --python pipeline/render_batch.py -- --character steve
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character cryptolocker
& $b --factory-startup --background --python pipeline/render_batch.py -- --character cryptolocker
```

Open `renders/steve/turnaround_office_front.png` — Steve's full body (CRT head, box torso, wheel) should be centred. Open `renders/cryptolocker/turnaround_office_front.png` — the safe-chassis body should be fully in frame. If either is still clipped or too small, adjust the relevant entry in `_BOT_CAMERA_PARAMS` and re-run just the render step.

- [ ] **Step 10: Commit**

```bash
git add pipeline/render_batch.py tests/test_render_batch.py
git commit -m "fix: per-bot-class camera framing for Steve and Cryptolocker"
```

---

## Task 3: Fix corp colour palette — bot cage slot and humanoid top-level colours

This task has two independent sub-bugs with no shared code. Fix 3a first (simpler), then 3b.

### 3a: Add `cage` to `BOT_SLOT_MAP` (Cryptolocker's magenta cage never applied)

**Root cause:** The bot colour slot map is an inline anonymous dict inside `assemble_character`. It has no `"cage"` key, so `cfg["colors"]["cage"] = "#FF00FF"` for Cryptolocker is silently dropped by `apply_color_overrides`.

**Files:**
- Modify: `pipeline/assemble_characters.py` — extract inline dict to `BOT_SLOT_MAP`; add `"cage"` entry
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 1: Write failing test**

Append to `tests/test_assemble_characters.py`:

```python
def test_bot_slot_map_is_exported():
    from pipeline.assemble_characters import BOT_SLOT_MAP
    assert isinstance(BOT_SLOT_MAP, dict)


def test_bot_slot_map_contains_cage():
    from pipeline.assemble_characters import BOT_SLOT_MAP
    assert BOT_SLOT_MAP.get("cage") == "GP.Cage"
```

- [ ] **Step 2: Run tests to verify they fail**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -k "bot_slot_map" -v
```

Expected: 2 FAILED — `ImportError: cannot import name 'BOT_SLOT_MAP'`

- [ ] **Step 3: Extract the inline dict to a module-level constant and add `cage`**

In `assemble_characters.py`, find the `elif gp_obj and archetype == "bot":` block (around line 207). The anonymous dict inside `apply_color_overrides(...)` currently looks like:

```python
apply_color_overrides(gp_obj.data, bot_colors, {
    "head_casing": "GP.Chassis",
    "torso_casing": "GP.Chassis",
    "arm_casing":  "GP.Chassis",
    "chassis":     "GP.Chassis",
    "secondary":   "GP.Accent",
    "display":     "GP.Screen",
})
```

Replace with a module-level constant (add it near the other slot maps at the top of the file, after `HUMANOID_SLOT_MAP`):

```python
BOT_SLOT_MAP = {
    "head_casing": "GP.Chassis",
    "torso_casing": "GP.Chassis",
    "arm_casing":   "GP.Chassis",
    "chassis":      "GP.Chassis",
    "secondary":    "GP.Accent",
    "display":      "GP.Screen",
    "cage":         "GP.Cage",
}
```

Then update the call site to:

```python
apply_color_overrides(gp_obj.data, bot_colors, BOT_SLOT_MAP)
```

- [ ] **Step 4: Run tests to verify they pass**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -k "bot_slot_map" -v
```

Expected: 2 PASSED

### 3b: Apply top-level `colors` for humanoid archetype (Enforcer's crimson visor)

**Root cause:** The humanoid path in `assemble_character` only applies `costumes[].colors`. Enforcer has a top-level `"colors": {"chassis": "#0A0A0A", "visor": "#DC143C"}` block that is never read. The crimson visor material therefore keeps the default grey. Additionally, `HUMANOID_SLOT_MAP` is missing `"chassis"`.

**Files:**
- Modify: `pipeline/assemble_characters.py` — add `chassis` to `HUMANOID_SLOT_MAP`; apply top-level colors in humanoid path
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 5: Write failing tests**

Append to `tests/test_assemble_characters.py`:

```python
def test_humanoid_slot_map_contains_chassis():
    from pipeline.assemble_characters import HUMANOID_SLOT_MAP
    assert "chassis" in HUMANOID_SLOT_MAP


def test_apply_color_overrides_applies_visor_via_humanoid_slot_map():
    from pipeline.assemble_characters import HUMANOID_SLOT_MAP, apply_color_overrides
    mock_gp = MagicMock()
    visor_mat = MagicMock()
    visor_mat.name = "GP.Accent"
    mock_gp.materials = [visor_mat]
    apply_color_overrides(mock_gp, {"visor": "#DC143C"}, HUMANOID_SLOT_MAP)
    assert visor_mat.grease_pencil.fill_color == pytest.approx(
        (0xDC / 255, 0x14 / 255, 0x3C / 255, 1.0), abs=1e-3
    )
```

- [ ] **Step 6: Run tests to verify they fail**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -k "chassis or visor" -v
```

Expected: `test_humanoid_slot_map_contains_chassis` FAILED; `test_apply_color_overrides_applies_visor_via_humanoid_slot_map` may pass if `visor` is already in the map — confirm.

- [ ] **Step 7: Add `chassis` to `HUMANOID_SLOT_MAP`**

In `assemble_characters.py`, find `HUMANOID_SLOT_MAP` (lines 18–38). Add one entry:

```python
    "chassis":    "GP.Suit",
```

(Add it after `"blazer": "GP.Suit"` — both map the body casing to GP.Suit.)

- [ ] **Step 8: Write failing test for top-level humanoid colours being applied**

Append to `tests/test_assemble_characters.py`:

```python
def test_humanoid_top_level_colors_call_apply_color_overrides():
    """Top-level cfg['colors'] must be applied for humanoid characters."""
    from pipeline.assemble_characters import apply_color_overrides
    mock_gp = MagicMock()
    visor_mat = MagicMock()
    visor_mat.name = "GP.Accent"
    chassis_mat = MagicMock()
    chassis_mat.name = "GP.Suit"
    mock_gp.materials = [visor_mat, chassis_mat]

    from pipeline.assemble_characters import HUMANOID_SLOT_MAP
    top_colors = {"visor": "#DC143C", "chassis": "#0A0A0A"}
    apply_color_overrides(mock_gp, top_colors, HUMANOID_SLOT_MAP)

    assert visor_mat.grease_pencil.fill_color == pytest.approx(
        (0xDC / 255, 0x14 / 255, 0x3C / 255, 1.0), abs=1e-3
    )
    assert chassis_mat.grease_pencil.fill_color == pytest.approx(
        (0x0A / 255, 0x0A / 255, 0x0A / 255, 1.0), abs=1e-3
    )
```

This test exercises `apply_color_overrides` directly (it's already correct) — it will pass once `chassis` is in the map. The integration gap is that `assemble_character` never CALLS `apply_color_overrides` with top-level colors for humanoids. Add the integration call in the next step.

- [ ] **Step 9: Apply top-level `colors` in the humanoid path of `assemble_character`**

In `assemble_characters.py`, in the `if gp_obj and archetype == "humanoid":` block, find the section that reads costumes (currently around line 197):

```python
        costumes = cfg.get("costumes", {})
        for variant_cfg in costumes.values():
            costume_colors = variant_cfg.get("colors", {})
            if costume_colors:
                apply_color_overrides(gp_obj.data, costume_colors, HUMANOID_SLOT_MAP)
```

Immediately **before** that block, add:

```python
        top_colors = cfg.get("colors", {})
        if top_colors:
            apply_color_overrides(gp_obj.data, top_colors, HUMANOID_SLOT_MAP)
```

(Top-level colors are applied first so costume-specific overrides can win if they overlap.)

- [ ] **Step 10: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```

Expected: all tests pass.

- [ ] **Step 11: Test-render Enforcer and Cryptolocker**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character enforcer
& $b --factory-startup --background --python pipeline/render_batch.py -- --character enforcer
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character cryptolocker
& $b --factory-startup --background --python pipeline/render_batch.py -- --character cryptolocker
```

Open `renders/enforcer/turnaround_default_front.png` — the visor should be clearly crimson (#DC143C). Open `renders/cryptolocker/turnaround_office_front.png` — the cage geometry should render magenta (#FF00FF).

- [ ] **Step 12: Commit**

```bash
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git commit -m "fix: add cage to BOT_SLOT_MAP; apply humanoid top-level colors for corp characters"
```

---

## Task 4 (Investigative): Verify hair library attachment

**Context:** All six humanoid characters render with the same silhouette — no distinguishable hair shapes (bob, tousled, undercut). The root cause is unknown. This task is investigative; it produces either a follow-up plan or a direct fix depending on what is found.

**Files to examine:**
- `pipeline/stroke_variants.py` — `attach_hair()` function
- `library/hair_library.blend` — must contain collections named after hair styles
- An assembled `characters/<name>/<name>.blend` — must contain a hair object after assembly

- [ ] **Step 1: Assemble one character and inspect the blend in Blender GUI**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b characters/sasha/sasha.blend
```

In the Blender GUI, open the Outliner and look for an object named `Hair.bob` (or similar). If it is absent, `attach_hair` is not successfully appending from the hair library.

- [ ] **Step 2: Check `attach_hair` in `stroke_variants.py`**

Read the function. Verify:
- It calls `bpy.ops.wm.append(...)` with the correct collection name matching the style key
- The appended object is parented or joined to the GP object
- The hair library `.blend` file actually has a collection for each style: `bob`, `tousled`, `undercut`, `visor`, `styled`, `none`

If any style collection is missing from the library, the append silently fails and the character gets no hair.

- [ ] **Step 3: Report findings**

If hair objects ARE present in the assembled blend but don't read at render resolution: increase hair geometry scale. If hair objects are ABSENT: file a separate plan to rebuild the hair library with correct collection names, or stub in basic GP curves per style as a placeholder.

---

## Task 5: Full-cast render and visual quality check

After all code fixes are in place, render all 9 characters and score against the visual quality checklist in `CLAUDE.md`.

- [ ] **Step 1: Run full pipeline**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& .venv\Scripts\python.exe pipeline/build_all.py
```

Or individually if build_all.py doesn't yet drive all steps:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/gen_bot_template.py -- library/bot_template.blend
& $b --factory-startup --background --python pipeline/gen_heavy_mech_template.py -- library/heavy_mech_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```

- [ ] **Step 2: Score each character's turnaround_*_front.png using the CLAUDE.md checklist**

Minimum pass: silhouette/turnaround/emotion ≥ 7.0, technical ≥ 8.0.

Priority order for any failures:
1. Colour/lighting regressions → adjust `bg_node.inputs[1].default_value` in `setup_render`
2. Bot framing clipped/too-small → adjust `_BOT_CAMERA_PARAMS` values
3. Corp palette wrong → check slot map entries
4. Hair indistinguishable → Task 4 investigation

- [ ] **Step 3: Commit final tuned values**

```bash
git add pipeline/render_batch.py pipeline/assemble_characters.py
git commit -m "fix: tune camera params and world strength after visual verification pass"
```

---

## Fix Order Summary (from notes.md)

| Priority | Fix | Task |
|----------|-----|------|
| 1 | Colour/lighting | Task 1 |
| 2 | Bot camera framing (Steve + Cryptolocker) | Task 2 |
| 3 | Corp colour palette | Task 3 |
| 4 | Hair library attachment | Task 4 |
| 5 | Accessory scale/visibility | Out of scope for this plan — investigate after Tasks 1–4 |
