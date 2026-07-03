---
name: gp-line-quality
description: Use when stroke taper, line weight, point density, shadow compositing, or rim highlight technique needs fixing — covers per-layer taper values, cyclic rules, base_radius ranges, and shadow/highlight patterns for GP v3 Grease Pencil characters.
---

# GP Line Quality

## The One Rule That Matters Most

**Outline strokes taper to `radius = 0` at both tips.** This single characteristic separates organic hand-drawn line art from pipeline placeholders. Confirmed in all 7 production reference `.blend` files inspected via MCP.

## Per-Layer Stroke Conventions

All exact values from production references (Pepe rig, Pineapple robot, tutorial character):

| Layer | taper | cyclic | base_radius | Material type |
|---|---|---|---|---|
| `color` (fills) | 0.0 | True | 0.005–0.01 | show_fill only; stroke invisible under fill |
| `shadow` | 0.0 | True | 0.005 | semi-transparent dark fill; open edge shapes use cyclic=False |
| `line` (outlines) | 1.0 | False | 0.003–0.006 | show_stroke only |
| `face` (detail) | 0.7–0.9 | False | 0.001–0.004 | show_stroke only; finer than body lines |
| `fx` (highlights) | 0.7 | False | 0.003 | show_fill bright material; open strokes along lit edge |

## Shadow Compositing

Shadow = semi-transparent dark material on REGULAR blend layer.

- `fill_color = (0.05, 0.05, 0.1, 0.25–0.4)` — alpha range, not a fixed value
- `show_fill=True, show_stroke=False`
- Layer blend mode: REGULAR
- **Never MULTIPLY** — no production file uses MULTIPLY anywhere

This darkens the covered region without blend mode complexity. The dark fill on REGULAR visually multiplies because it overlays semi-transparently.

## Rim Highlight Technique

Separate `fx` layer, bright `GP.*.Light` material, open non-cyclic strokes tracing the lit edge of each body part silhouette.

- `cyclic=False` (open stroke — traces the lit edge, not a closed shape)
- `taper=0.7` (tapers at tips but not to zero — highlights fade, not cut off)
- `base_radius=0.003`
- Material: `GP.Skin.Light` / `GP.Suit.Light` etc. (`lighten(base, 1.35)` clamped)
- Light direction: upper-left (10 o'clock) — right edges of body parts are in shadow

## Fill Stroke Behaviour

Fill strokes on the `color` layer are **invisible** — they exist only as closed shapes for the material fill to render into:
- `taper=0.0` (uniform, very thin)
- `cyclic=True` (closed shape)
- `base_radius=0.005–0.01` (thin but non-zero for renderer)
- `stroke.fill_color = (0,0,0,0)` — always transparent per-stroke; material fill_color provides color

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| `taper=0.0` on outline layer | All lines same weight, plastic look | Set `taper=1.0` on `line` layer strokes |
| `cyclic=False` on fill shapes | Fill doesn't close, gaps appear | Set `cyclic=True` for all `color` layer strokes |
| Shadow on MULTIPLY layer | Dark areas too dark, artifacts | Change layer blend_mode to REGULAR |
| `stroke.fill_color` set per-stroke | Colors override material, look wrong | Set `stroke.fill_color=(0,0,0,0)` everywhere |
| `base_radius` too large on fill | Thick colored edges visible under fill | Keep fill strokes at 0.005–0.01 |
