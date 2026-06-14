# GP Quality Overhaul — Design Spec
**Date:** 2026-06-14  
**Status:** Approved for implementation

---

## Goal

Fully procedurally generate GP v3 characters that match the reference JPEG quality: clean cel-shaded 2D illustration with confident variable-weight outlines, hard shadow, full face detail, garment detail — driven by `characters.json` alone with zero manual intervention in Blender.

---

## Evidence Sources — Updated 2026-06-14 (Session 2)

**Revised findings from Hero + Walter (new examples, MCP-inspected this session):**

- **Material separation is NOT universal.** `anim-hero-p13.blend` GP Bane uses `show_stroke=True, show_fill=True` on ALL materials (combined). Stroke_color = fill_color for body parts; black outline comes from a separate `Black.001` material with fill_color alpha=0. Hero's `Shadow Skin` achieves fill-only by setting stroke_color_alpha=0 while show_stroke=True. Our `materials.json` uses a mix of approaches — this is valid. The critical fix is setting both flags explicitly, not which approach you choose.
- **Color fill strokes are UNIFORM radius (NOT tapered).** Hero color layer: radius=0.005 uniform across 454 pts, CYCLIC closed shapes. Taper=0.0 for fill strokes.
- **Shadow strokes are non-cyclic, 1000-1500 pts, slightly tapered.** Not cyclic fill shapes.
- **Line strokes are non-cyclic, 10-127 pts, tapered.** Some taper to 0 at both tips.
- **FX_RIM appears TWICE on Hero** (two rim lights at different angles/colors). FX_GLOW on same object.
- **Walter (anim-walter-test_v12.blend)**: 2 layers only (Fill / Lines). Fill = 3 strokes, 1515 pts each, NON-CYCLIC, r_end=0 (painted brush strokes covering body region). Lines = 832 short strokes (~3 pts). Shows minimum viable 2-layer approach works at production quality.
- **Brain Graft (still-sketch-2-demo-by-brain-graft.blend)**: 1 layer, 1937 strokes, GREASE_PENCIL_BUILD modifier for sketch build-on animation.

| Source | Key finding |
|---|---|
| `characters/sasha/front.jpeg` + all 7 front.jpeg refs | Target style: clean confident lines, hard cel shading, flat color blocks, full face + garment detail |
| `characters/sasha/expressions.jpeg` | Face feature breakdown: almond eyes, iris+pupil layers, Cupid's bow lips, cheek shadow, per-emotion brow/mouth variation |
| `characters/enforcer/reference_mockup.jpeg` | Villain palette + silhouettes; Enforcer is geometric/rigid |
| **`anim-grease_pencil_basics_tutorial.blend`** (fully inspected) | Two characters: `CharacterAnimated` (lines only) and `CharacterColorized` (+ fills). **KEY**: outline strokes taper to `radius=0` at tips (rad range 0–0.016 per stroke). Colors layer has fill strokes at r=0.0005 uniform with fill_alpha=0 (material provides fill). FX_RIM on the colorized character. Shadow + Lights as semi-transparent overlay materials on REGULAR blend. |
| `manuals/examples/anim-hero-p13.blend` | 3-layer architecture, 129–1581 pts/stroke, `obj.shader_effects` API, FX_GLOW + FX_RIM on character objects (inspected in prior session — file no longer on disk) |
| **`cutout-rig-pepe-by-daniel-martinez-lara-pepeland.blend`** (fully inspected) | **KEY**: 15 layers — one per animatable body part. All REGULAR blend mode (NOT MULTIPLY). `stroke.fill_alpha=0` everywhere. Radius tapers to 0 at stroke tips (rad 0–0.00339 per stroke). 309–2217 pts/shape. `GREASE_PENCIL_THICKNESS` modifier. Shadow done as semi-transparent dark fill material (alpha=0.054) on REGULAR layer, NOT a separate MULTIPLY layer. |
| **`still-replicant-by-daniel-martinez-lara.blend`** (fully inspected) | Confirmed NOT our approach — uses `GREASE_PENCIL_BUILD` modifier + Color Attribute (vertex colors) for painterly fills. `stroke.fill_alpha=1` (per-stroke color). Very thick brush strokes (rad up to 0.1385). Per-point opacity variation (0–1). Hi layer = semi-transparent highlight strokes on REGULAR. **Take: opacity taper is an additional line quality lever; otherwise wrong pipeline.** |
| **`pineapple_extracted/Pineapple/sc_00.blend`** (fully inspected via MCP) | **CRITICAL**: fill and stroke materials ALWAYS separated (never combined). FX_RIM on every environment object. 400–1200 pts on cloud/tree fills. sky uses `fill_style=GRADIENT`. Holdout material `(0,0,0,1)` for masking. GREASE_PENCIL_TINT for colour grading. |
| **`pineapple_extracted/Pineapple/sc_01.blend`** robot character | **Character structure confirmed**: `body_fill` layer (fill mat, show_fill=True, show_stroke=False) → `lens` layer → `Clean` layer (outline mat, show_stroke=True, show_fill=False). `stroke.fill_color=(0,0,0,0)` on ALL strokes. FX_GLOW on character. 190–810 pts/stroke. |
| **`pineapple_extracted/Pineapple/sc_02.blend`** robot (close-up) + pineapple | **Rim highlight technique**: separate `rim_robot` layer with bright fill material, open strokes along lit edge — this is the cel-shade highlight zone. GREASE_PENCIL_COLOR modifier for colour grading. Multiple outline materials matching their fill colour (not always pure black). |
| **`pineapple_extracted/Pineapple/sc_03.blend`** | Exterior/field scene: FX_BLUR on background spaceship for depth. Light layer `(1,1,1,1)` + FX_GLOW for point-source light cone. All patterns consistent across scenes. |
| Blender 5.1 GP v3 API | `mat.grease_pencil.show_stroke/fill`, `obj.shader_effects.new()`, layer `blend_mode` enum, `GREASE_PENCIL_THICKNESS` modifier type |

---

## Root Cause of Current Quality Problems

Four stacked issues, each independently visible in the current renders:

1. **Material flags broken** — `mat.grease_pencil.show_stroke` and `show_fill` default to `False` in GP v3. `make_gp_material()` never sets them. Nothing renders through the normal path. `propagate_fill_colors()` patches fills only via the per-stroke override, but outlines are still broken.

2. **Wrong stroke fill approach** — `propagate_fill_colors()` sets `stroke.fill_id = 1` and `stroke.fill_color = mat_color`. The production approach (Pepe) leaves `stroke.fill_color = (0,0,0,0)` and lets the material fill_color render directly once `show_fill=True`. The workaround must be removed.

3. **Shape geometry too coarse** — `_oval(n=16)` produces visible polygons. Body parts use 5–20 point polylines. Production references use 300–2200 pts for smooth, organic silhouettes.

4. **Missing detail** — face layers have 2–4 point tick marks instead of full eye/nose/mouth geometry. Costume detail layer is empty. Hair has no internal strokes.

---

## Files Changed

| File | What changes |
|---|---|
| `pipeline/gp_utils.py` | Fix `make_gp_material`, add `bezier_oval`, `catmull_rom`, `add_curve_stroke`, remove `propagate_fill_colors` |
| `pipeline/gen_humanoid_template.py` | New LAYERS (5 canonical), all body geometry at target point counts, new `draw_face`, `draw_hair`, `draw_body_shadow` |
| `pipeline/stroke_spec.py` | Add `layer: str = "color"` to `StrokeSpec`; update `GpAdapter.apply()` to accept `layers: dict[str, frame]` |
| `pipeline/costume_pieces.py` | All 22 draw functions: high point counts + `layer` tag on every `StrokeSpec` |
| `pipeline/assemble_characters.py` | Create 5 canonical layers; call `_add_gp_effects` and `_add_thickness_modifier` after assembly; remove `propagate_fill_colors` call |

**Unchanged:** `registry/characters.json`, `pipeline/render_batch.py`, `pipeline/draw_registry.py`, `pipeline/bot_pieces.py`, all tests.

---

## Section 1 — Material Architecture

### Fix in `gp_utils.make_gp_material()`

Add two lines. This is the single highest-impact change:

```python
def make_gp_material(name, fill_color=None, stroke_color=(0,0,0,1),
                     show_stroke=True, show_fill=True):
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_stroke = show_stroke   # ADD
    gp.show_fill   = show_fill     # ADD
    if fill_color is not None:
        gp.fill_color = fill_color
    gp.color = stroke_color
    return mat
```

### Remove `propagate_fill_colors()`

Delete the function from `gp_utils.py`. Remove all calls. Remove all `stroke.fill_id` and `stroke.fill_color` assignments from `add_polyline_stroke()` and `add_rect_stroke()`. Per-stroke fill is transparent by default; material fill renders directly.

### Material Table

**Revised rule (all examples, including Hero/Walter):** The critical requirement is that `show_stroke` and `show_fill` are ALWAYS SET EXPLICITLY — never left at default. Both combined (`show_stroke=True, show_fill=True` with matching colors) and separated approaches produce professional results. Our `materials.json` already has both; just pass the flags through to `make_gp_material()`. `stroke.fill_color` on strokes is never needed when material flags are set correctly — remove `propagate_fill_colors()` entirely.

All colors converted from hex via `hex_to_rgba()`. Shadow colors computed as `darken(base, 0.55)` — pure function multiplying RGB channels. Highlight colors computed as `lighten(base, 1.35)` — clamped at 1.0.

| Material | show_stroke | show_fill | stroke_color | fill_color |
|---|---|---|---|---|
| `GP.Skin` | False | True | `(0,0,0,0)` | skin hex |
| `GP.Skin.Shadow` | False | True | `(0,0,0,0)` | skin × 0.55 |
| `GP.Skin.Light` | False | True | `(0,0,0,0)` | skin × 1.35 (clamped) |
| `GP.Hair` | False | True | `(0,0,0,0)` | hair hex |
| `GP.Hair.Hi` | False | True | `(0,0,0,0)` | hair × 1.35 (clamped) |
| `GP.Suit` | False | True | `(0,0,0,0)` | suit hex |
| `GP.Suit.Shadow` | False | True | `(0,0,0,0)` | suit × 0.55 |
| `GP.Suit.Light` | False | True | `(0,0,0,0)` | suit × 1.35 (clamped) |
| `GP.Shirt` | False | True | `(0,0,0,0)` | shirt hex |
| `GP.Accent` | False | True | `(0,0,0,0)` | accent hex |
| `GP.Eye.White` | False | True | `(0,0,0,0)` | `#E0DDD8` |
| `GP.Eye.Iris` | False | True | `(0,0,0,0)` | eye_color hex |
| `GP.Eye.Pupil` | False | True | `(0,0,0,0)` | `#0A0A0A` |
| `GP.Outline` | True | False | `#000000` | `(0,0,0,0)` |
| `GP.Detail` | True | False | `#111111` | `(0,0,0,0)` |

Eye iris color added to `characters.json` face block as `"eye_color"`. Default fallback: crew → `#7A9080`, corp → `#4A4A4A`.

Shadow fills (`GP.*.Shadow`) sit on the `shadow` layer (REGULAR blend). **All 7 inspected examples use REGULAR for every layer — MULTIPLY is not used in any production file.** Shadow is achieved via a semi-transparent dark fill material, e.g. `fill_color=(0,0,0,0.3)`. Drawn on top of the base fill, this darkens the covered region without requiring a special blend mode.

Highlight/rim fills (`GP.*.Light`) sit on the `fx` layer (REGULAR blend, or ADD for glowing accents). Bright fill strokes placed along the lit edge of each body part, matching the `rim_robot` layer from Pineapple sc_02 and the `Hi` layer from the tutorial and replicant. Open (non-cyclic) strokes using a lighter material.

---

## Section 2 — Layer Architecture

### 5 Canonical Layers (bottom→top)

Confirmed from all 7 production files. **All production files use REGULAR blend mode for every layer** — no MULTIPLY anywhere. The order is fills first, then shadow overlays, then outlines, then face details, then highlight fx.

```python
LAYERS = [
    ("color",  "REGULAR",  1.0),   # base fill shapes: skin, hair, suit, shirt (show_fill mats)
    ("shadow", "REGULAR",  1.0),   # shadow fills — semi-transparent dark material on REGULAR
    ("line",   "REGULAR",  1.0),   # outline + internal detail strokes (show_stroke mats only)
    ("face",   "REGULAR",  1.0),   # eye/brow/nose/mouth drawn above body color
    ("fx",     "REGULAR",  1.0),   # rim highlight fill strokes — lighter material on REGULAR
]
```

In `gen_humanoid_template.py`, replace the existing LAYERS list with this. All layers REGULAR. `new_gp_layer()` gains an optional `blend_mode` parameter for future use.

**The `fx` layer holds highlight fill strokes** (bright `GP.*.Light` materials) along the lit edge of body parts — open (non-cyclic) strokes matching Pineapple sc_02's `rim_robot` layer and the tutorial/replicant `Hi` layer.

### View and Emotion Frame Numbering

Unchanged from current:
- Front: frame 1 | Side: frame 10 | Quarter: frame 20
- Field offset: +30
- Emotions (face layer only): frames 61–66, mapped by `EMOTION_FRAME_MAP`

All 5 layers contain frames for all views. The body layers (color, shadow, line) contain front+side+quarter frames but are static — only `face` changes per emotion.

### `StrokeSpec` Layer Routing

```python
@dataclass(frozen=True)
class StrokeSpec:
    points:     list
    material:   str
    line_width: int             = 25
    cyclic:     bool            = True
    layer:      str             = "color"   # ADD THIS FIELD
```

`GpAdapter.apply()` signature changes:

```python
def apply(self, layers: dict[str, object], specs: list[StrokeSpec], gp_data) -> None:
    for spec in specs:
        frame = layers[spec.layer]
        mat_idx = self._get_mat_idx(gp_data, spec.material)
        add_curve_stroke(frame, spec.points, mat_idx=mat_idx,
                         base_radius=spec.line_width / 1000.0,
                         taper=spec.taper, cyclic=spec.cyclic)
```

`draw_look()` in `draw_registry.py` creates a `layers` dict mapping layer name → current frame for that layer, passes it to `GpAdapter`.

---

## Section 3 — Shape Quality

### New helpers in `gp_utils.py`

```python
def bezier_oval(cx, cz, rx, rz, n=200, y=0.0) -> list:
    """High-resolution oval. Default n=200 for silhouette-quality smoothness."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), y, cz + rz * math.sin(a)))
    return pts

def catmull_rom(ctrl_pts, subdivisions=12, closed=False) -> list:
    """Catmull-Rom spline through control points. subdivisions per segment."""
    # Standard Catmull-Rom with phantom end-point extension for open curves
    ...

def add_curve_stroke(frame, points, mat_idx, base_radius=0.002,
                     taper=0.0, cyclic=True) -> None:
    """Like add_polyline_stroke but per-point radius with optional taper.
    taper=0: uniform radius. taper=1: tapers to 0 at both ends.
    Stroke fill_color intentionally NOT set — material fill_color renders directly.

    CONFIRMED from all 7 production examples: outline strokes taper to radius=0
    at their tips. Tutorial Lines: rad 0–0.016. Pepe body: rad 0–0.003. This is
    the single biggest source of organic line quality. All outline strokes should
    use taper=1.0. Fill strokes use taper=0.0 (uniform, tiny radius for closed shapes).
    """
    drawing = frame.drawing
    drawing.add_strokes([len(points)])
    stroke = drawing.strokes[-1]
    stroke.material_index = mat_idx
    stroke.cyclic = cyclic
    # No fill_id or fill_color — material handles fill
    n = len(points)
    for i, co in enumerate(points):
        pt = stroke.points[i]
        pt.position = co
        pt.opacity = 1.0
        if taper > 0:
            t = i / max(n - 1, 1)
            envelope = 4 * t * (1 - t)  # bell curve: 0→1→0
            pt.radius = base_radius * (1 - taper + taper * envelope)
        else:
            pt.radius = base_radius
```

### Stroke Conventions by Layer

**`line` layer (outlines):** Always `taper=1.0`, `cyclic=False`. `base_radius` = 0.003–0.006. This produces strokes that taper to zero at tips — the defining characteristic of organic hand-drawn line art, confirmed in all 7 production files.

**`color` layer (fills):** Always `taper=0.0`, `cyclic=True`. `base_radius` = 0.005–0.01 (thin enough not to be seen under fill, but non-zero for renderer). Fill comes entirely from material.

**`shadow` layer:** Same as fill strokes — `cyclic=True`, `taper=0.0` — but uses semi-transparent dark material (alpha=0.25–0.4). Open shadow edge shapes use `cyclic=False`.

**`fx` layer (highlights):** `cyclic=False`, `taper=0.7`. Open strokes along lit edge of shapes.

**Pepe two-stroke system** (Phase 3 reference): Each layer in Pepe has TWO strokes with identical point paths — one fill stroke (skin material) + one outline stroke (darker material). This gives exact stroke/fill registration. For Phase 2 static renders our separate layers achieve the same result without duplicating geometry.

### Point Count Targets

Calibrated against: Pepe (head=309, body=2217, arm=1189), Pineapple robot (body_fill=810, outline=190–316), tutorial (Colors=150–114), Pineapple clouds=400–800. Our characters are smaller in screen-space so targets are lower but orders of magnitude above current.

| Shape | Current | Target |
|---|---|---|
| Head oval | 16 | 200 |
| Ear | 8 | 64 |
| Torso body (catmull-rom, ~8 ctrl pts) | 8–12 | 300 |
| Arm/forearm | 4–8 | 150 |
| Hand | 4 | 48 |
| Leg/shin | 4–8 | 150 |
| Shoe | 4–8 | 64 |
| Hair silhouette | 18 | 150 |
| Hair highlight sub-shape | — | 48 |
| Shadow per body region | 4–9 | 100 |
| Costume fill (jacket body, per half) | 7 | 100 |
| Costume fill (shirt, trousers) | 7 | 80 |
| Detail line stroke | 2–4 | 24–40 |
| Main silhouette outline | 4–8 | 100 |

All `_oval(n=16)` calls → `bezier_oval(n=200)`. All hand-coded 7-point polylines → `catmull_rom()` with 8+ control points × 12 subdivisions.

---

## Section 4 — Face System

New `draw_face(layers, lm, face_cfg, skin_cfg, hair_cfg)` in `gen_humanoid_template.py`. Called for each view × each emotion frame. All positions derived from `compute_landmarks()` + existing `face.eye_rx`, `jaw_taper`, `face.scale` JSON params — no new JSON fields needed except `face.eye_color`.

### Front View Feature Set

Derived from `characters/sasha/expressions.jpeg` (9-panel expression sheet):

| Feature | Layer | Material | Shape method | ~pts | Notes |
|---|---|---|---|---|---|
| Ear (×2) | color | GP.Skin | `bezier_oval` half | 64 | Placed at head edge ±ear_x |
| Eye white (×2) | face | GP.Eye.White | `catmull_rom` almond | 80 | Scaled by `face.eye_rx` |
| Iris (×2) | face | GP.Eye.Iris | `bezier_oval` | 48 | 55% of eye_rx |
| Pupil (×2) | face | GP.Eye.Pupil | `bezier_oval` | 24 | 30% of eye_rx |
| Upper eyelid line (×2) | face | GP.Outline | `catmull_rom`, taper=0.8 | 28 | Arc above white, base_radius=0.002 |
| Lower lash hint (×2) | face | GP.Detail | `catmull_rom`, taper=0.9 | 14 | Very thin, base_radius=0.001 |
| Eyebrow (×2) | face | GP.Outline | `catmull_rom`, taper=0.7 | 24 | base_radius=0.004; angle driven by `face.brow_weight` + emotion offset |
| Nose bridge shadow | face | GP.Skin.Shadow | fill shape | 20 | Narrow fill on nose bridge right side |
| Nostril hints (×2) | face | GP.Detail | short arc, taper=0.9 | 12 | base_radius=0.0015 |
| Upper lip | face | GP.Outline | `catmull_rom` Cupid's bow | 28 | 4 ctrl pts; shape varies by emotion `mouth` key |
| Lower lip | face | GP.Outline | `catmull_rom` | 22 | Fuller curve; shape varies |
| Cheek/jaw shadow | shadow | GP.Skin.Shadow | fill, right-side slice of face oval | 40 | Covers right ~30% of face |
| Chin shadow | shadow | GP.Skin.Shadow | small fill under jaw | 20 | |

### Emotion Variations (`face` layer, frames 61–66)

Existing `_EMOTION_SPECS` drives eyebrow: `inner_dz` shifts inner brow corner Z, `outer_dz` shifts outer corner Z. These become catmull_rom control point offsets.

Mouth shapes (`mouth` key from `_EMOTION_SPECS`):

| Key | Upper lip ctrl pts (x,z offsets from mouth_center) | Lower lip |
|---|---|---|
| `parted` | bow shape, slight open | relaxed curve, 3mm gap |
| `grimace` | flat/compressed | tight |
| `open_o` | rounded open | rounded |
| `smile` | upturned corners | fuller |
| `closed` | neutral bow | touching upper |
| `frown` | downturned corners | pulled in |

Each mouth shape is a fixed table of 4 catmull_rom control point offsets, interpolated to ~24 pts.

### Side and Quarter View Face

Side view: ear (full), single eye set (×1), profile nose (2 strokes), lips in profile (~half stroke count). Eye/nose positions shifted to side of head center.

Quarter view: same as front but eye/nose/jaw positions offset by `face.scale * 0.3` in X.

### Face Preset Table

`face.preset` maps to proportional adjustments applied to all computed positions:

| Preset | head_rx/rz ratio | eye_x_offset | jaw_taper | brow_arch |
|---|---|---|---|---|
| `oval_sharp` | 0.80/1.00 | ±0.22 | 0.68 | 1.1 |
| `square_jaw` | 0.90/1.00 | ±0.24 | 0.85 | 0.9 |
| `round_soft` | 0.88/0.95 | ±0.20 | 0.75 | 0.8 |
| `angular_lean` | 0.75/1.00 | ±0.21 | 0.62 | 1.2 |
| `narrow_aged` | 0.72/1.00 | ±0.19 | 0.70 | 0.7 |
| `blank_visor` | 0.88/1.00 | — | 1.00 | — |

`blank_visor` skips all face features except the outer head oval.

---

## Section 5 — Costume Detail

`StrokeSpec` carries `layer` tag. `draw_look()` creates a `layers` dict before calling each piece draw function. Each piece emits specs tagged for the correct layer.

### `draw_blazer()` output (representative example)

| Stroke | layer | material | pts | Notes |
|---|---|---|---|---|
| Jacket body left | color | GP.Suit | 100 | catmull_rom ~8 ctrl pts |
| Jacket body right | color | GP.Suit | 100 | mirrored |
| Right-side shadow | shadow | GP.Suit.Shadow | 80 | covers right ~35% of jacket |
| Lapel shadow on shirt | shadow | GP.Suit.Shadow | 32 | V-shape over shirt fill |
| Left lapel V-line | line | GP.Detail | 24 | taper=0.7, base_radius=0.002 |
| Right lapel V-line | line | GP.Detail | 24 | |
| Button 1 | line | GP.Detail | 16 | small cyclic oval |
| Button 2 | line | GP.Detail | 16 | |
| Left pocket flap | line | GP.Detail | 16 | horizontal + slight arc |
| Right pocket flap | line | GP.Detail | 16 | |
| Left cuff edge | line | GP.Detail | 14 | |
| Right cuff edge | line | GP.Detail | 14 | |

All 22 other costume pieces follow the same pattern: color fills → shadow → line details.

### Key detail strokes per garment type

- `shirt_v`: collar points (×2, 10 pts), visible buttons (×3, 16 pts)
- `trousers_slim`: centre crease per leg (2×20 pts), waistband edge (24 pts)
- `shoes_heeled`: sole edge (20 pts), heel block (12 pts), toe cap (12 pts)
- `leather_jacket`: zipper (20 pts), epaulette seams (2×14 pts), lapel lines (2×24 pts)
- `hoodie`: pocket rectangle (24 pts), drawstring cords (2×16 pts), hood seam (20 pts)
- `glasses_thick`: frames left+right (2×32 pts), bridge (12 pts), temple arms (2×10 pts)

---

## Section 6 — Hair

New `draw_hair(layers, lm, hair_cfg)` in `gen_humanoid_template.py`. Replaces `attach_hair()` library approach for template-time drawing.

| Style | Characters | Front silhouette | Side shape | Internal strokes |
|---|---|---|---|---|
| `bob` | Sasha | Chin-length oval, slightly wider than head | Slight inward curve at collar | 3 direction strokes, slight taper |
| `tousled` | Trevor, Neil | Jagged catmull_rom with 6 outward spikes | Roughly upward mass | 5 wild internal strokes |
| `undercut` | Lynx | Short flat crown, faded sides | Straight flat top | 2 crown strokes |
| `visor` | Enforcer | No hair strokes | — | — |
| `none` | Auditor | Minimal fringe at temples only (2 strokes) | — | — |
| `styled` | Syndicate | Swept back, elongated rearward | Elongated silhouette | 3 smooth direction strokes |

All styles emit to:
- `color` layer: main hair fill — `GP.Hair`, ~150 pts
- `color` layer: highlight sub-shape — `GP.Hair.Hi`, ~48 pts, positioned upper-left of hair mass
- `face` layer: internal volume/direction strokes — `GP.Detail`, 3–5 strokes × ~24 pts, `taper=0.8`

---

## Section 7 — Body Shadow

`draw_body_shadow(layers, lm, anatomy)` in `gen_humanoid_template.py`. Adds to `shadow` layer only. Fixed light from upper-left (10 o'clock position).

Shadow regions (all use `GP.Skin.Shadow` or `GP.Suit.Shadow` depending on visible layer):

| Region | Material | ~pts | Coverage |
|---|---|---|---|
| Neck right | GP.Skin.Shadow | 32 | Right ~40% of neck cylinder |
| Torso right | GP.Suit.Shadow | 100 | Right ~35% of torso + inside arm gap |
| Right arm inner | GP.Skin.Shadow | 64 | Inner/right face of arm |
| Left arm inner | GP.Skin.Shadow | 64 | Inner face |
| Leg inner thighs | GP.Suit.Shadow | 80 | Between legs and right side |

Shadow shapes are computed as sub-regions of the body fill shapes — taking the right/inner portion of each bezier_oval or catmull_rom body shape and closing it with a vertical edge line.

---

## Section 8 — Shader Effects & Thickness Modifier

Added at the end of `assemble_character()` in `assemble_characters.py`.

### Thickness Modifier (from Pepe production approach)

```python
def _add_thickness_modifier(gp_obj):
    thick = gp_obj.modifiers.new("Thickness", type='GREASE_PENCIL_THICKNESS')
    # factor=1.0 means no change; tune per character if needed
    # Base stroke radii stay small (0.001–0.004); modifier scales for screen
```

Base stroke radii in all draw functions use world-space values (0.001–0.005). The Thickness modifier provides a global scale handle without touching geometry.

### Shader Effects (from hero production approach)

```python
def _add_gp_effects(gp_obj, faction: str, accent_rgba: tuple):
    # Glow on accent/fx colors only (bright accents exceed luminance threshold)
    glow = gp_obj.shader_effects.new("Glow", type='FX_GLOW')
    glow.mode = 'LUMINANCE'
    glow.threshold = 0.34
    glow.glow_color = accent_rgba[:3]
    glow.size = (40, 0)
    glow.samples = 16
    glow.opacity = 0.6

    # Subtle rim — barely perceptible warm edge
    rim = gp_obj.shader_effects.new("Rim", type='FX_RIM')
    rim.mode = 'ADD'
    rim.rim_color = (0.15, 0.12, 0.10)
    rim.offset = (5, 7)
```

Glow `threshold=0.34` means cyan (`#00FFFF` linear ≈ 0.8) and magenta (`#FF00FF` linear ≈ 0.7) trigger it; skin and suit colours (linear 0.04–0.4) do not. This ensures only faction accents glow.

---

## Section 9 — Phase 3 Forward Compatibility Note

The Pepe rig demonstrates that production cutout animation requires one GP layer per independently animatable body part (head, body, armL, armR, earL, earR, eyeL, eyeR, pupilL, pupilR, eyelidL, eyelidR, mouth, nose), each parented to an armature bone.

The current 5-layer architecture is correct for Phase 2 static turnaround renders. Phase 3 (`gen_animation_clips.py`) will require a separate architecture pass: splitting the 5-layer content into per-part layers and adding an `Armature` object. This is a separate spec.

---

## Constraints

- `registry/characters.json` — no new required fields. One optional new field: `face.eye_color` per character (fallback: `#7A9080` crew, `#4A4A4A` corp).
- All geometry generated by Python — no Blender draw mode, no manual strokes.
- All 9 characters share the same pipeline; adding a 10th character requires only a new JSON entry.
- Bot characters (Steve, Cryptolocker) use separate `bot_pieces.py` — not in scope for this overhaul.
