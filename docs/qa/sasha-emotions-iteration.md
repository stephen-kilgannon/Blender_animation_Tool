# Sasha — Emotions, Hair and Hands Iteration Log

The emotion section is added in Task 7.

## Hair and hands (Task 10)

Measured headless against `characters/sasha/front.jpeg` and `side.jpeg` with
`pipeline/qa/reference_metrics.py`. Gates: front IoU ≥ 0.85, side IoU ≥ 0.84; front palette
distance ≤ 54.21 and front proportions within ±12% were strict xfails waiting on hair.

| # | Change | front IoU | side IoU | front palette | front shoulder/head | Hair reads | Hands read |
|---|---|---|---|---|---|---|---|
| 0 | cap-plus-polyline, before the part list (the draw engine drew no hair) | 0.8560 | 0.8471 | 96.38 | +15.2% | no — bald skull | yes — small fists, five digits |
| 1 | part list as the brief wrote it: mass, fringe, shadow, highlight | 0.8330 | 0.8311 | 89.94 | −13.9% | helmet: mass hangs below the chin, side mass sits in front of the face, shadow and highlight read as two patches | unchanged (identity) |
| 2 | mass re-authored to the reference's row widths; fringe becomes the crown cap; a side/quarter `lock` covers the near side of the head | 0.8652 | 0.8210 | 29.33 | +2.1% | front: bob. side: the face vanished | unchanged |
| 3 | hair no longer counts as an occluder (the lock's bounding box had hidden the skull in profile) | 0.8652 | 0.8459 | 29.33 | +2.1% | bob in all three views | unchanged |
| 4 | narrower crown, fringe edge lowered toward the brows, side back edge pulled in | **0.8680** | **0.8480** | **29.41** | **+2.1%** | bob in all three views; no parting, ears show over the hair | unchanged |

Row 4 is final. Both strict xfails now pass and their markers are removed; side palette
(93.38) and side shoulder/head (−0.7%) are recorded for Task 10b, which adds those gates.

**Reductions accepted:** the parting is not drawn — the fringe is one swept cap with a
shadow sliver along its edge rather than a parted fringe with separate locks. The ears
draw over the hair in front and quarter, because they sit on the face layers above
`back_hair` and a front-hair curtain over them would cross the eye line; the reference
hides them. No hand detail was reduced: the hand keeps its palm, thumb and four fingers
and sasha's parameters reproduce it exactly.

## Task 10b — hands per view

| # | Change | front IoU | side IoU | front palette | side palette | Hands read |
|---|---|---|---|---|---|---|
| 0 | Task 10 final: one open palm in every view, on `body_base` | 0.8680 | 0.8480 | 29.41 | 93.38 | front: fists half under the cuff; side: near hand hidden |
| 1 | front edge-on blob plus thumb; open palm for side and quarter, hung 0.08 lower so it starts below the cuff; hand on the `exposed` hint | **0.8719** | **0.8480** | **28.79** | **92.79** | front: narrow edge-on hands below the cuff, thumb on the near face; side: the near open palm hangs over the blazer hem, with the thumb forward and four fingers; quarter: open palms below the cuffs |

**How exposed skin crosses the body/garment boundary.** Hands now carry
`layer_hint: "exposed"`. Every exposed stroke, whatever its role or weight, lands on
`garment_base` with the garment fills. Its depth then decides whether it draws in front of
a garment, and its shadow seams sort with their palm rather than above every fill. This was
corrected in review, after the seams had first gone to `garment_shadow`. Depths equal to
float precision tie, and authored order breaks the tie. The existing order bias still lets the garment at the same
depth cover it, which keeps the cuff over the wrist. In profile the near hand (depth
−0.79) therefore sorts above the blazer body (key 0.79 against 0.20) and survives
occlusion. The far hand (+0.79) sorts below every garment and stays hidden.

This rule beat the alternatives because it adds no special case and no view test:
- A near-hand `layer_hint` switch, or a compositor rule keyed on "side" and "near", would
  have to define "near".
- A garment occlusion exception would leave the hand under the blazer in the draw order.

Any skin a garment would wrongly cover can opt in with one key: a bare forearm under a
rolled sleeve, a neck in front of a collar, a knee below a skirt. The hand also had to
hang below the sleeve's round cap. Before that, 67% of the palm's bounding box lay inside
the near sleeve's, so occlusion hid it in profile, and in front the hands read as fists.

**Quarter** keeps the open palm. At 45° a hand at the thigh shows more palm than edge, the
fingers read in the render, and the hand parameters stay visible there. An edge-on quarter
hand was not tried.
