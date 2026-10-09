# Girth Depth Calibration

Phase 1 seeded every girth's depth at a ratio of its width, because the front reference
carries no depth information. This document records the measurement that replaced those
seeds.

**Source:** `characters/sasha/side.jpeg`, with `characters/sasha/front.jpeg` for limb ratios
**Script:** `scripts/measure_depth.py`
**Measured:** 2026-10-03

## Method

Key the flat background out of the reference (`load_mask`, which reads the key colour from
the image border; the side art sits on ~`#7A7B76`, not the nominal `#737373`). Take the
maximum row-wise pixel width in each joint's height band and halve it. Convert to head units
by dividing by figure height / 6: the engine's figure is six heads by construction, and the
961px side figure gives a 160px head, the same as the 160px head measured on the front.

A girth is a **body** cross-section, but the outline a reference shows is the costume,
and garments scale girths before they reach the silhouette (the blazer's `hem_flare: 1.00`
doubles the hip; `shoulder_slope: 0.30` takes 30% off the shoulder). Copying the measured
outline into the depth would double-count those multipliers in side view. So each joint is
converted by the rule that matches what draws its outline:

| Rule | Joints | Depth = |
|---|---|---|
| Blazer panel outline | shoulder, armpit, chest, waist, hip | side half-width ÷ the panel's multiplier for that joint (0.70, 1.00, 1.00, 1.05, 2.00) |
| Single limb, same tube in both views | knee, ankle, toe | width × (side ÷ front single-limb half-width) |
| No consumer | crown, head | side half-width directly |

Maximum rather than mean, because the projection formula
`half_extent = sqrt((w·cos a)² + (d·sin a)²)` produces the silhouette half-extent.

| Joint | Width (front-measured) | Depth seeded in Phase 1 | Side half-width measured | Depth set | Ratio set/seeded |
|---|---|---|---|---|---|
| crown | 0.360 | 0.187 | 0.418 | 0.418 | 2.24 |
| head | 0.425 | 0.221 | 0.468 | 0.468 | 2.12 |
| chin | 0.289 | 0.150 | 0.418 (hair) | 0.150 (seed kept) | 1.00 |
| neck | 0.225 | 0.225 | 0.300 (hair, collar) | 0.225 (seed kept) | 1.00 |
| shoulder | 0.665 | 0.279 | 0.396 | 0.566 | 2.03 |
| armpit | 0.560 | 0.235 | 0.450 | 0.450 | 1.91 |
| chest | 0.520 | 0.218 | 0.450 | 0.450 | 2.06 |
| waist | 0.456 | 0.192 | 0.418 | 0.398 | 2.07 |
| hip | 0.303 | 0.145 | 0.465 | 0.233 | 1.61 |
| elbow | 0.094 | 0.094 | — (in front of torso) | 0.094 (seed kept) | 1.00 |
| wrist | 0.070 | 0.070 | — (in front of torso) | 0.070 (seed kept) | 1.00 |
| hand | 0.105 | 0.070 | — (in front of hip) | 0.070 (seed kept) | 1.00 |
| knee | 0.098 | 0.098 | 0.287 (front 0.242) | 0.116 | 1.18 |
| ankle | 0.087 | 0.087 | 0.222 (front 0.173) | 0.112 | 1.29 |
| toe | 0.110 | 0.264 | 0.375 (front 0.185) | 0.223 | 0.84 |

Every Phase 1 torso depth was about half the measured one. The seeded torso was a 0.42
ellipse; sasha in her blazer is about 0.87 deep for her width.

## Bands corrected during measurement

- **`ankle`** moved from the plan's `(0.900, 0.940)` to `(0.880, 0.910)`: below 0.91 the
  band runs into the heel and the shoe's instep, which would have measured the shoe.
- **`elbow`, `wrist` and `hand`** bands were dropped (see below).

The plan's bands follow the reference's landmarks (hem at 0.50, crotch at 0.555), not the
skeleton's joint heights (hip.C solves at 0.585 of figure height, knee at 0.749). Depth is a
property of the drawn anatomy, so the reference's landmarks are the right place to measure.

## Joints the side reference cannot resolve

- **chin** and **neck**: the bob covers the jaw-to-nape line in profile, and the shirt
  collar sits on the neck. The measured widths are hair and collar, not anatomy. Seeds kept
  (chin 0.52 of width, neck circular). The chin girth feeds only the top of the neck tube,
  which the bob will cover once Phase 4 draws hair.
- **elbow**, **wrist** and **hand**: in profile the arm hangs in front of the torso and the
  hand in front of the hip, so no row isolates them. Seeds kept: a forearm section is close
  to circular, which is what the seed says. sasha's own `girths.elbow` and `girths.wrist`
  overrides from Phase 2 are untouched.
- **crown** and **head** include the bob's back volume.

## Per-view blob outlines measured from side.jpeg

Read off the side reference at each part's height band, in head units (160px), relative to
the anchor joint. Side view projects y to screen-u and sasha faces −u, so "forward" is
negative. The figure's axis is column 198, the centre of the neck.

| Part | View | Control points (du, dv in head units) | Measured from |
|---|---|---|---|
| head.skull | side | (−0.05, 0.48) (0.20, 0.42) (0.32, 0.20) (0.32, −0.05) (0.22, −0.30) (0.02, −0.46) (−0.20, −0.49) (−0.38, −0.46) (−0.43, −0.30) (−0.50, −0.15) (−0.44, 0.00) (−0.44, 0.12) (−0.40, 0.25) (−0.28, 0.42) | Face edge from skin pixels: forehead −0.41 at dv +0.20, nose tip −0.50 at −0.15, chin −0.41 at −0.45. The back of the skull is under the bob (hair to +0.40); taken as +0.32, one hair thickness in |
| foot (heel blob) | side | (0.07, −0.36) (0.19, −0.36) (0.165, −0.50) (0.14, −0.57) (0.115, −0.50) | Stiletto behind the ankle: +0.10…+0.18 at the floor, from the ankle's centre (col 208) |
| shoes_heeled (heel blob) | side | (0.08, −0.38) (0.18, −0.38) (0.16, −0.50) (0.14, −0.57) (0.12, −0.50) | Same heel, inside the foot's |
| hand.palm | side | **none** — shared outline kept | See below |

The heel ends in a point, not a flat base: a closed Catmull-Rom spline overshoots a flat
bottom's corners by 0.026 and puts the figure below the floor, but passes exactly through a
tip whose neighbours are symmetric.

**The hand needs no side override.** The plan expected the side hand to be "a narrow wedge,
about 40% of the front outline". The reference says otherwise: the hands hang palm-to-thigh,
so the **front** view sees the hand edge-on (0.16 head units wide, two skin runs: thumb and
fingers) and the **side** view sees the open palm (0.22 wide, four separate fingers at dv
−0.25). The shared outline is already an open palm 0.23 wide with five fingers, which matches
the side reference. If anything it is the front view that draws the wrong hand; that is a
front-view finding outside this phase and is recorded in the iteration log.

Two torso seams take a `views` filter instead of points: the clavicle (shoulder.L to
shoulder.R) and the sternum line project edge-on in profile, as a stray tick, so they list
`["front", "quarter"]`. No primitive reads these girths
  (the skull is a `blob` with its own per-view points), so the values are recorded for
  completeness and have no render effect.

## Neutral archetype girths (Phase 5 Task 2)

`registry/anatomy/humanoid.json` no longer carries sasha's measured widths and girths; her values live in
`registry/characters/sasha.json`. The archetype keeps a neutral figure so a character file missing a key still solves.

Method: each neutral girth width is sasha's Phase 3 girth width scaled by neutral/old-archetype for the `widths` key
that drives that joint; each depth is the new width times sasha's depth/width ratio for that joint. The old archetype
widths are the ones the girths were calibrated against (torso_hw_s 0.665, not her current 0.58).

| Joint | Driven by | Scale | Depth/width kept |
|---|---|---|---|
| crown, head, chin | face_width 0.80 to 0.82 | 1.025 | 1.161, 1.101, 0.519 |
| neck | neck_hw 0.225 to 0.230 | 1.022 | 1.000 |
| shoulder, armpit, chest | torso_hw_s 0.665 to 0.700 | 1.053 | 0.851, 0.804, 0.865 |
| waist | jacket_waist_hw 0.456 to 0.500 | 1.096 | 0.873 |
| hip | hip_hw 0.606 to 0.620 | 1.023 | 0.769 |
| elbow, wrist, hand | arm_w 0.32 to 0.34 | 1.063 | 1.000, 1.000, 0.667 |
| knee, ankle, toe | leg_w 0.26 to 0.28 | 1.077 | 1.184, 1.287, 2.027 |
