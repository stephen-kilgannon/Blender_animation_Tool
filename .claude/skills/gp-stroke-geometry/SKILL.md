---
name: gp-stroke-geometry
description: Use when shapes look coarse, show polygon edges, or a part is the wrong shape — covers the eight draw-engine primitives, point-density floors, subdivisions/segments defaults, control-point authoring in registry parts, and the face feature parts.
---

# GP Stroke Geometry

All geometry is registry data turned into `Path`s by `pipeline/draw/` (pure Python). Nothing
hand-writes strokes per character. Invoke `draw-engine-guardrails` before editing.

## The eight primitives (`pipeline/draw/primitives/`)

| Prim | Draws | Typical use | Density floor (`MIN_POINTS`) |
|---|---|---|---|
| `tube` | a limb between two joints, girth at each end | neck, arms, legs | 100 |
| `panel` | a garment front/back over the torso joints | shirts, jackets, hoodies | 100 |
| `sleeve` | a garment tube over an arm | sleeves | 100 |
| `band` | a wrap round a joint | belts, cuffs, collars | 48 |
| `patch` | a small rect/rounded shape at an anchor | pockets, welts, badges | 40 |
| `notch` | a lapel notch | lapels | 40 |
| `seam` | an open line between anchors or along another part (`path_of`) | seams, creases, lids, shadows | 24 |
| `blob` | a closed catmull-rom shape from `[du, dv]` control points | heads, hair, face features, hands | 48 |

`shading.py` is not a primitive: it derives the `.shadow` / `.hi` role for `shade*` params.
A new primitive is ladder rung 4 — the only sanctioned Python growth.

Every closed path must meet the lowest floor (`tests/test_draw_invariants.py`). Coarse
curves: raise `subdivisions` (blob, panel, notch) or `segments` (tube, band, seam, patch) on
the part, or the default in `anatomy.<archetype>.primitive_defaults` (shared by every
character of that archetype). Face features use the plain `blob` and `seam` defaults;
`face_blob` and `face_seam` in `primitive_defaults` are read by nothing.

## Authoring control points

- **Blob `pts`**: `[du, dv]` relative to the anchor joint, about ±0.5 of the part's scale,
  ordered round the outline. Bodypart blobs may give per-view lists (`{"front": [...],
  "side": [...], "quarter": [...]}`); face feature blobs take one plain list (the engine
  foreshortens them). Fewer, well-placed points give cleaner curves than many.
- **Mirroring**: `"mirror": true` on a file or part draws the `.L` / `.R` pair; author the L
  side.
- **Sizing** comes from `scale` × `scale_from` paths into the character file, never from a
  number tuned per character in the part.
- **Gating**: `enabled_by: "<dotted.path>"` draws the part only while that value is > 0.
- **Views**: `"views": [...]` restricts a part to some views.
- Schemas: `registry/schemas/{bodypart,feature,wardrobe}.schema.json`. No `line_width`,
  `base_radius` or `taper` anywhere in the registry.

## Face features (`registry/features/*.json`, all six faced humanoids)

| Feature | Parts today |
|---|---|
| `eye` (×2) | white (`skin.hi`, the per-character eye-white colour), iris, pupil, catchlight, warm lower-lid seam, `lash` blob (`hair.shadow`, tapered, with a short flick), `lid` line seam, crease shade |
| `brow` (×2) | one blob; the default is a rounded oval (neil), per-character shapes come from `face.styles.brow` → `features/brow/<style>.json` (`tapered`, `rough`, `sharp`, `bushy`, `wedge`); angle comes from the emotion |
| `nose` | side-plane shade (front, quarter), `tip` shade with a warm seam along its lower edge (front, quarter), two nostril blobs |
| `mouth` | under-lip shade, `lips` blob from a named shape (`pts_from_shape`; the shape's upper edge is the parting line), warm lower seam, dark parting-line seam |

| `jaw` | chin-shadow blob, seam — **never a contour**: the head bodypart owns the silhouette (`tests/test_draw_emotions.py`) |
| `ear` (×2) | shell blob |

A seam on a shape-driven blob should take `"span_by": "points"`: its span then counts the source's
points, so it ends on the same control point (the mouth corner) in every shape and view. The default
`"length"` span is an arc-length fraction, which drifts when the shape's edges change length.

The head silhouette is the `skull` blob in `registry/bodyparts/head[/<style>].json`. How
anchors, sizing and emotions work: `face-construction`.

## Common mistakes

| Mistake | Fix |
|---|---|
| Visible polygon edges | raise `subdivisions` / `segments`, not the point count by hand |
| A shape tuned for one character inside a shared part | move the difference into a `scale_from` value or a style file |
| Per-view points that disagree with the front | check side and quarter every time; the quarter must interpolate |
| A face part that pokes outside the head in profile | it is fitted to the skull outline; fix the outline or the anchor line, not the fit |
