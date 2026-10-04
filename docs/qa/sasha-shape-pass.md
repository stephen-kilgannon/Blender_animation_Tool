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

## Carried to Phase 5

- The `trousers_slim` seat panel's `hem_flare` 0.8 is tuned on sasha; syndicate also wears `trousers_slim`, so its migration to the draw engine must re-check it or override it per character.
