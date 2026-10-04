# Sasha shoulders and collar: iteration log

Phase 4.6 Task 2. Gates: front IoU >= 0.85, side IoU >= 0.84, palettes <= 54.21, Tier A/B green, 0 xfailed.
Numbers are `silhouette_iou` / `palette_distance` from `pipeline/qa/reference_metrics.py` on
`renders/sasha/turnaround_office_{front,side}.png` against `characters/sasha/front.jpeg` / `side.jpeg`
(the pairs `tests/test_reference_metrics.py` gates).

## Measurement

Width profile of the height-normalised `front.jpeg` mask (512 px, head = 85.3 px):

- chin row 92 (narrowest row in 10-30 % of height), neck base row 95 (last row narrower than half a head).
- The brief's tip rule (first row at 97 % of the window's maximum width) gave row 131, a 0.422 head drop, outside
  0.15-0.30. Viewing the mask showed why: the trapezius rises steeply from row 100 (53 px) to a clear shoulder
  corner at row 110 (110 px); below it the side contour is the sleeve drifting outward about 1 px every 2 rows
  (110 -> 121 px by row 131), which the 97 %-of-max rule mistook for the shoulder.
- Fixed method: the tip is the first row after the steepest 3-row growth where growth falls below 1 px/row.
  Steepest row 100, tip row 110.
- Drop = (110 - 95) / 85.3 = 0.176 head -> `shoulder_drop_frac` 0.0352 (body_h = 5 heads). Used 0.035.

The render's own profile explains why the measured drop costs IoU: the reference's trapezius starts at row ~98,
but the render's neck joint (the top of its torso) sits at row ~119, about 0.24 head lower. Dropping the shoulder
tip below that moves it further from the reference's tip (row 110). The slope is the right shape; it starts from a
neck that is too long.

## Rows

| # | Change | front IoU | side IoU | front palette | side palette | notes |
|---|--------|-----------|----------|---------------|--------------|-------|
| 0 | baseline (Phase 4.5 head) | 0.8610 | 0.8636 | 36.02 | 33.64 | flat shelf at the neck, skin outline past both front sleeves |
| 1 | drop 0.035 (measured); sleeves `head_cap` round; arm upper `girth_a` 0.17, `taper` 0.90, `cap_a` round | 0.8487 | 0.8446 | 31.53 | 32.18 | **fails** front IoU and side `shoulder_over_head` (0.682 vs 0.879). Shelf gone, jacket edge slopes collar -> shoulder; skin outline gone. Round sleeve heads stand ~one radius above the jacket's shoulder point (puff + notch). Side: jacket top falls to the dropped shoulder, collar band floats on a longer bare neck |
| 2 | drop 0.02 | 0.8581 | 0.8544 | 36.17 | 32.88 | all gates pass. Sleeve heads rise to about collar height, so the silhouette's top reads nearly flat again: slope, notch, puff |
| 3 | drop 0.03; sleeve `girth_a` 0.16 (blazer, shirt_collar); arm upper `girth_a` 0.15 | 0.8484 | 0.8474 | 31.76 | 32.45 | **fails** front IoU. Smaller heads sit lower; slope reads better, notch still there |
| 4 | drop 0.025 (sleeves 0.16, arm 0.15 kept) | 0.8517 | 0.8502 | 31.72 | 32.47 | **stop**: all gates pass. Front and quarter: jacket edge slopes from the collar into a round sleeve head that sits just below the collar; no skin past either sleeve. Side: bare neck longer than baseline |

## Limit

No row both matches the measured drop (0.035) and holds front IoU: every 0.01 of drop costs about 0.006 front IoU,
because the render's neck is about 0.24 head longer than the reference's. Row 4 (0.025, 0.125 head) is the largest
passing drop with the narrower sleeves.

Two shapes the tunables cannot fix:

- The round sleeve head is centred on the shoulder joint, where the panel's top edge ends, so it always stands about
  one sleeve radius above that edge: a notch between collar slope and sleeve head.
- In profile the panel is drawn from its outer edges only, which start at the shoulder joint, so the collar point
  does not reach the neck in side view; the jacket top drops with the shoulder and the bare neck lengthens.

Both, and the neck length (`neck_frac`), are geometry or anatomy changes outside this task's tuning set.
