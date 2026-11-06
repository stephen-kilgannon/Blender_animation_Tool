---
name: gp-character-design
description: Use when tuning a character's body shape, silhouette, proportions, posture or emotions — which registry keys really move the skeleton and girths, silhouette targets per character, and how emotions are built and tuned. Face and head shape live in face-construction.
---

# GP Character Design

Invoke `draw-engine-guardrails` before editing. Face and head shape: `face-construction`.
The reference images in `characters/<name>/` are the target; numbers here are mechanics,
not targets.

## Body shape: the keys that move it

`solve_skeleton` (`pipeline/draw/skeleton.py`) builds the joints; primitives hang girths on
them. Character `anatomy` overrides `registry/anatomy/<archetype>.json` key by key.

| Key | What it moves |
|---|---|
| `anatomy.head_count` | figure height in head units (`crown_z`); higher = longer body, relatively smaller head. Each humanoid's is distinct (test-enforced) |
| `anatomy.head_h` | head height unit |
| `anatomy.segments.*_frac` | joint heights as fractions of body height: `neck`, `armpit_drop`, `shoulder_drop`, `torso_to_waist`, `waist_to_hip`, `hip_to_crotch`, `thigh`, `shin` |
| `anatomy.widths` | joint x: `torso_hw_s` (shoulder), `arm_w`, `jacket_waist_hw` (elbow x), `hip_hw` (wrist x), `crotch_x`, `knee_x`, `ankle_x` |
| `anatomy.girths.<joint>` | `[width, depth]` half-extents at a joint; depth only shows in side and quarter |
| `anatomy.offsets.<joint>` | `[dx, dy, dz]` posture (e.g. sasha's chest back, knees forward) |
| `pose.targets.<joint>` | replaces a solved joint outright (arms of most characters) |
| wardrobe `params` in a look | per-look garment shape: `hem_at`, `hem_flare`, `waist_suppression`, `scale`, ... (schema per piece) |

Dead — do nothing: `anatomy.build`, `widths.face_width` / `neck_hw` / `leg_w` / `jaw_taper`,
`segments.torso_h_frac` / `shoe_frac`, the legacy `pose` scalars (`weight_shift`,
`head_tilt`, `arm_spread_*`, ...), `pose.targets.hand.L/R` (hands anchor at the wrist),
`skin.tone` / `shadow_intensity`, and `arm_w` / `jacket_waist_hw` / `hip_hw` wherever
`pose.targets` replaces the elbow and wrist. Full list with reasons:
`registry/measurement/dead_keys.json`.

Measure, don't guess: `scripts/measure_report.py <name>` reports per-unit error and which
keys move it; `scripts/measure_character.py` measures a reference's widths. The IoU gates
(front ≥ 0.85, side ≥ 0.84) must hold after every body change.

## Silhouette targets

Each must read at thumbnail size and differ from the other eight. From the references:

- **sasha** — sharp blazer, upright: inverted triangle anchored at the waist; blunt bob.
- **trevor** — wide leather jacket, relaxed lean back: broad T with a low anchor; shaggy hair.
- **neil** — oversized hoodie, shoulders hunched forward: soft C-curve; glasses, messy hair.
- **lynx** — slim hoodie, weight forward: precise vertical; undercut with long fringe.
- **auditor** — long narrow older figure in shirt and tie; receding hair, wire glasses.
- **syndicate** — overcoat and waistcoat, square shoulders; swept pompadour.
- **enforcer** — armoured, plate carrier, tall rounded helmet with visor.
- **cryptolocker** — hood up, Fawkes mask, sling bag; heavy-set street silhouette.
- **steve** — CRT head on a box torso on one wheel, claw arms, antennas.

## Emotions

An emotion is data: a transform set over the face anchors in the character's `emotions`
block, applied by `pipeline/draw/face.py`. It moves anchors and reshapes blobs; it never
adds geometry. All six are required: Neutral, Angry, Stressed, Happy, Focused, Defeated
(frames 1–6). Brows carry most of the read, then the mouth, then the lids.

| Key | Acts on | Effect |
|---|---|---|
| `du`, `dv` | any anchor | shift, scaled by face size |
| `rot`, `scale` | any feature | rotate / scale about its anchor |
| `inner_dz`, `outer_dz` | brow | tilt the brow (inner vs outer end) |
| `lid_cover`, `squint` | eye | close upper / raise lower lid (`squint` < 0 widens) |
| `shape` | mouth | a named shape from `registry/features/mouth.json`: `neutral`, `parted`, `closed`, `smirk` (image-right corner up), `smile`, `frown`, `grimace`, `open_o` |
| `corner_turn` | mouth | lift (+) or drop (−) both corners |
| `openness` | mouth | scale the lip's vertical extent |
| `mirror` | any | copy another feature's transform, negating `du` and `rot` |

An unlisted paired feature mirrors its twin (`brow.R` from `brow.L`). Unknown features or
keys raise. Defaults: `registry/faces/default.json`. Sasha's `expressions.jpeg` is her
emotion target; for the others, emotions must read and stay in character.

| Failure | Fix |
|---|---|
| All six read the same | widen the spread of `inner_dz` / `outer_dz` / `lid_cover` / `corner_turn` between emotions |
| One reads as another | that emotion's `rot`, `shape`, `corner_turn` |
| Mouth shapes indistinct | `mouth.json` `shapes.<name>` control points (rung 2: all six faced characters) |
| One-sided smirk needed | not expressible today (`corner_turn` lifts both corners) — rung 3 work in W1 |
| Feature sits wrong on the head | `face.proportions.*_line` (`face-construction`), not the emotion |
| No pose change per emotion | not expressible today — W4 |
| Faceless / steve emotions blank | not expressible today — W4 |

Never fix an expression in Python: `tests/test_draw_emotions.py` fails if a mouth shape name
or an emotion constant appears in `face.py`. Generate a starting block with
`.venv\Scripts\python.exe scripts/gen_emotions.py --character <name>`.

## Hair

Hair is a part list on `back_hair` / `front_hair`, chosen by `hair.style`
(`registry/bodyparts/hair/<style>.json`: `receding`, `undercut`, `messy`, `tousled`, `slick`; no style
→ `hair.json`; `none` → no hair) and sized by `hair.parts.<part>` values through each
part's `scale_from` / `side_from`. `hair.parts.strand.count` is dead (no style has a strand
part).
