# Humanoid Pipeline Redesign — Design Spec

**Date:** 2026-05-06
**Status:** Approved — pending implementation plan
**Supersedes:** `gen_sasha_body.py` prototype approach

---

## Problem Statement

The current implementation diverged from the approved Phase 2 spec. `gen_sasha_body.py` is a one-off
script that bypassed the intended template architecture. Consequences:

- Renderer set to `BLENDER_EEVEE` despite spec requiring `BLENDER_WORKBENCH` — GP fills render wrong
- Fill colours set via `stroke.fill_color` (overridden by material in GP v3) — all fills appear black
- All stroke Y coordinates = 0.0 — side-view camera sees a vertical line
- 5 incorrectly-named layers instead of the spec's 8-layer structure
- 8 primitive geometric shapes with no clothing detail, invisible face features, no hair fill
- Sasha-only script — cannot serve the other 8 characters or the JSON-only principal workflow

Quality target: renders must clearly read as the correct character (correct proportions, colour
blocking, hair silhouette, visible face features). Rich illustration-level detail is a stretch goal
once the pipeline is stable.

---

## Architecture

Three layers — unchanged from the Phase 2 spec:

```
Layer 1: Template generators  (gen_humanoid_template.py, gen_hair_library.py, etc.)
         ↓
Layer 2: Character assembler  (assemble_characters.py — 9 iterations from registry JSON)
         ↓
Layer 3: Batch renderer       (render_batch.py — Workbench, 3 angles × 2 costumes × emotions)
```

### What changes

| Old | New |
|---|---|
| `gen_sasha_body.py` (one-off) | `gen_humanoid_template.py` (reusable base for all humanoids) |
| 5-layer structure | 8-layer structure (see below) |
| `BLENDER_EEVEE` | `BLENDER_WORKBENCH` |
| `stroke.fill_color` per stroke | `mat.grease_pencil.fill_color` per material |
| All Y=0.0 (flat) | Per-angle frame sets (front=1, side=2, quarter=3) |
| `gen_sasha_body.py` called in fast rebuild | `gen_humanoid_template.py` + assemble for Sasha |

### What stays

- `compute_landmarks()` coordinate system — sound, extended not replaced
- `gp_utils.py` — minor fill fix, otherwise unchanged
- `render_batch.py` — two bug fixes, otherwise unchanged
- All existing Phase 1 tests — no breakage

---

## Section 1: Layer Structure

All humanoid GP objects use this 8-layer stack, drawn bottom → top:

| Layer | Stroke type | Line weight | Purpose |
|---|---|---|---|
| `fill.suit` | Filled closed strokes | — | Suit/clothing flat colour |
| `fill.skin` | Filled closed strokes | — | Face, neck, hands flat colour |
| `fill.hair` | Filled closed strokes | — | Hair flat colour |
| `fill.accent` | Filled closed strokes | — | Accent details |
| `fill.glow` | Filled closed strokes, emission | — | Lapel pin, tech glows |
| `detail` | Open strokes | 1pt | Lapels, seams, pocket flaps, trouser crease |
| `outline` | Closed strokes | 2.5pt | Outer silhouette contour |
| `face` | Mixed | 1–40pt | Expression features, animated per emotion |

Fill strokes and outline strokes are strictly separate. Fills use dedicated materials whose
`fill_color` is set once. Outlines use `GP.Outline` material (stroke only, no fill).

---

## Section 2: Critical Bug Fixes

### 2.1 Renderer

`render_batch.py` `setup_workbench()` changes one line:

```python
scene.render.engine = "BLENDER_WORKBENCH"   # was BLENDER_EEVEE
```

Workbench with Material colour mode renders GP flat fills correctly with no lighting calculation.

### 2.2 Fill colours

Remove all `stroke.fill_color` assignments. Fill colour is set on the material:

```python
mat.grease_pencil.fill_color = rgba_tuple
mat.grease_pencil.show_fill = True
```

Called once per material during template generation and overridden per character during assembly.

### 2.3 Side-view geometry

The template draws three separate stroke sets on distinct frame numbers. Render batch scrubs to the
correct frame before each camera angle fires.

| Frame | Geometry |
|---|---|
| 1–6 | Front-view office: neutral, angry, stressed, happy, focused, defeated |
| 10 | Side-view (office costume) |
| 20 | Quarter-view (office costume) |
| 31–36 | Front-view field: neutral, angry, stressed, happy, focused, defeated |
| 40 | Side-view (field costume) |
| 50 | Quarter-view (field costume) |

Emotion frames (1–6, 31–36) are on the front-facing body geometry. The `face` layer uses the same
frame numbers so body and expression advance together. Side and quarter frames (10, 20, 40, 50)
show the neutral pose only — emotion variants are front-view only.

Side and quarter drawings are distinct authored shapes — profile head, jacket profile, trouser
profile, hair inward curve at collar — not transformations of the front. This is how 2D animation
handles multi-angle characters.

### 2.4 Face visibility

Face layer strokes use correct line weights:
- Eyes: filled almond closed strokes, 40pt
- Brows: arc strokes, 15pt
- Nose: bridge/tip shape, 10pt
- Mouth: lip shape with upper/lower, 12pt

---

## Section 3: Shape Vocabulary

The landmark system (`compute_landmarks()`) is extended — same coordinate convention, more control
points and more regions.

### Front-view shapes

| Region | Current | New |
|---|---|---|
| Head | 8-pt oval | 16-pt oval on `fill.skin` |
| Neck | 4-pt rect | Tapered 4-pt, correct width |
| Torso | Single contour | Jacket on `fill.suit` + shirt strip on `fill.skin` between lapels |
| Lapels | None | 2 triangular closed strokes on `detail` |
| Arms | 6-pt slab | 8-pt tapered sleeve on `fill.suit`, cuff break on `detail` |
| Legs | 6-pt slab | 8-pt tapered trouser on `fill.suit`, centre crease on `detail` |
| Shoes | None | Heel-pump closed stroke on `fill.suit` |
| Hands | None | Mitten closed stroke on `fill.skin` |
| Hair | Outline only | Filled closed stroke on `fill.hair` (power_bob silhouette) |
| Face | 2-pt line segs | Almond eyes, arc brows, nose, lips on `face` layer |
| Lapel pin | None | Disc on `fill.glow` at correct chest landmark |

### Side-view shapes

Profile head oval, neck, jacket profile (shoulder seam visible, slight back puff), trouser profile
with heel shape, hair profile (bob curves inward at collar per reference `side.jpeg`).

### Quarter-view shapes

3/4 head turn, near-side arm fully visible, far-side arm partially occluded at outline edge, hair
volume visible on both sides.

### Build variant scaling

`build` parameter scales landmark X values before any strokes are drawn:

| Build | Shoulder scale | Waist scale | Hip scale |
|---|---|---|---|
| `athletic` | 1.10 | 0.82 | 0.95 |
| `lean` | 0.95 | 0.78 | 0.88 |
| `stocky` | 1.20 | 0.95 | 1.10 |
| `heavy` | 1.35 | 1.10 | 1.25 |

All downstream stroke shapes inherit adjusted proportions automatically.

---

## Section 4: Assembly System

### `gen_params.py` (pure Python, no bpy)

Maps JSON vocabulary strings to concrete numeric values. Two dicts:
- `BUILD_VARIANTS` — shoulder/waist/hip scale ratios (table above)
- `HAIR_LAYER_SLOT` — hair style ID → layer name

### `stroke_variants.py`

Operates on `bpy.data.grease_pencils` stroke point arrays directly (no `bpy.ops`):

- `scale_to_head_count(gp_obj, n)` — rescales body so total height = n × head height
- `apply_build_variant(gp_obj, build)` — adjusts shoulder/waist/hip X coords from `gen_params`

### `assemble_characters.py` per-character sequence

1. Copy `library/humanoid_template.blend` → `characters/{name}/{name}.blend`
2. Open headlessly, set `mat.grease_pencil.fill_color` on each named material from registry `colors`
3. Call `scale_to_head_count` and `apply_build_variant` from registry `gen` block
4. Append hair GP object from `hair_library.blend`, parent to head landmark
5. Append accessories from `props_library.blend`
6. Write emotion frame stroke offsets via `emotion_frames.py`
7. Create/verify 3 cameras — front, side, quarter — each targeting the correct frame number
8. Save

### Principal workflow (no Python required)

To add a new character, add one JSON entry to `characters/characters_registry.json`:

```json
"maya": {
  "archetype": "humanoid",
  "faction": "crew",
  "colors": { "suit": "#1A3A5C", "undershirt": "#A2CFFE", "glow": "#00FFFF" },
  "gen": {
    "head_count": 5.8,
    "build": "lean",
    "hair": "braids",
    "accessories": ["lapel_pin_cyan"]
  }
}
```

Run `python pipeline/build_all.py`. The character is generated and rendered with no Python changes.

---

## Section 5: Retirement of gen_sasha_body.py

`gen_sasha_body.py` is deleted once `gen_humanoid_template.py` produces equivalent or better output
for Sasha. The fast-rebuild shortcut in CLAUDE.md updates to:

```powershell
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

---

## Files Affected

| File | Change |
|---|---|
| `pipeline/gen_humanoid_template.py` | Rewrite — generic reusable base |
| `pipeline/gen_sasha_body.py` | Delete once template passes visual QA |
| `pipeline/render_batch.py` | Fix renderer (`WORKBENCH`), fix per-angle frame scrubbing |
| `pipeline/gp_utils.py` | Fix fill colour — material-based, not stroke-based |
| `pipeline/stroke_variants.py` | Implement `scale_to_head_count`, `apply_build_variant` |
| `pipeline/gen_params.py` | Implement `BUILD_VARIANTS`, `HAIR_LAYER_SLOT` dicts |
| `pipeline/assemble_characters.py` | Implement full per-character assembly sequence |
| `pipeline/gen_hair_library.py` | Implement `power_bob` filled closed stroke variant |
| `CLAUDE.md` | Update fast-rebuild shortcut |

---

## Acceptance Criteria

1. `render_batch.py` uses `BLENDER_WORKBENCH`
2. Sasha front-view render shows correct colour blocking — navy suit, cerulean shirt strip, skin tone face
3. Sasha side-view render shows a recognisable profile — not a line
4. Sasha face layer shows visible eyes, brows, nose, mouth at 512×512
5. Sasha hair reads as filled dark brown bob shape — not outline strokes
6. A second character (Trevor) can be generated by adding only a JSON entry — no Python changes
7. All existing Phase 1 tests pass: `pytest tests/ -v`
