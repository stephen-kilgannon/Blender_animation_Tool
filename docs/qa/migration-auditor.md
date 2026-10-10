# Auditor — Phase 5 Migration Log

**Reference art:** `front.jpeg` (384 × 1024, figure rows 170–985) and `character_spec.md` only. No side, no back, no
silhouette, no expressions, no MP4.
**Emotions judged against:** `character_spec.md` ("tired corporate drone", "bureaucratic detachment", "neutral
expression masking institutional cruelty", "never looks you in the eye") plus the structural tests.
**Side view judged against:** no reference. The side and quarter views are judged by the interpolation checks in
`tests/test_draw_quarter.py` (parametrised over the four characters without a side reference in Task 6, Step 1) plus
Tier C against the front reference and the spec. **Depth girths are not measured**: there is no `side.jpeg`, so every
depth is the archetype's depth-to-width ratio applied to auditor's own width (see Measured). These two facts are the
most likely source of a silently wrong side view.

**Target, written before rendering:** a slight, unremarkable man standing straight with his arms hanging close at his
sides. Mid-grey long-sleeved dress shirt (loose, rounded sloping shoulders, pointed collar, left-breast pocket on the
image right, buttoned cuffs at the wrist), a slightly darker grey narrow tie from the collar to just above the belt,
a near-black belt, wide straight dark-grey trousers with a front crease breaking on the shoes, plain dark dress shoes
turned slightly out. Long narrow face, tired heavy-lidded eyes behind thin rectangular wire glasses, straight brows,
a long nose, nasolabial lines, thin mouth turned down; short grey-brown hair receding at the temples. The spec's
clipboard, compliance shield, ID badge and pens are not in the reference art and not in the look's pieces, so none
is drawn (the legacy `accessories`/`fx` blocks are kept for the legacy path only).

## Measured

`measure_character.py auditor`: head_count 7.70 (neck row), head 0.387, neck 0.778, shoulder 1.0, armpit 1.085,
chest 1.123, waist 1.175, hip 1.118, knee 0.712, ankle 0.528 (head units, arms included); ratios shoulder/head
2.671, waist/shoulder 1.137, height/width 3.115; colours #5A5958 #868582 #484844 #74746E #14130F #C6B3A0.

**The 7.70 is a mis-measurement, not a tall figure.** The reference background is a light grey (#B4B4B4), and the
skin (#C8AF98) is within 28 of it, so `load_reference_mask` keys the face and hands out as holes. The neck-row search
(the narrowest row in the top 10–30%) lands inside the face hole, and `head_hw` 0.387 is the hair and ears only. The
same holes inflate the reference's `shoulder_over_head` (2.671), which the render, with a solid face, cannot reach
exactly; the render sits at −8.5%, inside the ±12% gate.

Evidence (`load_reference_mask("characters/auditor/front.jpeg")`, set pixels in a row against the row's extent from
first to last set pixel): row 200 (forehead) 38 of 88, row 250 (eyes and glasses) 57 of 91, row 265 (nose) 40 of 74,
row 280 (mouth) 47 of 60. The missing pixels are skin. The hands key out the same way.

**Landmarks instead** (pixels in the 1024-row image): hair top 172, skull top ~178, chin 296, floor 985. With the
engine's 1-unit skull (crown to chin) and the floor at 0: 118 px per registry unit, chin at z 5.84, head_count
**6.84**, hair top at 6.89. The spec's 6.6 is close; the reference wins.

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | 7.70 to the neck row (8.18 scaffold units) — mis-measured, see above; 6.84 from landmarks | 6.6 | **6.84** |
| build | — | unassuming, bureaucratic | `average` |
| shoulder half-width | 1.0 (arms in); row profile: shoulder outer ±0.75–0.80 at z 5.5, sleeves to ±1.03 at z 4.4 | — | `torso_hw_s` 0.65, shoulder girth w 0.80 (panel shoulder), sleeve heads radius 0.20 |
| waist half-width | 1.175 (arms in); row profile: torso ±0.60–0.62 under the arms, belt ±0.62–0.65 | — | waist girth w 0.62, belt ±0.645 |
| hip half-width | 1.118 (hands in); row profile: trousers ±0.71 at the hip, each leg ±0.34 at the crotch, ±0.21 at the hem | — | trouser blobs to ±0.71; hip girth w 0.34 |
| depth girths | **not measured — no side.jpeg** | — | archetype depth/width ratios × auditor's widths: crown 1.16, head 1.10, chin 0.52, neck 1.0, shoulder 0.851 (× the torso's 0.62, not the 0.80 that includes the sleeve heads: d 0.53), armpit 0.803, chest 0.865, waist 0.872, hip 0.768, elbow/wrist 1.0, hand 0.67, knee 1.18, ankle 1.29, toe 2.03 |

Landmarks (front, registry units): chin 5.84, collar top 5.80, collar points 5.45, shoulder outer 5.5–5.6, armpit
~4.96, elbow ~4.45, belt 3.73–3.90 (waist 3.81), cuff end ~3.38, hand end ~2.84, crotch ~2.95–2.99, knee ~1.5, trouser
hem ~0.30, shoes 0–0.30. Segments (body_h 5.84): `neck_frac` 0.03, `shoulder_drop_frac` 0.03, `armpit_drop_frac`
0.12, `torso_to_waist_frac` 0.318, `waist_to_hip_frac` 0.07, `hip_to_crotch_frac` 0.07, `thigh_frac` 0.249,
`shin_frac` 0.159 (ankle at ~0.6: lower, the shared foot's heel blob pokes under the floor in profile, the same
limit lynx met; the trouser hem reaches the shoe because the legs are blobs, not ankle-ended tubes).

Posture (`offsets`): head, crown, chin y −0.10, neck −0.05, shoulder −0.04 — the spec's "hunched slightly,
defensive" read in profile. Front unaffected. Spec-driven, not measured (no side art).

**Quarter interpolation checks** (Task 6 Step 1, now running for auditor): every joint's quarter half-extent lies
between front and side (this holds by construction of `half_extent` for any girth), and the composed figure width
front 2.194 / quarter 1.730 / side 1.317 is in order. A probe with every depth girth set to 6× its value still passed
the figure-width check (3.05 / 4.86 / 6.72), so the checks catch per-view outline mistakes, not wrong depths: they do
not validate the archetype-ratio depths.

## Pose targets (`pose.targets`, anchored at `waist`, L mirrors R by sign)

| Joint | du | dv | dy |
|---|---|---|---|
| elbow | ±0.82 | +0.65 | 0.0 |
| wrist | ±0.94 | −0.42 | 0.0 |
| hand | ±0.94 | −0.62 | 0.0 |

## Palette

Reference colours are medians of hand-picked patches. Max channel distance from the render background #7C7C7C is
the margin the P2 render mask keys against (it keys at 1 on a flat render).

| Role | Used | Reference | Spec | Max channel distance from #7C7C7C |
|---|---|---|---|---|
| shirt | #868684 | #848484 (chest), #848481 (sleeve) | #7A7A7A | 10 (reference 8; picked 2 lighter for margin) |
| shirt.shadow (tie fill, explicit) | #737571 | #787A76 | #444444 (legacy) | 11 (reference 6; picked darker for margin) |
| trousers | #5A5958 | #5A5859 / #5A5958 | #7A7A7A (legacy) | 36 |
| suit (belt, shoes, foot) | #484843 | belt #4A4B45, shoes #474843 | #1A1A1A (legacy shoes) | 59 |
| skin | #C9B09A | face #C8AF98, forehead #CBB19A, hand #CAB29C | #C8956A (legacy) | 77 |
| hair | #6A5F52 | #716659 top, #5A534A sides | #1A1A1A (legacy) | 42 |
| iris / lip | #6A746E / #A88270 | grey-green eyes behind the lenses | — | small roles |
| accent / glow | #FF00FF | — | magenta compliance shield #FF00FF | not drawn |

The spec's single grey #7A7A7A for the whole uniform is 2 off the render background and does not match the art,
which has a mid-grey shirt and much darker trousers; the reference wins. The legacy shirt #8A8A7A and trousers
#7A7A7A are replaced. `shirt.shadow` is declared explicitly (the palette allows overriding a derived role) so the
tie is a lighter grey than the derived 34%-darker shirt shadow (#585857), which no part of the art shows.

## Wardrobe pieces created by this task

- `registry/wardrobe/dress_shirt.json` — panel body (`open_front` 0, `collar_rise` 0.15, hem at the belt via
  `hem_at` 0.01 so the shirt never draws over the far trouser leg in quarter), full-length sleeves (`girth_a` 0.25,
  `head_cap` round, `taper` 1.2, cuff), two pointed collar-wing blobs at the neck (all three views), a breast-pocket
  outline (`line` role, front/quarter only).
- `registry/wardrobe/tie.json` — knot and blade blobs on `shirt.shadow`, outlined by `line` seams `path_of` each,
  with a thin profile tie on the shirt front in the side view. The blade starts at the knot's lower edge so its
  outline does not show through the knot.
- `registry/wardrobe/trousers_wide.json` — each leg is one per-view blob from inside the belt to the hem on the shoe
  (front: straight wide leg, slight out-splay; side: seat and leg profile; quarter: front widths × ~0.88 with the top
  matched to the belt), a belt blob on `suit`, `trousers.shadow` crease seams. Blobs, not tubes: a tube ends at the
  ankle joint, which the shared foot keeps at ~0.6.
- `registry/wardrobe/shoes_dress.json` — one low blob per side anchored at `toe.{side}` with per-view outlines
  (toe turned out in front, long low last in profile), `suit.shadow` welt seams.
- `registry/wardrobe/glasses_wire.json` — two rectangular rims, bridge and temple stubs on the `line` role at edge
  and detail weights, re-authored per view (front, quarter with a foreshortened far rim and a temple arm, profile rim
  plus arm), lowered 0.02 so the brows clear the top rim. Every part carries all three views: the per-view filter
  budget (≤ 25% of wardrobe/bodypart parts) allows only one new filtered part, the pocket.

## New primitives needed

None. No engine, schema or QA code changed.

## Shared style files touched

`registry/bodyparts/head/long.json` and `registry/bodyparts/hair/receding.json` were authored in P1 for auditor and no
other character uses them, so they were adjusted in place (ruling 3): every front control point's width × 0.8 and
quarter × 0.85, so the skull is the reference's 0.64 head heights wide and the hair keeps its fit on it. Profiles
unchanged. Head girth w 0.33 matches.

## Iterations

Builds are Blender headless (`auditor-build-<n>.log`, 0 Tracebacks each, 12 PNGs each). Between builds a scratch
pure-Python preview rasteriser (polygon fills plus outline strokes at the compositor's widths; within ±0.005 of the
Blender front IoU on lynx and auditor) and a normalised row-extent diff against the reference mask drove the widths.
Not committed.

| # | Change | front IoU | side IoU | Silhouette | Turnaround | Emotions | Technical |
|---|---|---|---|---|---|---|---|
| 0 | scaffolded (sasha face/hair, legacy colours, head_count 8.18) | — (pieces did not exist) | n/a | — | — | — | — |
| 1 | own palette, face, girths, segments, pose targets, five pieces; `long`/`receding` narrowed | 0.8924 | n/a | — | — | — | — |
| 2 | trousers as two belt-to-hem halves (no seat blob), collar_rise 0.15, elbows out, shoulder depth 0.53 | 0.8928 | n/a | — | — | — | — |
| 3 | quarter details re-centred on the panel's centre line, side belt fitted | 0.8928 | n/a | — | — | — | — |
| 4 | per-view budget: glasses/tie/collar carry all three views; profile tie; blob density floor — **Tier A + B green**, Tier C baseline | 0.8926 | n/a | 5.50 | 5.50 | 6.25 | 6.50 |
| 5 | Tier C 1 (silhouette): profile hunch offsets, tie knot no longer shows the blade through it, glasses down 0.02 | 0.8926 | n/a | 5.67 | 5.67 | 6.33 | 6.75 |
| 6 | Tier C 2 (turnaround): round sleeve heads, shoulder_drop 0.03, torso_hw_s 0.65 | 0.8893 | n/a | 5.67 | 5.83 | 6.33 | 6.75 |
| 7 | Tier C 3 (turnaround): shirt hem raised (`hem_at` 0.12) — still a shirt band under the belt in quarter | 0.8891 | n/a | 5.83 | 5.83 | 6.33 | 6.75 |
| 8 | Tier C 3 finished (`hem_at` 0.01) + Tier C 4 (emotions): stronger Angry/Focused/Stressed, smug Happy | **0.8890** | n/a | **5.83** | **5.83** | **6.50** | **6.75** |

Final gates: front IoU 0.8890 (≥ 0.85); no side gate (no side reference); palette front 7.47 (≤ 54.21); role colours
with the full built palette (`build_palette(cfg["palette"], cfg["style"])`, as the gate measures): suit 1.0, shirt
3.5, trousers 0.0 (≤ 96.8; skin and hair are below the gate's area floor); proportions shoulder/head 2.444 vs 2.671
(−8.5%, the tightest; see Measured for why the reference value is inflated), waist/shoulder +3.3%, height/width
+0.9%.

**Every Tier C category is below its bar**: silhouettes 5.83, turnarounds 5.83 and emotions 6.50 against 7.0,
technical 6.75 against 8.0. Tier C does not block landing (ruling 1).

Final per-item scores (build 8):

| Category | Front / Neutral | Side / Angry | Quarter / Stressed | Happy | Focused | Defeated | Mean |
|---|---|---|---|---|---|---|---|
| Silhouettes | 6.0 | 6.0 | 5.5 | | | | 5.83 |
| Turnarounds | 6.5 | 5.5 | 5.5 | | | | 5.83 |
| Emotions | 6.5 | 6.5 | 7.0 | 6.0 | 6.5 | 6.5 | 6.50 |
| Technical | stroke quality 7.0 | artifacts 6.5 | intersections 6.5 | materials 7.0 | | | 6.75 |

What limits each: silhouettes — the arms hang against the body as in the reference, so the front silhouette is a
plain block with no signature prop (the spec's clipboard and shield are not in the art or the look); the shared hand
is about two-thirds of the reference's hand length. Turnarounds — the profile torso is a straight-sided panel and the
sleeve reads as a box hanging at the centre line; the quarter panel is a scaled front (its centre seam at u 0), so the
tie, collar and pocket are front art compressed rather than turned. Emotions — no gaze control exists, so "never looks
you in the eye" cannot be posed; the nose feature is two dots and a short stroke against the reference's long nose.
Technical — in quarter the far sleeve's cuff curve (garment_detail) draws over the near trouser leg, and the profile
tie is a thin loop on the shirt front.

## Reductions accepted

- Hands: the shared hand part (fixed `scale` 1.5) is shorter than the reference's; not churned on (spec 12).
- Lens glare: the reference lenses carry a pale reflection; the draw palette has no light line role, and a filled
  lens on a garment layer would sit under the face layers, so the rims are drawn empty.
- The breast pocket is front/quarter only.

## Other characters checked for regression

After the final auditor build, sasha, trevor, neil and lynx were rebuilt and re-rendered fresh (`<name>-build-task6.log`,
0 Tracebacks each):

| | front IoU | side IoU | palette front/side | roles |
|---|---|---|---|---|
| sasha | 0.8562 | 0.8768 | 32.24 / 34.14 | skin 22.8, hair 15.8, suit 9.8, shirt 41.7 |
| trevor | 0.8888 | 0.8716 | 10.81 / 14.69 | skin 28.1, suit 11.7, shirt 44.5, trousers 20.7 |
| neil | 0.8826 | 0.8549 | 17.65 / 22.99 | skin 20.9, suit 1.4, trousers 2.2 |
| lynx | 0.9082 | 0.8750 | 29.85 / 24.92 | skin 4.6, hair 17.7, suit 4.1, trousers 1.0 |

None moved. After `regen_golden.py`, sasha's and trevor's goldens differ by CRLF only (`git diff --ignore-space-at-eol`
empty, restored); neil's and lynx's are byte-identical. No shared file other than auditor's own two style files
changed.
