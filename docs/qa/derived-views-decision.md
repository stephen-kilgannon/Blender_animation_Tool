# Derived Views — Go/No-Go Decision

**Date:** 2026-10-03
**Question:** can a side and a quarter view be derived cleanly from a 3D skeleton, or does
each view need to be drawn?

## Evidence

| Criterion | Threshold | Measured | Pass |
|---|---|---|---|
| Per-view overrides as a share of all parts | ≤ 25% | 8.8% (5 of 57) | yes |
| Per-view overrides, re-counted at Phase 4 (Task 10b) | ≤ 25% | bodyparts + wardrobe 23.8% (15 of 63); features 23.5% (4 of 17); all 23.8% (19 of 80) | yes — see note 3 |
| Side IoU vs `side.jpeg` | ≥ Task 8 threshold | 0.8471 | yes — see note 1 |
| Front IoU (no regression) | ≥ 0.8554, the Phase 2 figure | 0.8555 | yes |
| Objective quarter checks | 8 of 8 | 8 of 8 (plus 2 added: 10 of 10) | yes |
| Tier C side — silhouette / turnaround / technical | 7.0 / 7.0 / 8.0 | 6.0 / 5.5 / 7.5 | **no** — see note 2 |
| Tier C quarter — silhouette / turnaround / technical | 7.0 / 7.0 / 8.0 | 6.0 / 5.5 / 7.5 | **no** — see note 2 |

**Note 1.** Task 8 sets the side threshold one measured noise floor below the achieved
value, so criterion 2 cannot fail against it by construction. The meaningful number is the
trajectory: side IoU 0.05 → 0.847 with the front held, against 0.855 for a front view that
took all of Phase 2 to tune.

**Note 3.** The count uses the same definition as Phase 3: a part carries an override if it
has a `views` filter **or** per-view `pts`. Counted by `views` filter alone, the figures are
bodyparts + wardrobe 12.7% (8 of 63), features 23.5% (4 of 17) and all 15.0% (12 of 80).
`TestPerViewOverrideBudget` gates only that `views`-only bodyparts + wardrobe share, against
its 25% ceiling. Of the 14 overrides added since Phase 3, all are in face, hair and hands:
- four face-feature seams, which are edge-on in profile;
- four hair parts (mass, lock, fringe, shadow);
- six hand parts: front draws the hand edge-on, side and quarter the open palm.

Spec §12 expected the escape hatch to be used for face and hair. No torso, limb or
garment part gained an override. The combined share is now 1.2 points under the ceiling,
so the next character's organic parts will need the ceiling revisited, or will need
sharing between views, rather than more filters.

**Note 2.** Tier C is capped by what the figure does not have yet, not by how its views
are derived. The draw engine has no hair or face until Phase 4. The front view, which no
derivation touches, scored 5 / 5 / 6.5 for the same reason at the end of Phase 2, and the
user accepted that as deferred to Phase 4 on 2026-10-03. In profile the bob is the largest
shape above the collar: the back of the head loses 13–19px a row at 0.10–0.20 of the height
in every side render. Two further faults are real but not derivation failures either: the
near hand is hidden under the garment layers in profile (a layer-stack design limit), and
the blazer is too long in every view (the Phase 2 front-calibrated hem and crotch).

## Parts that needed a per-view override, and why

- `bodyparts/head.json` skull — per-view `pts` (front, side, quarter). A head profile is
  not a rotated oval; the side outline is measured from `side.jpeg`. These have existed
  since Phase 1; Phase 3 replaced the estimated side points with measured ones.
- `bodyparts/foot.json` heel blob — side `pts`. One point list cannot put a heel under the
  ankle in front and behind it in profile.
- `wardrobe/shoes_heeled.json` heel blob — side `pts`. Same.
- `bodyparts/torso.json` clavicle seam — `views: [front, quarter]`. Edge-on in profile, a
  stray tick.
- `bodyparts/torso.json` sternum seam — `views: [front, quarter]`. Same.

No override was added after Task 3. The hand, which the plan expected to need a side
override, needed none: the reference shows the open palm in profile, which the shared
outline already draws. Phase 4 (Task 10b) added the override on the other side: the front
reference shows the hand edge-on, so the palm and thumb carry front `pts` and the four
fingers carry `views: [side, quarter]`.

## Decision

**GO.**

The question is whether the views derive, and the evidence says they do. Five of 57 parts
(8.8%; 19 of 80 at the Phase 4 re-count, see the evidence table) carry a per-view override, all of them organic blobs or edge-on seams, which is what
spec §12 predicted the escape hatch would be for. Every gain from side IoU 0.05 to 0.847,
and every quarter fix, came from correcting how the engine derives a view: the picture
plane each view is drawn in, panels spanning full depth in profile, posture as depth,
patches on the body surface, depth for front-facing outlines, garment stacking. None came
from authoring a view. The one failing criterion, Tier C, fails for the same reason the
non-derived front view fails it, and that reason is already scheduled.

This is a GO with one condition: **Tier C for side and quarter is re-scored after Phase 4
brings hair and face**, alongside the front's deferred gates. If side or quarter then stay
below 7 / 7 / 8 while front clears it, the gap is a derivation fault and this decision is
reopened.

## Phase 4 re-score

The condition was checked on 2026-10-03 (Phase 4 Task 7), once hair and the face had
landed:

| View | Silhouette | Turnaround | Technical | Phase 3 |
|---|---|---|---|---|
| Front | 7.0 | 6.0 | 7.5 | — |
| Side | 6.0 | 6.0 | 7.5 | 6 / 5.5 / 7.5 |
| Quarter | 5.5 | 5.5 | 7.5 | 6 / 5.5 / 7.5 |

Side and quarter are still below 7 / 7 / 8, but so is the front: its turnaround scores 6.0.
The front does not clear the bar, so the reopen condition is **not triggered**. All three
views are capped by the same body and garment shape: the box blazer, straight legs, no
lapels, and the block neck. That shape is shared, not derived. The only view-specific fault
is the quarter far eye, which reads as a pinched blob on the head's edge. It is a
foreshortening limit in `face.py`, not a derivation fault.

**GO stands.** It is still conditional: re-score once the body and garment shape is
reworked. If side or quarter then trail a front that clears the bar, reopen this decision.

## Consequences

Phases 4–6 proceed as planned. Task 7 deletes all of the legacy per-view side and quarter
functions, not only the side ones.

Expected to recur for other characters:

- **Heel and toe blobs** will need side points for any heeled or shaped shoe; a flat boot
  should not.
- **Posture offsets** (`anatomy.offsets`) are per-character identity. Each Phase 5
  character needs them measured from its own `side.jpeg`; the four corp characters have no
  side reference.
- **The hidden near hand** affects every character whose hands hang inside a garment's
  profile, so Phase 4 or 5 should give exposed limbs a way to draw above garments in side
  view. *Resolved in Phase 4 (Task 10b):* skin with `layer_hint: "exposed"` joins the garment
  stack, where depth decides. The near hand draws over the blazer in profile and the far
  hand stays hidden. No view-specific rule is needed. The WHY is in
  `docs/qa/sasha-emotions-iteration.md`, under "Task 10b".

## Phase 4.5 re-score

Checked on 2026-10-04 after the Phase 4.5 shape pass, by an independent opus scorer blind to the iteration log:

| View | Silhouette | Turnaround | Phase 4 |
|---|---|---|---|
| Front | 6.0 | 5.5 | 7.0 / 6.0 |
| Side | 5.5 | 5.0 | 6.0 / 6.0 |
| Quarter | 5.0 | 5.0 | 5.5 / 5.5 |

Technical averages 6.5 (Phase 4 about 7.0). Scorer variance is about ±0.5, so most deltas sit inside the noise; the
silhouette average fell from 6.2 to 5.5.

**The GO condition is still not met.** Front, side and quarter do not clear 7, and none improved. The shape pass
gained objective numbers (side IoU 0.8479 to 0.8636, the side palette xfail lifted by the metric fix, four face
blockers fixed, a stray stroke and beads removed) but not scored quality. As in Phase 4, all three views trail
together, so the reopen condition (side or quarter trailing a front that clears the bar) is not triggered either.

What still caps them, all shared body and garment shape rather than derivation: the box torso with a flat shoulder
shelf and no waist or flare, quarter arms fused into the torso, straight legs with the profile seat-to-leg step,
blocky feet, and a head count near 5.7 against the spec's 6.8 with a long neck.

**Whether Phase 5 proceeds on this basis is a human go/no-go call.** Per-view overrides stand at exactly 25.0%
(20 of 80, up from 19 of 80), at the ceiling.

## Phase 4.6 re-score

Checked on 2026-10-04 after the Phase 4.6 shoulders-and-collar pass, by three independent opus scorers blind to the
iteration log (means of the three; full table in `docs/qa/sasha-shoulders-collar.md`, "Checkpoint (Task 4)"):

| View | Silhouette | Turnaround | Phase 4.5 |
|---|---|---|---|
| Front | 5.83 | 5.67 | 6.0 / 5.5 |
| Side | 5.50 | 4.83 | 5.5 / 5.0 |
| Quarter | 4.83 | 4.50 | 5.0 / 5.0 |

Technical averages 6.6 (Phase 4.5: 6.5). In blind before/after pairs all three scorers preferred the Phase 4.6 render
in all six office views (18 of 18), for the sloped neck-to-shoulder line and the shorter neck. The absolute scores
did not move outside the noise.

**The GO condition is still not met.** No view clears 7. All three views still trail together, front highest, so the
reopen condition (side or quarter trailing a front that clears the bar) is not triggered. The same order holds as in
every earlier re-score: front, then side, then quarter, about 0.5-1.0 apart.

The caps the scorers named are shared body and garment shape: the box torso with no waist, tube arms with hard
seams, column trousers, boot-like feet, floating lapels. Two are view-specific and drawn, not derived: the side
jacket back's shade band reads as a separate slab, and the quarter view has a ring artifact at the face edge and arms
that merge into the torso. Per-view overrides are unchanged at 20 of 80 (25.0%): Phase 4.6 added none.
