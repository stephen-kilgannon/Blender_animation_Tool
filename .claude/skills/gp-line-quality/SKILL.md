---
name: gp-line-quality
description: Use when stroke taper, line weight, point density, shadow compositing, or rim highlight technique needs fixing — covers the four weight classes, directional taper, cyclic rules, and shadow/highlight patterns for GP v3 Grease Pencil characters.
---

# GP Line Quality

## The One Rule That Matters Most

**Never write a raw width.** Every width comes from a weight class, and closed strokes never
taper. Open strokes thin toward their end; a symmetric bell that pinches both tips (and the
seam of a closed loop) was spec bug 6 and is gone.

## Weight Classes — Never Write a Raw Number

Line width is resolved centrally in `pipeline/draw/compositor.py`. No draw code and no
registry file writes a numeric width; `registry/schemas/wardrobe.schema.json` rejects
`line_width` and `base_radius` outright.

```
line_width = round(figure_height × style.base_radius_frac × style.weights[class] × 1000)
```

| Class | Relative weight | Taper (open) | Taper (closed) | Used for |
|---|---|---|---|---|
| `silhouette` | 1.00 | 0.0 | 0.0 | Outer contour of the whole figure |
| `contour` | 0.62 | 0.0 | 0.0 | Garment and body-part outer edges |
| `edge` | 0.40 | 0.15 | 0.0 | Lapel, collar, cuff, pocket-flap boundaries |
| `detail` | 0.24 | 0.35 | 0.0 | Seams, creases, buttons, stitching, folds |

Because the base is a fraction of *figure height*, the same registry values hold at any
`head_count` and any render resolution. For a six-head figure at
`base_radius_frac = 0.0035`: 21 / 13 / 8 / 5.

**Closed strokes never taper.** A symmetric envelope pinches a cyclic loop shut at its
seam; `taper_for(weight, closed=True)` returns 0.0 unconditionally, and
`add_curve_stroke` ignores `taper` when `cyclic` is true.

Base fills carry their own outline in the palette's `line` / `line.warm` colour at the
path's weight-class width (see `gp-material-setup`).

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
