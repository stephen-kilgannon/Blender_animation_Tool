---
name: gp-material-setup
description: Use when Grease Pencil fills are black, missing, or wrong colors — covers the GP v3 show_stroke/show_fill flag gotcha, the role material table, 11-layer canonical stack, frame numbering, and FX shader thresholds.
---

# GP Material Setup

## Critical Gotcha — The Flag That Breaks Everything

`mat.grease_pencil.show_stroke` and `show_fill` **default to `False`** in GP v3.

If not set explicitly, nothing renders. This is the single highest-impact fix.

**Correct `make_gp_material()` call** (already in `pipeline/gp_utils.py`):
```python
make_gp_material(name, fill_color=None, stroke_color=(0,0,0,1),
                 show_stroke=True, show_fill=True)
```

Both flags must be passed explicitly. Never rely on defaults.

**Also never set `mat.use_nodes = False`** — this breaks color rendering. Remove from any existing code.

## stroke.fill_color Rule

`stroke.fill_color` must be `(0,0,0,0)` on ALL strokes. Material `fill_color` is authoritative. The old `propagate_fill_colors()` workaround is removed — it set per-stroke fill which overrides material and causes color drift.

## Role Material Table

Draw-engine characters (`"engine": "draw"`) get one material per **role**, built by
`DrawAdapter.build_materials` from the character's `palette` block — the one colour source.
`.shadow` and `.hi` are derived by `style.shadow_shift` / `style.highlight_shift`
(`pipeline/draw/palette.py`) unless the palette names them explicitly.

| Material | show_fill | show_stroke | stroke colour |
|---|---|---|---|
| `GP.Skin`, `GP.Hair` | True | True | `palette["line.warm"]` |
| `GP.Suit`, `GP.Shirt`, `GP.Accent` | True | True | `palette["line"]` |
| `GP.*.Shadow`, `GP.*.Hi`, `GP.Glow` | True | False | — (overlays carry no line) |
| `GP.Line`, `GP.Line.Warm` | False | True | its own hex |

A base fill outlines itself on the **same stroke** (`OUTLINE_ROLE` in
`pipeline/draw/adapter.py`), so a later fill occludes an earlier part's outline; a separate
outline layer would draw the body's outline over the garments. Line width comes from the
path's weight class, never a number in code (see `gp-line-quality`).

A role that does not resolve raises `KeyError`; there is no slot-0 fallback. Material names
are reused by name (`reuse_or_make_gp_material`) because materials are file-global and the
template already holds legacy `GP.*` datablocks — `materials.new` on a taken name returns
`GP.Skin.001`.

Legacy characters (no `engine` flag) still use the template's own material set until
Phase 5 migrates them.

## 11 Canonical Layers (bottom → top)

A stroke's layer is a function of its **role and depth**, not which body part it belongs to.
Defined in `pipeline/draw/constants.py` as `LAYER_STACK`; created by
`DrawAdapter.build_layers`. Identical for all nine characters and both archetypes — this is
the interface rigging, animation and scene assembly bind against. All REGULAR blend mode.

```python
LAYER_STACK = (
    "back_hair",        # hair behind the head
    "body_base",        # skin and chassis fills
    "body_shadow",      # semi-transparent dark overlays on the body (opacity 0.4)
    "garment_base",     # garment fills
    "garment_shadow",   # garment shadow overlays (opacity 0.4)
    "garment_detail",   # seams, creases, buttons, stitching
    "face_base",        # the face silhouette
    "face_features",    # eyes, brows, nose, mouth
    "front_hair",       # hair in front of the face
    "line",             # strokes whose role is line or line.warm
    "fx",               # rim highlights and glow
)
```

No layer is named after a body part. `torso`, `color`, `arm_l` and the rest are gone: a
garment stroke has nowhere to land except a `garment_*` layer, which is what makes the
old "everything draws into torso" bug inexpressible.

For bots, `body_*` reads as chassis. The stack does not change.

## Frame Numbering

- Front: frame 1 | Side: frame 10 | Quarter: frame 20, plus 30 per look in the order the
  character's `looks` block lists them (`pipeline/character/domain/look_frames.py`). No code
  names a look.
- Emotions: Neutral 1 → Defeated 6, per `EMOTION_FRAME_MAP`. Every character has all six
  at the same numbers — asserted by `tests/test_draw_invariants.py`.
- Every layer in the stack carries a frame at each view number.

## Shader Effects

Added after assembly in `assemble_characters.py` via `_add_gp_effects(gp_obj, faction, accent_rgba)`:

```python
# Glow — triggers on cyan/magenta accents only
glow = gp_obj.shader_effects.new("Glow", type='FX_GLOW')
glow.mode = 'LUMINANCE'
glow.threshold = 0.34   # cyan linear ≈ 0.8, magenta ≈ 0.7 → trigger
                        # skin/suit linear 0.04–0.4 → do not trigger
glow.size = (40, 0)
glow.samples = 16
glow.opacity = 0.6

# Rim — subtle warm edge light
rim = gp_obj.shader_effects.new("Rim", type='FX_RIM')
rim.mode = 'ADD'
rim.rim_color = (0.15, 0.12, 0.10)
rim.offset = (5, 7)
```

## Thickness Modifier

Added after assembly via `_add_thickness_modifier(gp_obj)`:

```python
gp_obj.modifiers.new("Thickness", type='GREASE_PENCIL_THICKNESS')
```

Base stroke radii stay small (0.001–0.005 world-space). The modifier provides a global scale handle. Do not change individual stroke radii to fix visual size — adjust the modifier instead.

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| Missing `show_fill=True` | Fills black or invisible | Pass `show_fill=True` to `make_gp_material()` |
| Missing `show_stroke=True` | Outlines missing | Pass `show_stroke=True` to `make_gp_material()` |
| `mat.use_nodes = False` | Wrong colors (override pipeline) | Remove this line entirely |
| `stroke.fill_color` set | Color drift, wrong material colors | Set `stroke.fill_color=(0,0,0,0)` everywhere |
| MULTIPLY blend mode | Over-dark artifacts | Change to REGULAR |
| `propagate_fill_colors()` call | Per-stroke fill overrides material | Remove function and all calls |
| Strokes sharing a `fill_id` | Overlapping fills cancel (even-odd), parts render as bare outlines | Each stroke gets its own id — `add_curve_stroke` does this |
| `world.use_nodes = False` | Ignored in 5.1; renders sit on the default `#3F3F3F` world | Paint the world's Background node — `set_flat_background` |
