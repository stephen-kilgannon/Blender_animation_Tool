# Sasha Side and Quarter — Phase 3 Iteration Log

Every row is a full rebuild and render of sasha (`assemble_characters` + `render_batch`), with
IoU from `pipeline/qa/reference_metrics.silhouette_iou` against `characters/sasha/side.jpeg`
and Tier C scored by eye against the same reference. Front IoU is the regression guard
(Phase 2 result 0.8554, gate 0.85).

Tier C on this figure is capped by the same thing that capped Phase 2's front at
5 / 5 / 6.5: the draw engine has no hair or face until Phase 4. In profile the bob is the
largest single shape above the collar. The user accepted that deferral on 2026-10-03, and it
applies to side and quarter exactly as it does to front.

## Side

| # | Change | IoU vs side.jpeg | Front IoU | Silhouette | Turnaround | Technical | Per-view overrides used |
|---|---|---|---|---|---|---|---|
| 0 | baseline after depth calibration, occlusion and per-view outlines | 0.0517 | 0.8554 | — (a line) | — | — | 2 views + 3 pts |
| 1 | **fix:** each view drawn in the plane its sprite camera faces (`b750230`) | 0.7683 | 0.8554 | — | — | — | 2 views + 3 pts |
| 2 | **feat:** panels span front-to-back in profile (`55d21cd`) | 0.8063 | 0.8554 | 5.5 | 5 | 7 | 2 views + 3 pts |
| 3 | posture offsets: chest/armpit −0.08, waist −0.07, knee +0.07, ankle +0.11 | 0.8408 | 0.8533 | — | — | — | 2 views + 3 pts |
| 4 | z-order by look order (row 3 put the shirt over the blazer in front) | 0.8387 | 0.8554 | — | — | — | 2 views + 3 pts |
| 5 | panels carry their joints' y; `path_of` seams spaced as seen (`c663d5b`) | 0.8471 | 0.8554 | 6 | 5.5 | 7.5 | 2 views + 3 pts |
| 6 | patches on the body surface; look order as a 0.05 depth bias (`a9d16d1`) | 0.8471 | 0.8554 | 6 | 5.5 | 7.5 | 2 views + 3 pts |

"2 views + 3 pts" means two parts with a `views` filter (the clavicle and sternum seams)
and three with per-view points (the skull, which has had them since Phase 1, and the two
heel blobs). Nothing was added for the side view after Task 3: every gain in rows 1–6 came
from fixing how the engine derives a view, not from authoring one.

### What rows 0–6 found

- **Row 0 is not a calibration result; it is a bug.** The compositor flattened every view
  into the front picture plane `(u, 0, v)`, but `_add_sprite_cameras` orbits the camera, so
  the side camera saw sasha's side frame edge-on as a vertical line. Phase 2 gated only the
  front view, so it never showed. The legacy per-view frames already draw side strokes at
  `x = 0`; the draw engine now does the same.
- **The panel drew half a torso in profile.** It emitted its R half only, which runs from
  the body axis to the back, so the skin tube showed through in front.
- **Posture was the largest remaining silhouette error.** The reference stands with the
  chest ahead of the axis and the lower legs behind it. A per-joint `offsets` block in
  anatomy moves joints in y, which front view projects only to depth.
- **Posture exposed two latent ordering faults.** Garments stacked by joint-average depth,
  so the shirt (which ends at the waist) sorted in front of the blazer (which ends at the
  hip) once those joints moved differently. And `path_of` seams spaced their dashes by 3D
  arc length, so depth moved them on screen.
- **Patches were stickers.** In profile both chest pockets slid along the outline side by
  side. They now sit on the anchor's cross-section and foreshorten by how far they face the
  camera.

### Scores at row 6

- **Silhouette 6.0.** Reads as a woman in profile facing left with an upright,
  slightly forward chest and legs set back, as in the reference. Loses on the missing bob
  (the back of the head is 14px short at 512px), a blazer that is a near-rectangle with no
  waist, and a blazer that runs to the crotch.
- **Turnaround 5.5.** Height 6.00 against the reference's 6.04. No face or hair, no visible
  shirt collar, the shoe reads as a wedge more than a pump, and the hand is not drawn.
- **Technical 7.5.** Clean fills and outlines, no artifacts after rows 1–6. Shoulders are
  square-cut (the flat-capped sleeve, Phase 2 finding 5), and the hand is missing (below).

### Findings carried forward

1. **The near hand is hidden in profile.** It is a `body_base` path and every garment draws
   above `body_base`, so a hand hanging in front of the blazer cannot show. The reference
   shows it below the cuff. Fixing it needs depth to cross the body/garment layer boundary
   for exposed limbs. That is a layer-stack design change, not a registry value.
2. **The blazer is too long in both views.** Both references put the hem at about 0.51 of
   the figure's height; the panel ends at the crotch joint (0.60). The reference's crotch is
   also higher (0.555 against the skeleton's 0.602). These are Phase 2's front-calibrated
   segment fractions, two of them pinned by tests as pixel-measured, so changing them means
   re-tuning the front. Not done here because of the front-regression guard.
3. **The front hand is the wrong hand.** In front view the reference shows the hand
   edge-on (the palm faces the thigh) and the engine draws an open palm. See
   `docs/qa/depth-calibration.md`.
4. **The back of the head is the bob.** Rows 0–6 all lose 13–19px a row at 0.10–0.20 of the
   height where the reference's hair reaches back. Phase 4.

## Quarter

**There is no quarter reference image** for any of the nine characters — `characters/<name>/`
holds `front`, `side`, `back`, `silhouette` and `expressions` only. Tier B therefore cannot
score this view. It is judged by the objective interpolation checks in
`tests/test_draw_quarter.py` plus Tier C against the front and side references jointly: a
quarter view is wrong if it could not be the same character seen from between them.

| # | Change | Objective checks | Silhouette | Turnaround | Technical | Per-view overrides used |
|---|---|---|---|---|---|---|
| 0 | after the side work (Task 4) | 8 of 8 | 5.5 | 5 | 6 | 2 views + 3 pts |
| 1 | panel depth is its points' mean, not its side's joints; `shirt_v` `shoulder_slope` 0.08 → 0.30 | 8 of 8 | 6 | 5.5 | 7.5 | 2 views + 3 pts |

Row 0's technical faults were both ordering. The trouser waistband drew across the far half
of the blazer, because a panel half took its depth from its side's joints, and in quarter
the far side's joints are the far side of the body. A panel is a front-facing outline,
so even the far half of a jacket is the jacket's front. It now takes the mean depth of its
points, as blob, band, notch and seam already did. The shirt also showed past the blazer's
far shoulder: the inner shirt's outline was wider than the jacket worn over it
(`shoulder_slope` 0.08 against 0.30), which the front hides under the sleeves. That one is a
registry value.

At row 1 the quarter reads as the figure from the front and side turned 45°: the near
shoulder and sleeve lead, the far sleeve tucks behind the torso edge, the feet point
forward-left and the shirt shows only in the V. The scores are capped by the same missing
hair and face as front and side, and the hand findings apply here too.
