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
