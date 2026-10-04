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

## Limit (rows 1-4)

No row both matches the measured drop (0.035) and holds front IoU: every 0.01 of drop costs about 0.006 front IoU,
because the render's neck is about 0.24 head longer than the reference's. Row 4 (0.025, 0.125 head) is the largest
passing drop with the narrower sleeves.

Two shapes the tunables cannot fix:

- The round sleeve head is centred on the shoulder joint, where the panel's top edge ends, so it always stands about
  one sleeve radius above that edge: a notch between collar slope and sleeve head.
- In profile the panel is drawn from its outer edges only, which start at the shoulder joint, so the collar point
  does not reach the neck in side view; the jacket top drops with the shoulder and the bare neck lengthens.

Both, and the neck length (`neck_frac`), are geometry or anatomy changes outside this task's tuning set.

## Fix round 1: collar rise

Ruling: the slope starts above the neck joint (a panel `collar_rise`, in head units, on shoulder-origin panels and
in profile) instead of the shoulder dropping below it; `neck_frac` stays. Sleeve heads are flat and must not rise
above their panel's top edge at the same screen-x (0.01 head tolerance), which needs the panel to span the sleeve
head, so the blazer's `shoulder_slope` comes down from 0.30.

### Measurement 2

Same width-profile method on `front.jpeg`; the render's neck joint row is the baseline render's shoulder shelf
(drop 0), the first row at full width: row 119 (40 px at 118 -> 123 px at 119).

- reference neck base row 95, tip row 110.
- `collar_rise` = (119 - 95) / 85.3 = **0.281 head**.
- reference tip = (119 - 110) / 85.3 = 0.105 head *above* the render's neck joint, i.e. `shoulder_drop_frac`
  -0.021.

The side-view occlusion pass hides a path when 80 % of its bounding box sits under a later fill; the neck column
is 0.34 head tall, so a rise above about 0.27 hides the whole neck in profile and the head floats (row 5). Rise
0.25 keeps the top 0.09 head of the neck.

### Rows

| # | Change | front IoU | side IoU | front palette | side palette | notes |
|---|--------|-----------|----------|---------------|--------------|-------|
| 5 | `collar_rise` 0.28 on blazer, shirt_v, shirt_collar, field_vest; drop 0; sleeve heads flat, `girth_a` 0.18 (arm 0.17, `cap_a` flat); blazer `shoulder_slope` 0.08 | 0.8766 | 0.8596 | 31.62 | 33.18 | **fails** side `shoulder_over_head` 1.115. Front and quarter: one slope from a raised collar to the sleeve, short neck like the reference. Side: neck culled by occlusion (head floats), and the torso is 89 px deep vs 70 because `shoulder_slope` also sets the profile's shoulder depth |
| 6 | rise 0.25; blazer `shoulder_slope` 0.12 | 0.8744 | 0.8730 | 35.95 | 33.38 | **fails** side `shoulder_over_head` 1.064: the shoulder corner (half-depth 0.498) is deeper than the armpit (0.45). Neck back in profile, short. Quarter: far sleeve shows a small square step at the panel corner |
| 7 | blazer `shoulder_slope` 0.19; sleeve `girth_a` 0.14 (arm 0.13) | 0.8697 | 0.8732 | 31.63 | 33.63 | **fails** side `shoulder_over_head` 0.994 (limit 0.984): the torso is full depth from 0.235 of height down, inside the 0.16-0.26 band |
| 8 | drop 0.03 | 0.8511 | 0.8760 | 35.96 | 33.20 | **stop**: all gates pass. Front and quarter: one line from the raised collar to the sleeve, no notch, no puff; the sleeve head ends in a short flat, squared tip (about 0.13 head) rather than a rounded one. Side: neck shorter than baseline, jacket top a broad sloped trapezoid. No skin past a sleeve |

Final: `collar_rise` 0.25 (four panels), `shoulder_drop_frac` 0.03, blazer `shoulder_slope` 0.19, sleeve heads
flat with `girth_a` 0.14, arm upper `girth_a` 0.13.

### Limit (rows 5-8)

One `shoulder_slope` sets both the front shoulder width and the profile's shoulder depth. Front and quarter need it
at or below about 0.19 (with 0.14 sleeves) so the panel spans the sleeve head; the side band needs the profile's
shoulder corner shallower than the armpit, which only happens near the baseline's 0.30. Row 8 resolves the conflict
by dropping the shoulder below the band (drop 0.03, against the measured -0.021), which costs front IoU (0.8511,
gate 0.85). Narrower sleeves widen the window only at 0.10, which makes the upper arm thinner than the forearm. A
profile-only shoulder depth, separate from `shoulder_slope`, would remove the conflict; that is Python outside this
round's tuning set.

## Fix round 2: field vest neckline

The field look is not Tier B gated; office numbers must not move. `field_vest`'s rise 0.25 pulled its narrow opening
(`open_front` 0.04) into a peak up to the chin.

| # | Change | front IoU | side IoU | front palette | side palette | notes |
|---|--------|-----------|----------|---------------|--------------|-------|
| 9 | field only: `field_vest` `collar_rise` 0.25 -> 0.03, `shirt_collar` `collar_rise` 0.25 -> 0 | 0.8511 | 0.8760 | 35.96 | 33.20 | office unchanged. Three builds: vest rise 0 alone exposed the shirt_collar panel's own 0.25 peak as a pale tent to the chin (shirt_collar is worn only in the field look); shirt at 0 too opened the neck in front and quarter but left the side vest top at the dropped shoulder with the collar band floating; vest 0.03 closes the profile at the neck base. Final: front and quarter read as a vest with an open neck at the neck base and gently sloped shoulders, shirt collar corners showing; side vest top at the neck base, neck about baseline length. No-puff test still green for the shirt_collar sleeves |

## Task 3: shirt collar band

**No change.** Within `width`, `rise` and `wrap`, the band can't give the reference's shirt-collar read, so `rise` was
not added (YAGNI). Checked at f4a9661 against `front.jpeg`, using two throwaway builds that were then reverted and
rebuilt.

What the committed renders show: the band (`at` neck, width 0.05, wrap 0.60) can't be seen in any view. It spans
v 4.635 to 4.685 (head units, neck joint 4.66), but the shirt and jacket panels now rise to 4.91, and in front and
quarter their collar points meet at the centre top. The band sorts under them (depth 0, order 1, against the
jacket's order 4).

| # | Change (throwaway) | front IoU | side IoU | front palette | side palette | notes |
|---|--------------------|-----------|----------|---------------|--------------|-------|
| 10 | temporary `rise` 0.22, width 0.08, wrap 1.0 | not measured | | | | front and quarter: only two pale tips show, one outside each side of the neck column, where the panels slope away. The sagging centre (4.73) sinks under the panels' centre peak. It reads as wings, not a collar |
| 11 | temporary `rise` 0.28, width 0.06, wrap 0.2 | 0.8520 | 0.8775 | 35.88 | 32.18 | gates hold. Front and quarter: a flat, outlined pale bar sits over the jacket peak just under the chin. It is wider than the neck column (±0.225 against ±0.184), leaves a 0.04-head neck stub and has no V. It reads as a neck brace, not a shirt collar. Side: a thin pale strip on top of the jacket |

Why no tuning within the brief helps:
- The reference collar is an open V, with neck skin between two points that spread over the lapels. The panels
  close at the centre top, so a band with `wrap` sag hides its centre under them. Without sag it becomes a bar
  above them. `open_front` and the panel neckline are outside this task.
- The band's horizontal extent comes from the `neck` joint girth (half 0.225), and the drawn neck tube is narrower
  (`girth_a` 0.52, half 0.184). The band always overhangs the neck, and none of `width`, `rise` or `wrap` controls
  that.
- The band and the shirt panel are the same colour (`shirt`), so wherever the band lies over the shirt, its edge
  stroke is the only thing that separates them.

Office numbers are unchanged: front IoU 0.8511, side 0.8760, front palette 35.96, side palette 33.20.
