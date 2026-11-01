---
name: gp-line-quality
description: Use when line weight, taper, outline colour or shadow/highlight overlays look wrong — covers the four weight classes, how width is derived from figure height, directional taper for open strokes only, and how shade overlays are drawn.
---

# GP Line Quality

Invoke `draw-engine-guardrails` before editing a registry file or the compositor.

## Never write a raw width

Every width comes from a **weight class**. No registry file and no draw code writes a number;
the schemas reject `line_width`, `base_radius` and `taper`
(`tests/test_draw_invariants.py::test_no_registry_file_contains_a_raw_line_width`).

```
line_width = round(figure_height × style.base_radius_frac × style.weights[class] × 1000)
```
(`pipeline/draw/compositor.py`, `line_width_for`.) Because the base is a fraction of figure
height, the same values hold at any `head_count` and resolution.

| Class | Default weight | Taper (open stroke) | Used for |
|---|---|---|---|
| `silhouette` | 1.00 | 0.0 | outer contour: heads, the figure |
| `contour` | 0.62 | 0.0 | garment and body-part edges |
| `edge` | 0.40 | 0.15 | lapels, collars, cuffs, lid lines |
| `detail` | 0.24 | 0.35 | seams, creases, face detail |

Tuning knobs, per character, in each character's `style` block (every character sets its own, so
the copy in `anatomy/humanoid.json` is unused):
`base_radius_frac` (sasha 0.0035) scales every line; `weights.<class>` rebalances them.
Corp characters may run heavier ink (syndicate). Choose a part's class in its registry
file (`weight`), never a width.

## Taper

`taper_for(weight, closed)` returns the class taper for open strokes and **0.0 for closed
strokes, always**. The envelope (`pipeline/gp/domain/stroke_envelope.py`) is directional: a
short lead-in from half width, then a monotonic thin-out toward the end, floor 0.05. A
symmetric bell that pinches both ends (and a closed loop's seam) was a past bug; do not bring
it back. `tests/test_draw_invariants.py::test_no_cyclic_stroke_carries_a_taper` guards it.

## Outlines and overlays

- A base fill (`skin`, `hair`, `suit`, `shirt`, ...) outlines **itself** on the same stroke in
  `line` or `line.warm` (`OUTLINE_ROLE`, `pipeline/draw/materials.py`), so a later fill
  occludes an earlier part's outline. There is no separate outline pass.
- Shadow and highlight overlays are their own parts with `.shadow` / `.hi` roles (or a
  part's `shade*` params), drawn on `body_shadow` (opacity 0.4) or `garment_shadow`
  (opacity 1.0, occlusion hides the covered ones). Colours derive from the palette by
  `style.shadow_shift` / `highlight_shift` unless the palette names them.
- For the clean-cartoon target, keep shading to flat shapes; no painterly gradients.

## Common mistakes

| Symptom | Fix |
|---|---|
| All lines look the same weight | rebalance `style.weights`, or move the part to the right class |
| Lines too thin/thick everywhere | `style.base_radius_frac` |
| A closed shape pinched at one point | something set taper on a cyclic stroke — a failing invariant test, fix the code path |
| An outline drawn over a garment | the part is on the wrong layer or role; check `layer_hint` and `mat` |
