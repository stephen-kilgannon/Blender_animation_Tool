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

## W1 step 2: shared face parts (2026-11-06)

**What changed.** All rung 2 or rung 1 JSON. No engine code changed.
- `features/nose.json`: a shaded side plane from below the brow to the wing (front and quarter), and a
  tip-and-wing shadow under the tip with a tapered warm line along its lower edge (front and quarter). Smaller
  nostrils. The vertical nose-to-mouth seam is gone (it read as a drip).
- `features/eye.json`: the whites move from `shirt` to `skin.hi`, which made lynx's whites near black,
  syndicate's dark red and trevor's grey. A tapered upper lid (`hair.shadow`, so lashes match the hair) runs
  over the top of the white with a short flick past the outer corner. There is a crease shade above it and a
  shorter warm lower lid. The lid line seam stays. The white no longer has a dark outline all round.
- Rung 1, `palette."skin.hi"` per faced character: each eye-white colour was sampled from the reference
  (sasha #D6CBC6, trevor #B7A6A0, neil #EBE7E1, lynx #CECCC5, auditor #BBC2BB, syndicate #EDE4DE). neil first took
  his brightest sample, #F7F4EF. That pushed `test_iris_centres_land_within_1px[neil]` to 0.055 rms (limit 0.05), so he
  now uses the mean of his three brightest samples. The blind pair saw #F7F4EF. `skin.hi` is
  used only by the eye whites and the catchlight.
- `features/mouth.json`: each shape's upper edge is now the parting line, drawn as a tapered `line` seam. Below
  it is the lower lip in `lip`, with a short warm seam along its bottom and a shadow under it. The whole-mouth
  dark outline that drew a black blade is gone. There is a new `smirk` shape with the image-right corner raised
  (it is added to the schema enum). trevor's and lynx's resting mouths use it, with less `rot`.
- `bodyparts/neck.json`: the column extends up under the jaw (0.35 of its length here; 0.55 after review, see below) to hide its flat top under
  the chin. The vertical shadow seam is gone. `anatomy/humanoid.json` lists `neck` before `head`, so at equal
  depth (sasha in every view, everyone in profile) the head draws over the neck. Without this, the extended neck
  covered sasha's chin. Rung 1: `girths.chin` (the neck top) is trevor 0.46→0.39 (his neck was wider than
  his jaw), neil 0.27→0.32 and lynx 0.22→0.26, toward the reference neck-to-jaw ratios. The depths were scaled
  with the widths (trevor 0.2→0.17, neil 0.16→0.19, lynx 0.15→0.177). Changing the width alone moved the measured
  depth/width band that cryptolocker and enforcer are checked against
  (`test_unmeasured_depths_stay_within_the_measured_characters_depth_ratios`).
- `measurement/vocabulary/humanoid.json`: `alar.*` and `subnasale` derive from the new `#tip` part, not part
  indices.
- Tests that picked eye and brow parts by role now pick them by source, because the lid shares the brow's role
  and the white shares the catchlight's.

**Blind pair** (`renders/_face_blind/`: the reference face, then neutral and happy face frames per version, order
randomised; key in the scratchpad). After won 6 of 6: high confidence on five, medium on auditor. After sat as A
three times and as B three times.

| Character | Vote | Confidence | Biggest remaining gap (scorer) |
|---|---|---|---|
| sasha | **after** | high | brows are flat blobs, not stern and angled; a white band under the iris looks tired |
| trevor | **after** | high | no stubble or jaw shading, no cocky squint, weak cheekbone and jaw |
| neil | **after** | high | no worried, centre-raised brows; eyes too narrow for his round stare |
| lynx | **after** | high | no sharp, arched brows or hooded eyes |
| auditor | **after** | medium | no lens glare, no age lines |
| syndicate | **after** | high | no V-shaped brows or hooded eyes; his smile should be a tight asymmetric smirk |

The gap shared by all six winners is the brows: flat ovals with no per-character angle. That is the next face
item.

**Gates.** Front IoU before → after: sasha 0.8557 → 0.8557, trevor 0.8847 → 0.8839, neil 0.8824 → 0.8831,
lynx 0.9121 → 0.9126, auditor and syndicate unchanged (0.8877, 0.8571). Side: sasha 0.8768 → 0.8771, trevor
0.8712 → 0.8714, neil 0.8529 → 0.8554, lynx 0.8834 → 0.8834. Tier A/B: 330 passed, 17 skipped. `test_a_head_style_replaces_the_skull` now picks the skull by source (the first skin path is now the neck). Goldens moved
for the eight humanoids. cryptolocker and enforcer were rendered and looked at: the shared neck is hidden under the
hood and helmet, and their renders look unchanged.

## W1 resting brows (2026-11-06)

**What changed.** Rung 1 only. Each faced character's `emotions.Neutral` brow transform (`inner_dz`, `outer_dz`,
`rot`, auditor also `dv`) was set from its reference expression:
- sasha: stern, inner ends down.
- trevor: his image-left brow comes down into a squint, and his raised image-right brow is kept.
- neil: worried, inner ends up.
- lynx: sharp, inner ends down and outer ends up.
- auditor: low and heavy.
- syndicate: a V. His inner ends were raised before, the opposite of his reference.

Measured inner-end minus outer-end height (head units): sasha +0.004 → −0.023, syndicate +0.037 → −0.037,
lynx +0.002 → −0.032, trevor (image left) +0.016 → −0.015. The other emotions are unchanged. `brows.arch`,
`thickness` and `inner_drop` are still dead, so the brow outline itself (a rounded oval) did not change.

**Blind pair** (`renders/_brow_blind/`: reference face, then neutral and happy frames per version, order
randomised). After won 5 of 6. The scorer called sasha medium-high, trevor, auditor and syndicate medium, lynx
low, and neil high. The syndicate vote went to before, but its stated reason ("B angles the inner ends down
more") described the after geometry. A re-check on a larger crop (`renders/_brow_blind2/`, fresh order) asked the
scorer to describe each brow's slope first. It described both versions correctly and picked after with high
confidence, so after won 6 of 6. The scorer's gap for every winner: the brow shape (a thick rounded oval, not a
tapered stroke) now limits the result more than the angle. That is the brow-variant item (W1 step 3).

**Gates.** Tier A/B: 330 passed, 17 skipped. Goldens moved for the six `emotion_neutral` files only.

## W1 step 2 review fixes (2026-11-06)

The Opus review of `25c3913` found five registry issues. Its other checks were clean: the winding, the tip-seam
span, lid and crease under `lid_cover`, the draw order, and the edited test selectors, none of which match an
empty set.
- **neck.jaw landmark measured inside the head.** Its band [0.85, 1.0] of the column now covered the stretch
  hidden under the jaw. The bands are rescaled to the visible stretch: jaw [0.55, 0.645], collar [0, 0.097] for
  a column 1.55× its joint length. `neck.jaw` is back at the chin (sasha 4.955, trevor 6.358, lynx 5.912).
- **lid.apex measured the top of the lash band.** The `lid` id had moved to the new lash blob. The blob is now
  `lash`, and `lid` is back on the lid line seam. `lid.apex` again equals the top of the white.
- **The neck top still showed** for trevor, neil and lynx in front, against this doc's earlier claim. A
  cap-coverage check over the extension found 0.55 hides it in every view for sasha, auditor and syndicate,
  in front for trevor and neil, and in profile for all of them. Only one corner point shows in three-quarter for
  trevor and neil. Larger values expose lynx's neck in profile. lynx is the exception: her forward head offset
  runs the neck axis mostly in depth, so extending it barely raises the top in front view. Her neck top shows in
  front and three-quarter as it did before this step. Her `girths.chin` went back to [0.22, 0.15], because the
  wider value widened that ledge.
- **The mouth's dark parting line overran or fell short of the right corner.** A fixed arc-length span cannot land
  on the corner when the upper and lower edges change length: smile and quarter wrapped onto the lower lip;
  grimace and frown in quarter stopped early. Rung 3, generic: `seam.span_by: "points"` counts a `path_of`
  source's points instead of its length, so [0, 0.5] ends on control point 3 (the right corner) in every shape
  and view. It is tested in `tests/test_draw_primitives.py`. The mouth seams and the nose-tip seam use it.
- **The under-lip shadow floated** below closed mouths. Its top moved from −0.17 to −0.10, so it tucks under the
  lower lip, which draws over it.
- Also fixed: `test_a_brow_is_never_heavier_than_an_eye_lid` keyed weights by role and never compared against
  the lid. It now selects the brow and the lid by source. The skills `gp-character-design` (smirk) and
  `gp-stroke-geometry` (the eye, nose and mouth part lists, and `span_by`) were updated.

## W1 step 3: brow styles (2026-11-07)

Every scorer had named brow shape as the top face gap: one rounded oval for all six faces. Rung 3, generic:
`face.styles.<feature>` (keyed by feature name, validated by the character schema) loads
`registry/features/<feature>/<style>.json` in place of `features/<feature>.json`. The schema limits the keys to
the humanoid's features (a test pins the enum to `anatomy/humanoid.json`), an unknown style lists the ones that
exist, and `validate_registry`, `reached_files` and the sensitivity digest read the styled file. Tests: `tests/test_draw_feature_styles.py`. neil keeps the default brow
(thick and rounded, as in his reference).

**Blind pair, round 1** (`renders/_brow_style_blind/`, before = `renders/_browstyle_before/`): `sharp` lynx won
(medium-high), `wedge` syndicate won (high). `tapered` sasha (low), `rough` trevor (medium) and `bushy` auditor
(low) lost. The scorer asked for thin, tapered strokes for all three: sasha thin with a fine tail, trevor tapering
and ragged rather than a flat block, auditor thin and drooping outward.

**Blind pair, round 2** (`renders/_brow_style_blind2/`, fresh scorer): `fine` sasha (medium), `ragged` trevor
(low-medium) and `droop` auditor (medium) all won. The round-1 losers were deleted.

**Kept:** sasha `fine`, trevor `ragged`, lynx `sharp`, auditor `droop`, syndicate `wedge`: 5 of 5 after the second
try. Remaining brow gaps from the scorers: lynx's brow is still about twice the reference's thickness; sasha's and
trevor's inner ends should sit lower and heavier (a squint); auditor's inner ends should rise. The last two are
emotion angles (`emotions.Neutral`, rung 1), not shapes.

**Guard caught after the vote.** Three brow tests selected brows by the source `features/brow.json`, so they
skipped styled brows silently. With the selectors fixed to match `features/brow/<style>.json` too,
`test_a_brow_is_never_wider_than_its_eye` (cap 1.05× the eye) failed for `wedge` (1.10×) and `ragged` (1.07×). Both were
narrowed 8% horizontally (thickness, angle and tail unchanged) and re-rendered; they still read as the shapes that
won, but the narrowed versions were checked by eye only, not re-voted. The scorer's note that syndicate's brow
should sweep further out conflicts with this cap.

**Gates.** Tier A/B: 330 passed, 17 skipped; 0 build tracebacks. Goldens moved for the six emotion files of the
five restyled characters only (turnaround goldens carry no face).

**Review (Opus, `6380e80`).** One high finding: the measurement vocabulary derived the six brow landmarks and the
`brow` region from `features/brow.json` only, so the five styled characters silently lost their brow landmarks
(and brow pixels fell into the `skin` region). Fixed in the vocabulary data, as the head landmarks already do
(`["features/brow.json#parts[0].L", "features/brow/*.json#parts[0].L"]`; no landmark renamed, so no version
bump), and guarded by `test_every_faced_character_produces_every_feature_landmark` (fails for the five without the
fix). Also fixed: the skills named the deleted round-1 styles; the winding test could pass with no blob; a test now
pins the schema's `styles` enum to the humanoid feature list.

## Tier C completion, Task 1: open face items (2026-11-10)

Plan: `docs/superpowers/plans/2026-11-10-tier-c-completion.md`. Rung 1 except two single-user parts (rung 2, one
user each).

| Character | Change | Blind pair (`renders/_t1_blind/`) | Kept |
|---|---|---|---|
| sasha | Neutral brows lower and angled inward (`dv` −0.03, `inner_dz` −0.15); lower lid up (`squint` 0.08 → 0.34) to close the white band under the iris | after, medium | yes |
| trevor | Neutral brows lower (`dv` −0.05 / −0.03), L inner end down (`inner_dz` −0.18), R kept raised for the skeptical asymmetry | after, medium | yes |
| auditor | Neutral inner brow ends raised (`inner_dz` +0.1) | **before**, high: raised brows read as alarmed; his reference brows sit low on the frames | **reverted** |
| lynx | `features/brow/sharp.json` (lynx only) thinned to 0.55× about its centreline | after, low–medium | yes |
| neil | Neutral `lid_cover` 0, `squint` −0.35 (round stare); `wardrobe/glasses_thick.json` (neil only) rims `silhouette` → `contour` weight, lenses 0.015 deeper so the opened eye shows | after, high | yes |
| syndicate | Happy: open `smile` → closed `smirk` (openness 0.7, corner_turn 0.2, rot 0.05) | after, high | yes |

5 of 6 kept. Goldens moved only for sasha/trevor neutral, syndicate happy, lynx's six emotions and neil (three views
plus neutral, from the glasses). Tier A/B: 330 passed, 17 skipped; 0 build tracebacks.

Scorer's remaining face gaps (for W3): auditor's brows are thick blocks (reference thin, drooping), his glasses
are heavy black bars (reference thin metal), and he lacks eye bags and wrinkles (Task 2); trevor's eyes should squint
and he has no stubble (Task 2); lynx's brows need a sharper inward-down angle and her eyes are too round (reference:
narrow, sly, heavy lids); neil's brows are blobby ovals (reference: thick, worried inner rise); syndicate's happy face
keeps flat brows and neutral eyes (reference: V brows, narrowed eyes, cheek creases); sasha's eyes are narrow under a
heavy lash bar and the tan crease reads as a second brow. Common: resting eyes too round and brows too high above
the eyes; most references have heavier lids with the brows close above them.

## Tier C completion, Task 2: `face.detail` wired (2026-11-10)

Rung 3, generic. Face feature parts now honour `enabled_by` (the gate moved to `pipeline/draw/gates.py` and is shared
with the engine), and a feature's anchors are read from its file's `anchor`, so a feature can sit on an existing
anchor. Four new features in `anatomy/humanoid.json` `features`: `under_eye` (eye anchors), `nasolabial` (mouth,
sized by `mouth.width`), `forehead` (brow anchors) and `cleft` (jaw). Each is gated by `face.detail.<key>` and sized
by it through `scale_from`: 0 or absent draws nothing, 1 is the authored size. The schema types the five detail
keys (0–2). Every earlier `under_eye`/`nasolabial` value was invisible (both were in `dead_keys.json`); they were
re-set from the references and the two entries removed. Tests: `tests/test_draw_face_detail.py`.

**Blind pair, round 1** (`renders/_t2_blind/`, before = `renders/_t2_before/`): auditor (forehead lines, eye bags,
creases) won, high; trevor (long creases) and syndicate (long creases, cleft) lost: the long folds read as age and
jowls, and the chin mark as a stray drip.

**Round 2** (`renders/_t2_blind2/`, fresh scorer) used per-character styles via `face.styles.nasolabial`:
`features/nasolabial/short.json` (trevor, short brackets at the smirk corners) won, medium, and
`features/nasolabial/cheekbone.json` (syndicate, higher strokes slanting toward the cheekbone) won, medium-high.
The cleft stays off (`cleft` 0.0): it lost and was not retried.

**Kept:** auditor `nasolabial`/`under_eye`/`forehead_lines` 1.0; trevor `nasolabial` 1.0 `short`; syndicate
`nasolabial` 1.0 `cheekbone`. The other faces draw no detail. Goldens moved only for those three characters' emotion
frames. Tier A/B: 354 passed, 17 skipped; 0 build tracebacks.

**Open:** trevor's stubble is still the existing sign-gated shade on `head/angular.json`, and it reads as jaw shading.
Real stubble needs a stipple primitive, because seam dashes always come out as about four long runs (rung 4, W3
trevor). Scorer notes: auditor's forehead lines are too heavy and too wide; trevor's brackets are slightly heavy.

## Tier C completion, Task 3: emotion close-ups show the whole head (2026-11-10)

The emotion camera used figure-height fractions (top margin 0.12, span 0.22). Its top edge sat about 0.007 figure
heights below the hair top, so every close-up clipped the hair. `sprite_cameras(z_min, z_max, chin)` now frames
the skeleton's `chin` joint to the drawn top (hair included), padded 10% of that span on each side.
`character_cameras(cfg)` is the one entry point, used by assembly and the measurement raster, so renders and
measurement frame identically. Body views are unchanged and no goldens moved. All nine characters were rebuilt with 0
tracebacks, and every faced close-up shows hair top to chin.

## W1 checkpoint: independent scorer, all nine (2026-11-10)

One fresh scorer with `gp-visual-score` only, from contact sheets and renders against `characters/<name>/`. No
history.

| Character | Sil | Turn | Emo | Tech | Baseline 2026-10-21 (Sil/Turn/Emo/Tech) |
|---|---|---|---|---|---|
| sasha | 5.5 | 5.0 | 6.0 | 6.0 | 6.0 / 5.5 / 6.0 / 6.5 |
| trevor | 5.5 | 5.0 | 5.5 | 6.0 | 6.5 / 6.0 / 6.0 / 6.5 |
| neil | 6.0 | 5.5 | 5.5 | 6.0 | 6.0 / 5.0 / 6.0 / 6.5 |
| lynx | 6.0 | 5.5 | 5.0 | 6.0 | 5.5 / 5.0 / 5.5 / 6.5 |
| auditor | 5.5 | 5.5 | 6.0 | 6.0 | 6.5 / 6.0 / 6.0 / 6.5 |
| syndicate | 5.0 | 4.5 | 5.0 | 5.5 | 5.5 / 5.0 / 5.0 / 6.0 |
| enforcer | 5.0 | 4.5 | 2.0 | 6.0 | 6.0 / 5.0 / n/a / 6.5 |
| cryptolocker | 6.5 | 5.5 | 2.0 | 6.0 | 6.5 / 6.0 / n/a / 7.0 |
| steve | 7.0 | 6.5 | 2.0 | 7.0 | 7.0 / 6.5 / 1.0 / 7.0 |
| **mean** | **5.8** | **5.3** | **4.3** | **6.1** | 6.2 / 5.6 / — / 6.6 |

**Verdict: below the bar in every category for every character.** The absolute scores are flat to slightly down
against the baseline, from a different scorer (single scores are noisy; see W1.1). The W1 changes each won a blind
pair, yet the absolute numbers did not move. The scorer names **body and garment shape** as what caps every score:
- boxy segmented arm tubes with hard seams; stub or missing hands;
- a flat side-view torso; a triangular pelvis panel at the crotch;
- blob shoes;
- small narrow heads on long necks;
- uniform line weight.

Faceless and bot emotions are identical across all six frames (2.0). These are W2, W3 and W4 items. Faces are no
longer the top gap for any character except as hair.

Top gaps, most important first (they seed W3):
- **sasha:** lapels float as two ellipses (no notch V or waist button); boxy sleeves, stub hands and boot feet
  (reference: slim pumps); flat hair dome with no fringe, squashed side profile.
- **trevor:** face narrow and long on a long neck, and the hair is a dreadlock crown (reference: shaggy swept-back
  mop); the jacket is a plain box (no biker lapels, zip or belt); hands lost behind the hem, crotch triangle, blob
  boots.
- **neil:** sleeves end at the elbow; the hair is a small tuft (reference: a wide mop over the forehead); head small
  on a long neck, pelvis triangle, a lump of hood in the side view.
- **lynx:** sleeves end at the elbow; the swept side of the hair is spiky and blocks half the face in close-ups;
  the happy mouth is a toothy wedge and the angry and defeated faces are only a mouth flip.
- **auditor:** huge sausage arms with ball shoulders and tiny hands; small head with big ears, and the forehead
  wrinkles read as "old"; plain belt, blob shoes, bulging trouser seat.
- **syndicate:** the hair is a tall flat-top box (reference: short side-parted quiff); the coat hem flares into
  skirt flaps, with puffed sleeves; the waistcoat is hidden, there is an ankle gap, and the stressed mouth is a
  tongue blob.
- **enforcer:** the six emotions are identical; the helmet is a small hood (reference: a large full-face helmet
  with a V-visor and antenna); the torso is a vase shape, the pads are flat squares and the hands are missing.
- **cryptolocker:** the six emotions are identical; box arms leave a notch at the shoulder and pink finger stubs
  show; the sling bag and pouch are blobs, and the mask has no moustache.
- **steve:** the six emotions are identical (same smiley); the stickers are plain squares and the wire wraps are
  missing; the wheel has no tread or hub, and the side screen bezel and cup holder are featureless.

Common to the humanoids: the Focused face is barely different from Neutral, and the Stressed open mouth reads as a
tongue.

## Tier C completion, Task 5: hoodie sleeves to the wrist (2026-11-10)

`hoodie` (lynx, neil) now draws its sleeve with the `sleeve` primitive (shoulder to wrist, flat head, girth
0.21, taper 0.9) and a `suit.shadow` band at the wrist as the cuff. The skin forearm and the elbow cuff blob are
gone. New invariant: the skin forearm stays inside every `sleeve` (all garments, three views). A first try with a
round sleeve head puffed above the shoulder line and was dropped before scoring.

Blind pair (full-body front + side, independent scorer): **2/2 for the change** (lynx and neil both picked the
full sleeves). Goldens moved for lynx and neil only. Tier A/B gates: 355 passed, 17 skipped.

## Tier C completion, Task 6: hands at the reference size (2026-11-21)

Measured wrist-to-fingertip against head height (chin to head top) in each `characters/<name>/front` annotation:
the references sit at 0.47–0.59 head heights (sasha 0.47, trevor about 0.49 on the hips, auditor 0.52–0.54,
syndicate 0.53–0.57, lynx 0.56, neil 0.57). The relaxed, half-curled reference hands are the target, not the generic
0.7–0.8. Every render was 0.37.

- `registry/bodyparts/hand.json`: every hand part `scale` 1.5 → 2.3 (0.57 head heights; all eight humanoids).
- New optional `hands.size` (schema: > 0, ≤ 2), a factor on every hand part's scale, read in
  `pipeline/draw/hands.py`; absent means 1. Set for sasha 0.82, trevor 0.86, auditor 0.91 from their measured ratios.
  sasha's front IoU fell to 0.8436 at the shared size and is 0.8518 with her own.
- Forearm girths were not changed: the forearms are under sleeves in every primary look, and the scorer did not name them.

Blind pair (full-body front, plus side where a side reference exists; independent scorer): **8/8 for the change**
(sasha, trevor, neil, lynx, auditor, syndicate, enforcer, cryptolocker). Remaining gap named by the scorer: front hands
are still narrow, fingerless capsules. Goldens moved for the eight humanoids' body views only (no emotion golden, not
steve). Tier A/B gates: 355 passed, 17 skipped.

### Task 6b: the front hand at the reference width (2026-11-21)

The references' front hands measure 0.43–0.55 wide÷long; the renders were 0.36 (an edge-on capsule).

- `registry/bodyparts/hand.json`: front palm redrawn to the reference profile (13 points, widest at mid-hand), plus
  three front-only finger-gap slivers (`skin.shadow`, `detail`). All eight humanoids.
- The old "edge-on front hand" and "no separate fingers" tests contradicted the references and were replaced by
  `test_the_front_hand_is_as_broad_as_the_reference_hands` (0.4–0.6) and
  `test_the_front_hand_draws_finger_gaps_not_separate_fingers`.
- sasha `hands.size` 0.82 → 0.72: the broader hand put her front IoU at 0.8460; 0.72 restores 0.8510. Her hand is now
  about 0.41 head heights against the reference 0.47 (width over length; the larger misses are shoulders and sleeves).

Blind pair, round 1 (`t6b_pairs`) was discarded: the scorer asserted the same difference on every sheet and had three
sheets backwards against its own crops. Round 2 (fresh scorer, new order, each sheet described before the pick):
**8/8 for the change**. Still wrong, per the scorer: hands are about 70–80% of cuff width where the references are
cuff width or wider; one symmetric teardrop for everyone, with no thumb and no curl; cryptolocker and enforcer should
wear dark gloves. Goldens moved: the seven other humanoids' front views, and all six of sasha's body views. Tier A/B
gates: 355 passed, 17 skipped.

## Tier C completion, Task 7: no elbow seam on auditor and syndicate (2026-11-21)

There is no seam part to gate: the elbow line was the sleeve primitive's upper and lower closed tubes meeting. A
generic sleeve parameter `elbow_seam` (default `true`, so every other golden is identical) draws one closed outline
from shoulder to cuff when `false`. It is set on `dress_shirt.json` and `overcoat.json`, which only auditor and
syndicate wear; both references show one smooth sleeve line. New invariants:
`test_elbow_seam_is_off_only_where_the_reference_has_none` and
`test_no_auditor_or_syndicate_sleeve_strokes_across_the_elbow`.

Blind pair (front; fresh scorer, order randomised per sheet): **2/2 for the change, both high confidence**. Still
wrong, per the scorer: arms too long and straight (cuffs near mid-thigh, the references at the hip line), shoulder
caps that dome above the shoulder line, auditor's sleeve does not narrow into a fitted cuff, and syndicate's coat
bulges under the arms. Goldens moved for auditor and syndicate only. Tier A/B gates: 407 passed, 17 skipped.

## W2 checkpoint: independent scorer, all nine (2026-11-21)

One fresh scorer with `gp-visual-score` only, from contact sheets and renders against `characters/<name>/`. No
history. After Tasks 5–7 (hoodie sleeves, hand size and shape, joined sleeves).

| Character | Sil | Turn | Emo | Tech | W1 2026-11-10 (Sil/Turn/Emo/Tech) |
|---|---|---|---|---|---|
| sasha | 6.0 | 5.5 | 6.5 | 6.0 | 5.5 / 5.0 / 6.0 / 6.0 |
| trevor | 5.5 | 5.0 | 5.5 | 6.0 | 5.5 / 5.0 / 5.5 / 6.0 |
| neil | 5.5 | 5.5 | 5.5 | 6.5 | 6.0 / 5.5 / 5.5 / 6.0 |
| lynx | 5.5 | 5.5 | 6.0 | 6.5 | 6.0 / 5.5 / 5.0 / 6.0 |
| auditor | 6.5 | 6.0 | 6.0 | 6.5 | 5.5 / 5.5 / 6.0 / 6.0 |
| syndicate | 5.0 | 4.5 | 5.5 | 5.5 | 5.0 / 4.5 / 5.0 / 5.5 |
| enforcer | 5.0 | 4.5 | 2.0 | 6.0 | 5.0 / 4.5 / 2.0 / 6.0 |
| cryptolocker | 6.0 | 5.0 | 2.0 | 6.0 | 6.5 / 5.5 / 2.0 / 6.0 |
| steve | 7.0 | 6.5 | 3.0 | 6.5 | 7.0 / 6.5 / 2.0 / 7.0 |
| **mean** | **5.8** | **5.3** | **4.7** | **6.2** | 5.8 / 5.3 / 4.3 / 6.1 |

**Verdict: below the bar in every category for every character except steve's silhouette (7.0).** Means are flat
against W1 (single scores move ±0.5 between scorers). Auditor, whose sleeves changed most, rose 1.0 in silhouette.
Every W2 change won its blind pair, but the arm work has not moved the absolute numbers. The scorer's top gaps:

- **sasha:** lapels are two floating lens shapes (reference: notched lapels rolling into a V); square shoulder blocks
  and a box side torso; block boots (reference: pumps, bare ankles) and no fringe.
- **trevor:** small head on a long neck with radial dreadlock hair (reference: shaggy swept mop, short thick neck); a
  plain cardigan jacket (no asymmetric lapels or zip); kite crotch panel, blob boots, hands-on-hips half-reads.
- **neil:** a tall spiky afro (reference: messy forward fringe); inflated ring hood and stiff sleeves; kite crotch,
  small narrow head, and neutral/focused/defeated nearly identical behind the glasses.
- **lynx:** a sideways spike mop with the undercut a sliver; the hood reads as two ear lumps, no drawstrings; missing
  chain, flat cargo pockets, blob boots.
- **auditor:** balloon sleeves bulging above the shoulder line; a narrow head under a helmet-like hair cap; no belt
  or buckle, and identical forehead lines in every emotion.
- **syndicate:** coat skirt as two flared panels to mid-thigh and lapel notches floating at the shoulders (reference:
  one long open coat to the knee); flat-top hair on a small head; vest buttons on the tie, a floating pocket, ankle
  pillars, and a tongue-like stressed mouth.
- **enforcer:** a balaclava hood with a small window (reference: full helmet, wraparound visor); six identical
  emotions; square shoulder plates, mitten hands, a flat side view.
- **cryptolocker:** the mask lacks dark eye holes, moustache and goatee; six identical emotions; T-shaped flat upper
  arms, blob sling bag, unstructured pouch, bare hands (reference: fingerless gloves).
- **steve:** six identical smile screens; a smooth capsule wheel with no tread or hub; plain square stickers, a
  grey-nub cup holder, no neck spring or wire wraps.

Common: faceless and bot emotions are blank (3 of 9 characters, pulling the emotion mean down hardest); heads too
small and narrow on long necks, with hair that misses each reference's cut; boxy or balloon shoulders; garment
details (lapels, coat skirts, bags) floating rather than attached; one generic shoe and paddle hand for everyone.

## Tier C completion, Task 18: per-emotion pose and a bust close-up (2026-11-21)

Run ahead of W3 at the user's call (W4 first), because the faceless and bot emotions need its machinery.

- `emotions.<E>.pose.targets` (schema: `$ref` to the top-level `pose`) merge joint by joint over the base pose through
  `emotion_cfg` in `pipeline/draw/engine.py`. `build_paths(emotion=E)` and `frame_passes` apply it themselves, so the
  measurement tools see the posed face too. Each emotion frame rebuilds the posed body under its face.
- **The emotion close-up is now a bust** (floor = shoulder line, `emotion_floor`): sasha's `expressions.jpeg`, the only
  emotion reference, is head and shoulders, and at chin framing no body pose could be seen. The whole head is still in
  frame (Task 3's rule).
- Poses for the six faced humanoids, in head heights. The head moves as crown, head, chin and neck together (the
  collar is placed from the neck, and auditor's and syndicate's sit 0.006–0.025 below the chin). Angry: head −0.03,
  shoulders +0.06. Stressed: head −0.04, shoulders +0.09. Happy: head +0.04, shoulders +0.02, chest +0.03. Focused:
  head −0.04. Defeated: head −0.10, shoulders −0.07.

Blind pair (emotion rows, fresh scorer, order randomised per sheet): **6/6 for the change** (medium confidence; the
tight rows showed the face features more clearly, the bust rows separated the emotions and kept the identity).
Still limiting, per the scorer: the pose is only a vertical bob and a shoulder slump, with no head tilt or turn;
Neutral and Focused are nearly identical; Angry's turned-down mouth reads as sad (trevor, lynx, auditor, syndicate);
the eyes barely change. Goldens moved: the five posed emotions of the six faced humanoids only. Tier A/B gates:
357 passed, 17 skipped.

## Tier C completion, Task 19: pose-only emotions for cryptolocker and enforcer, visor glow (2026-11-21)

- Schema: a humanoid with no `face` may declare `emotions`, each holding only `pose` and `glow` (0–2); a face transform
  under a faceless emotion is rejected. A faceless emotion draws no face paths.
- `emotions.<E>.glow` keys the glow material's colour on that emotion's frame (`palette.glow_hex`: 1 is the palette
  colour, 0 black, 2 white); the palette colour is re-keyed on frame 7, so no turnaround frame changes.
- Poses are larger than the faced six (pose is the only cue): Angry head −0.06, shoulders +0.08; Stressed head −0.05 with
  a 0.05 sideways lean, shoulders +0.18; Happy head +0.06, chest +0.05; Focused head −0.09; Defeated head −0.16,
  shoulders −0.12. Enforcer glow: Angry 1.12, Stressed 0.8, Happy 1.0, Focused 0.65, Defeated 0.35.

Blind pairs (emotion rows, fresh scorers): against no emotions, **2/2 high**; the tuned values against round 1,
**2/2 low**. Still unreadable, per the scorer: Angry and Focused for both. Enforcer's visor is always the same three bars,
so only colour carries it (a glyph that changes shape is the fix, with Task 20's mechanism); cryptolocker's fixed grin
leaves only small head moves in a bust (arms in frame would help). Goldens unchanged (faceless emotions have no face
paths). Tier A/B gates: 357 passed, 17 skipped.

## Tier C completion, Task 20: steve's screen face (2026-11-21)

- Six glyph files in `registry/screens/` (moved from the plan's `features/screen/`, which is the feature-style convention) (new `screen` schema), each a list of small rectangles placed as
  offsets from the screen panel's centre, so the pixel-step shapes suit the CRT. Neutral is the old smiley exactly, so
  steve's turnaround goldens did not move.
- `crt_head.json` draws its face through a `glyphs` slot (a new pseudo-primitive in the part schema) that names the
  screen part. The engine expands it in place into patches from the glyph that `emotion_cfg` selects
  (`emotions.<E>.screen`), or its default outside an emotion frame. steve's emotions also carry small head poses.
- Bot emotions may hold only `screen` and `pose`; a face transform is rejected.

Blind pairs (emotion rows, fresh scorers): against the fixed smiley, **1/1 high**; refined glyphs (continuous slanted
brows, worried Stressed brows, a low Focused brow, drooping Defeated brows) against the first set, **1/1 medium-high**.
Per the scorer, Angry, Stressed, Happy and Defeated are nameable; Neutral is close to mild happy (the reference smiles)
and Focused is close to deadpan. Remaining glyph noise: the Defeated brow-and-eye stack, stepped Angry brows, and a thin
Focused mouth. Goldens unchanged. Tier A/B gates: 357 passed, 17 skipped.

## Tier C completion, Task 9 (W3 syndicate): one long coat (2026-11-21)

- The overcoat was a jacket panel that stopped at the hip, with two separate flared blobs hanging behind it. Two
  filled outlines always draw an edge where they meet, and a blob has no depth control, so rung 2 could not remove
  the hip step (tried: wider panel hip, straighter blobs, squared hems — the panel hem line still cut across).
- Rung 3: the panel primitive gained `skirt` (head heights below its hem joint, default 0), `skirt_flare` and
  `skirt_open` (the opening's share of the skirt hem). A skirted panel carries its own outline to the knee, in every
  view. `skirt: 0` is byte-identical to before. The overcoat now uses `skirt 0.95`, `hem_flare 1.6`, `open_front 0.6`,
  and its two skirt blobs are gone. Only syndicate wears it.
- Blind pair (front, fresh scorer, random order): **1/1 high for the change** ("one continuous A-line piece"). A second
  round, longer and straighter per the scorer's note, was dropped. Narrowing the coat cost front IoU (0.836), and the
  longer hem ran past the reference hem in the height-normalised mask (0.851). Round 1 stays.
- Front IoU 0.8625 → 0.8561 (gate 0.85). The remaining misses are the gap between the arms and the coat, and the
  reference's wider arm line. Goldens moved: syndicate's three views only. Tier A/B gates: 357 passed, 17 skipped.

### Task 9: syndicate's hair redrawn (2026-11-21)

- `hair/slick.json` (syndicate only) redrawn from the annotations: the old flat-top slab put the hairline about 0.2 head
  too high and stood out past the temples. The new cap hugs the skull (half-width 0.345), its top peaks right of
  centre, and the hairline sits at 0.70 of head height (reference 0.71). Volume alone could not lower the hairline,
  so this is rung 2.
- Blind pair (emotion rows, fresh scorer): **1/1 for the change** (medium). Still missing, per the scorer: the
  side-parted, swept-up front with lift. The scorer also called the forehead short; measured, the brows sit high
  (brow_line 0.57 against 0.50), not the hairline low. Front IoU 0.8561 → 0.8613. Goldens moved: syndicate only.
  Tier A/B gates: 357 passed, 17 skipped.

### Task 9: syndicate's face at the measured proportions (2026-11-21)

- Rung 1, from `annotations/front.json` (head height 320 px from the eye line): face half-width `girths.head[0]`
  0.27 → 0.29, cheekbone 1.0, forehead 0.93, jaw 0.76, chin 0.43. The jaw and chin products are unchanged; the cheekbone
  and forehead are wider. `brow_line` 0.57 → 0.51 (measured 0.50) and `brows.length` 1.0 → 1.25. Eye, mouth, nose and
  ear sizes are rescaled so their products with the wider face are unchanged.
- **Brow cap raised from 1.05× to 1.35× the eye's width** (`test_a_brow_is_never_wider_than_its_eye`). syndicate's
  reference brow measures 1.30× his eye (67 px against 51.5 px), so the old cap forbade the reference. 1.35× still
  catches the oversized angry brow the test was written for.
- Blind pair (emotion rows, fresh scorer): **1/1 for the change** (medium): "heavy, low, dark, angled brows pressed onto
  narrowed eyes … the smug, predatory look". Angry, focused and defeated now separate by brow too. Still missing: the
  swept quiff, and a resting smirk. Front IoU 0.8620. Goldens moved: syndicate only. Gates plus the emotion and
  face-detail tests: 414 passed, 17 skipped.

### Task 9: syndicate's emotion mouths (2026-11-21)

- Neutral: `parted` → a small `smirk` (openness 0.5, corner 0.1, rot 0.03), the reference's resting face. Stressed:
  `open_o` (it read as a tongue or a gasp) → a wide, tense `grimace`. Angry: corners −0.3 → −0.08, so it reads less
  as sad.
- Blind pair (emotion rows, fresh scorer): **1/1 for the change** (medium-high). Neutral now reads as "smug,
  self-satisfied". The old Stressed "makes him look rattled", which breaks the brief. Weakest frame now: Focused,
  which is close to Angry. Stressed partly overlaps Angry and Defeated. Goldens moved: three syndicate emotion frames.
  Gates plus emotion tests: 390 passed, 17 skipped.

### Task 9: syndicate's tie tucks into the waistcoat; the coat hangs over the legs (2026-11-21)

- The shared `tie` (auditor wears it too) ran down over the waistcoat, and the vest buttons were painted on it. The
  tie draws on `garment_shadow`, above every base fill, so no waistcoat fill can cover it without also covering the
  coat. New syndicate-only `tie_short.json`: the blade tapers to nothing at the waistcoat's V point, so it reads as
  tucked in. Four vest buttons sit at the reference spacing below it.
- Rung 3, panel: a skirted panel's depth is never farther than the nearer leg at its hem (interpolated hip → knee).
  On the centre plane, the near trouser leg drew over the coat in quarter and profile (visible before Task 9 too).
  Known limit: the trouser leg's side shade band is an overlay and can only be hidden whole, so a dark strip still
  shows through the coat in profile.
- Blind pair (front, fresh scorer): **1/1 high for the change**. Still missing, per the scorer: bolder buttons, a
  clear V with shirt either side of the tie, the vest's welt pockets, narrower lapels. Front IoU 0.8621. Goldens:
  syndicate's three views only. Gates plus primitives: 568 passed, 17 skipped.

### Task 9, round 1 score: syndicate (independent scorer, 2026-11-21)

| | Sil | Turn | Emo | Tech |
|---|---|---|---|---|
| W2 | 5.0 | 4.5 | 5.5 | 5.5 |
| Task 9 round 1 | 5.2 | 5.0 | 5.6 | 6.5 |

Gains in every category, all still below the bar. The scorer's top gaps, costliest first:

1. The coat's upper body: puffed shoulder bumps where the reference has square tailored shoulders, lapels drawn as
   long closed loops that read as suspenders, and too little open-front V below the waist.
2. The head: flat helmet hair where the reference has swept-up volume, a tapering jaw where it has a broad square one,
   and large ears.
3. Lower legs: trousers end above the ankle, a dark ankle stub, then a boxy toeless shoe.

Also named: Angry, Focused and Neutral sit close together; eyeliner-like upper lids; the side view's trouser shade
strip; a stray line under the waistcoat in quarter.

### Task 9, round 2: syndicate's trousers reach the shoe (2026-11-21)

- Rung 3, tube: `extend_b` carries a tube past its *to* joint (the mirror of `extend_a`). The default is 0,
  byte-identical, also for round caps. syndicate's look passes `{"type": "trousers_slim", "params": {"extend_b":
  0.15}}`, so the hem falls to just under the shoe top, and shoes are listed before trousers so the hem breaks over
  the shoe. sasha (the other wearer, bare ankles in her reference) is unchanged.
- Blind pair (front, fresh scorer): **1/1 high** ("no ankle shows… the shoe reads as attached to the leg"). Still
  missing: lace-up oxfords with toe, sole and heel, and the trouser stripe. Known limit: in quarter and profile, the
  shared `foot.json` ankle-to-toe tube still draws over the trouser hem (depth). It is shared by all eight humanoids,
  so fixing it is a separate change.
- Gate fixes from the first full run after round 1: `tie_short`'s side blade gained a control point (density floor
  48), the measurement vocabulary maps `tie_short` to the tie region, and syndicate's head depth went 0.483 → 0.52.
  The wider face had put his depth/width ratio (1.67) outside the measured characters' band (1.77–2.15). The
  `bound_box_z` fixture re-recorded syndicate's z_max from the rebuilt .blend (7.9971 → 7.9371, the lower hair; the
  Blender bound box equals the pure frame bounds). Gates plus the previously failing files: 1127 passed, 17 skipped
  before the fixture, then `test_sprite_framing` 39 passed. Front IoU 0.8616.

### Task 9, round 2: syndicate's lapels (2026-11-21)

- `overcoat.json` (syndicate only): the notch primitive's smooth blob, stretched to length 2.4, read as two long
  loops ("suspenders"). Front and quarter now draw each lapel as an explicit blob that hugs the coat's inner edge,
  wide at the shoulder line with a notch, tapering to a point at the waistcoat's V. The lapels are anchored at the
  neck so they sort in front of the panel, and the notch is kept for profile only. The coat's dashed outline seam
  is removed: its dashes across the shoulders were the "shade spikes" in every close-up, and the reference has no
  dashed seams.
- Blind pair (front, fresh scorer): **1/1 for the change** (low-medium): "reads as lapels folded back, though a bit
  popped". The popped tops also failed `test_front_proportions_are_within_tolerance` (shoulder/head 2.16 against
  2.47; the tops widened the measured head row), so they were lowered below the neck. That gate passes, and the
  lapels lie flatter, as the scorer's note asked. Front IoU 0.8607. Goldens: syndicate's three views. Gates: 746
  passed, 17 skipped.

### Task 9, round 2: a squarer jaw for syndicate, lost (2026-11-21)

- Tried (rung 1): `jaw_width` 0.76 → 0.83 (the annotated jaw angle measures 0.24 head), `chin_width` 0.43 → 0.55,
  smaller and more inset ears. That followed round 1's "broad, square jaw" gap.
- Blind pair (emotion rows, fresh scorer): **0/1, lost** (medium). The scorer read the reference as "lean and angular,
  with a tapered jaw and a defined chin" and preferred the narrower jaw. Reverted. Two scorers disagree on the jaw,
  so it stays at the measured round-1 values. Both name the swept, side-parted quiff as the head's remaining gap.

### Task 9, round 2: syndicate's quiff (2026-11-21)

- `hair/slick.json`: the crown is lower on the left and sweeps up to the right into two small tufts, and the short
  shadow strand became a long side-part sweep. The first version (tufts at 0.61/0.64 head above the head joint) won
  its blind pair 1/1 medium-high but failed `test_front_proportions_are_within_tolerance` (shoulder/head 2.99 against
  2.47). Any hair taller than the old peak (0.56) makes the sprite camera shrink the body, and the band metric's
  16% row slides down the shoulder slope. Lapel height and hair width did not move it.
- The kept version caps the tufts at the old peak. Blind pair against the same "before": **1/1 medium** ("side-swept
  quiff … echoes the reference more closely"). Still missing: a taller, layered quiff with more tufts and strands;
  the gate caps height. `bound_box_z` re-recorded from Blender (7.93749, equal to the pure bounds). Goldens:
  syndicate only. Gates: 521 passed, 17 skipped before the fixture; sprite framing 39 passed.

### Task 9, round 2: a stronger Angry and a calmer Focused, lost (2026-11-21)

- Tried: Angry brows knitted harder (inner −0.16, outer +0.18) with a wider grimace (openness 0.95); Focused with level
  brows, narrower eyes and a smaller closed mouth.
- Blind pair (emotion rows, fresh scorer): **0/1, lost** (low-medium). The fuller angry mouth read as "sulky or
  pouting" and blurred into Stressed and Defeated. The old compressed mouth reads as "cold, clenched anger". Reverted.
  The weakest frame now, per that scorer, is Happy, which is barely different from the Neutral smirk.

### Task 9, round 2 score: syndicate (independent scorer, 2026-11-21)

| | Sil | Turn | Emo | Tech |
|---|---|---|---|---|
| W2 | 5.0 | 4.5 | 5.5 | 5.5 |
| round 1 | 5.2 | 5.0 | 5.6 | 6.5 |
| round 2 | 5.5 | 5.2 | 5.9 | 6.5 |

Another gain in three categories, all still below the bar. Top gaps now: (1) shoulder, collar and lapel region:
puffed shoulder caps, grey gaps and stacked outlines around the neck in the close-ups, and no shirt collar points.
This scorer also wants the lapels longer, toward the waist; round 1's scorer called the long ones "suspenders".
(2) Side view: a hard trapezoid coat with no neck, and a black bar from mid-coat to the floor. (3) Hair still short of
the reference's volume (the proportion gate caps its height); neutral and happy, and angry and focused, sit close.

### Task 9, round 3: syndicate's shoulders and side bar (2026-11-21)

- Rung 1, look params only (the shared pieces stay unchanged): `dress_shirt` gets `head_cap: flat`, because its
  round sleeve caps were the "puffed shoulders" poking above the coat; `trousers_slim` gets `shade: 0`, because its
  side shade band was the black bar showing through the coat in profile.
- Blind pair (front, fresh scorer): **1/1 high**. A straight sloping shoulder line with a squared corner, where the
  old version made a "bump-dip-bump". The side view loses the bar. Front IoU 0.8594. Goldens: syndicate's three
  views. Gates: 747 passed, 17 skipped.

### Task 9, round 3 score and close: syndicate (independent scorer, 2026-11-21)

| | Sil | Turn | Emo | Tech |
|---|---|---|---|---|
| W2 | 5.0 | 4.5 | 5.5 | 5.5 |
| round 1 | 5.2 | 5.0 | 5.6 | 6.5 |
| round 2 | 5.5 | 5.2 | 5.9 | 6.5 |
| round 3 | 6.0 | 5.3 | 6.25 | 7.0 |

Every round gained, but no category meets the bar. Task 9 closes here on a time box (see the ledger ruling). What
still blocks syndicate, with the rung each needs:

- **Waistcoat V and shirt collar** (rung 2, `waistcoat.json`/`dress_shirt` look params): the vest reads as a column up
  to the neck, the crimson shirt and its collar points do not show, and the hem is flat rather than pointed.
- **Breast pocket**: the shirt's box pocket floats across the vest and lapel edge. It should be a thin welt on the
  coat (rung 1 look param or rung 2).
- **Side view torso** (rung 2/3): the coat is a trapezoid block with the head forward of it, with no chest or lapel
  profile.
- **Head identity** (rungs 1-2): slab brows, cheek strokes that read as scars, oversized ears, and quiff height
  capped by the shoulder/head band gate. Scorers disagree on the jaw (one wants it squarer, one lost that pair).
- **Emotions** (rung 1): Neutral, Angry and Focused sit too close, and a one-sided smirk does not read at bust size.
  The stronger Angry trial lost.
- **Shoes** (rung 2, shared with auditor): blocky stubs, not oxfords. **Hands** (shared): small mittens.
- Known limits: the shared `foot.json` ankle tube draws over the trouser hem in quarter and profile, and overlays can
  only be hidden whole.

## Tier C completion, Task 10 (W3 enforcer): a wraparound visor that changes per emotion (2026-11-21)

- **Helmet** (`helmet_visor.json`, enforcer only): the small shield window inside a thick rim (a balaclava read) is now
  a visor about 0.87 of the helmet's width with a flat brow and a V to the chin guard, measured from `front.png`; ear
  cups in front, quarter and side. Blind pair: **1/1 for the change** (medium; "reads as a riot helmet" against "a
  hood or balaclava").
- **Visor glyphs** (rung 3): a faceless emotion may name a `screen` glyph (schema), and a `glyphs` slot passes its
  `views` to the patches it draws, so the visor display stays off the profile. Six `registry/screens/visor_*.json`
  glyphs: Neutral is the old three scan bars exactly; Angry, slanted pixel brows over narrowed eyes; Stressed, a
  broken zigzag; Happy, raised arc eyes; Focused, a scan line with a lock box; Defeated, drooping dim eyes. Blind
  pair: **1/1 for the change** (high; the scorer named Neutral, Angry, Happy, Focused and Defeated unaided). Weakest:
  Stressed reads as glitch, Happy as smug.
- **Plate carrier in profile** (`plate_carrier.json`, enforcer only): the side strip with forked, notched ends (a
  stroke artifact) is now a clean slab flush with the chest front. Blind pair (side view, built by hand since enforcer
  has no side reference): **1/1 for the change** (medium). Still weak in profile: the back panel is a dark wedge and
  the carrier shows little bulk.
- **Dropped without a pair:** a high collar tube under the helmet. The helmet sits on the vest (head offset −0.18), so
  the collar showed as a 1–2 px band.
- **Shoulder guards** (`armour_guards.json`, enforcer only): wider domed guards (±0.30) that cap the jacket's
  shoulder corner, instead of boxes hanging below it. The dome top stays at the shoulder joint: a top 0.15 higher
  entered the proportion metric's head band (the helmet sits low) and dropped shoulder/head to 1.11 against 1.93.
  Blind pair: **1/1 for the change** (medium; "a broad, sloped armoured shoulder line").
- **Round 1 score** (fresh scorer, no history): silhouette **5.5**, turnaround **5.0**, emotion **6.5**, technical
  **6.0** (W2: 5.0 / 4.5 / 2.0 / 6.0). The visor and its six displays "read well". Top gaps: a long tapered tunic to
  the hips where the reference vest stops at a gear-laden belt (no thigh holster, logo or badge); boxy tube arms, tiny
  hands, straight column legs and blob boots; a thin side profile with detached plates and a skewed quarter pelvis.
  Technical: stray wavy seam lines across the forearms.
- **Round 2, sleeve cuff line off** (look param `cuff: 0.0` on enforcer's `zip_jacket`): the sleeve's cuff stroke ran
  past both forearm edges; the wrist band already draws the cuff. Blind pair: **1/1 for the change** (medium-high).
  cryptolocker wears the same jacket (check in its task). Not taken: a vest that stops at the belt (`hem_at` 0.3 left
  bare torso above `cargo_joggers`, whose top sits at the hip); a neutral black outline (the cast-wide warm near-black
  line test). Quarter view: the near trouser leg is one slanted slab over the far leg (shared trousers/leg drawing).
- **Round 2, visor displays refined:** Stressed is worried brows rising to the centre over a jittery mouth (was a
  glitch scatter); Happy gets a stepped smile under its arc eyes; Defeated's glow 0.35 → 0.5. Blind pair: **1/1 for
  the change** (medium; the scorer named Angry, Stressed, Happy, Focused and Defeated unaided). Weakest now: Neutral
  (three offset dashes read as a data readout) and a Happy a little warm for a cold machine.
- **Round 2 score** (fresh scorer): **5.5 / 5.0 / 6.5 / 6.0**, unchanged from round 1. Top gaps: missing kit (belt
  gear and cuffs, thigh holster, shoulder radio and antenna, a real logo and badge); thin outline (tube arms, column
  legs, blob boots); the side vest plate still floats forward of the chest, and the quarter trousers split.
- **Round 3, shoulder radio and side plate** (`plate_carrier.json`): a radio on the left vest strap with an upright
  antenna (front only; in the quarter view the antenna crossed the visor), and the profile slab pulled 0.05 back onto the
  chest. Blind pair (front and side sheet): **1/1 for the change** (medium, on the radio; the scorer saw the side
  views as equal).
- **Round 3 score** (fresh scorer): **5.5 / 5.0 / 6.5 / 6.0**, unchanged for two rounds, so the task closes on the
  time box (W2 → close: 5.0 / 4.5 / 2.0 / 6.0 → 5.5 / 5.0 / 6.5 / 6.0). The scorer's "visor on the back of the head in
  profile" is a misread: visor, chest plate and boot toes all face left in the side render.

**Enforcer blockers, with their rung:**
- Body mass: tube arms, stubby hands, straight column legs and blob boots (shared `arm`/`hand`/`leg`/`foot` bodyparts
  and `boots_combat`, rung 2; a per-character limb girth pass is rung 1 but moves the front IoU).
- A tunic torso to the hips where the vest should stop at a gear belt: `zip_jacket` `hem_at` together with
  `cargo_joggers`' rise and `duty_belt`'s height (rung 2).
- Chest logo and badge are white blocks: a logo needs glyph-like marks on the carrier (the `glyphs` slot could carry a
  fixed glyph, rung 2).
- Quarter trousers: the near leg is one slanted slab over the far leg (shared trousers/leg drawing, rung 2–3).
- Emotion: no visible pose change in the bust frames for a faceless figure; Angry and Stressed close; Neutral reads as
  a readout.

## Tier C completion, Task 11 (W3 cryptolocker): the Fawkes mask redrawn (2026-11-21)

- **Mask features** (`mask_fawkes.json`, cryptolocker only): the outlined eye and brow ovals, wavy grin and hollow beard
  are now filled shapes placed from `front.png`: dark almond eye holes, thick arched brows dipping to the nose, a
  handlebar moustache with curled ends over a thin smile line, a nose-base line, a pointed goatee and grey cheek
  creases (`shirt.shadow`); profile marks moved inside the mask edge. Dark fills use the `hair` role (the line role
  has no fill; cryptolocker draws no hair). Blind pair (face close-up + profile head): **1/1 for the change** (high;
  "dark slit eyes under heavy brows, a curled handlebar moustache and a pointed black goatee"). Gates: 357 passed,
  17 skipped. Goldens: cryptolocker front/side/quarter only.
- **Pose-carried emotions with arms in frame** (rung 3 + rung 1): `framing.bust` (a joint; cryptolocker: `waist`)
  lowers the emotion close-up so the arms show, and `hands.aim` (0–1) turns each hand blob toward its hand joint, so a
  raised forearm no longer ends in a hand hanging straight down (default off; every other character unchanged).
  cryptolocker's emotions add arm poses: Angry fists raised before the chest, Stressed hands gripping the hood,
  Happy fingers steepled at the chin, Focused the wrist device raised to the face; Defeated keeps the head and
  shoulder drop. The sling bag is a shadow overlay drawn above all skin, so hands are posed clear of it. Blind pair
  (emotion rows): **1/1 for the change** (high; Neutral, Stressed and Focused named unaided, Angry fairly, Happy
  partly; Defeated still close to Neutral). Full-body front (the rest hands turn ~9°): **equal** (low). Gates: 414
  passed, 17 skipped; cryptolocker's dead-key scan passes. Goldens: cryptolocker front and quarter.
- **Round 1 score** (fresh scorer, no history): silhouette **5.3**, turnaround **4.9**, emotion **4.8**, technical
  **5.4** (W2: 6.0 / 5.0 / 2.0 / 6.0; single-scorer moves of ±0.5 are noise, the emotion gain is not). The mask "reads
  clearly" (7.0 as an item). Top gaps: rigid slab arms and right-angle shoulders, flat mitten hands, and an arm
  hanging as a separate panel in profile; a long barrel jacket to the crotch instead of a bomber ending at the belt;
  an under-drawn sling bag, USB pouch and boots. Emotion: Angry and Happy share "two hands at the chest" and read as
  pleading; Defeated is close to Neutral. Technical: spiky stroke ends at the cuffs, the hood's cowl outline across
  the shoulders in the close-ups.
- **Round 2, emotion poses re-cut:** Angry hands on hips with elbows flared (was fists at the chest, read as
  pleading); Happy one arm raised in a wave (was steepled fingers); Defeated a deeper slump (head −0.24, shoulders
  −0.2) with the arms hanging inward in front. Blind pair (emotion rows): **1/1 for the change** (high; all six named
  unaided, Angry the softest). Gates: 373 passed, 17 skipped. No golden change (faceless emotions draw no face paths).
- **Round 2, fingerless gloves and no cuff stroke:** a new `gloves_fingerless.json` (cryptolocker only; a dark
  `trousers`-role blob over the palm that leaves the fingertips bare, aimed with the hand) and look param `cuff: 0.0`
  on his `zip_jacket` (the cuff stroke overhung the forearm, as on enforcer). Vocabulary region `gloves` added. Blind
  pair (full body + hand crop): **1/1 for the change** (high; "dark fingerless gloves with only the fingertips
  showing"). Gates: 501 passed, 17 skipped. Goldens: cryptolocker only.
- **Round 2, a shorter bomber, lost:** `zip_jacket` `hem_at` 0.3 with `cargo_joggers` `hem_at` 1.0 (the seat panel
  carried to the hip so no torso shows). Blind pair: **0/1** (medium; the seat read as "a wide rectangular block, like
  shorts or a skirt panel" and the legs looked short). Reverted. A bomber needs a jacket hem band and a trouser seat
  that tapers into the legs (`cargo_joggers` panel shape, rung 2).
- **Round 2, the sling bag** (`sling_bag.json`, cryptolocker only): the narrow capsule is now a flat rounded
  rectangle (about 0.85 × 0.45 head units) set diagonally from the right shoulder, measured from `front.png`. Blind
  pair: **1/1 for the change** (medium; "reads as a pouch"; still smaller than the reference, no strap past it).
  Gates: 357 passed, 17 skipped. Goldens: cryptolocker only.
- **Round 2 score** (fresh scorer): **5.6 / 5.9 / 6.1 / 6.4** (round 1: 5.3 / 4.9 / 4.8 / 5.4), a gain in all four.
  The six poses are "distinct" and the gloves, USB pouch and wrist device are present. Top gaps: slab arms set away
  from a barrel torso with gaps at the armpits and hard elbow seams; the bag still small, no ribbed waistband,
  missing sleeve pocket and slanted pockets; a 5.3-head look (hood), splayed tube legs and blob boots. Emotion:
  Angry reads as impatient, Defeated keeps square shoulders.
- **Round 3, arms closer to the body, lost:** base-pose elbows ±1.15 → ±1.05, wrists ±1.24 → ±1.12 (front IoU
  0.8705 → 0.8721). Blind pair: **0/1** (low; the scorer judged the unchanged render's arms the tighter of the two and
  called the pair near-equal). Reverted.
- **Round 3, a hunched Angry and a deeper Defeated, dropped:** Angry head −0.12 / shoulders +0.18, Defeated head
  −0.28 / shoulders −0.2 (deeper drops pushed neck skin above the shoulders and the drawstrings onto the mask). Blind
  pair: **equal** (medium; no visible difference at close-up scale). Reverted.
- **Close:** round 3 kept no change, so the round 2 score stands and the task closes on the three-round time box
  (W2 → close: 6.0 / 5.0 / 2.0 / 6.0 → 5.6 / 5.9 / 6.1 / 6.4). Full suite at close: one dead key (Happy hand straight
  above its wrist, so its `dv` never turned the hand) fixed by tilting the wave hand out 0.05.

**Cryptolocker blockers, with their rung:**
- Slab arms and right-angle shoulders with hard elbow seams, set off a barrel torso (shared `zip_jacket` sleeve and
  torso girths, rung 1–2; moving the arms in lost its pair).
- A bomber that ends at a ribbed band at the belt: needs a jacket hem band and a trouser seat that tapers into the legs
  (`zip_jacket` + `cargo_joggers`, rung 2; the plain short hem lost its pair).
- Missing details: upper-sleeve zip pocket, slanted chest pockets, flapped cargo pockets, knee seams, boot laces
  (rung 2 parts).
- Emotion: no hood tilt (no head roll in a pose, rung 3); Angry reads as impatient; the slab arms dominate the bust.
- Side view: the far sleeve shows as a slab behind the back; drawstrings float forward.

## Tier C completion, Task 12 (W3 trevor) (2026-11-21)

- **A soft mop instead of spiky hair, lost:** `tousled.json` (trevor only) redrawn as a rounded, gently waved mop
  with a strand-tipped fringe, sides at ±0.45 (narrower failed the shoulder/head proportion gate) and the crown
  lowered 0.71 → 0.63; side and quarter outlines smoothed. Blind pair: **0/2** (front+side medium-high, emotions
  high; "a smooth rounded mop like a helmet… close to an afro", where the spiky version "reads as the reference's
  messy rocker cut"). Reverted. The W2 "radial dreadlock" remark is not borne out by a direct comparison.
- **A short, thick neck** (rung 1): `neck_frac` 0.05 → 0.025, `neck_hw` 0.26 → 0.29, neck girth 0.30 → 0.32; the
  freed length goes to the legs (`thigh_frac` 0.189, `shin_frac` 0.2) so the feet stay on the floor and the frame
  bounds are unchanged. Blind pair: **2/2 for the change** (front+side medium, emotions low-medium; "head set into a
  wide jacket collar"). Gates: 398 passed, 17 skipped. Goldens: trevor only.
- **Biker lapels** (`leather_jacket.json`, trevor only): two lapel blobs at the neck (front and quarter), measured
  from `front.jpeg` and scaled to the model's shoulders, give a raised collar and wide folded-back lapels with the
  right one larger (asymmetric); the notch now draws only in profile. Blind pair: **1/1 for the change** (low-medium;
  "distinct folded lapels and a raised collar"; the collar tops read a little like bumps over the shoulders).
  Gates: 501 passed, 17 skipped. Goldens: trevor only.
- **Round 1 score** (fresh scorer): **5.5 / 4.8 / 6.3 / 6.1** (W2: 5.5 / 5.0 / 5.5 / 6.0). Top gaps: a long narrow
  head under spiky hair with a soft jaw and faint stubble, a symmetric smirk; the jacket still lacks zips,
  epaulettes and the belted waist strap, and the lapels read weakly; a near-invisible hip pouch, a crotch yoke panel,
  black blob boots (reference: dark brown lace-ups). Technical: a grey stroke across the upper chest, humps over the
  shoulders, a disjointed side jacket.
- **Round 2, a cocky resting smirk and a narrowed Focused:** Neutral raises the right brow (dv +0.03) and tilts the
  smirk further (rot 0.1, corner 0.1); Focused narrows the eyes (lid 0.5, squint 0.32) under lowered, knitted brows
  with a tighter mouth. Blind pair: **1/1 for the change** (low-medium; "the only frame in either row near the
  reference's cocky half-smirk"). Gates: 357 passed, 17 skipped. Goldens: trevor's Neutral/Focused and those that
  inherit the resting face.
- **Round 2 score** (fresh scorer): **5.3 / 5.0 / 6.3 / 7.0** (round 1: 5.5 / 4.8 / 6.3 / 6.1): technical up, the rest
  flat. Top gaps: the collar reads as "a thick grey band across the neck… a neck brace" and the tee's centre line as a
  zip; a crotch apron panel, a barely visible pouch, black blob boots; a soft long jaw, faint stubble, starburst hair.
- **Round 3, the tee's neck band and centre seam removed** (`tshirt.json`, trevor only): the neck rib is a
  `shirt.shadow` overlay, so it drew over the jacket and lapels as a grey bar (a "neck brace"); thinning it did not
  help. The dashed centre seam went with it. The tee panel's own centre line stays (a closed panel's two halves).
  Blind pair: **2/2 for the change** (front+side low-medium, emotions medium). Gates: 357 passed, 17 skipped.
  Goldens: trevor only.
- **Round 3 score** (fresh scorer): **5.2 / 4.6 / 5.7 / 6.8**, flat within scorer noise (round 1: 5.5 / 4.8 / 6.3 /
  6.1; round 2: 5.3 / 5.0 / 6.3 / 7.0). Task closes on the three-round time box (W2 → close: 5.5 / 5.0 / 5.5 / 6.0 →
  5.2 / 4.6 / 5.7 / 6.8). Every kept change won its pair (neck 2/2, lapels 1/1, smirk 1/1, tee band 2/2); the absolute
  scores did not move.

**Trevor blockers, with their rung:**
- Head and hair: a long, narrow face with a soft chin (head style `angular`, rung 1–2); the spiky hair is preferred
  over a soft mop in a direct pair but still reads as "dreadlocks" in absolute scoring; a swept-back cut with crown
  volume is untried (rung 2).
- Hands-on-hips pose: the forearms hang beside the hips; the reference's flared elbows need the hands at the waist
  front (rung 1 `pose.targets`, front IoU 0.889 has room).
- Jacket identity: no asymmetric zip, belt strap, chest zip pocket or cuff zips; the round sleeve caps read as lumps
  by the neck (`leather_jacket.json`, rung 2).
- Lower body: the jeans' seat blob reads as a crotch yoke; orange knee bars; tiny cargo pockets; near-invisible pouch
  (dark on dark: `belt_holster` has no olive role); near-black boots (shared `boots_combat` takes `suit`; a brown boot
  needs a role per piece or a palette role, rung 2–3).
- Quarter view: the head turns to near-profile against a three-quarter body (shared quarter projection, rung 3).

## Tier C completion, Task 13 (W3 neil) (2026-11-21)

- **Shaggy, wide, low hair** (`messy.json`, neil only): the tall narrow spiky column becomes the reference's outline
  scaled 0.85: tufts flaring sideways past the temples, a crown 0.65 high (was 0.70), a fringe of points ending above
  the brows (a first version down to the brows hid them; the scorer named that, so it was raised). Blind pair round 1
  discarded (the scorer swapped the letters on the body sheet; checked against the sheet). Round 2, fresh scorer:
  **2/2 for the change** (medium; "matches the reference's shaggy mop… B's tall spiky crown reads like a cockatoo").
  Bound-box fixture: neil re-recorded from the rebuilt `.blend` (equal to the pure frame bounds). Gates: 398 passed,
  17 skipped. Goldens: neil only.
- **A broader jaw, lost:** `jaw_width` 0.84 → 0.9, `chin_width` 0.38 → 0.5. Blind pair: **0/2** (low-medium and medium;
  the narrower, tapered jaw "reads more like the lean, gaunt reference"). Reverted; W2's "small narrow head" is not
  borne out at the jaw.
- **Round 1 score** (fresh scorer): **5.0 / 5.4 / 6.3 / 7.1** (W2: 5.5 / 5.5 / 5.5 / 6.5). Top gaps: the hair still too big
  and curly ("low and close to the skull, mostly straight" in the reference); a boxy hoodie with tube sleeves where
  the reference's are pushed up to bare forearms; a jeans "shield" panel below the hoodie hem and jeans poking through
  in profile. Emotion: Stressed and Focused too close to Neutral/Angry.
- **Round 2, Stressed and Focused pulled apart:** Stressed lifts the inner brows (0.3), opens the eyes wide (squint
  −0.45) and opens a small "o" mouth; Focused levels and lowers both brows over narrowed eyes (lid 0.42, squint 0.38)
  with a small closed mouth, away from Angry's V. Blind pair (emotion rows): **1/1 for the change** (low-medium;
  "Stressed plainly distinct… A's six are more distinct as a set"). Gates: 357 passed, 17 skipped. Goldens: neil's
  Stressed and Focused.
- **Round 2, the jeans seat no longer hangs below the hoodie** (`jeans_slim.json`, neil only): the seat blob's
  pointed bottom (1.4 below the waist) is now a shallow V at 1.2. Blind pair: **1/1 for the change** (medium; "the
  hoodie sits straight on the trousers"). Gates: 357 passed, 17 skipped. Goldens: neil only.
- **Round 2 score** (fresh scorer): **5.3 / 5.0 / 6.3 / 6.5** (round 1: 5.0 / 5.4 / 6.3 / 7.1), flat. Top gaps: in
  profile the jeans seat bulges past the hoodie front and back and draws over it; boxy hoodie and slab sleeves with no
  cuffs; the hair still a "starburst"; quarter glasses floating outside the head.
- **Round 3, the seat inside the hoodie in profile** (`jeans_slim.json`): the seat's side outline 0.8× as deep and its
  quarter outline 0.9×, both ending at 1.2 below the waist like the front. Blind pair: **1/1 for the change** (high;
  "the hoodie's back edge is clean and straight"). Gates: 357 passed, 17 skipped. Goldens: neil only. The leg tubes
  still draw over the hoodie hem in profile (leg `extend_a`, shared tube drawing).
- **Round 3 score** (fresh scorer): **5.5 / 5.2 / 6.5 / 7.3** (round 2: 5.3 / 5.0 / 6.3 / 6.5), a small gain in all
  four. Task closes on the three-round time box (W2 → close: 5.5 / 5.5 / 5.5 / 6.5 → 5.5 / 5.2 / 6.5 / 7.3).

**Neil blockers, with their rung:**
- Hair: still read as a "spiky ball" in absolute scoring though the wide low mop won its pair; the reference is swept
  to one side and close to the skull, and the hair highlight arc and three strand stripes read as a cap
  (`messy.json` overlays, rung 2).
- Head: a narrow V face on a long neck (a broader jaw lost its pair; the neck is untried, rung 1).
- Hoodie: square sleeve caps, slab sleeves with elbow seams, no pushed-up sleeves or bare forearms (`hoodie.json`,
  shared with lynx, rung 2).
- Legs: straight wide jeans where the reference is slim and tapered (`jeans_slim` leg girth, rung 2); the leg tubes
  draw over the hoodie hem in profile.
- Quarter: the head turns further than the body and the glasses float past the face (shared quarter projection and
  `glasses_thick`, rung 2–3).
- Emotion: face only; no shoulder pose support; Focused still close to Neutral.

## Tier C completion, Task 14 (W3 lynx) (2026-11-21)

- **A darker shaved side, lost:** the undercut patch's role `skin.shadow` → `hair.shadow`. Blind pair: **0/2** (low and
  low-medium; it rendered as "a cool grey band… like a helmet edge", where the warm skin shadow "reads as buzzed
  scalp"). Reverted.
- **Visible drawstrings and cuffs** (rung 1): lynx's palette sets `suit.shadow` to a charcoal `#454B4E` (the derived
  shadow of her near-black suit was invisible on it), which lifts the hoodie drawstrings, cuff bands and boot band.
  Blind pair: **2/2 for the change** (medium and low-medium; "the drawstrings read clearly as two cords"). Gates: 357
  passed, 17 skipped. Goldens: unchanged (a colour, not a path).
- **Round 1 score** (fresh scorer): **5.5 / 5.3 / 6.6 / 7.4** (W2: 5.5 / 5.5 / 6.0 / 6.5). Top gaps: the hair a spiky
  starburst with a heavy outline (reference: a soft sweep, close-shaved side); a square box hoodie, tube arms,
  straight joggers and splayed boots; the wallet chain missing ("the key secondary silhouette read").
- **The hip cable** (new `coil_cable.json`, lynx only): a near-black loop hanging from the waistband at the image-right
  hip with dashed coil ridges, front and quarter, placed from `front.jpeg`; vocabulary region `cable` added. Blind pair:
  **1/1 for the change** (medium; "adds the hip-hanging accessory the reference shows, on the same side"; reads as a
  single cord and is absent in profile). Gates: 504 passed, 17 skipped. Goldens: lynx front and quarter.
- **Round 2, Focused and Defeated pulled apart:** Focused levels and lowers both brows over narrowed eyes (lid 0.48,
  squint 0.42) with a pressed, slightly tilted mouth; Defeated tilts the inner brows up, drops the lids (0.6) and
  deepens the frown. Blind pair (emotion rows): **1/1 for the change** (low-medium; "the six look more distinct as a
  set"). Gates: 357 passed, 17 skipped. Goldens: lynx's Focused and Defeated.
- **Round 2 score** (fresh scorer): **5.5 / 6.0 / 6.6 / 7.4** (round 1: 5.5 / 5.3 / 6.6 / 7.4): turnaround up. Top gaps:
  a rigid box hoodie with square shoulders and sleeves to the wrist (reference: pushed-up sleeves, bare forearms);
  the hair a spiky starburst with a faint shaved side; straight-tube joggers, and no chain in profile.
- **Round 3, the cable in profile:** `coil_cable` gains side points (a loop at the back hip, behind the hand) and drops
  its view filters. That also brings the wardrobe per-view-filter share back under its 25% cap (the full suite at
  the end of round 2 failed the two budget tests at 68/270 after Tasks 12–14 added filtered parts). Blind pair:
  **1/1 for the change** (medium; "its front and side views agree, which matches the reference"). Gates: 594 passed,
  17 skipped. Goldens: lynx only.
- **Round 3 score** (fresh scorer): **5.3 / 5.3 / 6.6 / 6.8**, flat within noise (round 1: 5.5 / 5.3 / 6.6 / 7.4; round 2:
  5.5 / 6.0 / 6.6 / 7.4). Task closes on the three-round time box (W2 → close: 5.5 / 5.5 / 6.0 / 6.5 → 5.3 / 5.3 / 6.6 /
  6.8). Every kept change won its pair (drawstrings 2/2, cable 1/1 and 1/1, emotions 1/1).

**Lynx blockers, with their rung:**
- Hoodie: a rigid box with square shoulders and tube sleeves to the wrist; the hood reads as two knobs at the neck
  (reference: sloped shoulders, sleeves bunched at the forearm, a draped hood ring) (`hoodie.json`, shared with neil,
  rung 2; pushed-up sleeves need a sleeve that stops short of the wrist and a bare forearm, rung 2–3).
- Hair: sawtooth crown with a heavy brown outline; the shaved side reads as a translucent slab (a darker patch lost its
  pair; the outline weight is cast-wide, rung 3).
- Lower body: straight joggers with no taper or gathered ankle; small flat cargo pockets (`cargo_joggers`, rung 2).
- Profile: head forward with no visible neck; a fist in front of the thigh (pose and side head, rung 1–2).
- A semi-transparent chin shade over the neck in every close-up (shared jaw shade feature, rung 2).

## Tier C completion, Task 15 (W3 sasha) (2026-11-21)

- **Blazer lapels as blobs, lost:** two lapel blobs at the neck (front, side, quarter; notch removed) measured from
  `front.jpeg`. Version 1 (collar to 0.25 above the neck): **0/2** ("a high wrapping collar… like a neck brace", pale
  triangles at the waist). Version 2 (collar lowered, V widened, tips to the waist; front IoU 0.8506): **1/2**, front
  sheet for (medium; "a converging V… reads as a closed suit jacket"), emotion sheet against (low). A tie is not a
  majority: reverted.
- **Round 1 score** (fresh scorer): **5.2 / 4.5 / 6.4 / 7.0** (W2: 6.0 / 5.5 / 6.5 / 6.0; within scorer noise). Top
  gaps: box shoulders and a blazer open its whole length with ellipse lapels; short legs (crotch at 61% of height),
  wide straight trousers, blunt feet; a rectangular face on a tube neck, ears showing through the bob; Focused nearly
  Neutral, Neutral stern.
- **Round 2, a composed Neutral and a furrowed Focused:** Neutral relaxes the brows (no inner drop), opens the eyes
  (lid 0.3, squint 0.18) and closes the mouth; Focused draws the brows down and in (inner −0.22, rot −0.08) over
  narrowed eyes with a pressed mouth. Blind pair: emotion rows **for** (low-medium; "open, alert eyes closer to the
  reference and a composed professional"; Focused now near Angry), turnaround **equal** (low). Kept on one vote for and
  none against. Gates: 357 passed, 17 skipped. Goldens: sasha's Neutral and Focused only.
- **Cropped trousers, dropped before a pair:** a negative tube `extend_b` (tested, rung 3) on sasha's `trousers_slim`
  (−0.07) showed a bare ankle, but front IoU fell to 0.846 (gate 0.85) and `shoes_heeled` is a high navy bootie, not a
  pump. Both the look param and the engine change were reverted; the pump needs a low-cut `shoes_heeled` first
  (rung 2).
- **A shorter neck, length moved to the legs, kept** (`d24eb53`): `segments` neck_frac 0.055, thigh 0.1835, shin
  0.1935, bounds unchanged; front IoU 0.8506 -> 0.8701. Blind pair (2026-11-27): body **for** (medium; "narrower,
  sloped shoulders and longer, slimmer legs match the reference lean frame"), emotion rows **for** (low; head lower,
  shoulders closer to the chin, like the reference crops). Goldens: sasha's six view goldens and the skeleton test's
  neck pin.
- **Round 2 score** (fresh scorer, 2026-11-27): **5.5 / 4.8 / 5.9 / 6.5** (round 1: 5.2 / 4.5 / 6.4 / 7.0), mixed
  within scorer noise. Top gaps: square shoulder-pad blocks and disconnected sleeve heads (front, quarter); floating
  leaf lapels, no shirt collar points, hip-length hem with a crotch panel; a boxy side torso with the arm in front and
  ruler-straight trousers; a helmet bob with a one-stroke fringe and a wide flat face (quarter features crowd the
  edge); blunt bootie feet and untapered trousers. Stressed reads as surprised; Focused near Angry.
- **Round 3, a worried Stressed and a level Focused, lost:** Stressed `parted` mouth under raised inner brows (no
  open O), Focused with level lowered brows (no slant). Blind pair (emotion rows): **against** (medium; the open-O
  Stressed "matches the reference's open-mouth anxious frames", the new Focused "almost indistinguishable from
  neutral"). Reverted. Round 2's scorer and this judge disagree on the open O; the reference's stressed frames do part
  the lips.
- **Round 3, rounded blazer sleeve heads, lost:** `head_cap: "round"` on `blazer`'s sleeve (sasha only; a steeper
  `shoulder_slope` 0.30/0.24 left a notch at the cap and was dropped before the pair). Blind pair: body **against**
  (medium; "puffy, pasted-on shoulder pad"), emotion rows **for** (low; "rounded, sloped shoulders… though the puffy
  caps are a little odd"). A tie is not a majority: reverted. Same lesson as syndicate and trevor: a round cap on an
  outboard sleeve reads as a pad.
- **Close:** round 3 kept no change, so the round 2 score stands and the task closes on the three-round time box
  (W2 -> close: 6.0 / 5.5 / 6.5 / 6.0 -> 5.5 / 4.8 / 5.9 / 6.5).

**Sasha blockers, with their rung:**
- Shoulders: the sleeve sits outboard of the panel's shoulder point, so a flat cap reads as a box and a round cap as
  a pad. A sleeve that starts inside the panel's shoulder line (a sleeve `inset`, or the panel drawing over the
  sleeve head) is rung 3.
- Blazer front: notch lapels as blobs lost twice (Task 15 round 1); a hip-covering hem and two buttons are rung 2 on
  `blazer`, the shirt collar points rung 2 on `shirt_v`.
- Side view: a box torso with the arm in front and straight trousers; a side-only waist/seat curve on the panel and a
  tapered trouser are rung 2-3.
- Hair and face: a helmet bob with a one-stroke fringe; a side-swept fringe with inward-curving ends is a redraw of
  `bodyparts/hair.json` (rung 2, sasha only). The wide flat face and crowded quarter features are rung 2-3
  (`face-construction`).
- Feet: a high bootie; a low-cut pump `shoes_heeled` (rung 2) unblocks the cropped trouser (the negative tube
  `extend_b`, rung 3, measured at IoU 0.846 with the bootie).

## Tier C completion, Task 16 (W3 auditor) (2026-11-27)

- **Flat sleeve heads, lost:** `dress_shirt` `head_cap: "flat"` as a look param (syndicate's fix). Blind pair: body
  **for** (medium; "flat, sloped line closer"), emotion rows **against** (medium; "a stiff yoke"). A tie: reverted.
  The third character (after syndicate's coat and sasha's blazer) where neither cap wins on both sheets.
- **Lighter forehead lines, lost:** `face.detail.forehead_lines` 1.0 -> 0.5. Blind pair (emotion rows): **against**
  (medium; the lined forehead "matches a tired, lined, middle-aged man"). Reverted.
- **Smaller ears, kept** (`6099fc2`): `face.ears.height` 1.005 -> 0.75. Blind pair (emotion rows): **for** (medium;
  "A's ears are noticeably oversized").
- **Thin wire glasses, kept** (`938ccd6`): `glasses_wire` rims `edge` -> `detail` weight (auditor only). Blind pair
  (emotion rows): **for** (medium; "thin wire frames match much better than heavy black frames").
- **Round 1 score** (fresh scorer): **6.0 / 5.7 / 6.4 / 6.5** (W2: 6.5 / 6.0 / 6.0 / 6.5; within scorer noise). Top
  gaps: balloon sleeve caps above the shoulder line and thick arms held off the torso (domes in the emotion crops); a
  flat-backed side torso with the tie hanging off the chest and a bulging seat; a narrow bullet head under a helmet
  hair cap (the quarter's near glasses rim floats outside the face); no belt or buckle, small paddle hands, a stray
  sliver at the quarter cuff; Focused nearly Neutral.
- **Slimmer shirt sleeves, kept** (`79d1ebd`): `dress_shirt` `girth_a` 0.25 -> 0.18 as an auditor look param. Blind
  pair: body **for** (medium; "slimmer arms and tighter shoulder join"), emotion rows **for** (low-medium).
- **A belt buckle, lost:** a light `welt` patch at the front of `trousers_wide`'s waistband. Blind pair (body):
  **against** (low; "a gap and notch at the waist"). Reverted.
- **A Focused that squints, kept:** brows lowered level (dv −0.07, no slant) over narrowed eyes (lid 0.54, squint
  0.46), mouth pressed. Blind pair (emotion rows): **for** (low; "separates from neutral a bit more").
- **Round 2 score** (fresh scorer): **5.5 / 5.3 / 6.1 / 6.5** (round 1: 6.0 / 5.7 / 6.4 / 6.5), flat within noise.
  Top gaps: sleeves as separate tubes with pauldron tops and an armpit gap; a narrow capsule head with no jaw or chin
  that reads elderly (creases, folds, bags); a rigid box side torso, a floating tie and pear-shaped side hips wider
  than the front; small mitten or fist hands; Neutral, Focused and Angry still close; a stray cuff sliver (quarter)
  and brow strokes past the side profile.
- **Slim trousers in profile, kept:** `trousers_wide` side hips and seat narrowed about 15% (auditor only). auditor
  has no side reference, so the pair sheet shows his front reference beside each candidate's front and side. Blind
  pair: **for** (medium; "a straight, slim column from hip to ankle, which matches the thin, lean figure").
- **Round 3 score** (fresh scorer): **5.8 / 5.7 / 6.5 / 6.5**, flat within noise (round 1: 6.0 / 5.7 / 6.4 / 6.5;
  round 2: 5.5 / 5.3 / 6.1 / 6.5). Task closes on the three-round time box (W2 -> close: 6.5 / 6.0 / 6.0 / 6.5 -> 5.8
  / 5.7 / 6.5 / 6.5).

**Auditor blockers, with their rung:**
- Shoulders: the sleeve head sits outboard of the panel shoulder (puffs above a flat shoulder in every view and in
  the emotion crops), the same blocker as sasha and syndicate. A sleeve that starts inside the panel's shoulder line
  is rung 3.
- Side torso: a stiff box with a flat back and the tie floating as a strip in front of the chest; a side-view chest
  and back curve on the panel and a tie laid on the chest in profile are rung 2-3.
- Glasses in profile: the lens sits in front of the face in side and hangs off the face edge in quarter; the
  `glasses_wire` side and quarter points need anchoring to the face surface (rung 2, or rung 3 for a surface anchor).
- Head: taller above the brows than the reference, with little jaw or chin; `head/long.json` (rung 2, auditor only).
- Hands: small, under wide cuffs (shared `hand.json`, rung 2); a stray cuff stroke in quarter. A buckle lost as a
  patch (read as a gap); a belt with loops is a rung 2 piece.
- Emotion: Focused improved but still close to Neutral; the spec's averted gaze needs an eye-direction transform
  (rung 3).

## Tier C completion, Task 17 (W3 steve) (2026-11-27)

- **A treaded tyre, kept** (`bodyparts/wheel.json`, steve only): five chevrons across the front. The first version
  filtered them to the front view and broke the per-view filter budget (71/275 > 25%), so each chevron also carries
  side and quarter points as a tread block on the sidewall. Blind pairs: front-only **for** (medium), final **for**
  (medium; "its front tyre has tread, and its side wheel carries a bit more detail").
- **The cup holder as a cup, kept** (`claw_arms.json`, steve only): the grey nub becomes a tapered cup with a dark rim
  opening, in all three views. Blind pair: **for** (high; "reads as a cup, with a rim and a mug taper, in both views").
- **Round 1 score** (fresh scorer): **6.7 / 5.8 / 7.0 / 7.0** (W2: 7.0 / 6.5 / 3.0 / 6.5). **Emotion meets the bar**
  (the Task 20 screen face). Top gaps: side and quarter arms disconnected (the side arm lies across the torso, the
  claw floats by the wheel strut); the quarter screen pasted outside the casing and the quarter wheel drawn side-on;
  a plain side CRT (no speaker grille, vents or bezel); plain square stickers; Focused reads as bored and no frame
  tilts the head.
- **A box CRT in quarter, kept** (`862b40d`): the quarter-only round casing tube is gone, and the casing blob carries
  quarter points as a box with the screen inset in its front face and the side face shaded. Blind pair (each
  candidate's quarter beside the front and side references): **for** (medium; "the two-tone split is closer to a turn
  from front to side"). Removing the tube left steve's `crown` girth unread: it and its two fit keys are deleted.
  The same commit raises the tread, cup and rim to their 48-point density floors, which the tread and cup commits had
  missed.
- **Round 2 score** (fresh scorer): **6.3 / 5.7 / 7.2 / 6.5** (round 1: 6.7 / 5.8 / 7.0 / 7.0); emotion still at
  the bar. Top gaps: side and quarter wheel much wider than the torso (the quarter a wide ellipse, not near edge-on);
  side and quarter arms on the torso face with the claw detached; plain square stickers; a flat speaker dot and no
  louvres; no arm wiring, two-finger claws, the front cup hidden behind the arm; a wobbly casing outline.
- **A foreshortened quarter wheel, kept:** the quarter tyre, tread, hub and fork narrow by 0.65 about the axle (height
  unchanged). Blind pair (quarter vs the references): **for** (medium; "a tire seen turned halfway… about as wide as
  the chassis").
- **Round 3 score** (fresh scorer): **6.5 / 5.7 / 6.8 / 7.0** (round 1: 6.7 / 5.8 / 7.0 / 7.0; round 2: 6.3 / 5.7 /
  7.2 / 6.5), flat within noise; emotion sits at the bar across the three rounds (7.0, 7.2, 6.8). Task closes on the
  three-round time box (W2 -> close: 7.0 / 6.5 / 3.0 / 6.5 -> 6.5 / 5.7 / 6.8 / 7.0).

**Steve blockers, with their rung:**
- Quarter near arm: no shoulder or upper arm, the claw floats under the torso; the side arm lies on the torso face
  and the claw detaches from it. `claw_arms` per-view arm placement, or a pose for the bot arm joints (rung 2-3).
- Side head: a tapered wedge with a flat speaker dot; the reference's grille mesh, louvres and stepped CRT back are
  new `crt_head` parts (rung 2).
- Stickers: plain squares; circular and shield badges with icons need a disc/shield patch kind (rung 3) or per-view
  blob badges (rung 2, at the per-view filter budget).
- Arms: plain rods; segmented forearm casings and wire bundles (rung 2); the cup belongs in the right claw.
- Emotion: no frame tilts the head enough to read; Focused reads as blank and Happy is close to Neutral (glyph and
  pose values, rung 1).
- Technical: an uneven casing outline at the front/side join (rung 2).

## Task 21: final table (2026-11-28)

**Rebuild.** `pipeline/build_all.py` from clean after `3b85326`: 0 tracebacks; 114 of 114 renders are pixel-identical
to `renders/_t21_pre/` (the snapshot after Task 17, compared by pixel data). The one `Error` in the log is PowerShell
wrapping a Blender deprecation warning printed to stderr.

**Scores.** No fresh scorer was run. Each character's closing score from its W3 task was given to the renders that
exist now: each character's goldens last changed within its own task, and Tasks 15–17 changed only registry files
that no other character reads. Every other humanoid overrides `neck_frac`, `thigh_frac` and `shin_frac`, so the
`humanoid.json` change reaches only sasha. `glasses_wire` and `trousers_wide` are auditor's alone, and the bot parts
are steve's alone. This departs from plan Step 3 ("the independent scorer scores all nine").

| Character | Sil | Turn | Emo | Tech | W2 2026-11-21 (Sil/Turn/Emo/Tech) | Closed in |
|---|---|---|---|---|---|---|
| sasha | 5.5 | 4.8 | 5.9 | 6.5 | 6.0 / 5.5 / 6.5 / 6.0 | Task 15, round 2 |
| trevor | 5.2 | 4.6 | 5.7 | 6.8 | 5.5 / 5.0 / 5.5 / 6.0 | Task 12, round 3 |
| neil | 5.5 | 5.2 | 6.5 | 7.3 | 5.5 / 5.5 / 5.5 / 6.5 | Task 13, round 3 |
| lynx | 5.3 | 5.3 | 6.6 | 6.8 | 5.5 / 5.5 / 6.0 / 6.5 | Task 14, round 3 |
| auditor | 5.8 | 5.7 | 6.5 | 6.5 | 6.5 / 6.0 / 6.0 / 6.5 | Task 16, round 3 |
| syndicate | 6.0 | 5.3 | 6.25 | 7.0 | 5.0 / 4.5 / 5.5 / 5.5 | Task 9, round 3 |
| enforcer | 5.5 | 5.0 | 6.5 | 6.0 | 5.0 / 4.5 / 2.0 / 6.0 | Task 10, round 3 |
| cryptolocker | 5.6 | 5.9 | 6.1 | 6.4 | 6.0 / 5.0 / 2.0 / 6.0 | Task 11, round 2 |
| steve | 6.5 | 5.7 | 6.8 | 7.0 | 7.0 / 6.5 / 3.0 / 6.5 | Task 17, round 3 |
| **mean** | **5.7** | **5.3** | **6.3** | **6.7** | 5.8 / 5.3 / 4.7 / 6.2 | |

**Verdict: no character meets the bar in any category** (7.0 for silhouette, turnaround and emotion; 8.0 for
technical). Against W2, emotion rose 1.6 and technical 0.5. Most of the emotion gain comes from the three faceless
and bot characters, whose emotions were blank at W2. Silhouette and turnaround did not move beyond scorer noise
(±0.5). steve's emotion score was at the bar in rounds 1 and 2 (7.0, 7.2) and closed at 6.8. Each character's
blockers, with their rung, are listed under its task above. The common blocker is the sleeve head sitting outboard of
the panel's shoulder point (sasha, auditor, syndicate), which is rung 3. Whether to merge below the bar is a human
call.
