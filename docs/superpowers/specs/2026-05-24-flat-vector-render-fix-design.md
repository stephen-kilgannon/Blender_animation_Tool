# Flat Vector Render Fix — Design Spec

**Date:** 2026-05-24
**Scope:** Address all four scorecard failures identified in the Sasha visual quality audit (LINE REGULARITY: OPTIMIZE, OCCLUSION SHADOWS: FAIL, CONTOUR BREAKS: OPTIMIZE, MATERIAL MAPPING: FAIL).

---

## Problem Summary

Four concrete bugs prevent the pipeline from achieving its target adult-animation flat vector look:

1. **Color override chain broken** — look colors from the registry never reach GP material fills.
2. **World ambient lighting active** — EEVEE world strength=1.0 during render; GP fills may absorb ambient, defeating flat shading.
3. **Shadow fills have visible stroke outlines** — shadow shapes render with a black outline edge, making them look like separate objects rather than integrated flat shadow blocks.
4. **Costume layers render above face layers** — blazer collar covers lower face features, producing fused head/collar geometry.
5. **Hair overlay strokes too thin** — strand and highlight strokes at `line_width=8–10` against outline strokes at `line_width=25–30`; near-invisible at render resolution on characters using `strand_count` or `highlight_color`.

---

## Design

### Fix 1 — Color Override Chain (`assemble_characters.py`)

**Root cause:** `apply_color_overrides` is called with `cfg.get("colors", {})` (the top-level character colors block). Sasha and all characters using the `looks` model have no top-level `colors` — their colors live inside each look. Those look colors flow into `StrokeSpec.fill_color` via `param_class.resolve`, but `add_polyline_stroke` silently ignores the `fill_color` parameter, so GP materials are never updated.

**Fix:**

Extend `HUMANOID_SLOT_MAP` with look-specific color keys:

```python
HUMANOID_SLOT_MAP = {
    # existing entries ...
    "blazer":   "GP.Suit",
    "trousers": "GP.Suit",
    "shoes":    "GP.Suit",
    "vest":     "GP.Suit",
    "tie":      "GP.Accent",
}
```

In the look assembly loop, call `apply_color_overrides` with the look's colors dict before `_draw_look`:

```python
for look_name, look in looks.items():
    apply_color_overrides(gp_obj.data, look.get("colors", {}), HUMANOID_SLOT_MAP)
    for view, base_frame in _VIEW_FRAMES.items():
        frame_num = base_frame + _LOOK_FRAME_OFFSET.get(look_name, 0)
        gp_frame = new_gp_frame(
            new_gp_layer(gp_obj.data, f"costume.{look_name}.{view}"),
            frame_num,
        )
        _draw_look(gp_frame, lm, anatomy, look, gp_obj.data)
```

**Color flow (all values from registry, none hardcoded in Python):**
```
characters_registry.json
  └─ looks.office.colors { "blazer": "#2A3447", "shirt": "#B8D0E4", ... }
       └─ apply_color_overrides(gp_obj.data, look["colors"], HUMANOID_SLOT_MAP)
            └─ mat.grease_pencil.fill_color = hex_to_rgba("#2A3447")
```

**Conflict handling:** if two looks require different colors on the same GP material slot (e.g., office suit = dark, field suit = lighter), the last look's color wins. This is acceptable for current characters; a per-look material system can be added later if needed.

**Composed loop (Fix 1 + Fix 4 together):** Fix 4 (layer draw order) operates inside the same look loop. The two fixes must be implemented as a single composed block — not separately:

```python
for look_name, look in looks.items():
    # Fix 1: apply look colors to GP materials before drawing
    apply_color_overrides(gp_obj.data, look.get("colors", {}), HUMANOID_SLOT_MAP)

    for view, base_frame in _VIEW_FRAMES.items():
        frame_num = base_frame + _LOOK_FRAME_OFFSET.get(look_name, 0)

        # Fix 4: create layer then immediately reorder below face layers
        layer = new_gp_layer(gp_obj.data, f"costume.{look_name}.{view}")
        face_base = gp_obj.data.layers.get("face.base")
        if face_base:
            face_idx = gp_obj.data.layers.find("face.base")
            while gp_obj.data.layers.find(layer.name) > face_idx:
                gp_obj.data.layers.move(layer, 'UP')

        gp_frame = new_gp_frame(layer, frame_num)
        _draw_look(gp_frame, lm, anatomy, look, gp_obj.data)
```

---

### Fix 2 — Flat Lighting (`assemble_characters.py` + `render_batch.py`)

**Root cause:** Blender GP has a `use_lights` property at both the **object level** and per-layer. The community standard for flat vector/anime rendering is to disable it at the object level. Our code already sets `layer.use_lights = False` per layer inside `new_gp_layer()`, but never sets the object-level flag — which may override the layer setting in GP v3.

**Primary fix — object-level lighting disable (`assemble_characters.py`):**

After retrieving the GP object, set `use_lights = False` directly on it:

```python
gp_obj = bpy.data.objects.get(gp_name)
if gp_obj:
    gp_obj.use_lights = False   # GP v3 object-level: flat, unlit fills
```

This is the Blender-standard approach used by the 2D animation community for flat vector rendering. It guarantees no scene light (point, sun, or world ambient) affects GP fills, regardless of world settings.

**Secondary fix — world background (`render_batch.py`, `setup_render()`):**

Replace the node-based world (strength=1.0) with a flat `world.color` to keep the grey canvas background while eliminating any residual ambient contribution:

```python
world = bpy.data.worlds.new("RenderWorld")
world.use_nodes = False
world.color = (0.200, 0.200, 0.200)  # background grey, no ambient emission
scene.world = world
```

**Implementation note — secondary fix may be a visual no-op:** With `gp_obj.use_lights = False` set, the world strength no longer matters for GP fills. The `use_nodes = False` world change is still kept as a defensive guarantee and to simplify the setup. Do not revert it if there is no visual difference.

**What's already correct:** `new_gp_layer()` in `gp_utils.py` already sets `layer.use_lights = False` on every new layer — this is the right per-layer setting and does not need to change.

---

### Fix 3 — Material Definitions → JSON Config + Shadow Stroke Suppression

**Root cause (shadow):** Shadow materials (`GP.Suit.Shadow`, `GP.Skin.Shadow`, `GP.Hair.Shadow`) default to `show_stroke = True`, rendering a black outline around each shadow shape.

**Root cause (config):** The `MATERIALS` list in `gen_humanoid_template.py` hardcodes fill colors, stroke colors, and stroke visibility flags directly in Python. This violates the "config-driven everything" guiding principle — changing a shadow tone or adding a material slot requires a Python edit.

**Fix — new config file `pipeline/humanoid_materials.json`:**

Extract all material definitions to JSON. Colors use the same sRGB hex notation as `characters_registry.json` (converted to linear via the existing `hex_to_rgba` utility at build time):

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

**Implementation step — verify hex values before committing the JSON:**

The hex values above are approximations derived from the existing linear RGBA tuples in `gen_humanoid_template.py`. They must be verified before the JSON is committed. Run this outside Blender to print the correct sRGB hex for each material:

```python
def linear_to_srgb(v):
    if v <= 0.0031308:
        return v * 12.92
    return 1.055 * (v ** (1.0 / 2.4)) - 0.055

def to_hex(rgba):
    return "#{:02X}{:02X}{:02X}".format(
        round(linear_to_srgb(rgba[0]) * 255),
        round(linear_to_srgb(rgba[1]) * 255),
        round(linear_to_srgb(rgba[2]) * 255),
    )

# Paste the MATERIALS tuples from gen_humanoid_template.py and print:
materials = [
    ("GP.Skin",        (0.769, 0.604, 0.424, 1.0)),
    ("GP.Skin.Shadow", (0.490, 0.353, 0.216, 1.0)),
    # ... etc
]
for name, rgba in materials:
    print(name, to_hex(rgba))
```

Replace the approximate hex values in the JSON with the printed output before merging.

**Fix — `gp_utils.py`, `make_gp_material()`:**

Add `show_stroke` parameter (defaulting `True`) so the loader can pass it through:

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

**Fix — `gen_humanoid_template.py`:**

Remove the `MATERIALS` list. Load from JSON instead:

```python
import json, os

def _load_materials():
    path = os.path.join(os.path.dirname(__file__), "humanoid_materials.json")
    with open(path) as f:
        return json.load(f)

def build_humanoid_template(output_path, head_count=5.0, anatomy=None):
    ...
    for entry in _load_materials():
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

**Result:** Adding a new material slot, tweaking a shadow tone, or toggling stroke visibility on any material is now a JSON edit — no Python change required.

---

### Fix 4 — Layer Draw Order (`assemble_characters.py`)

**Root cause:** Costume layers are appended after template layers, so they render on top of face layers (`face.base`, `face.brows`, `face.eyes`, `face.mouth`). Blazer collar geometry covers the lower face.

**Fix:** After creating each costume layer, move it below `face.base` in the stack. See the composed loop in Fix 1 above for the exact placement — Fix 4 must not be implemented in isolation.

`move(layer, 'UP')` moves the layer one position toward the bottom of the draw order. The while loop repeats until the costume layer index is less than `face.base`'s index, placing it immediately below. All four face layers remain on top.

**Implementation note — verify API before use:** Research confirms `GreasePencilv3Layers.move()` takes `(layer, type)` where `type` is an enum — but the valid enum strings (e.g. `'UP'`, `'DOWN'`, `'TOP'`, `'BOTTOM'`) are not confirmed from search results and differ from GP v2. Neither `layers.find()` nor `layers.move()` exists elsewhere in this codebase. Before implementing the reorder loop:

1. Run `probe_gp_api.py` inside Blender to print `dir(gp_data.layers)` and confirm both methods exist and their signatures.
2. Verify the `type` enum values by trying `gp_data.layers.move(layer, 'UP')` — if it raises, check `bpy.types.GreasePencilv3Layers.move.keywords` for valid values.
3. If `layers.find()` is absent, use `next((i for i, l in enumerate(gp_data.layers) if l.name == name), -1)` as a fallback.
4. If `layers.find()` returns -1 (layer not found), skip the reorder silently — do not raise.

---

### Fix 5 — Hair Overlay Stroke Weight (`stroke_variants.py`, `attach_hair()`)

**Root cause:** Hair strand overlay strokes use `line_width=8` and highlight strokes use `line_width=10`, against body outline strokes at `line_width=25–30`. At render resolution (512px, ortho_scale≈8) these render near-invisible.

**Fix:** Raise to the light end of the detail tier, consistent with face detail strokes (nose=15):

```python
# strand lines: 8 → 15
add_polyline_stroke(overlay_frame, [...], line_width=15, cyclic=False)

# highlight accent: 10 → 15
add_polyline_stroke(overlay_frame, [...], line_width=15, cyclic=False)
```

This is a general improvement for any character using `strand_count > 0` or `highlight_color`. Does not affect Sasha (she uses neither).

**Note:** The sub-pixel thin strokes visible above Sasha's head in the office_front render are not from this layer. Their source (likely an appended accessory object or `signature_fx` geometry) should be identified and fixed during implementation.

---

## Files Changed

| File | Change |
|---|---|
| `pipeline/humanoid_materials.json` | **New file** — material definitions extracted from Python; single source of truth for all GP material slots |
| `pipeline/assemble_characters.py` | Extend `HUMANOID_SLOT_MAP`; set `gp_obj.use_lights = False`; call `apply_color_overrides` before each look draw; insert costume layers below face layers |
| `pipeline/render_batch.py` | Replace node-based world with `use_nodes=False` + `world.color` |
| `pipeline/gp_utils.py` | Add `show_stroke` param to `make_gp_material` |
| `pipeline/gen_humanoid_template.py` | Remove hardcoded `MATERIALS` list; load from `humanoid_materials.json` via `_load_materials()` |
| `pipeline/stroke_variants.py` | Raise hair overlay stroke widths from 8/10 → 15 |

---

## Testing

- Run `pytest tests/ -v` after each file change (pure Python logic is testable without Blender).
- Full rebuild for Sasha: template → assemble → render.
- Re-score renders against the four scorecard criteria.
- All categories must reach thresholds: silhouette/turnaround/emotion ≥7.0, technical ≥8.0.

---

## Out of Scope

- Per-look GP material system (two looks requiring different colors on the same slot).
- Identification of thin-stroke source above head in office_front (flagged for implementation investigation).
- Post-fix color tuning is out of scope for this spec but is expected work: once the color override chain is live, registry values will render for the first time and may need adjustment. That is a registry-only edit (no Python) and belongs to the visual quality iteration cycle, not this fix.
