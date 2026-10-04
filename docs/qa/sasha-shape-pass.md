# Sasha — Phase 4.5 Shape Pass Log

| # | Change | front IoU | side IoU | front palette | side palette | notes |
|---|--------|-----------|----------|---------------|--------------|-------|
| 0 | Baseline (145a786) | 0.8718 | 0.8479 | 37.50 | 92.16 | |
| 1 | Overlay roles (.shadow, .hi, glow) stroke in their own colour | 0.8715 | 0.8481 | 38.27 | 91.41 | Under-eye, nose line, lip shadow and garment suit.shadow seams now draw as thin lines. Seams read slightly heavy in places (nose line, ear edge ticks); not tuned here. |
| 2 | Blazer `hem_at` 0.55, `hem_flare` 0.62 | 0.8436 | 0.8077 | 28.78 | 91.88 | Both gates fail. The hem now exposes the pelvis: the trouser seat is only ±0.30 wide (reference ±0.60), and in profile the occlusion pass hides the seat panel and pelvis skin (bounding box 62-74% covered by the raised blazer, over `OVERLAP_MIN` 0.55), leaving a hole between hem and legs. |
| 3 | `hem_at` 0.60, `hem_flare` 0.62 | 0.8454 | 0.8080 | 95.12 | 92.24 | Tuning the hem alone cannot reach the gates; palette clustering flips to 95. |
| 4 | `hem_at` 0.50, `hem_flare` 0.62 | 0.8414 | 0.7969 | 28.13 | 92.09 | As row 3. |
| 5 | `hem_at` 0.55, `hem_flare` 1.00 | 0.8475 | 0.7984 | 27.92 | 91.95 | As row 3. |
| 6 | Row 2 + `trousers_slim` seat panel `hem_flare` 1.0 | 0.8763 | 0.8077 | 62.62 | 91.88 | Front recovers (seat reaches hip width). Side still has the hole; front palette fails (62.62 > 54.21). |
| 7 | Row 6 + `OVERLAP_MIN` 0.55 -> 0.80 | 0.8763 | 0.8490 | 62.62 | 91.52 | Side hole closed (hidden bbox coverage was 0.71 / 0.74). |
| 8 | Row 7, seat `hem_flare` 0.8 | 0.8696 | 0.8566 | 28.19 | 91.42 | **Chosen.** Gates held: front 0.8696 (>= 0.85), side 0.8566 (>= 0.84), front palette 28.19 (<= 54.21), side palette still the strict xfail. |
| 9 | Row 7, seat `hem_flare` 0.6 | 0.8631 | 0.8631 | 28.43 | 91.22 | Also passes; seat 0.8 kept for the closer front. |
| 10 | Row 8, blazer `hem_flare` 0.75 | 0.8724 | 0.8527 | 37.55 | 91.25 | Also passes; 0.62 kept, it is the measured value. |
| 11 | Row 7, blazer `hem_flare` 0.50, seat 1.0 | 0.8721 | 0.8505 | 62.63 | 91.46 | Front palette fails. |
| 12 | Task 3: blazer and leg `shade` 0.30 side, `garment_shadow` opacity 0.4 | 0.8696 | 0.8566 | 28.19 | 91.74 | Band invisible at 0.4: it merges into the suit cluster. |
| 13 | Row 12, opacity 0.7 | 0.8697 | 0.8563 | 27.81 | 91.98 | Still merged. |
| 14 | Row 12, opacity 1.0 | 0.8697 | 0.8561 | 36.68 | 89.30 | **Chosen.** Band is a distinct 24% cluster; side palette still xfail (missing: near-black line cluster). |
| 15 | Row 14, `shade` 0.20 | 0.8697 | 0.8561 | 36.68 | 89.37 | No gain. 0.30 kept. |
| 16 | Row 14, blazer `shade_views` + front, quarter | 0.8697 | 0.8561 | 35.30 | 89.30 | Gates hold but only the screen-right half is darkened, a lopsided stripe the reference does not show; reverted. |
| 17 | Task 4 neck: column `girth_a` 0.78 -> 0.60, `taper` 1.12 -> 0.82 | 0.8645 | 0.8496 | 36.64 | 89.07 | Neck 0.375 wide (0.39 of the 0.961 head row), was 0.49. The flat top shows as a short line under the chin. |
| 18 | Row 17 reversed (`neck -> chin`), `girth_a` 0.82, `taper` 0.60, `cap` round | 0.8646 | 0.8499 | 37.19 | 89.41 | The neck composites above the head, so the round cap paints over the chin and mouth line. Reverted. |
| 19 | Row 17 again (flat, `chin -> neck`) | 0.8645 | 0.8496 | 36.64 | 89.07 | Re-render to compare crops; flat top reads as the jaw line. |
| 20 | Neck `girth_a` 0.52, `taper` 0.82 | 0.8637 | 0.8487 | 36.30 | 88.90 | **Chosen.** Neck 0.33 under the chin to 0.375 at the collar, mean 0.35 of the head row: the target. A short flat top still shows under the chin (limit: the neck draws above the head). |
| 21 | Legs: leg `girth_a` 0.95 -> 0.875, `taper` 1.70 -> 1.90 (front-measured) | 0.8663 | 0.8486 | 94.33 | 89.06 | Ankle/thigh 0.62. Front palette rank-flips (hair-mid cluster replaces the shirt; deterministic, re-run gives the same). The seat box and the hip line remain. |
| 22 | Row 21 + `tube.extend_a` 0.30 (9e5a7dd); seat panel `hem_flare` -0.8, `waist_suppression` 0.4 | 0.8769 | 0.8402 | 61.35 | 88.71 | Front: the hip line is gone, legs run up under the hem, the narrow seat reads as a fly. But the skin thigh (girth 1.0 at the crotch) pokes past the 0.875 leg, and in profile the thin seat exposes the trunk skin front and back. |
| 23 | Seat as a `blob` at `waist` with per-view `pts` (front: fly strip to the crotch; side: hem-to-crotch seat profile from `side.jpeg`); leg `girth_a` 1.0, `taper` 2.10, `extend_a` 0.31 (extension now holds the hip girth, fb998c4) | 0.8559 | 0.8637 | 35.78 | 89.21 | One garment front and side; no skin shows. Profile bulb at the seat bottom is abrupt. Front legs 0.06 wider than the reference: `girth_a` cannot go below the skin thigh's 1.0. |
| 24 | Row 23, `taper` 1.95; side seat's lower control points pulled in to the leg edges | 0.8614 | 0.8600 | 60.67 | 88.94 | **Chosen.** Ankle/thigh measured 0.363 / 0.598 = 0.61 (reference 0.334 / 0.516 = 0.65; brief 0.6). Side below the hem 0.74 -> 0.60 -> 0.49 (reference 0.75 -> 0.68 -> 0.62): the seat must end at the crotch (pinned), so the profile steps to the leg there. Front palette rank-flips again (shirt is 0.8% of the render, the 5th cluster); re-checked after the lapels. |
| 25 | Lapels: notch `width` 0.30, `gorge_z` 0.195, `roll` 0.20, `length` 2.25 (5fdb9ab), anchor chest | 0.8617 | 0.8600 | 62.07 | 88.99 | Gorge at 4.56 (0.24), bottom at 3.42 (0.43): the target span. But the shape is two ovals meeting on the centre line, a shield over the shirt. |
| 26 | `width` 0.26, `roll` 0.35, `peak` 0.0 | 0.8617 | 0.8600 | 62.06 | 88.98 | Outer edge now runs from the notch (0.35) down to the bottom (0.12): a tapered lapel. The inner edge still meets the centre line at 0.69 of the length, so no shirt V shows. |
| 27 | Flipped notch: anchor waist, `gorge_z` -0.1156, `length` 3.79, `width` 0.40, `roll` -0.375, `peak` 0.52 | 0.8615 | 0.8600 | 61.54 | 88.99 | A negative gorge turns the shape over so the inner edge opens at the collar (a V to 4.21). The V is only a sliver after spline rounding, and a negative gorge is a misuse of the key. Reverted. |
| 28 | Row 26 + blazer `open_front` 0.14 -> 0.30 | 0.8617 | 0.8600 | 61.66 | 88.98 | Below the lapels the wider opening shows trunk skin beside the fly strip. Reverted. |
| 29 | Row 26 (chosen lapels) | 0.8617 | 0.8600 | 62.06 | 88.98 | **Chosen.** Stop rule reached. Limit: the notch's inner edge is pinned to the centre line (`u = 0` at `z - 0.2 gorge_z`), so the lapels cannot lie on an open front edge and the reference's shirt panel cannot show. Front palette still rank-flipped (shirt 0.8% of the render). |
| 30 | Blazer welt pockets `dv` 0.02 -> 0.80 | 0.8617 | 0.8600 | 62.09 | 88.98 | The pockets were anchored at the crotch and hung on the trousers below the raised hem (Task 2); now on the blazer at z 3.19 (reference flap pockets at 0.47). |
| 31 | Shoes: the `ankle -> toe` tube replaced by a per-view `blob` (`shoe`) after the heel blob | 0.8619 | 0.8642 | 61.83 | 89.18 | Front: a rounded pump widest at z 0.12 (0.31, reference 0.33). Side: toe forward, heel at the back, but the instep runs up to the hem and the toe box is a blunt boot. |
| 32 | Side pts: instep slopes from the hem to the toe box, pointed toe at -0.50, ball on the floor, arch up to the heel seat; front narrowed to 0.19 at the ankle | 0.8617 | 0.8651 | 62.14 | 89.26 | **Chosen.** Heel at the back, toe forward, sole on the floor. Limit: the reference's instep skin cannot show (the foot bodypart is `suit`, and a skin instep would be one more per-view part), so the front reads as a closed pump. The heel sliver is gone: the shoe body now covers the foot's heel blob (bbox 1.0 covered, hidden). |
| 33 | Slivers: `torso.json` trunk `girth_a` 0.88 | 0.8617 | 0.8636 | 62.14 | 89.17 | The trunk skin (bbox 0.746 covered by the blazer, under `OVERLAP_MIN` 0.80) poked 0.06 past the blazer front between armpit and chest. Now a 2 px tick. |
| 34 | Trunk `girth_a` 0.82 | 0.8617 | 0.8636 | 62.14 | 89.10 | **Chosen.** Chest sliver gone; `OVERLAP_MIN` stays 0.80 (0.74 would also hide the trunk but would hide the shirt collar band, 0.787 covered). Front unchanged. |
| 35 | Lapels on the open front: `notch.inset` 0.17 (0b8ff02), `width` 0.16, `roll` 0.25 (rest as row 29); blazer `open_front` 0.14 -> 0.385; seat front strip ±0.165 at the waist with a squared top | 0.8603 | 0.8634 | 40.29 | 89.12 | Lapels 0.17-0.38 wide, 0.237-0.430 of the height (targets 0.24 and 0.43); shirt panel ±0.20 at the chest (reference ±0.22) is now 4.1% of the render (reference 6.2%), so k-means finds the shirt cluster again. With a rounded strip top: 97.59; `open_front` 0.34 / `inset` 0.15: 97.60; 0.30 / 0.13: 39.66 (rank flips: lines and hair merge into one cluster). |
| 36 | Seat front strip narrowed below the hem to ±0.05 / ±0.04 (a fly); shoe `quarter` pts so the shoe covers the foot's tube in quarter | 0.8603 | 0.8634 | 40.29 | 88.78 | Strip ±0.06 / ±0.045: 97.41; ±0.07 / ±0.05: 40.28; ±0.08 / ±0.055: 97.42. The front palette sits on a k-means tipping point (lines+hair merged vs split); ±0.05 / ±0.04 kept as the narrowest fly. |
| 37 | Shoe ball at -0.565 (side), bottom at -0.555 (quarter) | 0.8603 | 0.8634 | 40.29 | 88.78 | The spline dipped 0.0014 / 0.0031 below the floor (`test_the_figure_stands_on_the_floor_at_any_head_count`). |
| 38 | Heel blob: per-view `pts` -> one list (the side points) | 0.8603 | 0.8634 | 40.33 | 88.78 | **Final.** Per-view override share back to 20/80 (25.0%). In front the heel now shows as a dark spike at each shoe's lower right instead of a tab at the top left. |
| 39 | `iris` and `lip` palette roles (sasha `#6E8E7A`, `#7A5548`); iris and lips are fill-only; face colour keys removed | 0.8607 | 0.8635 | 97.55 | 89.14 | Front palette flips to the other side of the tipping point (rows 35-36): the same render with iris `#798996` and lip `#3D2B1A` (the old shirt.shadow and hair colours) also gives 97.55, so the flip comes from the iris losing its shirt.shadow overlay stroke and the lips losing their hair outline, not from the new colours. Not retuned, per the task. Neutral shows a green-grey iris and a muted brown-pink lip. |
| 40 | `palette_distance` pairs clusters by optimal colour assignment, not size rank; `PALETTE_DISTANCE_MAX` 54.21 -> 15.36 | 0.8607 | 0.8635 | 36.25 | 33.56 | Metric change, render unchanged (rows 35-36 flip is gone: 3 runs identical). Both palette scores now exceed the re-derived 15.36: front gate fails, side stays xfail. See tier-b-baseline.md Revision Phase 4.5. |
| 41 | `PALETTE_DISTANCE_MAX` kept at 54.21 (R10: halved-anchor 15.36 rejected, the palette cannot discriminate same-style characters); side palette xfail lifted | 0.8607 | 0.8635 | 36.25 | 33.56 | Render unchanged. Both palettes pass the gross-error ceiling. |

Hem measurement (rows 2-11): `characters/sasha/front.jpeg` masked with `load_mask`, height-normalised to 512 px
(one head = 512 / 6 = 85.3 px). At the hem row (0.51 of the height) the figure row is 151 px wide, but that run
includes the hanging arms and sleeves, which the blazer panel does not draw. Rows just below the hem separate the
torso from the arms: the torso run is x 204-307 = 104 px, half-width 52 px = **0.604 head**. `hem_flare` =
0.604 / lerp(0.456, 0.303, 0.55) - 1 = 0.604 / 0.372 - 1 = **0.62** (the brief expected about 0.7; the arm-inclusive
0.885 would give 1.38 and is wrong because sleeves are separate parts).

Note on the occlusion change: the side occlusion pass hides any path whose bounding box is 55% covered by a later
closed fill. Raising the hem leaves the trouser seat panel (whose bbox runs to the chest control point at z 4.28)
71% covered and the pelvis skin 74% covered, so both vanished in profile. Raising `OVERLAP_MIN` to 0.80 is the
smallest change that stops that.

Stop-rule overruns in Task 4 (four iterations per item):
- **Lapels** stopped at row 29 after four tries (rows 25-28). Rows 35-36 reopened the item. The notch's centre-pinned
  inner edge hid the shirt, and the front palette suite test failed (61-62). A commit needs a passing suite, so the
  new `notch.inset` key (0b8ff02, controller ruling R8) was added and tuned in two more rows.
- **Legs** used four rows (21-24). Row 36's fly-strip narrowing is a fix-up: it removes the wide "tongue" below the
  hem that the row 35 open front exposed.
- **Shoes** used two shape rows (31-32). Rows 36-38 are fix-ups, not new shapes:
  - quarter points, so the foot's tube no longer shows in quarter;
  - floor dips that broke `test_the_figure_stands_on_the_floor_at_any_head_count`;
  - the heel blob as one point list, to keep the per-view override share at 25%.

Task 4 measurements (rows 17-38), same method (`load_mask`, height-normalised to 512 px, one head = 85.3 px;
`characters/sasha/front.jpeg` is 159.2 px per head at source):
- **Neck.** Skin-colour run under the chin at 0.18-0.20 of the height: 50-57 px at source = 0.31-0.36 head, against a
  0.949-head row at 0.12 (hair included) and a 0.57-head face: 0.35-0.38 of the head row. Render after row 20: 0.33
  under the chin to 0.375 at the collar, against a 0.961 head row.
- **Legs.** Reference trouser width at 0.62 / 0.66 / 0.70 / 0.80 / 0.90 of the height: 0.516 / 0.457 / 0.422 /
  0.398 / 0.334 head; ankle/thigh 0.65. Render after row 24: 0.598 / 0.563 / 0.527 / 0.445 / 0.363; ankle/thigh 0.61.
  The render is 0.03-0.08 wider because the skin thigh's girth (hip 0.303) sets the floor for the trouser's `girth_a`.
  Side reference below the hem: 0.75 / 0.68 / 0.62 / 0.55 / 0.49 at 0.54 / 0.58 / 0.62 / 0.66 / 0.70.
- **Lapels.** Collar at 0.24 of the height, lapel roll ending at the jacket edge at 0.43; shirt visible ±0.22 at the
  chest and ±0.16 at the waist; lapel notch reaches ±0.38.
- **Shoes.** Side reference (source px converted with 160.2 px per head, floor at row 1020): heel counter top at
  u 0.34, z 0.49; heel tip u 0.23-0.28 on the floor; ball on the floor at u -0.25; toe tip u -0.36, z 0.19; toe box
  top z 0.29. Front: widest 0.33 head at z 0.12, narrower (0.27) at the floor.
- **Per-view override share** (Phase 3 definition: a `views` filter or per-view `pts`), recounted after the shoes:
  **20/80 = 25.0%** (was 19/80). Gained: the trousers' seat `blob` and the shoe `blob`; lost: the shoe heel blob,
  now one point list. Bodyparts + wardrobe 16/63 (25.4%); features 4/17; `views` filters alone (the
  `TestPerViewOverrideBudget` gate) 8/63, unchanged. At the 25% ceiling exactly.

## Carried to Phase 5

- The `trousers_slim` seat is tuned on sasha (Task 2: panel `hem_flare` 0.8; Task 4: replaced by a `blob` with per-view points, and legs with `extend_a` 0.31); syndicate also wears `trousers_slim`, so its migration to the draw engine must re-check it or override it per character.
- The neck draws above the head, so its flat top shows as a short line under the chin and a round cap would paint
  over the chin (row 18).
- Front trouser legs are 0.03-0.08 head wider than the reference: the skin thigh (`leg.json` thigh `girth_a` 1.0 on
  hip girth 0.303) is wider than the reference trousers, and a narrower trouser lets it show.
- In profile the trouser seat must end at the crotch (pinned by `test_sasha_office_side_keeps_the_trouser_seat_panel`),
  so the side steps from the seat (0.60 deep) to the leg (0.49); the reference tapers through 0.62 / 0.55.
- No instep skin on the pump: the foot bodypart is `suit`, and a skin instep would be one more per-view part with the
  override share already at 25.0%.
- The front palette is at a k-means tipping point (rows 35-36): ±0.01 head on the fly strip flips it between 40 and 97.
| 42 | `clip_to`: iris, pupil and catchlight are clipped inside the lid-shaped sclera instead of being squashed by `lid_cover` and `squint` | 0.8607 | 0.8635 | 36.15 | 33.59 | Silhouette unchanged (face is interior). Angry, Defeated, Happy and Focused show an iris with a flat top cut by the lid line; Neutral and Stressed are lightly or not clipped. Six sasha emotion goldens changed on the six iris, pupil and catchlight paths only. |
| 43 | `seam.span`: the eye lid seam keeps the top 45% of the sclera loop (heavy `line`, edge), a light `line.warm` detail seam keeps 50-95% (the lower lid), the dashed lash shadow keeps 5-40%; the nose `skin.shadow` seam keeps the first 45% of nose to mouth | 0.8607 | 0.8634 | 36.38 | 33.25 | Silhouette unchanged (face is interior). Neutral through Defeated: a heavy black upper lid, a thin warm lower lid, no black ring; the nose shadow is a short stub under the nostrils instead of a line to the lip. Six sasha emotion goldens changed on the eye seams (46 -> 48 paths) and the nose seam. |
| 44 | Task 8: the hair-mass shadow seam keeps only its hem stretch (it was a screen-x-shifted dashed copy of the whole outline, so on the left edge it stood outside the bob); the eye-lash, lip-shadow and ear-tick `skin.shadow` dashes are removed (they read as light beads on black line seams) | 0.8610 | 0.8634 | 35.95 | 33.26 | Measured once after both commits. Silhouette unchanged. The thin vertical stroke left of the bob is gone, the lids, lips and ears are clean lines, and a thin dark hem shadow shows under the hair at the chin. Six sasha office/field hair goldens and the six emotion goldens changed (the removed dashes); the six hair goldens changed for the hem seam. |
| 45 | Final-review wave: heel blob du 0.02..0.10 (one list, I1); a strictly nearer closed fill hides a `.shadow`/`.hi` overlay in side view (I2); front/quarter panel band covers `shade` of the drawn width (M1, no part uses it) | 0.8610 | 0.8636 | 36.02 | 33.64 | Front and quarter: the heel is a small dark stiletto inside each shoe, no spur past the last. Side: the five placket seams over the near arm and the far trouser outseam are gone; the heel is a stiletto under the arch, ahead of the shoe's back edge. Per-view override share unchanged at 20/80 (25.0%). Front shoulder/head +2.1%. 0 Tracebacks. |

## Independent Tier C (Task 9)

An opus scorer, blind to this log, scored all 18 renders on 2026-10-04 (file in the SDD workspace,
`tier-c-independent.md`). Emotion pose support stays capped: 4.5 on every emotion, because the body does not pose at
the emotion frames. Scorer variance is about ±0.5.

| Category | Score | Threshold | Result | Phase 4 end | Delta |
|---|---|---|---|---|---|
| Silhouettes (front / side / quarter 6.0 / 5.5 / 5.0) | 5.5 | 7.0 | FAIL | 6.2 | -0.7 |
| Turnarounds (5.5 / 5.0 / 5.0) | 5.2 | 7.0 | FAIL | 5.83 | -0.6 |
| Emotions | 6.5 | 7.0 | FAIL | ~6.9 | -0.4 |
| Technical | 6.5 | 8.0 | FAIL | ~7.0 | -0.5 |

**The shape pass did not lift Tier C.** Every category fails and none improved. Only the silhouette drop and the
side turnaround drop exceed the ±0.5 scorer band; the rest read as no visible improvement.

Caps the scorer named:
- box torso and a flat shoulder shelf in all three views, with no slope, waist, back curve or jacket flare; in the
  quarter view the arms fuse into the torso outline;
- straight untapered legs, the profile seat-to-leg step, and boot or stump feet (the field side has a detached heel);
- head count about 5.7 against the spec's 6.8, and a long rectangular neck that leaves the head floating;
- a translucent jaw band over the hair ends; a skin-brown outline past both front sleeves; shirt-placket dashes over
  the arm in profile; the quarter near-eye ring outside the face contour; lapels with no shirt collar;
- emotions: pose support 4.5 on all six, neutral reads drowsy, focused is close to angry, stressed reads surprised.

## Objective gains (recorded separately, not offsets to the Tier C result)

- side IoU 0.8479 to 0.8634 (front 0.8718 to 0.8610, still above its gate);
- side palette strict xfail lifted, through the colour-paired metric (a metric fix, not a render change);
- four face blockers fixed: iris covered by the lid (`clip_to`), `iris` and `lip` palette roles, an upper-lid-only
  seam (`seam.span`), and visible `.shadow` and `.hi` seams;
- the stray hair stroke and the lid, lip and ear beads removed;
- suite 1698 passed, 0 failed, 0 xfailed (1619 passed, 1 xfailed at the start).

GUI check over MCP on `characters/sasha/sasha.blend`: 11 layers in canonical order, 16 materials including `GP.Iris`
and `GP.Lip`, face keys at frames 1-6, 10, 20, 31, 40 and 50, body_base keys at 1, 10, 20, 31, 40 and 50.
