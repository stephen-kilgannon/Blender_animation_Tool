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

## W1 hair checkpoint (2026-11-01)

**Change.** Hair redrawn against the narrowed skulls (rung 2), plus rung-1 face values where the gates showed
the head silhouette was too narrow:

- `hair/messy` (neil): a short messy mop whose sides stop above the ears, about 1.45× the face width as in the
  reference; `mass.width` 0.96 → 1.0.
- `hair/receding` (auditor): a thin cap close to the skull with an M-shaped hairline high on the forehead; the
  ears are clear.
- `hair/slick` (new, syndicate): a tidy pompadour with tight sides, in place of the shared `tousled` mop;
  `mass.width` 0.85 → 1.0. With the wider head girth below, his hair is about 1.29× wider than with `tousled`.
- Ears from the front annotations, for the three characters whose ears are visible in the reference. Drawn ears
  were about 0.1 head heights tall against 0.23–0.26 in the reference. `ears.height`: neil 0.448 → 1.045,
  auditor 0.381 → 1.005, syndicate 0.401 → 0.85. Syndicate's ears were trimmed from the landmark value of 1.2
  because the top of his ear is behind his hair.
- syndicate's face: head girth 0.247 → 0.27, `jaw_width` 0.72 → 0.85, `chin_width` 0.36 → 0.46. The
  girth-relative feature keys (eye spacing and width, nose tip, mouth) were scaled by 0.247/0.27 to keep their
  drawn size. His cheekbone landmarks give a half-width of 0.262 against 0.231 drawn, and the scorer had called
  his chin too narrow.

**Why the face values moved too.** The narrower hair exposed a gap the old oversized hair had been hiding:
measured against the shoulders, the reference head silhouette is wider than the render at every row. The
front proportion gate (`shoulder_over_head`) failed for neil, lynx and syndicate until the hair matched the
reference's width and syndicate's face and ears were widened. Taller hair also lowers front IoU, because the
height normalisation shrinks the whole figure. Neil's profile keeps its original hair depth: trimming it
failed the side proportion gate.

**Blind pair** (sheets in `renders/_hair_blind/`; reference head, then front crop and neutral face per version,
order randomised):

| Character | Vote | Scorer's reason | Biggest remaining gap |
|---|---|---|---|
| trevor | before | after's narrower mop hangs like a helmet; before is a wide shaggy mass | spiky side-swept locks, not round curls; face too long, no square jaw or stubble |
| neil | **after** | tall spiky outline with the ears showing | a messy fringe should fall to the brows; face too long |
| lynx | before | before's lock falls past the jaw like the reference | layered spiky volume on top; ragged lock; chin taper |
| auditor | **after** | short hair close to the head, ears visible | no receding temples read; glasses too heavy; no age lines |
| syndicate | **after** | slicked groomed hair; before reads as a different character | face long and soft; no square jaw or pointed hairline |

After won 3 of 5. The change was kept only for the three characters it won: `tousled` (now trevor only) and
`undercut` (lynx) are unchanged from master. The scorer put A first on all five sheets, but its reasons match
the images, so the votes stand.

**Gates.** Front IoU: neil 0.8821, auditor 0.8854, syndicate 0.8566. trevor (0.8838) and lynx (0.9064) are
unchanged. Front `shoulder_over_head` error (tolerance 12%): neil +3.2%, auditor −4.6%, syndicate +8.9%. Tier
A/B: 330 passed, 17 skipped. Goldens moved for auditor, neil and syndicate only.

**Review fixes.** The quarter views were front outlines with no hair behind the ear, so each style's
quarter now carries a nape. Auditor's crown shadow and highlight sit back inside the lowered cap. Slick drops a
duplicate closing point, and the side-view crowns of slick and receding now match the front within 0.01. With
full-size ears, the far ear in the quarter view (drawn at the face's near edge) is now noticeable; that ear
placement predates this change.

**Next for hair.** trevor needs his hair wide and shaggy with side-swept locks over the ears, not narrower.
lynx needs a longer ragged lock and a layered, spiky top. Several faces read as too long, which is a face-line
item for W1 step 2.

## W1 hair, second try: trevor and lynx (2026-11-06)

**What changed.** `hair/tousled` (trevor only) and `hair/undercut` (lynx only) were redrawn as layered locks
with a lean, not round scallops. On the sides the tips hang downward, and on top they sweep toward the part.
Lock sizes vary unevenly so the edge does not read as a saw blade. trevor keeps the wide shaggy width (front
half-width 0.48 head heights, was 0.45), with the sides and nape down to ear-bottom level and a fringe of two
broad locks swept across a visible hairline. lynx keeps the lock falling past the jaw, now with pointed strand
tips on its outer edge, pointed tufts on top, pointed bangs, and a profile with a forward-swept front lock, a
fuller back and a nape. The shaved-side shading is unchanged. Both crowns stay within the old top's point range (0.71 /
0.72), though the drawn tops still moved slightly (see Gates).

**Blind pair** (sheets in `renders/_hair_blind2/`: reference front and side, then a front head crop, a profile
head crop mirrored to match the reference, and the neutral face for each version; order randomised with a
fresh seed). After won 2 of 2.

| Character | Vote | Confidence | Scorer's reason | Biggest remaining gap |
|---|---|---|---|---|
| trevor | **after** | medium | messy, pointed locks with loose temple strands and a jagged profile; before is a rounded curly helmet | crown too tall and narrow, too little volume over the ears; temple strands hang like dreadlocks instead of sweeping sideways; the swept fringe does not read |
| lynx | **after** | high | spiky layered top and a long jagged fringe on one side with the shaved side showing, in front and profile; before's profile is a smooth pompadour | fringe covers too much of the eye and hangs low and wide; no upward flick at the crown; no long layered locks at the back of the neck |

Both versions sat as A, so this round says nothing about position bias. The reasons match the images.

**Gates.** Front IoU: trevor 0.8847 (was 0.8837), lynx 0.9121 (was 0.9060). Side IoU: trevor 0.8712 (was
0.8715), lynx 0.8834 (was 0.8755). The first lynx draft failed the side `shoulder_over_head` gate (1.106
against the reference's 0.947, 12% tolerance) because its profile was narrower than the old style's forward
flick. Widening the front lock and the back fixed it. Tier A/B: 330 passed, 17 skipped. Goldens moved for the
trevor and lynx turnarounds only. The shading slivers were first wound counter-clockwise, which failed
`test_every_style_blob_winds_like_the_default_skull`. They were reversed, which keeps the same drawn shape. trevor's
frame top moved to 7.6005 and lynx's to 7.1630, so `tests/fixtures/bound_box_z.json` was re-recorded from each
`.blend` bound box at frame 1. Blender and `frame_bounds` agree exactly.

**Review fixes.** Seven shading and highlight slivers had points outside the cap. The worst was lynx's long
streak, which crossed the gaps between the bang tips onto the face in front and quarter. Each sliver was moved back
inside the lock it shades, and a containment check now finds 0 points outside the cap. The bound boxes are unchanged.
