---
name: face-construction
description: Use when changing how a character's face or head looks — how faces are built from registry/features and head styles, what each face.* key really does (and which are dead), how to read a reference face, and the tuning order. Invoke draw-engine-guardrails first.
---

# Face Construction

Target: a **clean 2D-show cartoon** version of each reference face — flat colour and outlines,
an adult head, the right features and hair, recognisable from `characters/<name>/`. Not
painterly. Per-character targets: the face table in
`docs/superpowers/specs/2026-10-21-tier-c-quality-lift-design.md` (binding).

## How a face is drawn

```
head bodypart  ──► skull outline (silhouette, per view)       registry/bodyparts/head[/<style>].json
     │                 └─ side/quarter: features are fitted inside it
face_anchors   ──► 9 anchors on an ellipsoid through the head joint   pipeline/draw/face.py
     │                 height = chin + head_h × face.proportions.<x>_line
emotion        ──► moves/reshapes anchors (never adds geometry)     character "emotions" block
features       ──► primitive stacks per anchor                      registry/features/*.json
```

- **Which features, in what order:** `anatomy/humanoid.json` `features`: jaw, ear, eye, brow,
  nose, mouth. `eye`, `brow`, `ear` mirror to `.L` / `.R`.
- **Head shape** is the `skull` blob (part 0) of the head file chosen by `head.style`
  (`bodypart_style`, `engine.py:44`; styles: `long`, `sharp`, `narrow`, `angular`; no style →
  `head.json`). Points are `[du, dv]` per view (`front`, `side`, `quarter`), head-relative,
  roughly ±0.5. A style can add gated parts (`angular.json` stubble, `enabled_by:
  face.detail.stubble`).
- **Feature styles:** `face.styles.<feature>` (keyed by feature name: `jaw`, `ear`, `eye`,
  `brow`, `nose`, `mouth`) loads `registry/features/<feature>/<style>.json` in place of
  `features/<feature>.json` (`feature_style`, `load_feature` in `face.py`). Brow styles:
  `tapered` sasha, `rough` trevor, `sharp` lynx, `bushy` auditor, `wedge` syndicate; neil uses
  the default. Draw the L brow with +u toward the nose (inner), −u outer; keep the default's
  clockwise winding. A style's built-in slope adds to the emotion's `inner_dz`/`outer_dz` tilt.
- **Feature size** is `scale × product(scale_from)`, where `scale` is the head's front
  half-width and `scale_from` names dotted paths into the `face` block
  (`pipeline/draw/scaling.py`, strict: a missing path raises).
- **Faces draw as their own pass** (`frame_passes`): turnarounds use the resting emotion,
  emotion frames 2–6 key the front body plus that emotion's face.
- **Profile:** only the near side of a mirrored feature draws; non-ear features are
  foreshortened (floor 0.25) and fitted to the skull outline.
- Feature parts may use: `blob` (closed shape), `seam` (open line; `from`/`to` anchors or
  `path_of` another part, `span`, `offset`, `dash`), `patch`, plus `clip_to` (a blob clipped
  to an earlier blob's `id`), `pts_from_shape` (mouth shapes), `views` (restrict to views).
  Schema: `registry/schemas/feature.schema.json` — no `line_width`, no `taper`.

## What each `face.*` key does — live vs dead (2026-11-01)

Live (read by code or by a feature's `scale_from`):

| Key | Effect |
|---|---|
| `proportions.eye_line`, `brow_line`, `nose_line`, `mouth_line`, `ear_line` | anchor heights, fraction of head height from the chin |
| `anatomy.girths.head` | `[w, d]`: `w` is the face's half-width in head heights: the unit the four width keys below multiply, the feature scale (eye spacing, sizes) and the ear reach; `d` is the head's depth |
| `proportions.chin_width`, `jaw_width`, `cheekbone_width`, `forehead_width` | skull outline half-width at the chin, jaw, cheekbone and forehead bands = key × `girths.head[0]` (`pipeline/draw/head_shape.py`); `chin_width` also sizes the chin shadow |
| `proportions.cheekbone_line` | cheekbone band height; the other three come from `anatomy.head_bands` (chin 0.04, jaw 0.20, forehead 0.78) |
| `eyes.spacing` | eye/brow anchor x, fraction of head half-width |
| `eyes.width` | eye size; base of brow, iris, pupil, catchlight |
| `eyes.iris_frac`, `pupil_frac`, `catchlight` | sizes relative to eye width |
| `eyes.lid_cover` | upper-lid closure — only when an emotion omits `lid_cover` (all current emotions set it) |
| `brows.length` | brow length relative to eye width |
| `nose.tip_width` | nostril blob size |
| `mouth.width` | lip size |
| `ears.height`, `ears.protrusion` | ear size, ear inset from the head edge |

**Dead** (accepted by the schema, read by nothing — moving them changes nothing):
`eyes.height`, `tilt`, `crease`, `lash_weight`; `brows.thickness`, `arch`, `inner_drop`, `lift`;
`nose.length`, `bridge_width`, `nostril_flare`; `mouth.upper_fullness`, `lower_fullness`,
`corner_turn` (the resting one; the emotion key is live), `philtrum`; `ears.width`;
`detail.nasolabial`, `under_eye`; `detail.stubble` beyond its sign. Also
`anatomy.widths.face_width`, `jaw_taper`, `neck_hw`; `primitive_defaults.face_blob` /
`face_seam` (features use the plain `blob` / `seam` defaults). The authority is
`registry/measurement/dead_keys.json`; re-check it, since W1 wires more of these. Wiring a dead
key is rung 3 (schema already has it; add the reading code, generic and tested).

## Reading a reference face

Open `characters/<name>/front.*` (and `side.*`, `expressions.jpeg` where present) yourself;
never ask the user to describe it. Note, in this order:

1. **Head ratio** excluding hair: height ÷ width (adults ≈ 1.3–1.4). Chin point vs flat;
   jaw corners (where and how square); cheekbone width vs jaw width; forehead width.
2. **Feature heights** as fractions chin→crown: eye line (≈ mid-head), brow, nose base,
   mouth. These map straight to `proportions.*_line`.
3. **Eyes:** spacing (one eye-width apart is typical), upper lid line, crease, iris size and
   how much white shows, lid heaviness.
4. **Nose:** bridge, shaded side plane, tip-and-wing shape; length to the nose line.
5. **Mouth:** width vs eye spacing, upper lip line, lower lip shading, asymmetry (one-sided
   smirk: trevor, syndicate, lynx).
6. **Neck:** width under the jaw vs head width; how it meets the collar.
7. **Detail:** stubble, nasolabial / forehead lines, cleft chin, glasses.

`scripts/measure_report.py <name>` gives measured numbers for many of these
(`renders/measure/<name>/report.png`); trust the image over a number that disagrees.

## Tuning order

Fix the biggest shape first; small features cannot compensate for a wrong head (the fitter
proved this: it slid the mouth onto the chin to fit a round skull).

1. **Head outline** — `girths.head[0]` (the face half-width), then
   `jaw_width` / `chin_width` / `cheekbone_width` / `forehead_width` (rung 1), then the head
   style's points (rung 2). The width bands reshape front and quarter; the profile comes from
   the style's `side` points only. Measure the face edge from `characters/<name>/annotations/front.json`
   (chin, jaw angles, eyes, mouth, ears) and the skin edge per row; express widths in head heights
   (chin to crown, crown from `eye_line`).
2. **Feature lines** — `proportions.*_line` so features spread over the face, not a band.
3. **Feature shapes** — `registry/features/*.json` (rung 2; shared by all six faced
   humanoids, so blind-pair on all six), or a per-character style in
   `registry/features/<feature>/<style>.json` named by `face.styles` (blind-pair on its users).
4. **Feature sizes** — `eyes.*`, `nose.tip_width`, `mouth.width`, `brows.length` (rung 1).
5. **Resting expression and emotions** — `emotions.<Name>` transforms (see
   `gp-character-design`).
6. **Detail** — stubble, lines, cleft.

The fitter (`scripts/measure_fit.py`) is for step 4 only, after 1–3 look right, always with
the head-shape keys included, and never applied without a render review.

## Checks

- Faceless humanoids (cryptolocker mask, enforcer visor) and steve (bot) have no `face` /
  `emotions` blocks; their "face" is wardrobe (`mask_fawkes`, `helmet_visor`, `crt_head`).
- A face proportion in Python is an anti-goal; so is a feature keyed on a character name.
- After any feature or head-style edit: rebuild + render every user (table in
  `draw-engine-guardrails`), contact sheets, blind pair, full suite, IoU gates.
