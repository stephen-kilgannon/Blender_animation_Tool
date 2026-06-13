# Flat Vector Render Fix — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix all four scorecard failures (MATERIAL MAPPING, OCCLUSION SHADOWS, CONTOUR BREAKS, LINE REGULARITY) so Sasha and all humanoid characters render with a clean adult-animation flat vector look.

**Architecture:** Six targeted fixes across five pipeline files plus one new JSON config file. Each fix is independently testable. The composed Fix 1 + Fix 4 loop in `assemble_characters.py` is implemented as a single block. No new abstractions; no features beyond the scorecard.

**Tech Stack:** Python 3.11, Blender 5.0 GP v3 API, fake-bpy-module for unit tests, pytest.

**Spec:** `docs/superpowers/specs/2026-05-24-flat-vector-render-fix-design.md`

---

## File Map

| File | Role |
|---|---|
| `pipeline/humanoid_materials.json` | **New** — single source of truth for all GP material slot definitions |
| `pipeline/gp_utils.py` | Add `show_stroke` param to `make_gp_material` |
| `pipeline/gen_humanoid_template.py` | Remove `MATERIALS` list; load from JSON via `_load_materials()` |
| `pipeline/render_batch.py` | Replace node-based world with flat `world.color` |
| `pipeline/assemble_characters.py` | Extend `HUMANOID_SLOT_MAP`; set `gp_obj.use_lights = False`; apply look colors + reorder costume layers in composed loop |
| `pipeline/stroke_variants.py` | Raise hair overlay stroke widths 8→15, 10→15 |
| `pipeline/probe_gp_api.py` | **New (temporary)** — verify GP v3 layer move API inside Blender before implementing Fix 4 |

---

## Task 1: Generate Verified Hex Values + Create `humanoid_materials.json`

**Files:**
- Create: `pipeline/humanoid_materials.json`

The `MATERIALS` list in `gen_humanoid_template.py` stores linear-float RGBA. The JSON must use sRGB hex (same notation as `characters_registry.json`). We need to convert accurately — the approximated values in the spec must not be used verbatim.

- [ ] **Step 1: Run the hex-verification script**

Run this outside Blender (in the venv):

```powershell
.venv\Scripts\python.exe -c "
def linear_to_srgb(v):
    if v <= 0.0031308:
        return v * 12.92
    return 1.055 * (v ** (1.0 / 2.4)) - 0.055

def to_hex(rgba):
    return '#{:02X}{:02X}{:02X}'.format(
        round(linear_to_srgb(rgba[0]) * 255),
        round(linear_to_srgb(rgba[1]) * 255),
        round(linear_to_srgb(rgba[2]) * 255),
    )

materials = [
    ('GP.Outline',     None),
    ('GP.Skin',        (0.769, 0.604, 0.424, 1.0)),
    ('GP.Skin.Shadow', (0.490, 0.353, 0.216, 1.0)),
    ('GP.Shirt',       (0.635, 0.812, 0.996, 1.0)),
    ('GP.Suit',        (0.102, 0.204, 0.400, 1.0)),
    ('GP.Suit.Shadow', (0.055, 0.110, 0.216, 1.0)),
    ('GP.Hair',        (0.239, 0.137, 0.078, 1.0)),
    ('GP.Hair.Shadow', (0.102, 0.055, 0.024, 1.0)),
    ('GP.Hair.Hi',     (0.260, 0.149, 0.071, 1.0)),
    ('GP.Accent',      (0.0,   1.0,   1.0,   1.0)),
    ('GP.Glow',        (0.0,   1.0,   1.0,   1.0)),
]
for name, rgba in materials:
    if rgba is None:
        print(f'{name}: fill=null')
    else:
        print(f'{name}: fill={to_hex(rgba)}')
"
```

Expected output (approximate — use the printed values, not these):
```
GP.Outline: fill=null
GP.Skin: fill=#C49D6C
GP.Skin.Shadow: fill=#7D5A37
GP.Shirt: fill=#A2CFFE
GP.Suit: fill=#1A3466
GP.Suit.Shadow: fill=#0E1C37
GP.Hair: fill=#3D2B13
GP.Hair.Shadow: fill=#1A0E06
GP.Hair.Hi: fill=#423026
GP.Accent: fill=#00FFFF
GP.Glow: fill=#00FFFF
```

- [ ] **Step 2: Create `pipeline/humanoid_materials.json` with verified values**

Use the printed hex values from Step 1 (replace the placeholders below with actual output):

```json
[
  { "name": "GP.Outline",     "fill": null,      "stroke": "#000000", "show_stroke": true,  "show_fill": false },
  { "name": "GP.Skin",        "fill": "#C49D6C", "stroke": "#000000", "show_stroke": true,  "show_fill": true  },
  { "name": "GP.Skin.Shadow", "fill": "#7D5A37", "stroke": "#000000", "show_stroke": false, "show_fill": true  },
  { "name": "GP.Shirt",       "fill": "#A2CFFE", "stroke": "#000000", "show_stroke": true,  "show_fill": true  },
  { "name": "GP.Suit",        "fill": "#1A3466", "stroke": "#000000", "show_stroke": true,  "show_fill": true  },
  { "name": "GP.Suit.Shadow", "fill": "#0E1C37", "stroke": "#000000", "show_stroke": false, "show_fill": true  },
  { "name": "GP.Hair",        "fill": "#3D2B13", "stroke": "#000000", "show_stroke": true,  "show_fill": true  },
  { "name": "GP.Hair.Shadow", "fill": "#1A0E06", "stroke": "#000000", "show_stroke": false, "show_fill": true  },
  { "name": "GP.Hair.Hi",     "fill": "#423026", "stroke": "#000000", "show_stroke": true,  "show_fill": true  },
  { "name": "GP.Accent",      "fill": "#00FFFF", "stroke": "#000000", "show_stroke": true,  "show_fill": true  },
  { "name": "GP.Glow",        "fill": "#00FFFF", "stroke": null,      "show_stroke": false, "show_fill": true  }
]
```

Key rules encoded in the JSON:
- Shadow slots (`GP.Skin.Shadow`, `GP.Suit.Shadow`, `GP.Hair.Shadow`): `show_stroke: false` — no outline around shadow fills.
- `GP.Glow`: `show_stroke: false`, `stroke: null` — pure fill only.
- `GP.Outline`: `fill: null`, `show_fill: false` — stroke-only material.

- [ ] **Step 3: Verify the JSON is valid**

```powershell
.venv\Scripts\python.exe -c "import json; data = json.load(open('pipeline/humanoid_materials.json')); print(f'{len(data)} entries OK')"
```

Expected: `11 entries OK`

- [ ] **Step 4: Commit**

```powershell
git add pipeline/humanoid_materials.json
git commit -m "feat: add humanoid_materials.json with verified hex values and shadow stroke suppression"
```

---

## Task 2: Add `show_stroke` Param to `make_gp_material` (`gp_utils.py`)

**Files:**
- Modify: `pipeline/gp_utils.py:18-33`
- Test: `tests/test_gp_utils.py`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_gp_utils.py`:

```python
def test_make_gp_material_show_stroke_false_disables_stroke():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Skin.Shadow", fill_color=(0.5, 0.3, 0.2, 1.0), show_stroke=False)

        assert mock_mat.grease_pencil.show_stroke is False


def test_make_gp_material_show_stroke_defaults_true():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Suit", fill_color=(0.1, 0.2, 0.4, 1.0))

        assert mock_mat.grease_pencil.show_stroke is True
```

- [ ] **Step 2: Run test to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py::test_make_gp_material_show_stroke_false_disables_stroke tests/test_gp_utils.py::test_make_gp_material_show_stroke_defaults_true -v
```

Expected: FAIL — `make_gp_material` does not accept `show_stroke` kwarg.

- [ ] **Step 3: Implement the fix in `gp_utils.py`**

Replace lines 18-33 (the `make_gp_material` function):

```python
def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    show_stroke: bool = True,
) -> object:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    if fill_color is not None:
        gp.show_fill = True
        gp.fill_color = fill_color
    else:
        gp.show_fill = False
    gp.show_stroke = show_stroke
    gp.color = stroke_color
    return mat
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gp_utils.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gp_utils.py tests/test_gp_utils.py
git commit -m "feat: add show_stroke param to make_gp_material (defaults True)"
```

---

## Task 3: Load Materials from JSON in `gen_humanoid_template.py`

**Files:**
- Modify: `pipeline/gen_humanoid_template.py:1-48`
- Test: `tests/test_gen_humanoid_template.py`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_load_materials_returns_11_entries():
    from pipeline.gen_humanoid_template import _load_materials
    entries = _load_materials()
    assert len(entries) == 11


def test_load_materials_shadow_slots_have_show_stroke_false():
    from pipeline.gen_humanoid_template import _load_materials
    entries = _load_materials()
    shadow_names = {"GP.Skin.Shadow", "GP.Suit.Shadow", "GP.Hair.Shadow"}
    for entry in entries:
        if entry["name"] in shadow_names:
            assert entry["show_stroke"] is False, f"{entry['name']} should have show_stroke=False"


def test_load_materials_glow_has_no_stroke():
    from pipeline.gen_humanoid_template import _load_materials
    entries = _load_materials()
    glow = next(e for e in entries if e["name"] == "GP.Glow")
    assert glow["show_stroke"] is False
    assert glow["stroke"] is None
```

- [ ] **Step 2: Run tests to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_load_materials_returns_11_entries tests/test_gen_humanoid_template.py::test_load_materials_shadow_slots_have_show_stroke_false tests/test_gen_humanoid_template.py::test_load_materials_glow_has_no_stroke -v
```

Expected: FAIL — `_load_materials` not defined.

- [ ] **Step 3: Implement `_load_materials()` and update `build_humanoid_template()`**

In `pipeline/gen_humanoid_template.py`, replace lines 1-6 (imports) to add `json`:

```python
import json
import os
import sys
import math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame
```

Replace lines 36-48 (the `MATERIALS` list) with `_load_materials()`:

```python
def _load_materials():
    path = os.path.join(os.path.dirname(__file__), "humanoid_materials.json")
    with open(path) as f:
        return json.load(f)
```

Find the material-creation loop in `build_humanoid_template()` (it iterates over `MATERIALS`). Replace it with:

```python
    from pipeline.gp_utils import hex_to_rgba
    mi = {}
    for idx, entry in enumerate(_load_materials()):
        fill = hex_to_rgba(entry["fill"]) if entry["fill"] else None
        stroke = hex_to_rgba(entry["stroke"]) if entry["stroke"] else (0.0, 0.0, 0.0, 1.0)
        mat = make_gp_material(
            entry["name"],
            fill_color=fill,
            stroke_color=stroke,
            show_stroke=entry["show_stroke"],
        )
        gp_data.materials.append(mat)
        mi[entry["name"]] = idx
```

(The existing loop used `for idx, (name, fill, stroke_col) in enumerate(MATERIALS)` — replace the whole loop body.)

- [ ] **Step 4: Run all tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py -v
```

Expected: all PASS including the three new tests.

- [ ] **Step 5: Commit**

```powershell
git add pipeline/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "feat: load GP materials from humanoid_materials.json; remove hardcoded MATERIALS list"
```

---

## Task 4: Flat Lighting — World Fix (`render_batch.py`)

**Files:**
- Modify: `pipeline/render_batch.py:12-25`
- Test: `tests/test_render_batch.py`

The current `setup_render` creates a node-based world with `use_nodes=True` and world strength `1.0`. Replace with a flat `world.color` (no nodes). The object-level `gp_obj.use_lights = False` (Task 5) is the primary flat-shading fix; this is the defensive secondary fix.

- [ ] **Step 1: Write the failing tests**

The existing tests expect `input_1.default_value == 3.0` and `input_0.default_value == (1.0, 1.0, 1.0, 1.0)` from the node-based world. After the fix these will be irrelevant, but we need NEW tests for the flat-world behavior.

Add to `tests/test_render_batch.py`:

```python
def test_setup_render_world_uses_no_nodes():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb.setup_render(scene)
    assert mock_world.use_nodes is False


def test_setup_render_world_colour_is_grey():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb.setup_render(scene)
    assert mock_world.color == (0.200, 0.200, 0.200)
```

- [ ] **Step 2: Run new tests to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py::test_setup_render_world_uses_no_nodes tests/test_render_batch.py::test_setup_render_world_colour_is_grey -v
```

Expected: FAIL.

- [ ] **Step 3: Implement the fix in `render_batch.py`**

Replace lines 19-25 (the world setup block inside `setup_render`):

```python
    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = False
    world.color = (0.200, 0.200, 0.200)
    scene.world = world
```

- [ ] **Step 4: Update stale tests**

The three existing tests (`test_setup_render_sets_world_strength_to_3`, `test_setup_render_sets_white_world_colour`, and the helper `_make_scene_and_bg`) test node-based world behavior that no longer exists. Remove or replace them:

```python
# Remove: test_setup_render_sets_world_strength_to_3
# Remove: test_setup_render_sets_white_world_colour
# Remove the _make_scene_and_bg helper (no longer needed)
```

The remaining tests (`test_setup_render_uses_eevee_next`, `test_setup_render_sets_png_format`, `test_setup_render_sets_resolution`) do not depend on the world setup and stay unchanged. Update the fixture usage in those three tests to pass a bare `MagicMock()` scene without the world helper:

```python
def test_setup_render_uses_eevee_next():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb.setup_render(scene)
    assert scene.render.engine == "BLENDER_EEVEE"


def test_setup_render_sets_png_format():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb.setup_render(scene)
    assert scene.render.image_settings.file_format == "PNG"


def test_setup_render_sets_resolution():
    mock_world = MagicMock()
    scene = MagicMock()
    with patch.object(rb.bpy.data.worlds, "new", return_value=mock_world):
        rb.setup_render(scene)
    assert scene.render.resolution_x == 512
    assert scene.render.resolution_y == 512
```

- [ ] **Step 5: Run all render_batch tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_render_batch.py -v
```

Expected: all PASS.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/render_batch.py tests/test_render_batch.py
git commit -m "fix: replace node-based world with flat world.color in setup_render (no ambient emission)"
```

---

## Task 5: Probe GP v3 Layer API in Blender

**Files:**
- Create: `pipeline/probe_gp_api.py` (temporary script, run inside Blender, then delete)

Before implementing the costume-layer reorder loop in Task 6, we must confirm the exact API. `GreasePencilv3Layers.move()` and `.find()` are not used elsewhere in this codebase.

- [ ] **Step 1: Create `pipeline/probe_gp_api.py`**

```python
import bpy

def probe_gp_layers_api():
    gp_data = bpy.data.grease_pencils.new("__probe__")
    layer = gp_data.layers.new("test_layer")

    print("=== dir(gp_data.layers) ===")
    print([m for m in dir(gp_data.layers) if not m.startswith("__")])

    has_find = hasattr(gp_data.layers, "find")
    has_move = hasattr(gp_data.layers, "move")
    print(f"layers.find: {has_find}")
    print(f"layers.move: {has_move}")

    if has_find:
        idx = gp_data.layers.find("test_layer")
        print(f"layers.find('test_layer') = {idx}")

    if has_move:
        try:
            gp_data.layers.move(layer, 'UP')
            print("layers.move(layer, 'UP') OK")
        except Exception as e:
            print(f"layers.move(layer, 'UP') FAILED: {e}")
        try:
            gp_data.layers.move(layer, 'DOWN')
            print("layers.move(layer, 'DOWN') OK")
        except Exception as e:
            print(f"layers.move(layer, 'DOWN') FAILED: {e}")

    bpy.data.grease_pencils.remove(gp_data)

probe_gp_layers_api()
```

- [ ] **Step 2: Run the probe inside Blender**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/probe_gp_api.py
```

- [ ] **Step 3: Record results — choose the correct implementation approach for Task 6**

From the probe output, determine which of these two patterns to use in Task 6:

**Pattern A** (if `layers.find` and `layers.move` both exist):
```python
face_idx = gp_obj.data.layers.find("face.base")
if face_idx >= 0:
    while gp_obj.data.layers.find(layer.name) > face_idx:
        gp_obj.data.layers.move(layer, 'UP')
```

**Pattern B** (if `layers.find` is absent — use enumerate fallback):
```python
def _layer_idx(gp_data, name):
    return next((i for i, l in enumerate(gp_data.layers) if l.name == name), -1)

face_idx = _layer_idx(gp_obj.data, "face.base")
if face_idx >= 0:
    while _layer_idx(gp_obj.data, layer.name) > face_idx:
        gp_obj.data.layers.move(layer, 'UP')
```

If `layers.move` fails entirely, file a bug and skip Fix 4 in this task — the scorecard OCCLUSION SHADOWS fix (shadow stroke suppression, Task 3) is the higher-priority FAIL. Layer reorder can be re-planned.

- [ ] **Step 4: Delete the probe file**

```powershell
Remove-Item pipeline/probe_gp_api.py
```

No commit needed — this was a temporary discovery script.

---

## Task 6: Composed Fix 1 + Fix 4 Loop in `assemble_characters.py`

**Files:**
- Modify: `pipeline/assemble_characters.py:16-36` (HUMANOID_SLOT_MAP)
- Modify: `pipeline/assemble_characters.py:150-155` (gp_obj.use_lights = False)
- Modify: `pipeline/assemble_characters.py:196-204` (looks loop)
- Test: `tests/test_assemble_characters.py`

This task implements:
- **Fix 1** — color override chain: extend `HUMANOID_SLOT_MAP` + call `apply_color_overrides` per-look
- **Fix 2 primary** — `gp_obj.use_lights = False` at object level
- **Fix 4** — costume layers reordered below `face.base` immediately after creation

All three changes land in a single commit because Fix 1 and Fix 4 share the same loop.

- [ ] **Step 1: Write failing tests**

Add to `tests/test_assemble_characters.py`:

```python
def test_humanoid_slot_map_contains_look_color_keys():
    from pipeline.assemble_characters import HUMANOID_SLOT_MAP
    for key in ("blazer", "trousers", "shoes", "vest", "tie"):
        assert key in HUMANOID_SLOT_MAP, f"Missing look color key: {key!r}"


def test_apply_color_overrides_blazer_maps_to_gp_suit():
    from pipeline.assemble_characters import HUMANOID_SLOT_MAP, apply_color_overrides
    mock_gp = MagicMock()
    suit_mat = MagicMock()
    suit_mat.name = "GP.Suit"
    mock_gp.materials = [suit_mat]
    apply_color_overrides(mock_gp, {"blazer": "#2A3447"}, HUMANOID_SLOT_MAP)
    from pipeline.gp_utils import hex_to_rgba
    assert suit_mat.grease_pencil.fill_color == pytest.approx(hex_to_rgba("#2A3447"), abs=1e-3)


def test_assemble_calls_apply_color_overrides_per_look():
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "looks": {
            "office": {"pieces": [], "colors": {"blazer": "#2A3447", "shirt": "#B8D0E4"}},
        },
    }
    with patch("pipeline.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"), \
         patch("pipeline.assemble_characters.attach_hair"), \
         patch("pipeline.assemble_characters.attach_accessory"), \
         patch("pipeline.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.assemble_characters.apply_color_overrides") as mock_override, \
         patch("pipeline.draw_registry.draw_look"):
        mock_bpy.data.objects.get.return_value = MagicMock()
        assemble_character("sasha", cfg, "library", "characters")

    # apply_color_overrides must be called at least once with the look's colors dict
    look_color_calls = [
        c for c in mock_override.call_args_list
        if c[0][1] == {"blazer": "#2A3447", "shirt": "#B8D0E4"}
    ]
    assert len(look_color_calls) > 0, "apply_color_overrides not called with look colors"


def test_assemble_sets_gp_obj_use_lights_false():
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "looks": {"office": {"pieces": [], "colors": {}}},
    }
    with patch("pipeline.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"), \
         patch("pipeline.assemble_characters.attach_hair"), \
         patch("pipeline.assemble_characters.attach_accessory"), \
         patch("pipeline.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.draw_registry.draw_look"):
        mock_gp_obj = MagicMock()
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    assert mock_gp_obj.use_lights is False
```

- [ ] **Step 2: Run tests to verify they fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_humanoid_slot_map_contains_look_color_keys tests/test_assemble_characters.py::test_apply_color_overrides_blazer_maps_to_gp_suit tests/test_assemble_characters.py::test_assemble_calls_apply_color_overrides_per_look tests/test_assemble_characters.py::test_assemble_sets_gp_obj_use_lights_false -v
```

Expected: FAIL.

- [ ] **Step 3: Extend `HUMANOID_SLOT_MAP`**

In `pipeline/assemble_characters.py`, add the missing look-color keys to `HUMANOID_SLOT_MAP` (lines 16-36):

```python
HUMANOID_SLOT_MAP = {
    "suit":       "GP.Suit",
    "jacket":     "GP.Suit",
    "jumpsuit":   "GP.Suit",
    "hoodie":     "GP.Suit",
    "chassis":    "GP.Suit",
    "undershirt": "GP.Shirt",
    "shirt":      "GP.Shirt",
    "blazer":     "GP.Suit",
    "trousers":   "GP.Suit",
    "jeans":      "GP.Suit",
    "boots":      "GP.Suit",
    "shoes":      "GP.Suit",
    "vest":       "GP.Suit",
    "tie":        "GP.Accent",
    "sneakers":   "GP.Accent",
    "glow":       "GP.Glow",
    "display":    "GP.Glow",
    "accent":     "GP.Accent",
    "visor":      "GP.Accent",
    "cage":       "GP.Accent",
    "terminal":   "GP.Glow",
    "secondary":  "GP.Accent",
}
```

- [ ] **Step 4: Set `gp_obj.use_lights = False` at object level**

In `assemble_character()`, after `gp_obj = bpy.data.objects.get(gp_name)` and the duplicate-removal loop (around line 150), add:

```python
    if gp_obj:
        gp_obj.use_lights = False
```

- [ ] **Step 5: Replace the looks loop with the composed Fix 1 + Fix 4 block**

Replace lines 196-204 (the current `for look_name, look in looks.items():` block):

```python
        for look_name, look in looks.items():
            apply_color_overrides(gp_obj.data, look.get("colors", {}), HUMANOID_SLOT_MAP)

            offset = _LOOK_FRAME_OFFSET.get(look_name, 0)
            for view, base_frame in _VIEW_FRAMES.items():
                frame_num = base_frame + offset
                layer = new_gp_layer(gp_obj.data, f"costume.{look_name}.{view}")

                face_idx = next(
                    (i for i, l in enumerate(gp_obj.data.layers) if l.name == "face.base"),
                    -1,
                )
                if face_idx >= 0:
                    cur_idx = next(
                        (i for i, l in enumerate(gp_obj.data.layers) if l.name == layer.name),
                        -1,
                    )
                    while cur_idx > face_idx and cur_idx >= 0:
                        gp_obj.data.layers.move(layer, 'UP')
                        cur_idx = next(
                            (i for i, l in enumerate(gp_obj.data.layers) if l.name == layer.name),
                            -1,
                        )

                gp_frame = new_gp_frame(layer, frame_num)
                _draw_look(gp_frame, lm, anatomy, look, gp_obj.data)
```

Note: This uses the enumerate-based `_layer_idx` inline rather than `layers.find()`, making it safe regardless of the probe result from Task 5. If `layers.move()` raised in the probe, remove the `face_idx`/`cur_idx`/`while` block for now and leave a `# TODO: layer reorder — probe failed, needs investigation` comment.

- [ ] **Step 6: Run all tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v
```

Expected: all PASS.

- [ ] **Step 7: Commit**

```powershell
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git commit -m "fix: extend HUMANOID_SLOT_MAP, apply look colors per-look, set use_lights=False, reorder costume layers below face"
```

---

## Task 7: Hair Overlay Stroke Weight (`stroke_variants.py`)

**Files:**
- Modify: `pipeline/stroke_variants.py:104` (strand line_width 8→15)
- Modify: `pipeline/stroke_variants.py:114` (highlight line_width 10→15)
- Test: `tests/test_assemble_characters.py`

This is a general improvement for any character using `strand_count > 0` or `highlight_color`. Sasha uses neither, so this has no effect on her renders — but prevents near-invisible strokes for other characters.

- [ ] **Step 1: Write a failing test**

Add to `tests/test_assemble_characters.py`:

```python
def test_attach_hair_bob_strand_uses_width_15():
    from pipeline.stroke_variants import attach_hair
    import pipeline.gp_utils as gp_utils_mod

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    hair_mat = MagicMock()
    hair_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [hair_mat]
    mock_gp_obj.parent = None

    captured_widths = []

    def fake_add_polyline_stroke(frame, points, mat_idx=0, line_width=10, cyclic=False, fill_color=None):
        captured_widths.append(line_width)

    with patch("pipeline.stroke_variants.bpy"), \
         patch("pipeline.stroke_variants.add_polyline_stroke", side_effect=fake_add_polyline_stroke), \
         patch("pipeline.stroke_variants.new_gp_layer", return_value=MagicMock()), \
         patch("pipeline.stroke_variants.new_gp_frame", return_value=MagicMock()), \
         patch("pipeline.stroke_variants.make_gp_material", return_value=MagicMock()):
        attach_hair(mock_scene, mock_gp_obj,
                    {"style": "bob", "color": "#3D2B1A", "strand_count": 3, "highlight_color": "#5A4030"},
                    "library/hair.blend")

    assert all(w == 15 for w in captured_widths), f"Expected all widths=15, got {captured_widths}"
```

- [ ] **Step 2: Run test to verify it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_attach_hair_bob_strand_uses_width_15 -v
```

Expected: FAIL — widths are 8 and 10.

- [ ] **Step 3: Apply the fix in `stroke_variants.py`**

Line 104 — strand overlay stroke:
```python
                add_polyline_stroke(overlay_frame,
                    [(sx, 0, 5.05 - abs(sx) * 0.05),
                     (sx * 0.95, 0, 4.15)],
                    mat_idx=hair_mat_idx, line_width=15, cyclic=False)
```

Line 112-114 — highlight stroke:
```python
                add_polyline_stroke(overlay_frame,
                    [(-0.05, 0, 5.10), (0.18, 0, 5.08), (0.30, 0, 4.90)],
                    mat_idx=hl_idx, line_width=15, cyclic=False)
```

- [ ] **Step 4: Run tests**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_attach_hair_bob_strand_uses_width_15 -v
```

Expected: PASS.

- [ ] **Step 5: Full test suite**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all PASS. Fix any regressions before committing.

- [ ] **Step 6: Commit**

```powershell
git add pipeline/stroke_variants.py tests/test_assemble_characters.py
git commit -m "fix: raise hair overlay strand/highlight stroke widths from 8/10 to 15 (near-invisible at render resolution)"
```

---

## Task 8: Full Rebuild, Render, Visual Assessment, Registry Color Tuning

**Files:**
- Possibly modify: `characters/characters_registry.json` (color tuning only — no Python changes)

This task has no unit tests — it is the visual quality gate. Run the full pipeline and score the renders against the four scorecard criteria.

- [ ] **Step 1: Rebuild the humanoid template**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
```

Expected: exits 0, no Python errors in output.

- [ ] **Step 2: Assemble Sasha**

```powershell
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
```

Expected: `[assemble] sasha → characters/sasha/sasha.blend`

- [ ] **Step 3: Render Sasha**

```powershell
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Expected: `renders/sasha/` populated with PNGs.

- [ ] **Step 4: Score the renders**

View each render using the visual analysis checklist from `CLAUDE.md`. Score each of the four original scorecard criteria:

| Criterion | Was | Target |
|---|---|---|
| MATERIAL MAPPING (FAIL) | Colors never applied | Colors from registry visible on costume |
| OCCLUSION SHADOWS (FAIL) | Shadow shapes have black outlines | Shadow fills are outline-free |
| CONTOUR BREAKS (OPTIMIZE) | Blazer collar covers lower face | Costume layers draw below face |
| LINE REGULARITY (OPTIMIZE) | World ambient affects fills | All fills are flat, unlit |

All four criteria must pass before closing this task:
- Silhouettes / Turnarounds / Emotions: avg ≥ 7.0
- Technical Quality: avg ≥ 8.0

- [ ] **Step 5: Registry color tuning (if needed)**

If the renders pass visually but colors are off (expected — registry values will render for the first time), adjust hex values in `characters/characters_registry.json` under `looks.office.colors` and `looks.field.colors`. This is a registry-only edit. Rebuild from Step 2 for each tuning iteration.

- [ ] **Step 6: Commit**

```powershell
git add characters/characters_registry.json  # if tuned
git commit -m "chore: registry color tuning after flat vector render fix"
```

Update `CHANGELOG.md` with a summary entry covering all tasks from this plan.

---

## Self-Review

**Spec coverage check:**
- Fix 1 (color override chain) → Tasks 1 + 6 ✓
- Fix 2 (flat lighting — object level) → Task 6 (`use_lights = False`) ✓
- Fix 2 (flat lighting — world) → Task 4 ✓
- Fix 3 (shadow stroke suppression + JSON config) → Tasks 1 + 2 + 3 ✓
- Fix 4 (layer draw order) → Task 5 (probe) + Task 6 (implementation) ✓
- Fix 5 (hair overlay stroke weight) → Task 7 ✓
- Hex value verification → Task 1 Step 1 (script provided) ✓
- GP v3 API uncertainty → Task 5 (probe script) ✓
- Fix 1 + Fix 4 composed loop → Task 6 Step 5 (single block) ✓
- Registry color tuning → Task 8 Step 5 ✓

**Placeholder scan:** No TBD, TODO, or incomplete steps.

**Type consistency:** `_load_materials()` returns list of dicts with keys `name`, `fill`, `stroke`, `show_stroke`, `show_fill`. Task 3 Step 3 reads exactly these keys. `make_gp_material` in Task 2 Step 3 adds `show_stroke: bool = True` — Task 3 Step 3 passes `show_stroke=entry["show_stroke"]`. Consistent.
