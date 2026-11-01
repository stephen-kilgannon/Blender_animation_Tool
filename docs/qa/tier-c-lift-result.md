# Tier C Quality Lift — Results

Spec: [2026-10-21-tier-c-quality-lift-design.md](../superpowers/specs/2026-10-21-tier-c-quality-lift-design.md).
Scores count only from an independent scorer (`gp-visual-score`).

## W1.1 — Head-shape keys wired, faces recalibrated (2026-11-01)

**Change.** `jaw_width`, `chin_width`, `cheekbone_width`, `forehead_width`, `cheekbone_line` and
`anatomy.widths.face_width` now shape the skull outline (`pipeline/draw/head_shape.py`): each width key
sets the outline's half-width at its band (key × `face_width`/2), with the chin, jaw and forehead band
heights in `anatomy/humanoid.json` `head_bands`. Front and quarter take the band factors; the profile
is unchanged. For the six faced characters, the face width, head girth, eye spacing and width, mouth
width and the four width keys were set from the reference annotations
(`characters/<name>/annotations/front.json`) and a per-row skin-edge scan; nose and ear sizes keep
their drawn size; ears moved out to the face edge; neil's and auditor's glasses narrowed to the new
eye spacing.

**Measured.** The references' visible faces are 0.46–0.53 head heights wide; the renders were 0.70–0.86
(the "balloon head"). neil's skin matches the background and auditor's glasses break the scan, so their
widths come from landmarks (ear lobes, jaw rows) and are the least certain.

**Gates.** Tier A/B and all IoU gates pass. Front IoU before → after (pass 1): sasha 0.8562 → 0.8562,
trevor 0.8888 → 0.8838, neil 0.8826 → 0.8779, lynx 0.9082 → 0.9064, auditor 0.8890 → 0.8856,
syndicate 0.8656 → 0.8585 (gate 0.85). Side IoU unchanged. Goldens change for the six faced
characters only (front, quarter, emotions); every side golden and all of cryptolocker, enforcer and
steve are unchanged.

**Blind pair** (fresh scorer, head and face only, order randomised; sheets in `renders/_w1_blind/`):

| Character | Closer to reference | Confidence | Scorer's main reason |
|---|---|---|---|
| sasha | before | slight | after's face reads as a long rectangle with a flat jaw |
| trevor | **after** | slight | longer, narrower face with a jaw reads adult; before looks young and soft |
| neil | **after** | slight–clear | tapering oval face; glasses span the face as in the reference |
| lynx | **after** | slight | eyes with iris and rim; head shape near identical |
| auditor | before | clear | after's face is too narrow and pointed, reads gaunt |
| syndicate | **after** | clear | narrow angular face and pointed chin; before is a round baby face |

After wins 4 of 6: kept.

**Second pass on the two losses** (three-way blind: original, pass 1, pass 2; sheets in `renders/_w1_blind2/`).
sasha pass 2 narrowed the jaw (0.74) and chin; auditor pass 2 widened the face (half-width 0.232 → 0.26) with a
squarer jaw and chin, feature keys rescaled to keep their drawn size.

| Character | Ranking (best first) | Confidence | Kept |
|---|---|---|---|
| sasha | pass 1 > pass 2 > original | pass 1 vs pass 2 toss-up | pass 1 (measured values) |
| auditor | pass 2 > pass 1 > original | slight | pass 2 |

The two scorers disagreed on auditor's reference (the first read it as broad, the second as gaunt) and on
sasha (the first preferred the original slightly, the second ranked it last), so single blind votes on these
faces are noisy; the per-character decisions follow the vote each time.

**Head depth.** auditor and syndicate have no side art, so their head depth was re-derived as before: width ×
the middle of the measured characters' depth-to-width band (1.956). Faceless heads (helmet, mask) no longer
compare against faced heads on that band, since a faced head's width is now its face width.

**Fitter bounds.** `fit_keys.json` bounds for the head girth, eye spacing and eye width were recomputed with
the same `band()` rule from the new values. The identifiability results predate this change; re-run them
(measurement handoff, Task 18 step 8) before trusting the fitter on face keys.

**Code review fixes.** The head girth's width is now the one source of the face half-width (outline,
anchors, ears); `anatomy.widths.face_width` is read by nothing again and back in `dead_keys.json`. The warp
honours a head blob's `scale`. Faceless heads keep the pre-change head depth band (1.101–1.412) instead of
dropping the check; ears are bounded by their computed reach. Goldens unchanged by these fixes.

**Hair is not in the skull's width frame.** The skull narrowed about 35% and the hair did not: front hair
mass is now about 1.7× the head width (sasha 0.95 vs 0.57, neil 0.92 vs 0.51, trevor 0.90 vs 0.51). That
suits sasha's bob but is the next tuning item for the others (`hair.parts.*`, `bodyparts/hair/<style>.json`).

**Biggest remaining gaps (scorer).** Hair: trevor, neil and syndicate share one curly mop that matches
none of them; auditor's hair hangs like a bob over his ears; sasha has no fringe; lynx has no spiky top.
Jaw: trevor's should be broad and square, syndicate's chin too narrow. Eyes: no lid line.
