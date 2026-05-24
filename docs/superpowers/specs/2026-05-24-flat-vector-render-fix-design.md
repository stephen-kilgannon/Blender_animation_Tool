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

---

### Fix 2 — World Lighting (`render_batch.py`, `setup_render()`)

**Root cause:** `setup_render()` creates a node-based world with background strength=1.0. In EEVEE this is active ambient light.

**Fix:** Replace node-based world with a flat `world.color` assignment, contributing zero ambient:

```python
def setup_render(scene) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = False
    world.color = (0.200, 0.200, 0.200)  # background grey, no ambient emission
    scene.world = world
```

`use_nodes = False` with `world.color` preserves the grey canvas background while contributing zero ambient light to scene objects.

---

### Fix 3 — Shadow Fill Stroke Suppression (`gp_utils.py`, `make_gp_material()`)

**Root cause:** Shadow materials (`GP.Suit.Shadow`, `GP.Skin.Shadow`, `GP.Hair.Shadow`) default to `show_stroke = True`, rendering a black outline around each shadow shape.

**Fix:** Add `show_stroke` parameter to `make_gp_material`, defaulting `True`:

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

In `gen_humanoid_template.py`, shadow materials are created with `show_stroke=False`:

```python
MATERIALS = [
    ("GP.Outline",      None,                       (0.0, 0.0, 0.0, 1.0), True),
    ("GP.Skin",         (0.769, 0.604, 0.424, 1.0), (0.0, 0.0, 0.0, 1.0), True),
    ("GP.Skin.Shadow",  (0.490, 0.353, 0.216, 1.0), (0.0, 0.0, 0.0, 1.0), False),
    ("GP.Shirt",        (0.635, 0.812, 0.996, 1.0), (0.0, 0.0, 0.0, 1.0), True),
    ("GP.Suit",         (0.102, 0.204, 0.400, 1.0), (0.0, 0.0, 0.0, 1.0), True),
    ("GP.Suit.Shadow",  (0.055, 0.110, 0.216, 1.0), (0.0, 0.0, 0.0, 1.0), False),
    ("GP.Hair",         (0.239, 0.137, 0.078, 1.0), (0.0, 0.0, 0.0, 1.0), True),
    ("GP.Hair.Shadow",  (0.102, 0.055, 0.024, 1.0), (0.0, 0.0, 0.0, 1.0), False),
    ("GP.Hair.Hi",      (0.260, 0.149, 0.071, 1.0), (0.0, 0.0, 0.0, 1.0), True),
    ("GP.Accent",       (0.0,   1.0,   1.0,   1.0), (0.0, 0.0, 0.0, 1.0), True),
    ("GP.Glow",         (0.0,   1.0,   1.0,   1.0), None,                  False),
]
```

The `build_humanoid_template` loop unpacks the fourth element and passes it to `make_gp_material(show_stroke=...)`:

```python
for idx, (name, fill, stroke_col, show_stroke) in enumerate(MATERIALS):
    sc = stroke_col if stroke_col else (0.0, 0.0, 0.0, 1.0)
    mat = make_gp_material(name, fill_color=fill, stroke_color=sc, show_stroke=show_stroke)
```

---

### Fix 4 — Layer Draw Order (`assemble_characters.py`)

**Root cause:** Costume layers are appended after template layers, so they render on top of face layers (`face.base`, `face.brows`, `face.eyes`, `face.mouth`). Blazer collar geometry covers the lower face.

**Fix:** After creating each costume layer, move it below `face.base` in the layer stack:

```python
layer = new_gp_layer(gp_obj.data, f"costume.{look_name}.{view}")
face_base = gp_obj.data.layers.get("face.base")
if face_base:
    face_idx = gp_obj.data.layers.find("face.base")
    while gp_obj.data.layers.find(layer.name) > face_idx:
        gp_obj.data.layers.move(layer, 'UP')
```

`move(layer, 'UP')` moves the layer one position up in the stack (closer to the bottom), reducing its draw index. The loop continues until the costume layer sits immediately below `face.base`. All four face layers remain on top.

**Implementation note:** `layers.find()` and `layers.move()` are standard Blender collection API calls. Verify the exact signature against the Blender 5.0 GP v3 Python API before implementing — if `move` takes `(layer, direction)` or `(from_index, to_index)` differs from the GP v2 pattern, adjust accordingly. Use `probe_gp_api.py` as the verification script.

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
| `pipeline/assemble_characters.py` | Extend `HUMANOID_SLOT_MAP`; call `apply_color_overrides` before each look draw; insert costume layers below face layers |
| `pipeline/render_batch.py` | Replace node-based world with `use_nodes=False` + `world.color` |
| `pipeline/gp_utils.py` | Add `show_stroke` param to `make_gp_material` |
| `pipeline/gen_humanoid_template.py` | Add `show_stroke` column to `MATERIALS` tuple; unpack in `build_humanoid_template` loop |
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
- Any changes to `characters_registry.json` — all color values already correct in registry.
