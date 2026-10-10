---
name: gp-stroke-geometry
description: Use when writing or debugging GP stroke generators — covers point count targets by body part, the taper envelope formula, cyclic rules, body shadow regions, and face feature geometry specs. Invoke when polygon edges are visible or shapes look coarse.
---

# GP Stroke Geometry

## Overview

All stroke geometry helpers are in `pipeline/gp/infrastructure/gp_utils.py`. This skill covers WHICH values to pass, not how to implement the helpers (those exist). The biggest quality gains come from hitting the point count targets — going from 16-pt ovals to 200-pt ovals eliminates all visible polygon edges.

## Available Helpers

Curve maths is bpy-free, in `pipeline/draw/curves.py`. Stroke writing is in
`pipeline/gp/infrastructure/gp_utils.py`.

```python
# pipeline/draw/curves.py — no bpy
catmull_rom(control_pts, subdivisions=12) -> list
catmull_rom_closed(control_pts, subdivisions=12) -> list
mirror_x(points) -> tuple

# pipeline/gp/infrastructure/gp_utils.py — bpy
bezier_oval(cx, cz, rx, rz, n=200, y=0.0) -> list
add_curve_stroke(frame, points, mat_idx=0, line_width=10, cyclic=False, taper=0.0) -> None
```

`add_curve_stroke` takes **`line_width`**, an integer; the
stroke radius is `line_width / 1000`. Do not pass a width yourself — the compositor derives
it from the weight class. Each stroke also gets its own `fill_id`; strokes that share one
are filled as a single even-odd shape and overlapping fills cancel.

## Point Count Targets

Calibrated against Pepe rig (head=309, body=2217, arm=1189), Pineapple robot (body=810, outline=316), tutorial character (colors layer=150 pts).

| Shape | Current (broken) | Target | Method |
|---|---|---|---|
| Head oval | 16 | 200 | `bezier_oval(n=200)` |
| Ear | 8 | 64 | `bezier_oval` half |
| Torso | 8–12 | 300 | `catmull_rom(~8 ctrl, subdiv=12)` |
| Arm / forearm | 4–8 | 150 | `catmull_rom` |
| Hand | 4 | 48 | `bezier_oval` |
| Leg / shin | 4–8 | 150 | `catmull_rom` |
| Shoe | 4–8 | 64 | `catmull_rom` |
| Hair silhouette | 18 | 150 | `catmull_rom(6 spike ctrl pts)` |
| Hair highlight sub-shape | — | 48 | `bezier_oval` |
| Shadow per body region | 4–9 | 100 | sub-region of body shape |
| Costume fill (jacket, per half) | 7 | 100 | `catmull_rom` |
| Costume fill (shirt, trousers) | 7 | 80 | `catmull_rom` |
| Detail line stroke | 2–4 | 24–40 | `catmull_rom` |
| Main silhouette outline | 4–8 | 100 | `catmull_rom` |

## Taper Envelope

Implemented in `_envelope` in `gp_utils.py`. Directional, not symmetric.

```python
# cyclic, or taper == 0, or fewer than 2 points -> uniform radius
t = i / (n - 1)
lead = 0.5 + 0.5 * min(t / 0.15, 1.0)   # short lead-in from half width
falloff = 1.0 - taper * t              # thins monotonically toward the end
envelope = max(min(lead, falloff), 0.05)
```

The previous bell `envelope = 4·t·(1−t)` was symmetric and peaked mid-stroke, which pinched
closed loops shut at the seam. It is gone; do not reintroduce it.

## Cyclic Rules

- `cyclic=True`: closed fill shapes on `color` and `shadow` layers
- `cyclic=False`: ALL outlines, hair internal strokes, fx highlights, shadow edge shapes

## Body Shadow Regions

Light from upper-left (10 o'clock). All materials `show_fill=True, show_stroke=False`, `fill_color` semi-transparent dark (alpha 0.25–0.4), REGULAR blend.

| Region | Material | Target pts | Coverage |
|---|---|---|---|
| Neck right | `GP.Skin.Shadow` | 32 | Right ~40% of neck cylinder |
| Torso right | `GP.Suit.Shadow` | 100 | Right ~35% of torso + inside arm gap |
| Right arm inner | `GP.Skin.Shadow` | 64 | Inner/right face of arm |
| Left arm inner | `GP.Skin.Shadow` | 64 | Inner face of arm |
| Leg inner thighs | `GP.Suit.Shadow` | 80 | Between legs + right side |

Shadow shapes = sub-region of body fill shapes: right/inner portion of each `bezier_oval` or `catmull_rom` body shape, closed with a vertical edge line.

## Face Features

Nine anchors, drawn from six files in `registry/features/*.json` (`ear`, `eye` and `brow`
are mirrored). Features are primitive stacks anchored by `pipeline/draw/face.py`.

```
jaw   brow.L  brow.R   eye.L  eye.R   nose   mouth   ear.L  ear.R
```

Everything lands on `face_base` or `face_features`. Widths come from the weight classes
(`contour`, `edge`, `detail`); **no face part writes a `taper` or a stroke radius**, and
`registry/schemas/feature.schema.json` rejects both.

| Feature | Parts | Role | Weight | ~pts |
|---|---|---|---|---|
| eye (x2) | sclera blob, iris blob, pupil blob, catchlight blob, lid seam, under-eye seam | shirt / shirt.shadow / line / skin.hi / line / skin.shadow | detail, edge, detail | 80 / 48 / 24 / 16 / 28 / 14 |
| brow (x2) | one blob | hair.shadow | edge | 24 |
| nose | bridge seam, two nostril blobs | skin.shadow / line | detail | 20 / 12 |
| mouth | lip blob (shape-driven), lip seam, shadow seam | hair / line / skin.shadow | detail, edge, detail | 100 / 28 / 22 |
| jaw | chin shadow blob, dashed seam over it | skin.shadow | detail | 28 / 24 |
| ear (x2) | shell blob, fold seam | skin / skin.shadow | edge, detail | 64 / 24 |

**The jaw emits no contour.** The `head` bodypart primitive owns the head silhouette. A jaw
contour is what drew the chin over the jaw in the old angry render, and
`tests/test_draw_emotions.py` fails if one reappears.

**Anchors sit on the head surface.** `face_anchors` places each feature on an ellipsoid
through the skeleton's head joint, at a height set by the character's
`face.proportions` lines (`eye_line`, `brow_line`, `nose_line`, `mouth_line`, `ear_line`).
Side and quarter foreshorten each feature by how squarely its anchor faces the camera
(floor `FORESHORTEN_FLOOR`, 0.25) and fit it to the drawn skull outline, so a feature
never leaves the head. Ears are exempt from both.

**In profile only the near side of a mirrored feature is drawn.** Face paths are never
occluded, so the far eye, brow and ear would otherwise draw over the near ones.

**Sizes are products of registry fractions, never absolute weights.** A part's
`scale_from` is a dotted path, or a list of them multiplied together, into the character's
`face` block: the brow uses `["eyes.width", "brows.length"]`, the iris
`["eyes.width", "eyes.iris_frac"]`. Resolution is strict (`pipeline/draw/scaling.py`): a
path that is missing, or not a number, raises `KeyError` naming it. A test asserts a brow
is never wider than its eye.

## Emotions

An emotion is a **transform set over the nine anchors** in the character's `emotions`
block. It never emits geometry; it moves the anchors and reshapes the control points of
the blobs that hang off them.

| Key | Acts on | Effect |
|---|---|---|
| `du`, `dv` | any anchor | shifts the anchor, scaled by face size |
| `rot`, `scale` | any blob | rotates and scales the feature about its anchor |
| `inner_dz`, `outer_dz` | brow | tilts the brow; their mean also lifts the anchor |
| `lid_cover`, `squint` | eye | closes the upper and lower lid; `lid_cover` overrides `face.eyes.lid_cover` |
| `shape` | mouth | picks a named control-point set from the feature file |
| `corner_turn` | mouth | lifts or drops both corners |
| `openness` | mouth | scales the lip's vertical extent |
| `mirror` | any | copies another listed feature's transform, negating `du` and `rot` |

An unlisted paired feature mirrors its twin; an unlisted unpaired feature gets no
transform. Unknown features and unknown keys raise. Six emotions at frames 1 to 6,
`Neutral`, `Angry`, `Stressed`, `Happy`, `Focused`, `Defeated`, required by schema. The
default set is `registry/faces/default.json`; each character tunes its own. Seven mouth
shapes live in `registry/features/mouth.json`: `neutral`, `parted`, `closed`, `smile`,
`frown`, `grimace`, `open_o`.

Emotion frames key only the face layers, so Grease Pencil's hold keeps the frame-1 body.

## Hair and Hands

Hair is a part list on the `back_hair` and `front_hair` layers (`mass`, `fringe`, `strand`,
`shadow`, `highlight`), sized by the character's `hair.parts` block, not by Python.

Hands are parametric. `hands.finger_spread`, `hands.curl` and `hands.thumb` (sasha: 0.28,
0.15, 0.40) reshape the `hand` bodypart's digit blobs through `pipeline/draw/hands.py`,
with `hands.left` / `hands.right` overriding per side. Front draws an edge-on hand;
side and quarter draw an open palm hung below the cuff.

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| `bezier_oval(n=16)` | Polygon edges visible on camera | `bezier_oval(n=200)` |
| Hand-coded 7-point polylines | Jaggy costume fills | `catmull_rom(8 ctrl pts, subdiv=12)` |
| `cyclic=True` on outline strokes | Fill bleeds into outline | `cyclic=False` on `line` layer |
| `cyclic=False` on fill shapes | Fill gap, shape doesn't close | `cyclic=True` on `color` layer |
| Shadow as MULTIPLY layer | Over-dark, wrong look | Shadow fill on REGULAR layer, alpha 0.25–0.4 |
