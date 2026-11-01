---
name: gp-material-setup
description: Use when Grease Pencil fills are black, missing, or the wrong colour, or a stroke lands on the wrong layer — covers the GP v3 show_stroke/show_fill gotcha, role materials built from the palette, the fixed 11-layer stack, frame numbering, and the glow effect.
---

# GP Material Setup

Invoke `draw-engine-guardrails` before editing a palette, the materials code or the layer stack.

## The GP v3 gotcha

`mat.grease_pencil.show_stroke` and `show_fill` default to `False`; unset, nothing renders.
`make_gp_material` / `reuse_or_make_gp_material` (`pipeline/gp/infrastructure/gp_utils.py`)
set both explicitly. Never set `mat.use_nodes = False`. `stroke.fill_color` stays
`(0,0,0,0)`: the material's fill colour is authoritative.

## Role materials

One material per **role**, built by `DrawAdapter.build_materials` (`pipeline/draw/adapter.py`)
from the character's `palette` — the one colour source (looks carry no colours). Roles are
`pipeline/draw/constants.py::ROLES`: `skin`, `hair`, `suit`, `shirt`, `trousers`, `accent`,
`glow`, `iris`, `lip`, `line`, `line.warm`, and `.shadow` / `.hi` variants. Missing variants
derive from `style.shadow_shift` / `highlight_shift` (`pipeline/draw/palette.py`).

| Kind | fill | stroke |
|---|---|---|
| base fills (`skin`, `hair`, `suit`, `shirt`, ...) | yes | yes, in `OUTLINE_ROLE` colour (`line` / `line.warm`) |
| overlays (`*.shadow`, `*.hi`, `glow`) | yes | own colour, so open seams draw at their weight |
| `line`, `line.warm` | no | own colour |

A role that does not resolve raises `KeyError`; there is no fallback slot. Materials are
reused by name, since `materials.new` on a taken name returns `GP.Skin.001`.

## 11 canonical layers (bottom → top)

`LAYER_STACK` in `pipeline/draw/constants.py`, created by `DrawAdapter.build_layers`,
identical for all nine characters (tested). A stroke's layer is a function of its
`layer_hint`, weight and role (`compositor.layer_for`), never of the body part.

```
back_hair, body_base, body_shadow (0.4), garment_base, garment_shadow (1.0),
garment_detail, face_base, face_features, front_hair, line, fx
```

For bots, `body_*` is the chassis. No layer is named after a body part (tested).

## Frames

- Views per look: front 1, side 10, quarter 20, plus 30 × the look's index in the `looks`
  block (`pipeline/character/domain/look_frames.py`).
- Emotions: Neutral 1 … Defeated 6 (`EMOTION_FRAME_MAP`, `pipeline/draw/constants.py`).
  Frame 1 is both the front view and Neutral; frames 2–6 key every layer with the first
  look's front body plus that emotion's face.

## Effects and world

`_add_gp_effects` (`assemble_characters.py`) adds one subtle glow: `FX_GLOW`, threshold 0.9,
size (4, 4). There is no rim effect and no thickness modifier. The world is a flat grey via
`set_flat_background`; the view transform is `Standard` (AgX crushes flat fills).

## Common mistakes

| Symptom | Fix |
|---|---|
| Fills black or invisible | `show_fill` not set — use the gp_utils material helpers |
| Colour wrong | the character's `palette` (or a missing `.shadow` derived oddly: name it in the palette) |
| Parts render as bare outlines where they overlap | strokes sharing a `fill_id` cancel (even-odd); `add_curve_stroke` gives each its own |
| Render background wrong | paint the world's Background node (`set_flat_background`); `world.use_nodes = False` is ignored in 5.1 |
| Stroke on the wrong layer | its `layer_hint` / role in the registry part |
