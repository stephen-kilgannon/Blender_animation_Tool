---
name: gp-stroke-geometry
description: Use when writing or debugging GP stroke generators — covers point count targets by body part, the taper envelope formula, cyclic rules, body shadow regions, and face feature geometry specs. Invoke when polygon edges are visible or shapes look coarse.
---

# GP Stroke Geometry

## Overview

All stroke geometry helpers are in `pipeline/gp_utils.py`. This skill covers WHICH values to pass, not how to implement the helpers (those exist). The biggest quality gains come from hitting the point count targets — going from 16-pt ovals to 200-pt ovals eliminates all visible polygon edges.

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

`add_curve_stroke` takes **`line_width`**, an integer, not a float `base_radius`; the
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

## Face Feature Point Counts

All face features on `face` layer unless noted. Drawn by `draw_face()` in `gen_humanoid_template.py`.

| Feature | Layer | Material | ~pts | taper | base_radius |
|---|---|---|---|---|---|
| Eye white (×2) | face | GP.Eye.White | 80 | 0.0 | 0.005 |
| Iris (×2) | face | GP.Eye.Iris | 48 | 0.0 | 0.005 |
| Pupil (×2) | face | GP.Eye.Pupil | 24 | 0.0 | 0.005 |
| Upper eyelid (×2) | face | GP.Outline | 28 | 0.8 | 0.002 |
| Lower lash hint (×2) | face | GP.Detail | 14 | 0.9 | 0.001 |
| Eyebrow (×2) | face | GP.Outline | 24 | 0.7 | 0.004 |
| Nose bridge shadow | face | GP.Skin.Shadow | 20 | 0.0 | 0.005 |
| Nostril hints (×2) | face | GP.Detail | 12 | 0.9 | 0.0015 |
| Upper lip | face | GP.Outline | 28 | 0.7 | 0.003 |
| Lower lip | face | GP.Outline | 22 | 0.7 | 0.003 |
| Cheek/jaw shadow | shadow | GP.Skin.Shadow | 40 | 0.0 | 0.005 |
| Chin shadow | shadow | GP.Skin.Shadow | 20 | 0.0 | 0.005 |

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| `bezier_oval(n=16)` | Polygon edges visible on camera | `bezier_oval(n=200)` |
| Hand-coded 7-point polylines | Jaggy costume fills | `catmull_rom(8 ctrl pts, subdiv=12)` |
| `cyclic=True` on outline strokes | Fill bleeds into outline | `cyclic=False` on `line` layer |
| `cyclic=False` on fill shapes | Fill gap, shape doesn't close | `cyclic=True` on `color` layer |
| Shadow as MULTIPLY layer | Over-dark, wrong look | Shadow fill on REGULAR layer, alpha 0.25–0.4 |
