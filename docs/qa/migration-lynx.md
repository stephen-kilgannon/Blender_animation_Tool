# Lynx — Phase 5 Migration Log

**Reference art:** `front.jpeg`, `side.jpeg`, `back.jpeg`, plus three text references: `character_spec.md` (50
lines), `profile.md` (57) and `spec.md` (109). No silhouette, no expressions, no MP4.
**Emotions judged against:** `character_spec.md` ("quiet knowing half-smirk", "confident, slightly narrowed eyes")
plus the structural tests. Lynx has no `expressions.jpeg`.
**Side view judged against:** `side.jpeg`, mirrored (`SIDE_FACES_RIGHT`): it faces right, the engine draws profiles
facing left.
**Front gate does not identify lynx:** neil's and lynx's front references score 0.8725 IoU against each other, above
the 0.85 gate, so the front IoU cannot tell them apart. Identity rests on the role colours (near-black hoodie,
charcoal-green joggers, olive-brown hair) and Tier C (undercut, cargo pockets, ankle boots).

**Target, written before rendering:** lean, upright, arms hanging loose at the sides. Plain near-black pullover hoodie
to the hip, slightly fitted, hood lying round the neck (a lump behind the neck in profile), drawstrings, kangaroo pocket,
ribbed hem, sleeves pushed up just below the elbow with bare forearms; the hood opening shows skin. Charcoal-green cargo
joggers, a lighter tonal break, with large cargo pockets on the outer thighs, tapered into short black ankle boots with
a chunky toe. Sharp, narrow face, narrowed eyes, half-smirk; undercut with a long olive-brown sweep falling over
image-left to the jaw and a shaved band on image-right. Wallet chain and coiled cable at the right hip (not drawn).

## Spec reconciliation (three text references)

| | `character_spec.md` | `profile.md` | `spec.md` |
|---|---|---|---|
| Height / head count | 5'10", 6.7 heads | — | — |
| Build | lean, wiry athletic; upright confident posture, relaxed arms | (acting) chin down, "huddled pivot", shoulders rounded | small, slight; huddled pivot, hunched, chin tucked |
| Costume | plain black pullover hoodie, slightly fitted; charcoal-green cargo joggers; short black combat/chelsea boots; silver wallet chain | — (hood shadow framing) | black oversized zip-up hoodie, hood up; black or dark-grey skinny jeans with reinforced knees; red high-top sneakers #D32F2F; electric-blue dyed streak |

`profile.md` is a personality/acting brief and states no build, height or costume values; its posture cues
(huddled, chin down) disagree with `character_spec.md`'s upright stance. `spec.md` disagrees on every costume item and
on the build. The reference art (hood down, pullover, cargo joggers, ankle boots, no dyed streak, upright) matches
`character_spec.md`, which is authoritative by the plan; `spec.md` reads as a superseded draft of an earlier design. It
was not deleted. **Used:** `character_spec.md` for build and costume, the reference art for proportions.

## Measured

`measure_character.py lynx`: head_count 6.70 (neck row), head 0.418, neck 0.534, shoulder 0.837, armpit 0.908, chest
0.939, waist 1.01, hip 0.905, knee 0.575, ankle 0.337 (head units, arms included); ratios shoulder/head 2.04,
waist/shoulder 1.174, height/width 3.316; colours #1B2021 #414643 #313634 #0B0E0D #CEAE92 #968476.

`measure_depth.py lynx` girth depths (head units): crown 0.375, head 0.46, shoulder 0.617 (with hood), armpit/chest
0.451, waist 0.418, hip 0.224, knee 0.115, ankle 0.103, toe 0.199 (chin, neck unresolved).

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | 6.70 to the neck row; 7.12 registry units (x6.0/5.65) | 6.7 | **6.92**, with the hair rising to 7.14 (see below) |
| build | — | lean, wiry athletic | `lean` |
| shoulder half-width | 0.837 (with sleeves); row profile: hoodie shoulder ±0.72 at z 5.64, sleeves ±0.85–0.90 at z 5.5–5.3 | — | `torso_hw_s` 0.72, shoulder girth w 0.86 |
| waist half-width | 1.01 (includes the cuffs); row profile: hoodie body between the arms ±0.64 at z 3.6–3.9 | — | waist girth w 0.68, hem lerp × (1 + `hem_flare` 0.3) ≈ 0.60 plus the scaled rib |
| hip half-width | 0.905 (includes hands); row profile: thigh centre ±0.38, half 0.31; knee half 0.23; ankle half 0.165 | — | hip girth w 0.32 (leg tubes, girth_a 1.05), ankle 0.085 (taper 2.0) |
| depth girths | measured above, × 7.12/6 | — | shoulder 0.46, armpit/chest 0.56, waist 0.54, hip 0.38, knee 0.2, ankle 0.09, head 0.48, crown 0.44; tuned against the side IoU row profile and the side `shoulder_over_head` ratio |

**Why 6.92, not 7.12.** At 138.2 px per registry unit (7.12 over the 984-px figure), the reference's chin is at z
5.96 and the hair rises ~0.2 above the skull. The engine puts the skull top at `head_count` and draws hair above it,
so 7.12 would have made the figure ~0.2 taller than the reference and shrunk everything in the normalised IoU. With
6.92 the chin sits at 5.92 and the hair top at 7.14 (the `head_count ±0.25` gate holds), and every landmark below
keeps its measured height.

Landmarks (front, registry units): hair top 7.12, chin 5.96, hood collar 5.9, shoulder point 5.65, armpit ~5.2,
sleeve cuffs 4.0–4.2, hoodie hem 3.55, crotch 2.95, knee 1.8, boot top 0.87, ankle ~0.5. Segments (body_h 5.92):
`neck_frac` 0.01 (the neck is hidden by the hood; a higher neck joint lifts the hood lump to where side.jpeg has it),
`shoulder_drop_frac` 0.044, `armpit_drop_frac` 0.108, `torso_to_waist_frac` 0.25, `waist_to_hip_frac` 0.145,
`hip_to_crotch_frac` 0.083, `thigh_frac` 0.204, `shin_frac` 0.21 (ankle at 0.58: lower, the shared foot part's heel
blob pokes under the floor behind the boot).

Profile posture from `side.jpeg` (upright, head slightly forward, thigh forward of the calf): `offsets` y crown/head/chin
−0.18, neck −0.04, shoulder −0.02, armpit/chest −0.12, waist −0.14, hip −0.23, knee −0.13, ankle/toe −0.01.

Reference colours (median of a patch): hoodie #1C2023, joggers #3E4442 / #3D4442, hair #3F3C2B, face #CDAD90, neck
#CCAA8B, forearm #ADA18B, boots #313A3B.

## Pose targets (`pose.targets`, anchored at `waist`, L mirrors R by sign)

| Joint | du | dv | dy |
|---|---|---|---|
| elbow | ±0.84 | +0.07 | 0.0 |
| wrist | ±0.88 | −1.15 | 0.0 |
| hand | ±0.85 | −1.38 | 0.0 |

## Palette

| Role | Used | Reference | Spec |
|---|---|---|---|
| suit (hoodie, boots) | #1A1E20 | #1C2023 (boots #313A3B) | #0D0D0D (boots #151515) |
| shirt (unused) | #1A1E20 | — | — |
| trousers (joggers) | #3C4340 | #3D4442 | #3A3E36 |
| skin | #CAAA8C | #CDAD90 | #C4A882 |
| hair | #423E2C | #3F3C2B | #4A4830 |
| iris / lip | #6E7A6A / #A87A66 | grey-green eyes | — |

Every colour is at least 64 from the render background #7C7C7C on its widest channel. The reference wins over the
spec hexes (human ruling); the spec's #0D0D0D hoodie is darker than the art's #1C2023.

## Wardrobe pieces created by this task

- `registry/wardrobe/cargo_joggers.json` — lynx's own trousers on the `trousers` role (sasha's field
  `cargo_trousers` uses `suit`; switching its roles would have changed sasha's field goldens, so it is untouched):
  waistband, a short seat panel (`hem_at` 0.3, hidden under the hoodie), leg tubes (`girth_a` 1.05, `taper` 2.0,
  `extend_a` 0.25 so the legs meet the hoodie hem with no gap), large outer-thigh cargo pockets (front/quarter on the
  thigh surface at du ±0.22, a side-only pocket on the thigh's side face), `trousers.shadow` seams.
- `registry/wardrobe/boots_ankle.json` — one blob per side anchored at `toe.{side}` (so the sole is on the floor
  whatever the ankle height) with per-view outlines: ankle shaft to z 0.88 over the jogger hem, chunky toe-out foot in
  front, a long low toe box in profile. Replaces `boots_tactical`, a single ankle-to-toe tube that drew a flat
  triangle in profile and a stick in front.

**Hoodie reuse:** `registry/wardrobe/hoodie.json` is unchanged and neil's goldens are byte-identical. lynx passes
`{"hem_flare": 0.3, "waist_suppression": 0.96, "scale": 0.92, "hem_at": 0.6}` through the existing look-params
mechanism: `scale` is a `blob` parameter, so it reaches all four neil-sized blobs (cuffs, hem rib, kangaroo pocket,
hood) at once, and `hem_at` (panel only) moves the body hem up onto the scaled rib (rib bottom 4.38 − 0.92 × 0.86 ≈
3.59, hem 3.57). No part needed a new parameter, so no Python and no second hoodie file. The sleeve tube's
`girth_a` 0.13 is relative to the shoulder girth and so already follows lynx's frame.

## New primitives needed

None. No engine, schema or QA code changed.

## Shared style files touched

`registry/bodyparts/hair/undercut.json` and `registry/bodyparts/head/sharp.json` were authored in P1 for lynx and no
other character uses them, so they were adjusted in place (ruling 3):
- `undercut` — front mass and cap redrawn from front.jpeg (du/dv measured on a 4× face crop): the long sweep falls over
  image-left to the jaw (dv −0.46) with a flyaway at du −0.57, a ragged crown (peaks to dv 0.72), the hairline runs
  from the image-right temple across the forehead and down beside the image-left eye; the `skin.shadow` shaved patch
  now covers only the image-right side above the ear (it had covered the whole forehead) and is hidden in profile.
  Quarter = front × 0.88 shifted +0.02. Profile: a forward fringe tuft, the back pushed out and hair down to the nape.
- `sharp` — front skull du × 0.82 and quarter × 0.85 (the reference face is 0.6 of the head height wide, the style was
  0.84). With it the head girth w is 0.34, which also scales the face features.

## Iterations

Builds are Blender headless (`lynx-build-<n>.log`, 0 Tracebacks each). Between builds the scratch pure-Python
preview rasteriser (from Task 4) tracked the Blender IoU within ±0.01, and a row-by-row profile diff against the
normalised reference mask drove the side offsets. Roles gated: skin / hair / suit / trousers.

| # | Change | front IoU | side IoU | Silhouette | Turnaround | Emotions | Technical |
|---|---|---|---|---|---|---|---|
| 0 | scaffolded (sasha face/hair, legacy look) | — | — | — | — | — | — |
| 1 | own palette/face/girths/segments, hoodie fit + scale, boots_ankle, joggers seat | 0.8814 | 0.8290 | — | — | — | — |
| 2 | undercut/sharp redrawn, head_count 6.92, profile offsets from row diffs | 0.8854 | 0.8515 | — | — | — | — |
| 3 | wider shoulders, narrower cuffs, neck joint up (hood lump), torso forward; side `shoulder_over_head` +23% → +8% | 0.9048 | 0.8580 | — | — | — | — |
| 4 | own `cargo_joggers` (sasha's piece reverted), ankle to 0.58 (heel spike), thicker forearms/hands, quarter hair — Tier A+B green, Tier C baseline | 0.9093 | 0.8743 | 5.83 | 5.67 | 6.25 | 6.50 |
| 5 | Tier C 1 (turnarounds): wider cargo pockets, ragged crown, smirk | 0.9082 | 0.8716 | 5.83 | 5.83 | 6.33 | 6.50 |
| 6 | Tier C 2 (turnarounds): profile hair to the nape, shaved patch hidden in profile | 0.9082 | 0.8725 | 5.83 | 5.83 | 6.33 | 6.50 |
| 7 | Tier C 3 (turnarounds): pocket on the side face of the thigh in profile | 0.9082 | 0.8750 | 5.83 | 6.00 | 6.33 | 6.50 |
| 8 | Tier C 4 (emotions): Stressed opens and tightens, eye height 0.15 | **0.9082** | **0.8750** | **5.83** | **6.00** | **6.42** | **6.50** |

Final gates: front IoU 0.9082 (≥ 0.85), side IoU 0.8750 (≥ 0.84); palette front 29.85, side 24.92 (≤ 54.21); role
colours skin 4.6, hair 17.7, suit 4.1, trousers 1.0 (≤ 96.8); proportions within ±12% (front shoulder/head 1.88 vs
2.04, −8%; side shoulder/head 1.02 vs 0.95, +8%, the tightest).

**Every Tier C category is below its bar**: silhouettes 5.83, turnarounds 6.00 and emotions 6.42 against 7.0,
technical 6.50 against 8.0. Under the landing ruling (Tier A and B gate landing; Tier C is scored and reported) this is
non-blocking.

Final Tier C, per item (scored by me against the references and the spec):
- Silhouettes: front 6.0 (lean hoodie block, asymmetric hair sweep, ankle boots read), side 6.0 (hood lump, upright,
  toe box), quarter 5.5 (boxy torso, legs overlap stiffly, hood lumps read as epaulettes).
- Turnarounds: front 6.0, side 6.5, quarter 5.5. Colour blocking matches closely (near-black hoodie / charcoal-green
  joggers / olive hair); undercut and cargo pockets carry identity. Pulled down by the pullover's centre line (reads as
  a zip), the hood collar drawn as two lumps, thin hands, no wallet chain.
- Emotions: Neutral 6.5 (narrowed eyes, smirk), Angry 6.5, Stressed 6.5, Happy 6.0, Focused 6.5, Defeated 6.5.
  Face-only, no pose change; the long fringe frames image-left of every frame.
- Technical: 6.5. Clean fills, no stray geometry after the heel fix; thick `line.warm` skull outline, the emotion
  close-up crops the hair top (pre-existing framing).

## Reductions accepted

- **The pullover has a centre line** (the panel draws two outlined halves; needs Python). Not fought.
- **The hood collar is neil's two-lump front shape**, scaled; its shape is not lynx's draped collar.
- **No wallet chain or coiled cable.** The legacy accessories stay in the file for the legacy path only. A chain would
  be a new `line`-role piece; not attempted inside the Tier C budget.
- **Hands** are the shared hanging blob; forearms are plain tubes.
- **Feet are not staggered in profile**; no lug sole or laces on the boots.
- **The hair is one ragged mass**, not separate strands; the image-left flyaway is part of the mass.

## Other characters checked for regression

sasha, trevor and neil rebuilt and re-rendered after lynx's final build (`sasha-build-task5.log`,
`trevor-build-task5.log`, `neil-build-task5.log`, 0 Tracebacks each): sasha front 0.8562, side 0.8768, palettes
32.24 / 34.14, roles skin 22.8, hair 15.8, suit 9.8, shirt 41.7; trevor front 0.8888, side 0.8716, palettes
10.81 / 14.69; neil front 0.8826, side 0.8549, palettes 17.65 / 22.99, roles skin 20.9, suit 1.4, trousers 2.2 — all
unchanged. trevor's role distances read suit 11.7, shirt 44.5, trousers 20.7 (Task 4 logged 11.1 / 39.8 / 19.7) with
identical IoU, palettes and goldens; no file trevor's build reads changed in this task, so the drift is not from lynx (cause not investigated). `regen_golden.py`
rewrote sasha's and trevor's goldens with CRLF only (`git diff --ignore-space-at-eol` empty, noise restored); neil's
were byte-identical. No archetype, bodypart default, feature, or sasha/trevor/neil wardrobe or style value changed.
