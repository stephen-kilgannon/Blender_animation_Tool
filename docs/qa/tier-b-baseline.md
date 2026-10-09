# Tier B — Baseline and Derived Thresholds

Measured 2026-10-03 against `characters/sasha/front.jpeg`, height-normalised to 512px. The
background is keyed from each image's own border (tolerance 28): renders sit on the flat
grey `#7C7C7C` (linear 0.2) and the reference on `#7A7B76`, so no single hex keys both.

The baseline render is the first draw-engine build of sasha (commit `d91d81e`, after the
world-background fix). Before that fix every render sat on Blender's default `#3F3F3F`
world, within keying tolerance of the navy suit, so earlier numbers are not comparable.

## Measurements

| Quantity | Value |
|---|---|
| Upper bound — reference against itself | 1.0000 |
| Lower bound — sasha reference vs trevor reference | 0.5704 |
| Highest unrelated humanoid — sasha reference vs lynx reference | 0.8476 |
| Other unrelated humanoids — neil / auditor / steve | 0.8056 / 0.7780 / 0.5663 |
| Baseline — `turnaround_office_front.png` | 0.3828 |
| Baseline — `silhouette_office_front.png` | 0.4561 |
| Legacy (master) `turnaround_office_front.png`, for context | 0.3079 |

| Proportion ratio | Reference | Current render |
|---|---|---|
| head_count | 5.651 | 7.775 |
| shoulder_over_head | 1.487 | 0.990 |
| waist_over_shoulder | 1.235 | 0.278 |
| height_over_width | 3.363 (3.111 before the speck fix) | 1.944 |

| Palette distance | Value |
|---|---|
| Current `turnaround_office_front.png` vs reference | 108.42 |
| Reference against itself | 0.00 |

**Speck fix (same day).** The reference JPEGs carry a detached watermark in the bottom-right
corner (about 0.2% of the figure's area). It widened the reference bounding box and shifted
every comparison sideways, so `load_mask` now keeps only components of at least 1% of the
largest. The reference-vs-reference bounds above are re-measured with it; the baseline
render rows were measured before it (that render has since been rebuilt), and the render
mask is a single component, so only the reference side of those rows moved.

The baseline render is clipped top and bottom by a camera sized from stale bounds, which
depresses every number above; that is a Task 11 pipeline fix, not a threshold input.

## Derived thresholds

| Metric | Threshold | Derivation |
|---|---|---|
| `silhouette_iou` | 0.85 | midpoint(0.3828, 1.0) = 0.69, but that would pass lynx (0.8476) as sasha; floored above the highest unrelated humanoid and rounded up to two places |
| proportion ratios | ±12% of the reference | the measurement method's own repeatability under a ±1px band shift |
| `palette_distance` | 54.21 | midpoint(108.42, 0.0) in RGB euclidean units |

The plan floored IoU above sasha-vs-trevor only. Measuring every reference showed lynx and
neil sit far closer to sasha's silhouette than trevor, so the floor uses the highest
unrelated humanoid — the plan's own reason for the floor ("or it would pass a wrong
character") requires it. The three `reference_mockup.jpeg` characters key poorly (0.19) and
are not humanoid front views, so they do not enter the floor.

Thresholds are revisited once — at the end of Phase 3, when side and quarter views exist and
the metric has three views of evidence rather than one. They are not adjusted to make a
failing render pass.

## Revision — end of Phase 3

Three views of evidence rather than one. A threshold sits one measured noise floor below the
achieved value and above the highest unrelated humanoid, and is held rather than lowered
where that rule would put it below the Phase 2 figure.

**The noise floor is measured by stroke weight, not by shifting.** The plan specified a
±2px horizontal shift. `normalise_height` crops to the figure's bounding box, so a shift is
invisible to the metric and measured exactly 0.0 in both views. A render's real variation
is line weight, so the floor is the largest IoU drop from eroding or dilating the render's
mask by 1–2px (`scipy.ndimage`).

| Metric | Phase 2 threshold | Achieved | Noise floor (±1–2px stroke) | Highest unrelated humanoid | Phase 3 threshold |
|---|---|---|---|---|---|
| front `silhouette_iou` | 0.85 | 0.8555 | 0.0092 | 0.8476 (lynx) | **0.85, held** |
| side `silhouette_iou` | — | 0.8471 | 0.0069 | 0.7207 (neil) | **0.84** |
| front `palette_distance` | 54.21 | 87.31 | — | — | 54.21, held; strict xfail (hair) |
| side `palette_distance` | — | 90.41 | — | — | not gated (hair) |
| proportion ratios | ±12% | front shoulder/head +15.2%, side +14.6% | — | — | ±12%, held; strict xfail (hair) |

The side figures against sasha's `side.jpeg`: trevor 0.7170, neil 0.7207, lynx 0.7166,
steve 0.5092. Side references are much less alike than front ones (lynx sits at 0.8476 in
front), so the side gate is the more discriminating of the two.

Front: 0.8555 − 0.0092 = 0.8463 falls below the Phase 2 gate, so the gate holds at 0.85. That
leaves the front 0.0055 of headroom, less than its noise floor, and the gate should be
expected to wobble with stroke-weight changes. Side: 0.8471 − 0.0069 = 0.8402, rounded to
**0.84**.

Quarter view has **no reference image** and therefore no IoU threshold. It is gated by the
objective interpolation checks in `tests/test_draw_quarter.py` plus Tier C.

**Hair-dependent gates stay deferred.** Side palette distance (90.41) and side
shoulder/head (+14.6%) miss for the same reason as front: the reference's second colour and
its head width are the bob. Adding failing side gates now would duplicate the front's
xfails, so they are recorded here and added with hair in Phase 4.

**No threshold in this table was lowered to make a render pass.** The front IoU gate was
held at 0.85 even though the noise-floor rule alone would have set it to 0.84.

## Revision — Phase 4 hair (Task 10)

Hair landed as a part list on `back_hair` / `front_hair`. Measured on the final render:

| Metric | Gate | Before hair | With hair |
|---|---|---|---|
| front `silhouette_iou` | 0.85 | 0.8560 | 0.8680 |
| side `silhouette_iou` | 0.84 | 0.8471 | 0.8480 |
| front `palette_distance` | 54.21 | 96.38 | 29.41 |
| front shoulder/head | ±12% | +15.2% | +2.1% |
| side `palette_distance` | not gated | 90.03 | 93.38 |
| side shoulder/head | not gated | +14.6% | −0.7% |

The two front strict xfails pass and their markers are removed. Side palette and side
proportions stay ungated until Task 10b. No threshold was changed.

## Revision — Phase 4

Task 10b adds the two side gates the end-of-Phase-3 revision deferred, at the **same
thresholds** as front (palette 54.21, proportions ±12%). Measured on the Task 10 render:

| Metric | Gate | front | side |
|---|---|---|---|
| `silhouette_iou` | 0.85 front / 0.84 side | 0.8680 | 0.8480 |
| `palette_distance` | 54.21 | 29.41 — live | 93.38 — **strict xfail** |
| head_count | not gated in either view | +1.0% | −6.9% |
| shoulder_over_head | ±12% | +2.1% — live | −0.7% — **live** |
| waist_over_shoulder | ±12% | −10.4% — live | −3.1% — **live** |
| height_over_width | ±12% front only | −2.5% — live | −1.5% — not gated |

**Which side ratios are gated.** In profile a row's width is the figure's depth.
`shoulder_over_head` (chest depth against head-and-bob depth) and `waist_over_shoulder`
(hip-and-hem depth against chest depth) compare depths within the body, so both are gated.
`height_over_width` is not: its bounding width is set by the chest front (rows 0.29–0.37) and
the hem back (0.49–0.60) on different rows, so in profile it measures lean, which side IoU
already covers. `head_count` stays ungated in both views, as front has it.

**Superseded in Phase 4.5:** the side palette xfail described below was lifted by the colour-paired metric; see
"Revision — Phase 4.5 (palette pairing)" at the end of this file.

**Why side palette stays xfail.** The metric pairs the five k-means clusters by size rank.
The side render has four flat colours (suit 65.5%, hair 17.4%, line 8.8%, skin 6.4%) plus an
anti-aliasing cluster (1.8%). The reference's ranks are suit 46.6%, **suit shading 16.7%**,
hair 15.0%, black line 12.4%, skin 9.2%. Render skin is paired with reference black, and the
anti-aliasing cluster with reference skin. Together those two pairs make up most of the
distance. Front passes because the shirt gives the render a fifth real colour.

The brief allowed hair or palette iteration. Both were tried by recolouring the render's own
pixels, which is exact for a flat fill and needs no rebuild:

| Change (simulated on the render) | front | side |
|---|---|---|
| none | 29.41 | 93.38 |
| hair `#2C2620` (toward the reference's hair) | 95.76 | 97.26 |
| hair `#33291F` | 96.32 | 92.33 |
| hair `#382A1E` | 96.39 | 92.41 |
| back 30% / 45% / 60% of the side hair as `hair.shadow` | — | 92.68 / 94.69 / 95.01 |
| back 30% of the side suit as `suit.shadow` | — | **23.72** |

No hair or palette value fixes the ranking. Any darker hair breaks the front, by 66 points.
The one change that passes is suit shading over about a fifth of the suit in profile. That
is a garment-shading feature, not a registry value, so the gate is a strict xfail that names
it. No threshold was changed.

**After the Task 10b hands** (edge-on front hand, near hand over the blazer in profile):
front IoU 0.8719, side IoU 0.8480, front palette 28.79, side palette 92.79 (still a strict
xfail), and front height/width +2.5% (from −2.5%). The other proportion ratios are
unchanged. After the review fix (every exposed stroke on the fill's layer, depth ties broken
by authored order), front palette is 28.80 and side palette 92.16; the other values hold.


## Revision — Phase 4.5 (palette pairing)

**Defect.** `palette_distance` clustered both images into five colours, sorted each set by cluster size and
averaged the distance between equal ranks (Phase 2 finding 6). Two clusters of similar area swap rank on tiny
changes, so sasha's front flipped between about 40 and about 97 (rows 35-36, 39). Rendering with the old colours
gave the same 97.55, so the colours were not the cause.

**Fix.** The two cluster sets are paired by minimum total colour distance
(`scipy.optimize.linear_sum_assignment`); the score is the mean distance over matched pairs, in the same RGB
euclidean units. It is deterministic and cannot exceed the rank-paired score.

**Threshold.** The old 54.21 was `midpoint(108.42, 0.0)` from a Phase 2 render that no longer exists. Re-derivation
attempted the same way, anchored on the closest unrelated humanoid front reference against sasha's `front.jpeg`:

| Anchor (`<name>/front.jpeg` vs sasha) | distance |
|---|---|
| trevor | 41.11 |
| neil | 38.11 |
| lynx | 30.73 |
| auditor | 50.14 |

A halved-anchor threshold of `round(30.73 / 2, 2) = 15.36` was tried and rejected (Ruling R10). (Rank pairing scored trevor, neil, lynx, auditor 58.08 / 42.50 / 43.16 / 124.66.)

Sasha's renders measured against every reference under the new metric:

| front render vs reference of | sasha | neil | lynx | auditor | steve | trevor |
|---|---|---|---|---|---|---|
| distance | 36.25 | 34.75 | 45.11 | 46.58 | 53.27 | 59.77 |

| side render vs reference of | sasha | trevor | lynx | neil | steve |
|---|---|---|---|---|---|
| distance | 33.56 | 28.38 | 41.76 | 50.21 | 75.26 |

The five-cluster palette cannot discriminate same-style characters: the front render is nearer neil's reference and the side nearer trevor's. No anchor drawn from other characters gives a meaningful gate, so the halving rule is invalid.

**Final threshold: `PALETTE_DISTANCE_MAX = 54.21`**, the original midpoint(108.42, 0), kept as a provisional gross-error ceiling. Optimal pairing never scores above rank pairing on the same clusters, so it is no stricter than before. It catches a wrong-coloured or missing garment or hair, not shade nuance; silhouette IoU carries discrimination. Open question for the human in Phase 5: a stronger palette metric, e.g. per-role colour checks.

**Sasha numbers.**

| | rank pairing (before) | colour pairing (after) | gate |
|---|---|---|---|
| front palette | 97.55 | 36.25 | 54.21 |
| side palette | 89.14 | 33.56 | 54.21 |

Three runs each: before 97.545 / 97.545 / 97.545 and 89.144 / 89.144 / 89.144; after 36.2524 / 36.2524 / 36.2524
and 33.5616 / 33.5616 / 33.5616. The metric was always deterministic for a fixed render; the instability was in
the render-to-render response (cluster rank swap), which pairing by colour removes.

**Outcome.** Both sasha palettes pass 54.21. The side strict xfail is removed.

## Revision — Phase 4.5 (final numbers)

Measured on the clean `build_all.py` at the end of Phase 4.5 (0 tracebacks, 12 PNGs per character, 18 for sasha;
1698 passed, 0 failed, 0 xfailed; Tier A and B 51 passed):

| Metric | Gate | Phase 4 end | Phase 4.5 end |
|---|---|---|---|
| Front IoU | 0.85 | 0.8718 | 0.8610 |
| Side IoU | 0.84 | 0.8479 | 0.8634 |
| Front palette (colour-paired) | 54.21 | 37.50 (rank-paired) | 35.95 |
| Side palette (colour-paired) | 54.21 | 92.16 (strict xfail, rank-paired) | 33.26 |
| Front shoulder/head | ±12% | +2.1% | +2.1% (1.5185 vs 1.4868) |
| Front waist/shoulder | ±12% | -10.4% | -8.1% |
| Front height/width | ±12% | -2.5% | +2.5% |
| Side shoulder/head | ±12% | -0.7% | -0.7% |
| Side waist/shoulder | ±12% | -3.1% | +1.4% |

The palette numbers before and after are on different metrics (rank pairing, then colour pairing), so the change
from 92.16 to 33.26 is mostly the metric fix, not a colour improvement. See the palette-pairing revision above.

**IoU gates are not raised.** Front headroom is 0.0110 and side headroom is 0.0234 against a noise floor of 0.0092.
The front gap is only 1.2 noise floors, and the front IoU fell 0.011 over the phase as the side rose, so raising it
would leave no margin. The side gap clears two noise floors, but the side gain came from shape work that Tier C did
not confirm (see `docs/qa/derived-views-decision.md`, "Phase 4.5 re-score"), so the gate stays at 0.84 until a
later pass shows it holds.

**The palette gate is a gross-error ceiling only.** It catches a wrong-coloured or missing garment or hair. It does
not discriminate same-style characters (the front render sits nearer neil's reference and the side nearer
trevor's). Front palette history on this metric and the old one: 37.50 at Phase 4 end, 28.19 after Task 2, 36.68 after Task 3, 40.33 after Task 4, then 97.55 on the old metric with the same colours (a k-means rank swap), then 36.25 on the new one. A
stronger metric (per-role colour checks) is an open question for Phase 5.

## Revision — Phase 5 Task 1 (per-role colour gate)

`palette_distance` stays as the 54.21 gross-error ceiling. A second gate, `role_colour_distances`
(`pipeline/qa/reference_metrics.py`), labels each rendered pixel with its nearest palette role (within `tol` 24),
erodes each role's region twice, and reports, for every role covering at least `ROLE_MIN_FRACTION` (2%) of the
figure, the RGB euclidean distance between the role's hex and the median reference pixel under that region.

**Precondition (colour management).** On sasha's `turnaround_office_front.png`, 99.0% of figure pixels sit within
24 of some role's hex and 86.2% within 3; every large role (`skin`, `hair`, `suit`, `shirt`, `line`) has median
error 0. Classification is sound, so the distances mean what they say.

**Anchors** (sasha's office front render, worst role per reference):

| Reference | skin | hair | suit | shirt | worst |
|---|---|---|---|---|---|
| sasha | 22.8 | 15.8 | 9.8 | 41.7 | **41.74** (shirt) |
| auditor | — | — | 63.8 | 151.9 | **151.90** (shirt) — closest unrelated |
| steve | 164.0 | — | 79.5 | 133.1 | 164.0 (skin) |
| trevor | 44.1 | — | 15.4 | 218.6 | 218.6 (shirt) |
| neil | 25.5 | — | 15.9 | 224.4 | 224.4 (shirt) |
| lynx | 31.2 | — | 20.2 | 304.9 | 304.9 (shirt) |

The field look against sasha's (office) reference scores `shirt` 256.5, as it should: the reference shows the office
outfit, so the gate reads each character's first look only. `silhouette_*.png` renders are flat fills with no role
colours and return no roles.

**Threshold: `ROLE_COLOUR_MAX = 96.8`** = `round(midpoint(41.74, 151.90), 1)`, the same midpoint-of-anchors method as
the original palette gate. It sits 55 above sasha's worst role and 55 below the closest unrelated reference.
Sasha's worst role (41.7) is under the errata's stop line of 60. Verified to fail: at 40.0 the gate fails sasha on
`shirt` 41.7. Only the four large roles discriminate; `suit` is 15–20 against trevor, neil and lynx (all dark
jackets), so `shirt` and `skin` carry the signal.

The gate runs on every character with a front reference. cryptolocker, enforcer and syndicate now have one, cropped
from their shared model sheet (revision below, 2026-10-10).

## Revision — Phase 5 final review (2026-10-09): side anchors after the mirror

Commit 3ef6155 mirrors the side references of trevor, neil and lynx (`SIDE_FACES_RIGHT`) so every profile faces
screen-left, as the engine draws it. The Phase 3 side derivation above took its "highest unrelated humanoid" anchor
(0.7207, neil) from references that faced the other way, so that anchor, and the claim that the side gate is "the more
discriminating of the two", no longer hold. Re-measured with every right-facing reference mirrored, on the current
renders (sasha `turnaround_office_side.png`, trevor `turnaround_default_side.png`):

| side reference vs side reference | IoU |
|---|---|
| sasha – trevor | 0.8338 |
| sasha – neil | 0.8247 |
| sasha – lynx | 0.7912 |
| trevor – neil | **0.8609** |
| trevor – lynx | 0.8044 |
| neil – lynx | 0.8072 |
| steve – any of the four | 0.5092 – 0.5569 |

| side render vs side reference of | sasha | trevor | neil | lynx | steve |
|---|---|---|---|---|---|
| sasha render | **0.8760** | 0.8183 | 0.8002 | 0.7642 | 0.5096 |
| trevor render | 0.8203 | **0.8725** | 0.8312 | 0.8016 | 0.5403 |

Two different characters' side references (trevor and neil) score 0.8609 against each other, above the 0.84 gate,
and trevor's render, checked against neil's reference, falls only 0.009 short of the gate (0.8312). (The final review measured trevor–neil
at 0.850; this table, taken with `load_mask` + `normalise_height` exactly as `silhouette_iou` does and checked against
`silhouette_iou` for the render rows, gives 0.8609.) **Side IoU 0.84 is a regression floor, not an identity gate:** it
catches a profile that has lost its shape, not one that has taken another character's.

The front gate is the one that discriminates, for trevor at least:

| front render vs front reference of | sasha | trevor | neil | lynx | steve | auditor |
|---|---|---|---|---|---|---|
| sasha render | **0.8511** | 0.5357 | 0.7502 | 0.7821 | 0.5689 | 0.7365 |
| trevor render | 0.5961 | **0.8950** | 0.5695 | 0.6019 | 0.3952 | 0.6118 |

Trevor's closest unrelated front reference is auditor at 0.6118, 0.28 below his own. The front gate is not
discriminating everywhere: neil's and lynx's front references score 0.8725 against each other and sasha's and lynx's
0.8476, so for neil and lynx (Tasks 4 and 5) neither silhouette gate separates the pair, and identity rests on
`role_colour_distances` and Tier C.

**No threshold changes.** `SILHOUETTE_IOU_MIN` stays 0.85 and `SIDE_IOU_MIN` 0.84; only their meaning is restated.


## Revision � Phase 5 Task P2 (2026-10-10): flat renders keyed tightly

`load_mask` keyed every image with `tol` 28 against the colour read from its border. The render background (#7C7C7C)
sits inside that band, so any fill within 28 of it (trevor's reference tee #6B6C66, auditor's #8A8A7A and #7A7A7A,
steve's #8B8B7A) was keyed out of the mask and silently dropped by `role_colour_distances`.

**Rule.** An image is *flat* when it is not a JPEG (PIL's detected format, not the extension) and every border pixel
is within `FLAT_BORDER_NOISE` = 1 of the border median. A flat image is keyed at `FLAT_TOLERANCE` = 1; everything else
keeps `REFERENCE_TOLERANCE` = 28. An explicit `tol` still overrides. The reference images have border noise of 2 to 25
(steve's front is the cleanest at 2), so a pure border rule at 1 clears all 21 measured reference images and the JPEG
test is a second guard.

**Tolerance, measured.** All 30 sasha and trevor renders have a two-value border (124/123, dither) and no pixel more
than 8 px from the figure deviates from the background by more than 1. Keying above 1 therefore removes the whole
background; 94 to 100% of the pixels with deviation 2..28 lie within 3 px of the figure (the anti-aliased edge), which
the old band cut off. A tolerance of 2 would also key out auditor's #7A7A7A (2 off #7C7C7C), which the fix exists to
keep, so 1 is the largest tolerance that serves the purpose.

**Effect on the same renders (before = tol 28, after = tol 1):**

| Metric | Gate | sasha before | sasha after (mask only) | trevor before | trevor after |
|---|---|---|---|---|---|
| front IoU | 0.85 | 0.8511 | **0.8497 (fails)** | 0.8880 | 0.8887 |
| side IoU | 0.84 | 0.8760 | 0.8773 | 0.8706 | 0.8763 |
| front palette | 54.21 | 35.96 | 46.60 | 13.43 | 11.30 |
| side palette | 54.21 | 33.20 | 38.39 | 14.67 | 22.96 |
| front shoulder/head, waist/shoulder, height/width | �12% | 1.3765 / 1.2556 / 3.4479 | 1.3742 / 1.2768 / 3.4192 | 2.381 / 1.0467 / 2.641 | 2.352 / 1.0698 / 2.632 |
| side shoulder/head, waist/shoulder | �12% | 0.9745 / 1.0327 | 0.9625 / 1.0455 | 1.1905 / 1.0867 | 1.1783 / 1.0855 |
| roles (skin / hair / suit / shirt / trousers) | 96.8 | 22.8 / 15.8 / 9.8 / 41.7 | 23.6 / 15.8 / 9.8 / 41.7 | 28.1 / � / 11.7 / 16.1 / 20.7 | unchanged |

Reference proportions are unchanged (JPEG path). The mask change alone took sasha's front IoU 0.0003 under the gate.
Sasha's front IoU against flat tolerance 1 / 2 / 3 / 4 / 6 / 10 / 28: 0.8497 / 0.8501 / 0.8503 / 0.8507 / 0.8512 /
0.8506 / 0.8511.

**Forced tweak (sasha only).** Thresholds did not change. The human ruling kept the 0.85 gate and the corrected mask
and allowed a sasha-only value change in `registry/characters/sasha.json`. The row bands where the render exceeds the
reference are the legs (rows 288 to 416 of 512: render width 133 / 101 / 91 / 81 against 110 / 79 / 69 / 69).
Candidates (front IoU; side stayed at 0.8773 throughout):

| Candidate (anatomy values) | Front IoU |
|---|---|
| none (mask only) | 0.8497 |
| `knee_x` 0.324, `ankle_x` 0.36, `crotch_x` 0.305 (legs closer) | 0.8473 |
| `knee_x` 0.364, `ankle_x` 0.40, `crotch_x` 0.345 (legs apart) | 0.8493 |
| `leg_w` 0.22 | 0.8497 |
| `hip_hw` 0.55 | 0.8456 |
| `girths.knee` front 0.088 | 0.8497 |
| `girths.ankle` front 0.078 | 0.8572 |
| `girths.knee` 0.093 and `girths.ankle` 0.082 | 0.8538 |
| **`girths.ankle` front 0.082 (was 0.087)** | **0.8538** |
| `girths.ankle` front 0.080 | 0.8556 |

Chosen: `anatomy.girths.ankle[0]` 0.087 to 0.082, the smallest change that reaches 0.852. The ankle's front half-width
sets the trouser hem; the render changes only in the lower legs (pixel rows 619 to 915 of 1024), where the hem and
cuffs get about 6% narrower, and nothing else is visibly different. The side depth is untouched. Her `office_front`,
`office_quarter`, `field_front` and `field_quarter` goldens changed (regenerated on purpose); her side and emotion
goldens did not. No wardrobe or shared file changed.

**After the tweak (fresh build, 0 tracebacks):**

| Metric | Gate | sasha |
|---|---|---|
| front IoU | 0.85 | **0.8538** (margin 0.0038) |
| side IoU | 0.84 | 0.8773 |
| front / side palette | 54.21 | 46.55 / 38.39 |
| front shoulder/head, waist/shoulder, height/width vs reference | �12% | 1.3742 / 1.2768 / 3.4192 vs 1.4868 / 1.2345 / 3.3627 |
| roles | 96.8 | skin 23.6, hair 15.8, suit 9.8, shirt 41.7 |

**Her front margin (0.0038) is still below the metric's ~0.009 noise floor**: the gate passes, but a change of one or
two pixels of stroke can drop it again.

**Anchors re-run on the current renders (sasha office, trevor default):**

| front render vs front reference of | sasha | trevor | neil | lynx | steve | auditor |
|---|---|---|---|---|---|---|
| sasha render | **0.8538** | 0.5428 | 0.7512 | 0.7857 | 0.5743 | 0.7434 |
| trevor render | 0.6113 | **0.8887** | 0.5811 | 0.6168 | 0.3996 | 0.6222 |

| side render vs side reference of | sasha | trevor | neil | lynx | steve |
|---|---|---|---|---|---|
| sasha render | **0.8773** | 0.8247 | 0.8010 | 0.7691 | 0.5200 |
| trevor render | 0.8316 | **0.8763** | 0.8425 | 0.8021 | 0.5438 |

Sasha's worst role against each reference (gate 96.8): sasha 41.7 (shirt), auditor 151.9, steve 165.2, trevor 216.1,
neil 224.4, lynx 304.9, so the role-gate derivation (midpoint 96.8) is unchanged. Reference-against-reference IoU
values are unchanged (JPEG path).

### P2 fix round 1: the reference is keyed by role, and the render mask drops its edge ring

The review found two problems in the rule above. This round supersedes the rule's mechanics and keeps its tolerance
measurement.

1. **Flat detection is for the render argument only.** Reference figures cropped from the model sheet and pasted on
   flat grey would have passed `_is_flat` and been keyed at 1 (trevor's front pasted on its median grey: mask +8% from
   JPEG noise). Every metric's reference argument (`silhouette_iou`, `palette_distance`, `role_colour_distances`, and
   `proportion_ratios(..., reference=True)`) is now keyed at `REFERENCE_TOLERANCE` 28 through `load_reference_mask`,
   whatever its border; `load_mask` defaults to 28 again.
2. **The render mask no longer includes the anti-aliased ring.** The tol-1 render mask carried an edge ring the tol-28
   reference mask excludes (sasha: 4,640 px, 2.5% of the figure, median #747474), and k-means gave it a cluster:
   sasha's front palette rose from 35.96 to 46.55 (36.23 with a 1-px erosion). `load_render_mask` is now the
   tol-28 mask united with the tol-1 mask minus its outer 1-px ring, so interior near-grey fills (auditor's #7A7A7A
   trousers) survive and the ring is excluded as in the reference.

Measured on the current renders (sasha office, trevor default; sasha with the ankle tweak, trevor with the restored
tee), same renders throughout:

| Metric | Gate | sasha original (tol 28) | sasha mask tol 1 + tweak | sasha fix round 1 | trevor original | trevor mask tol 1 + tee | trevor fix round 1 |
|---|---|---|---|---|---|---|---|
| front IoU | 0.85 | 0.8511 | 0.8538 | **0.8562** | 0.8880 | 0.8887 | 0.8888 |
| side IoU | 0.84 | 0.8760 | 0.8773 | 0.8768 | 0.8706 | 0.8763 | 0.8716 |
| front palette | 54.21 | 35.96 | 46.55 | **32.24** | 13.43 | 11.66 | 10.81 |
| side palette | 54.21 | 33.20 | 38.39 | 34.14 | 14.67 | 23.01 | 14.69 |
| front shoulder/head vs reference | �12% | 1.3765 | 1.3742 | 1.3827 (ref 1.4868) | 2.381 | 2.352 | 2.381 (ref 2.318) |
| front waist/shoulder | �12% | 1.2556 | 1.2768 | 1.2589 (ref 1.2345) | 1.0467 | 1.0698 | 1.0500 (ref 1.0556) |
| front height/width | �12% | 3.4479 | 3.4192 | 3.436 (ref 3.3627) | 2.641 | 2.632 | 2.641 (ref 2.614) |
| side shoulder/head | �12% | 0.9745 | 0.9625 | 0.9684 (ref 0.8792) | 1.1905 | 1.1783 | 1.1811 (ref 1.1618) |
| side waist/shoulder | �12% | 1.0327 | 1.0455 | 1.0392 (ref 1.1298) | 1.0867 | 1.0855 | 1.0867 (ref 1.0759) |
| roles | 96.8 | 22.8 / 15.8 / 9.8 / 41.7 | 23.6 / 15.8 / 9.8 / 41.7 | 22.8 / 15.8 / 9.8 / 41.7 | 28.1 / 11.7 / 16.1 / 20.7 | 28.1 / 11.7 / 44.5 / 20.7 | 28.1 / 11.7 / 44.5 / 20.7 |

The edge ring was most of the mask-only palette jump, so the ankle tweak (kept; human-approved) now buys more margin than
it was sized for: **sasha's front IoU margin is 0.0062**, still below the metric's ~0.009 noise floor. Re-run
anchors (front IoU of the sasha render against sasha / trevor / neil / lynx / steve / auditor):
0.8562 / 0.5389 / 0.7520 / 0.7870 / 0.5700 / 0.7397; trevor render: 0.6069 / 0.8888 / 0.5786 / 0.6128 / 0.3956 /
0.6205. Side IoU, sasha render against sasha / trevor / neil / lynx / steve: 0.8768 / 0.8192 / 0.8005 / 0.7662 /
0.5111; trevor render: 0.8305 / 0.8716 / 0.8440 / 0.8087 / 0.5370. Role anchors are unchanged (auditor 151.9 worst).

## Revision - Phase 5 Task P3 (2026-10-10): front references cropped from the model sheet

`scripts/crop_model_sheet.py` cuts enforcer's, syndicate's and cryptolocker's main figure out of the shared
`reference_mockup.jpeg` (1024x559) and writes it to `characters/<name>/front.png` on a flat #A1A1A1 (161, the
border of trevor's `front.jpeg`), Lanczos-upscaled to a figure at least 640px high. `REFERENCE_FILES` names those PNGs;
the raw sheet is still refused by `measure_proportions`. Thresholds are unchanged. Figures in the source sheet are small
(figure height in source pixels: enforcer 240, syndicate 258, cryptolocker 170) so these references are soft and carry
no detail finer than the sheet; the PNG height is an upscale, not resolution.

Silhouette IoU of each crop (as the "render" argument) against every other front reference, same metric and key as the
gate:

| crop vs reference | sasha | trevor | neil | lynx | steve | auditor | enforcer | syndicate | cryptolocker |
|---|---|---|---|---|---|---|---|---|---|
| enforcer | 0.51 | 0.59 | 0.48 | 0.51 | 0.44 | 0.53 | self | 0.50 | 0.41 |
| syndicate | 0.59 | 0.62 | 0.58 | 0.61 | 0.48 | 0.56 | 0.51 | self | 0.24 |
| cryptolocker | 0.24 | 0.27 | 0.24 | 0.25 | 0.27 | 0.25 | 0.40 | 0.23 | self |

Discrimination: the three crops sit between 0.23 and 0.62 against every unrelated reference, the same band as sasha's and
trevor's cross-IoUs (0.40-0.79), so a front IoU gate with a threshold near 0.85 separates a correct render from an
unrelated figure. Syndicate's nearest unrelated humanoid is trevor at 0.62, enforcer's is trevor at 0.59. What the
low resolution costs is the noise floor: the crops' contours are soft, so expect more IoU noise than sasha's 0.009 and
re-derive each character's threshold from its own best render rather than copying sasha's 0.85. Syndicate's detached
tablet and hand are not in the crop (they float free of the figure), so a render should not draw them.

