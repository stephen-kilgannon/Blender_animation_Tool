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
