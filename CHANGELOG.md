# Changelog

One-sentence summaries of significant commits.

## 2026-12-03 (sasha shells)

**ec99b3e** - Sasha's office front, side, and back are drawn from contours traced off her reference, so those stills match the art instead of the primitive body.

## 2026-11-28 (tier C completion)

**7ab935f** - Tier C's final table records each character's closing score after a clean rebuild matched the Task 17 snapshot on all 114 renders; no character meets the bar in any category.

## 2026-11-27 (tier C completion)

**d7c6b90** - steve's three-quarter wheel foreshortens into a narrow oval about chassis width instead of a fat ellipse wider than his body; blind pair 1/1.
**862b40d** - steve's three-quarter CRT head is a box with the screen set into its front face instead of a screen pasted outside a round casing, and his tread, cup and rim meet their point-density floors; blind pair 1/1.
**eb94ec8** - steve's cup holder is a tapered cup with a rim instead of an ambiguous grey nub; blind pair 1/1 high.
**d27c744** - steve's tyre gets chevron tread across the front and tread blocks on the sidewall, replacing a smooth capsule; blind pairs 2/2.
**355e5cc** - the auditor's trousers no longer flare into a pear-shaped seat in profile, so his side view agrees with his lean front; blind pair 1/1.
**58e6884** - the auditor's Focused lowers his brows level over narrowed eyes so it no longer matches Neutral; blind pair 1/1.
**79d1ebd** - the auditor's shirt sleeves are slimmer, so his arms hang lean from sloped shoulders instead of reading as padded humps; blind pairs 2/2.
**938ccd6** - the auditor's glasses draw as thin wire rims instead of heavy black frames that dominated his face; blind pair 1/1.
**6099fc2** - the auditor's ears shrink from oversized flaps to a believable size close to the head, like his reference; blind pair 1/1.
**beec27a** - sasha's shorter-neck fractions moved into the humanoid archetype she alone reads, clearing the dead-key and duplicate-source failures, and two sasha tests stopped pinning old joint heights; no render changed.
**d24eb53** - sasha's neck is shorter with the length moved into her legs, so her head sits on her shoulders like the reference and front IoU rises from 0.8506 to 0.8701; blind pairs 2/2.

## 2026-11-21 (tier C completion)

**ce5c081** - sasha's resting face is composed and alert instead of stern and heavy-lidded, and her Focused furrows so it no longer matches Neutral; blind pair 1 for, 1 equal.
**ee5ae34** - lynx's hip cable also hangs at the back of her hip in profile, so front and side agree; blind pair 1/1.
**173d1af** - lynx's Focused (level lowered brows, narrowed eyes) and Defeated (upturned inner brows, heavy lids) now read apart from Neutral and Stressed; blind pair 1/1.
**f97b505** - lynx gets the coiled cable looping from her hip that her reference and spec name as a key silhouette detail; blind pair 1/1.
**ecbfda3** - lynx's hoodie drawstrings and cuffs now show against the black fabric through a charcoal suit.shadow in her palette; blind pair 2/2.
**298fbf4** - neil's jeans seat no longer bulges out behind and in front of his hoodie in profile; blind pair 1/1 high.
**e17eebf** - neil's jeans no longer show a pointed shield-shaped seat below his hoodie hem; blind pair 1/1.
**0496486** - neil's Stressed (wide eyes, small open mouth) and Focused (level, lowered brows over narrowed eyes) no longer blur into Neutral and Angry; blind pair 1/1.
**d6aca7d** - neil's hair is the reference's shaggy mop, wide and low with sideways tufts and a fringe above the brows, instead of a tall spiky column; blind pair 2/2.
**99f7e0c** - trevor's T-shirt loses the grey neck band that drew across his jacket like a neck brace, and its dashed centre seam; blind pair 2/2.
**789d1ed** - trevor's resting face is a lopsided half-smirk under a raised brow and his Focused narrows the eyes, so it no longer looks like Neutral; blind pair 1/1.
**b6f2ad8** - trevor's leather jacket gets a raised collar and wide folded-back biker lapels in place of a thin notch; blind pair 1/1.
**786e19c** - trevor's head sits on a short, thick neck (the length moves to his legs, so his height is unchanged); blind pair 2/2.
**d3a0974** - cryptolocker's sling bag is a flat rectangular pouch across the chest instead of a thin capsule; blind pair 1/1.
**c52dac3** - cryptolocker wears black fingerless gloves with bare fingertips, as in his reference, and his jacket drops the cuff stroke that overhung the forearm; blind pair 1/1 high.
**0e259e1** - cryptolocker's Angry (hands on hips), Happy (a raised wave) and Defeated (a deep slump) now read as distinct poses, so all six emotions are named unaided in a blind pair.
**14855d2** - cryptolocker's six emotions now read from posture (fists raised, hands gripping the hood, steepled fingers, wrist device to the face) in a waist-up close-up, with a new opt-in hands.aim so a raised hand follows its forearm; blind pair 1/1 high.
**bfb6f10** - a character may set framing.bust to a joint so its emotion close-up reaches that far down (unused yet; meant to put cryptolocker's arms in his pose-only emotion frames).
**8b4e07b** - cryptolocker's Fawkes mask gets filled dark eye holes, thick arched brows, a curled handlebar moustache, a pointed goatee and cheek creases in place of outlined ovals and a wavy grin; blind pair 1/1 high.
**0902f7b** - Tier C Task 9: syndicate's puffed shoulder bumps (the shirt's round sleeve caps) and the black bar through his coat in profile (the trouser shade band) are gone, via look params on the shared shirt and trousers; blind pair 1/1 high, and his Tier C scores reached 6.0/5.3/6.25/7.0 from 5.0/4.5/5.5/5.5.
**9872d92** - enforcer's helmet gets a wraparound visor with ear cups, and faceless emotions can name a visor glyph so his six emotions each show their own display.
**ee7eb83** - enforcer's plate carrier draws as a clean slab in profile instead of a strip with forked ends.
**d6ccc81** - enforcer's shoulder guards are wider domes capping the shoulder instead of boxes hanging below it.
**2e98a1e** - enforcer's sleeves drop the cuff stroke that overhung both forearm edges.

**0e406a4** - Tier C Task 9: syndicate's hair sweeps into a side-parted quiff with tufts, capped at the old peak because taller hair fails the shoulder/head proportion gate; blind pair 1/1 medium.

**7e40bfd** - Tier C Task 9: syndicate's coat gets notch lapels drawn along its front edge, replacing long loops that read as suspenders, and loses the dashed outline seam that drew spikes across his shoulders; blind pair 1/1.

**ec31efe** - Tier C Task 9: syndicate's trousers now fall onto his shoes with no bare ankle stub, through a new generic tube `extend_b` passed from his look (sasha's bare ankles unchanged), winning its blind pair 1/1 high; also fixes the gates the first round broke (tie density, vocabulary, head depth band, re-recorded bound box).

**0e00195** - Tier C Task 9: syndicate's tie now tucks into his waistcoat's V (a syndicate-only `tie_short`) with the vest buttons visible below it, and a skirted panel hangs in front of the legs, so the trouser leg no longer draws over his coat in quarter and profile; blind pair 1/1 high.

**5d28d81** - Tier C Task 9: syndicate's resting face now carries the reference's smirk, Stressed is a tense grimace instead of a gasping open mouth, and Angry's corners no longer droop into sadness; blind pair 1/1 medium-high.

**45d2d5f** - Tier C Task 9: syndicate's face is set to the widths, brow line and brow length measured from his reference, with the brow-width cap raised from 1.05x to 1.35x of the eye because his reference brow measures 1.30x; blind pair 1/1 medium.

**c794ffe** - Tier C Task 9: syndicate's slick hair is redrawn to hug the skull with the hairline at the reference's height, replacing a flat-topped slab; blind pair 1/1 medium.

**4b0b66d** - Tier C Task 9: syndicate's overcoat is now one long open coat to the knee, drawn by a new generic panel `skirt` (the panel's own outline carried below its hem), instead of a hip-length jacket with two flared tail blobs, winning its blind pair 1/1 with front IoU 0.8561.

**24b8792** - Tier C Task 20: steve's CRT screen now shows a different pixel face per emotion (six glyph files in `registry/screens/`, drawn through a `glyphs` slot in `crt_head`) instead of one fixed smiley, winning both blind pairs with his turnaround unchanged; all 3135 tests pass.

**0c16b49** - Tier C Task 19: cryptolocker and enforcer now have six emotions carried by pose (and, for enforcer, a visor glow keyed per emotion frame) instead of six identical frames, winning both blind pairs; angry and focused still need a changing visor glyph.

**4ed1503** - Tier C Task 18: each of the six faced humanoids now carries a small head, shoulder and chest pose per emotion (registry `emotions.<E>.pose`, rebuilt under the face in every emotion frame) and the emotion close-up frames head and shoulders like sasha's expression sheet, winning its blind pair 6/6.

**f56c663** - W2 checkpoint: a fresh independent scorer puts all nine characters flat against W1 (means 5.8 / 5.3 / 4.7 / 6.2, every category still below the bar except steve's silhouette), with per-character gaps that seed the W3 order.

**9751122** - Tier C Task 7: auditor's shirt and syndicate's overcoat sleeves are drawn as one smooth outline from shoulder to cuff, using a new generic `elbow_seam` sleeve parameter, winning their blind pair 2/2; all 3075 tests pass.

**6fb5416** - Tier C Task 6b: front hands are redrawn at the references' width (0.4-0.6 of their length) with three finger gaps, winning a fresh blind pair 8/8; sasha's hand size drops to 0.72 to hold her front IoU at 0.8510, and all 3073 tests pass.

**f6788fe** - Tier C Task 6: every humanoid's hand grows from 0.37 to the references' measured ~0.5 head heights (shared `hand.json` scale plus a new optional `hands.size` per character), winning its blind pair 8/8, with all 3073 tests passing.

## 2026-11-10 (tier C completion)

**343a249** - Tier C Task 5: lynx and neil's hoodie sleeves now run to the wrist with a darker cuff band in place of the bare forearm and elbow blob, guarded by a new forearm-inside-sleeve invariant; the change won its blind pair 2/2, with all 3057 tests passing.

**b376d5f** - Tier C Task 3: emotion close-ups now frame the chin to the hair top with padding (the old fractions clipped every character's hair), through one camera helper shared by assembly and measurement, with all 3032 tests passing.

**46d2fb8** - Tier C Task 2: the dead `face.detail` keys now draw eye bags, smile creases, forehead lines and a cleft, each sized by its value; blind pairs kept auditor's lines and per-character crease styles for trevor and syndicate (the cleft lost), with all 3019 tests passing.

**16edf95** - Tier C Task 1: five resting-face fixes won their blind pairs (sasha and trevor brows and lids, a thinner lynx brow, neil's round stare behind thinner glasses, syndicate's closed happy smirk) and auditor's raised brows were reverted, with all 2991 tests passing.

## 2026-11-07 (tier C quality lift)

**73b3b3f** - Fixed the W1 step 3 review: the measurement vocabulary now derives brow landmarks and the brow region from styled brow files too (the five restyled characters had silently lost them), with a per-character test guarding it.

**6380e80** - W1 step 3: a generic `face.styles.<feature>` key loads `registry/features/<feature>/<style>.json`, and five per-character brow shapes drawn from the references (sasha fine, trevor ragged, lynx sharp, auditor droop, syndicate wedge) each won a blind pair, with all 2984 tests passing.

## 2026-11-06 (tier C quality lift)

**0a6d1ac** - Re-review follow-ups: a `span_by: "points"` span ending at 1.0 on an open source now stops on its last point instead of wrapping to the first, and a skill table was repaired.

**6e1416d** - Fixed the W1 step 2 review: neck and lid landmarks measure the right parts again, the neck top hides under the jaw for every faced character but lynx, a new generic `seam.span_by: "points"` ends the mouth line on its corner in every shape and view, and the under-lip shadow no longer floats.

**f1a0292** - W1 resting brows: each faced character's neutral brow angle is set from its reference (sasha stern, trevor's one-sided squint, neil worried, lynx sharp, auditor low, syndicate a V), winning the blind pair 6 of 6.

**25c3913** - W1 step 2: the shared nose, eye, mouth and neck parts are redrawn (nose plane and tip line, off-white eye whites with a tapered lid and crease, lip line over a shaded lower lip plus a one-sided smirk, a neck tucked under the jaw), winning the blind pair 6 of 6 with all gates passing.

**f2946ad** - Fixed the W1 hair second-try review: seven shading slivers moved back inside the hair cap (lynx's streak had crossed onto the face) and a stale results-doc line about the framing fixture corrected.

**a0da67c** - W1 hair second try: trevor's `tousled` and lynx's `undercut` are redrawn as swept, layered locks (trevor wide and shaggy with a swept fringe; lynx with a spiky top, bangs and the lock past the jaw), winning the blind pair 2 of 2 with all gates passing and the framing fixture re-recorded for both.

## 2026-11-02 (tier C quality lift)

**883d7f8** - Fixed the W1 hair review: quarter views gain back-of-head hair, auditor's crown marks sit inside his cap, slick loses a duplicate point and side crowns match the front (goldens for the three kept characters only).

**d5825df** - W1 hair: neil and auditor hair redrawn to fit the narrowed skulls, a new `slick` pompadour for syndicate, landmark-sized ears for all three and a wider syndicate jaw; kept only where it won the blind pair (3 of 5: trevor and lynx hair unchanged), with all gates passing.

## 2026-11-01 (tier C quality lift)

**42fde07** - Fixed the W1.1 review: the head girth is the single face-width source, the warp honours a blob's scale, faceless heads keep a frozen depth band, ears get a tight bound, and the fitting outline is tested equal to the drawn skull in every view (goldens unchanged).

**82e7b42** - W1.1: the jaw/chin/cheekbone/forehead width keys and `face_width` now shape the skull outline (`head_shape.py`), and the six faced characters were recalibrated from their reference annotations (visible faces 0.46-0.53 head heights wide, renders were 0.70-0.86), winning the blind pair 4 of 6 with all IoU gates passing.

**6c29019** - W0: added the `draw-engine-guardrails` and `face-construction` skills, rewrote six character skills so none routes to deleted scripts or dead keys, and added `scripts/contact_sheet.py` (reference, turnaround, silhouette and emotion rows per character in `renders/contact/`).

**484a837** - Fixed the W0 review: the `face_blob`/`face_seam` defaults are documented as dead, every editing skill now invokes the guardrails first, and `pipeline-testing` drops its stale 621-test baseline and worktree command.

## 2026-11-01 (reference measurement)

**3f92d0c** - Identifiability starts at least 2.5 tolerances from the original, so small keys (ankle girths) are testable instead of passing before the fit runs.

**fb38877** - Fixed the M9 re-review: a vanished row now costs what zero overlap costs, at_bound uses trf's xtol, clipped starts closer than 2.5 tolerances are untestable, and posed-on-panelled-image and empty allow-list ranges are rejected at load.

**fe0f1eb** - Closed Task 16: `fit_keys.json` now holds all 44 keys on the 211 of 249 character pairs proven identifiable (was 3 keys); every face key fits on every faced character except lynx's brow line, and the 38 failing pairs are mostly body widths on armoured or bot silhouettes.

**5341804** - Added M10 reports (`scripts/measure_report.py`): per unit a reference, render and difference panel with landmark arrows, then the 15 largest errors on the fitter's scale with the keys that move them and an unvalidated tag until M11; checking sasha by eye showed small-feature IoU saturating at zero on full-figure units and a feet skin/shoe mismatch outranking the visibly worse hair shape.

**0988a96** - Fixed the M9 review findings: a key now counts as identifiable only when it is recovered from both a +10% and a -10% start, residual groups are scaled by their expected noise, a stalled trf falls back to Powell, proposals need a 5% objective gain, and `fit_keys.json` is schema-validated.

## 2026-10-31 (reference measurement)

**b12c5a0** - Added the M9 fitter (`pipeline/qa/measure/fit.py`, `scripts/measure_fit.py`): bounded least squares over an allow-list on a fixed residual layout across every view and emotion, with proposals rejected unless the raster IoU gates and the draw invariants pass on the proposal copy; only 3 of 44 candidate keys are proven fittable so far, because identifiability ran 112 of 249 jobs before host memory pressure stopped it.

**f3d147a** - Cut the dead-parameter test from about 280 s to 91 s without dropping any key or the quantised retry: unchanged build inputs short-circuit to dead, and body and face builds are memoised on their own inputs. Also corrected the jacket_waist_hw and hip_hw reasons and guarded the copy cleanup against cross-drive paths.

**ff0e195** - Fixed the M8 review: the sensitivity signature now covers landmark joints and face anchors, so `offsets/crown/1` is live; integer steps fall back to the float step and rounded outputs are retried as `quantised`; the step rule is in the cache header; the allow-list was regenerated with reasons checked against the code (236 dead key patterns, 311 entries).

**02a3d95** - Added the M8 sensitivity map (`sensitivity.py`, `scripts/measure_sensitivity.py`) and a dead-parameter test that fails on any character or archetype key no build reads unless `dead_keys.json` lists it with a reason; the first scan found 241 distinct dead key patterns (328 allow-list entries; jaw_width, cheekbone_width and forehead_width among them, but chin_width is live), with every key outside the face proportions waiting on user review.

**03591a9** - Fixed the M7 review findings: palette rows are labelled `rgb` and `head_height_ratio` `ratio`, a region annotated on one side only reports a null IoU marked missing instead of 0, predicted views report missing landmarks, and new tests cover back-unit prediction, reconstruction rows and skipped units.

**3561fa0** - Added the M7 metrics (landmark error with M6 predictions, face ratios mapped to registry keys, region agreement, palette on annotated regions, expression fit) and the `measure` stage (`measure.run`, `scripts/measure_run.py`), which writes a reproducible, header-stamped result for all nine characters.

**acaea4e** - Added the M6 multi-view reconstruction (`reconstruct`, `predict`, `prior_from_views`): per-landmark least squares over every orthographic view's azimuth, depth taken from the prior and named in `prior_axes` when the views leave it open, RMS consistency in head heights and the weight derived from it.

## 2026-10-28 (reference measurement)

**2927b0c** - Wrote the Task 13 handoff: Tasks 11 and 12 are closed, it adds plan deviations 10–14 (the alignment residual flag, ground fitted as a line, head-unit residuals, how back references align against the 3D prior), and it keeps the review-sizing preference.

**5d44bc8** - M5 alignment now flags a head-aligned unit when its residual exceeds 2% of the render's head height (figure-aligned units still use 2% of figure height), and head_height_ratio is always head.top–chin for humanoids (bots keep their head_box pair), so all four of sasha's expression panels now flag.

**fdbdb66** - Moved enforcer's elbows about 7 px toward the body, to the sleeve-only mid-width at the crease-group centre, because the elbow pad is an armour blob anchored at the joint, not part of the limb.

**3df9988** - Placed enforcer's elbows at the centre of each sleeve's crease group, and relabelled its left wrist band as jacket, its elbow pads as armour and the folded cloth band between the carrier and duty belt as jacket.

**53a358a** - Relabelled the shadow inside cryptolocker's hood opening (21,844 px) from skin to hood, matching the hood piece's own `opening` part, which also removes the ragged hood/skin threshold fringe.

**9f3c79d** - Added M5 alignment (pipeline/qa/measure/align.py): each annotated unit is fitted onto the render's ink-edge landmarks in head-height units, mirrored by facing without renaming L/R, with ground as a v-only line and residuals above 2% of figure height flagged (11 of 18 alignable units flag today, mostly real proportion differences).

**a1a2524** - Added the post-Task-11 handoff (state, plan deviations, rulings, pending user asks) and committed the annotation conventions as docs/qa/annotation-guide.md so the measurement plan can resume at Task 11d review and Task 12 in a fresh session.

**1735139** - Annotated cryptolocker's front reference (20 checked points including the four mask extremes; eight regions with the shadow inside the hood opening as skin and the wrist device's glow over the background left at 0), declaring not_visible the crown, chin, ears and neck under hood and mask, hips, ankles and waistband without a cue, and the visor landmarks it does not wear.

**7c95e49** - Annotated enforcer's front reference (12 checked points: head top, visor extremes, wrists, cuffs, leg hems and ground; eight regions with the gloves as skin and the thigh holster and handcuffs as belt), declaring not_visible everything the helmet, armour guards, belt and boots hide and the mask landmarks it does not wear.

## 2026-10-27 (reference measurement)

**f1105be** - Annotated syndicate's front reference (51 checked points, eleven regions with the black neck shadow as skin and the coat lining between the legs as jacket), declaring not_visible the crown under hair, the neck sides (the face contour meets the coat collar directly), the hips under the coat, the ankles under hem and shoes and the waistband under the waistcoat.

**79947c8** - Annotated auditor's front reference (48 checked points, ten regions with the unrendered belt painted as trousers and the eyes behind the lenses as eye), declaring not_visible the crown under hair, the neck sides (the face contour meets the collar directly), hips, knees and ankles without a cue, the waistband under the belt and the tucked shirt hem.

**e186e4a** - Gave every unlabelled hole fully enclosed by one region that region across steve's and lynx's six region maps (highlight lines and specks in arm, head, chassis, display, jacket, trousers and skin), keeping as background the larger see-through gaps (steve's hub windows and fork yoke, lynx's thumb-finger gaps).

**2cb2ca9** - Filled steve front's unlabelled highlight lines inside the chassis (and one inside the status-light housing as display), and moved the chassis/plinth boundary onto the casing's bottom ink in place of a straight polygon cut, keeping the separate block under the casing as the plinth (wheel).

**b23007d** - Applied the Task 11c review to lynx and steve: steve's front right shoulder moved to the cylinder's end-face centre, crown not_visible in every steve view, the front tyre's right rim placed under the axle cap with the wheel centre at the rims' midpoint, free-hanging wires painted background, the steve side arm/chassis/plinth boundary on the ink, and lynx's fingertips, thumb tips and hair-ink slivers relabelled.

**6b5da16** - Annotated steve's front, side and back references with the bot vocabulary (28/11/25 checked points, eight bot regions painted, the cup as arm and the plinth under the chassis as wheel), declaring not_visible the front left shoulder behind the chassis edge, the front tyre's right extreme behind the axle cap, the side tyre top behind the fork and the crown in side and back.

**11770a9** - Annotated lynx's front, side and back references (45/24/15 checked points, regions painted, the unrendered wallet chain left as background where it hangs free), declaring not_visible the crown under hair, the front ground cut off by the frame edge, the left face edge, brow end and ear under the hanging hair lock, the bunched-sleeve elbows, the back shoulders, ears and neck under hair, and hips and ankles without a cue.

**b72a4b2** - Relabelled trevor's hip pouch from bag to belt in all three region maps (the engine draws it as the belt_holster flap) and cleaned the front belt line: the trousers strip on the t-shirt hem and buckle top now follows its ink to shirt or belt, the stray belt dash at the pouch top is gone, and a trousers sliver on the jacket's front-edge facing is jacket.

**26ab3bb** - Re-placed every joint centre in the 14 annotated units at a cue visible in its image (armhole seam, crease group, outline bend, cuff edge, gluteal fold, ankle bone) at the limb's mid-width, measuring each side on its own, and declared not_visible the joints with no cue (most ankles and hips, neil's bunched-sleeve elbows, the silhouette's shoulders, elbows and knees, trevor's front shoulders and knees).

**5ae7a8c** - Took the joint centres out of the humanoid figure alignment set, which is now head.top, chin, ground and neck.collar.L/R (all on visible outlines), with a test that keeps body-joint landmarks out of every alignment set.

**093d823** - Placed head.top (outer ink of the topmost head silhouette point) on all 14 annotated units of sasha, trevor and neil and moved crown to not_visible in every one, since hair hides the skull top in all of them and the earlier crowns were estimates.

**f9bb1d4** - Added the base landmark head.top (max_v over head, hair, hood, helmet, mask, CRT head and antenna parts, so humanoid, faceless and bot all get it) and switched every alignment set from crown to head.top; the unit stays crown/chin, which is exact on the engine render.

**b3bbd7e** - Annotated neil's front, side and back references (55/27/29 checked points, regions painted including glasses), declaring not_visible only the neck base under the hood opening (front), the back chin and the waistband under the hoodie hem; the crown under his messy hair is an estimated skull top.

**9b5c901** - Repainted trevor's region maps so the outer silhouette ink belongs to its region instead of the background, matching sasha's maps.

**880302b** - Annotated trevor's front, side and back references (55/26/23 checked points, regions painted), declaring not_visible only the ear tops, back ears and neck tops hidden by hair, the back chin and the waistband under the belt; the crown under his voluminous hair is an estimated skull top.

**10fb7c2** - Second sasha review round: moved r3c1 ear.top.R onto the ear sliver and cleared stray jacket islands and skin specks from the expression panels' hair regions; dated CHANGELOG headers now run newest first.

**3c9256b** - Fixed sasha's annotation review findings: edge landmarks (side ground, hem, cuff, heel; both hairlines; r3c3 mouth corners; r3c1 ears) moved onto their ink features, silhouette ground declared not_visible because the heels run out of frame, and regions repainted so background gaps stay 0, collar undersides are shirt, eye sockets and ear slivers are skin, with no straight polygon cuts.

## 2026-10-21 (reference measurement and quality lift specs)

**4c7c93b** - Added the reference measurement spec (exact, registry-mapped comparison of renders against any character's own reference images, alongside visual review), the Tier C quality lift spec that builds on it, and a handover for the next session.

**4f35b29** - Refocused vision.md's roadmap on a character engine (look and feel, poses, motion, interaction, segment output) producing segments stitched downstream, and marked Kitsu and episode tooling out of scope in CLAUDE.md.

**27c3552** - Added the 19-task implementation plan for the reference measurement system, ordered so each component's acceptance test lands before the next uses it and every golden and render stays identical.

## 2026-10-22 (reference measurement)

**4f75375** - Narrowed the waistband, hem.upper, cuff, heel and toe derivations to the parts that define them, so a landmark whose defining part is occluded is absent instead of silently moving onto another part.

**bd2ba70** - Moved sprite framing into the pure `pipeline/character/domain/sprite_framing.py` (cameras, `to_pixel`, `RENDER_RESOLUTION`) with a `frame_bounds` that reproduces Blender's `bound_box` bit for bit (first look's front frame, radius-widened, float32), so the measurement rasteriser frames renders exactly as Blender does; all 114 renders stay pixel-identical.

**fb86837** - Moved the choice of which strokes frame the sprite cameras out of the bpy-bound assemble loop into pure `framing_specs` (keyed on `look_frame(0, "front")`, shared by assemble and the rasteriser, pinned to what assemble applies), with a test that every camera centres on u = 0; all 114 renders stay pixel-identical.

**108a081** - Added the M4 rasteriser (`pipeline/qa/measure/raster.py`), which draws vocabulary region labels in the exact Blender sprite frame, layer by layer as the adapter applies strokes, and a Blender acceptance test over all 66 frames: minimum silhouette IoU 0.9911 (steve front), extreme edges within 0.74 px, iris landmarks within 0.28 px.

**1f3f603** - Made the iris acceptance test check the landmark itself (centroid of its own drawn iris path, registration scored on iris and pupil pixels only: within 0.27 px), and made the rasteriser refuse 256+ regions and an emotion for a character without emotions.

**8d3dcd8** - Added the M2 reference manifest (schema, `pipeline/qa/measure/manifest.py`, `scripts/measure_init.py`) and declared all nine characters' `references.json` after viewing every image: 25 units, including five sasha emotion panels (24 after the review fix below), with the render's left facing pinned against landmark geometry.

**d37b5d3** - Review fix: dropped sasha panel r1c1 (not a resting Neutral) and moved Focused from r2c2 to the frontal r3c1, leaving four expression panels and 24 measurement units; manifest tests read UTF-8 and match the facing rule.

**f92fe35** - Added the M2 annotation tool (`scripts/measure_annotate.py`, a stdlib server on 127.0.0.1 serving `tools/annotate/index.html`) that records who placed and who checked each point, plus three registered placement aids (edge snap, ink-bounded region fill, L/R mirror) that only suggest a position the annotator must accept.

**c1d01fd** - Review fix: the annotation server clears the user review on a claude region edit, re-stamps it on a user edit, answers 404 for missing files and 500 for unexpected errors, and refuses foreign Host headers and wrong POST Content-Types with 403.

**8c1b000** - Annotated all eight sasha reference units (front, side, back, silhouette, expression panels r1c3/r2c3/r3c1/r3c3), each point placed and checked against its overlay, with regions painted on every unit except the solid-fill silhouette; ears, neck edges and waistband are declared not_visible only where the bob or jacket hides them.

## 2026-10-21 (reference measurement)

**914930f** - Added scripts/compare_renders.py, which counts differing pixels between two render trees, and captured the clean nine-character baseline in renders/_measure_baseline/ (114 PNGs) that later tasks prove unchanged against.

**5c9d2ff** - Added the M1 measurement vocabulary (base, humanoid, humanoid_faceless and bot layers under registry/measurement/vocabulary/ with a JSON Schema), whose landmarks declare their views and engine derivation and whose regions map every registry part a character draws, plus pipeline/qa/measure with the extends resolver, first-match region lookup and versioned point migration.

**86a64e2** - Versioned the resolved vocabulary per layer (`base@1.0.0/humanoid@1.0.0/...`) and applied every layer's migrations, so a parent rename migrates annotations made against an unchanged child; crown no longer claims to be the figure's top extreme.

**8274608** - Added `Path.source` (`<registry file>#<part id or parts[i]>[.L|.R]`), stamped in build_paths and build_face_paths without touching the golden serialisation, so every drawn path names the registry part it came from and the vocabulary's region lookup now resolves all nine characters.

**77845bb** - Added `pipeline/draw/landmarks.py` `build_landmarks`, which turns vocabulary entries into world `(u, v)` points from skeleton joints, face anchors after `apply_emotion`, and min/max/centroid picks over parts matched by `Path.source` (with `band`/`across`), leaving out any landmark the view hides or no drawn part matches; every visible landmark is produced for all nine characters.

**add339e** - build_landmarks now picks over the paths the render keeps after side-view occlusion, gives the centroid of points tied at a min/max extreme so path order cannot move `ground`, and rejects anchor derivations outside the front view; the pipeline.qa import guard now resolves relative imports.

## 2026-10-10 (phase 6 final gate)

**0efb314** - Captured the Phase 6 pre-flight baseline: all nine characters on the draw engine, 2649 tests green, and all 114 renders hashed by pixel data so the deletions can be proven not to change output.

**27584e2** - Collapsed the two definitions of the emotion frame map into one in pipeline/draw/constants.py and repointed render_batch, removing its last dependency on gen_humanoid_template.

**1685c36** - Deleted the legacy drawing branch, the two slot maps, the colour/skin/face/fx helpers and the separate bot path from assemble_characters; all nine characters take one path and every render is pixel-identical.

**085596b** - Deleted gen_humanoid_template.py and the template-generation build step; a character is built from registry data and an empty Grease Pencil object, and the assemble CLI no longer takes a library argument.

**6a7b626** - Deleted gen_bot_template.py and gen_heavy_mech_template.py, their build steps and the unused heavy_mech and industrial_lock enum values, and added a test asserting every bot class has a character using it.

**570050e** - Deleted both competing costume systems (about 1,900 lines across costume_pieces, bot_pieces, gen_costume_library, the CostumePiece ABC and draw_registry) and their empty packages; garments are registry JSON only.

**6818342** - Deleted compute_landmarks, apply_scale_to_gp_object, registry/materials.json and four orphaned gp_utils helpers, leaving the measured proportions with exactly one home in registry JSON.

**31475ff** - Deleted the legacy hair, prop and build-variant path (stroke_variants, gen_params, anatomy_profiles, registry_loader, gen_hair_library, gen_props_library) that Task 3 left reachable only from its own tests; build_all is now assemble plus render.

**758d732** - Deleted the engine migration flag, the bot camera override and the last hand-written validation vocabulary (now typed enums in the character schema); every Tier A and migration gate covers all nine characters without a filter.

**f66a05c** - Deleted the stale characters/characters_registry.json (a second copy of the cast) and the template-linking CreateCharacterOperator; every reader now defaults to registry/characters.

**e515c17** - Phase 6 verification: 7,697 lines deleted with every one of 114 renders pixel-identical to the pre-deletion baseline after a from-scratch build.

**acc4cd8** - Primitive draw engine complete: the legacy path and 7,697 lines deleted with every render pixel-identical, and CLAUDE.md, the README and the skill docs reconciled with the result.

**883921d** - Fixed the colour validators crashing on the registry/characters directory by moving load_registry into a bpy-free domain module both can use.

## 2026-10-10 (phase 5 nine characters)

**c5aad4a** - Phase 5 complete: all nine characters render through the draw engine with distinct measured proportions, faces and emotion blocks and Tier A/B passing (Tier C below the bar for all), and the next-session prompt is a standalone Phase 6 handoff.

**3475e52** - Cryptolocker's head_count moved 7.4 to 7.45 so no two humanoids share one (front IoU 0.8715).

**f09958c** - Migrated syndicate to the draw engine against the user's new clean front art (a man in a crimson overcoat) at head_count 7.85, front IoU 0.8656, with the spec updated to the art.

**43ef5cb** - Added syndicate's overcoat (hip-length panel plus straight A-line skirt blobs) and waistcoat pieces.

**bbb0f86** - Phase 5 result recorded: eight of nine characters render through the draw engine with Tier A and B passing (Tier C below the bar for all), syndicate stays legacy by human call, and the next-session prompt hands off to Phase 6 with syndicate as its blocker.

**e28344d** - Added syndicate's lapels piece (accent trim notched over the blazer lapels); her migration is paused for clean front art, as her only reference is a soft three-quarter model-sheet crop that topped out at front IoU 0.665.

**893538b** - Migrated enforcer to the draw engine as a faceless armoured humanoid at head_count 8.0 (front IoU 0.8677, palette 18.12), with the visor on the hair role and the red HUD on glow so no palette role was needed.

**8cd8c34** - Added enforcer's pieces: helmet_visor, plate_carrier (with the silver logo and badge that brought his palette under the ceiling), armour_guards and duty_belt.

**7a2a172** - Cryptolocker's mask features, drawstrings, sling bag and USB pouch draw profile shapes instead of view filters, keeping the per-view filter share under its 25% cap.

**e4e9729** - Migrated cryptolocker to the draw engine as a masked humanoid (new art in 3e29a8f made him a hooded human in a Guy Fawkes mask) at head_count 7.4, front IoU 0.8677, with no face or emotions and a character_spec.md written from the art.

**edce266** - Added cryptolocker's pieces: hood_up (drapes onto the shoulders below the neck notch), mask_fawkes, zip_jacket, sling_bag, usb_pouch and wrist_device.

**88c6454** - A humanoid now declares face and emotions together or not at all, so masked characters (cryptolocker, enforcer) carry neither, guarded by a FACELESS gate.

**33b1eb9** - Clean white-background front references replace cryptolocker's and enforcer's server-room scenes, so the 54009ca mattes are reverted and the unmeasurable-reference fixture now synthesises noise.

**54009ca** - Matted cryptolocker's and enforcer's scene references onto flat green (reverted in 33b1eb9 when clean art arrived).

**40e2923** - Migrated steve to the draw engine as the first bot archetype (bot.json, chassis/claw/wheel bodyparts, seven bot pieces) on the humanoid layer stack, weight classes and roles, with no face or emotion frames, the last top-level colors block deleted, front IoU 0.8587 and side 0.8596, and every other migrated character unchanged.

**6598787** - Characters without side art now have every joint's depth/width ratio checked against the range of the side-referenced characters (±0.005 for girth rounding), a real constraint where the quarter interpolation checks accepted any depths.

**ba11fca** - Migrated auditor to the draw engine at head_count 6.84, with side and quarter views judged by interpolation checks since only a front reference exists, depth girths from the archetype's ratios, front IoU 0.8890, and sasha, trevor, neil and lynx unchanged.

**3d9ca08** - Added auditor's wardrobe pieces (dress_shirt, tie, trousers_wide drawn as belt-to-hem leg blobs, shoes_dress, glasses_wire), all three-view except the shirt pocket to stay inside the per-view filter budget.

**08e6fb6** - The quarter interpolation checks now run on every character without a side reference (auditor, cryptolocker, enforcer, syndicate), skipping each until it migrates.
**e574316** - enforcer's Stressed visor shows worried brows and Happy a smile, so both read at a glance.
**19c056f** - enforcer wears a shoulder radio with an antenna, and his profile chest plate sits on the chest.

**1f6bc9c** - Migrated lynx to the draw engine at head_count 6.92 (hair to 7.14) in the reused hoodie, own cargo_joggers and boots_ankle, and redrawn undercut/sharp styles, with front IoU 0.9082 and side 0.8750, character_spec.md ruled authoritative over profile.md and spec.md, and sasha, trevor and neil unchanged.

**3f35816** - Added lynx's cargo_joggers (cargo trousers on the trousers role, so sasha's field piece and goldens stay untouched) and boots_ankle (per-view ankle boots anchored at the toe).


**301b315** - Migrated neil to the draw engine at head_count 7.74, resolving the duplicate side.jpeg/side.jpg reference in favour of side.jpeg (the two files are byte-identical), with front IoU 0.8826 and side 0.8549 and sasha and trevor unchanged.

**59f54ec** - Added neil's wardrobe pieces (hoodie with its fit set by look params so lynx can reuse it, jeans_slim, tee_crew, shoes_canvas, and glasses_thick drawn on the line layer over the face).

**a1ee2b3** - Enforcer, syndicate and cryptolocker now have cropped front references (`front.png`, figures 240/258/170 source px high) cut from the model sheet by `scripts/crop_model_sheet.py`, so their Tier B gates run, with measured head_counts and a cross-IoU table recorded.

**78f0a19** - Reference art is always keyed at 28 and a flat render's mask drops its anti-aliased edge ring, which restores sasha's front palette to 32.24 and lifts her front IoU to 0.8562.

**638c2e1** - Flat renders are keyed at tolerance 1 instead of 28 so palette colours near the #7C7C7C background (auditor, steve, trevor's tee) survive the mask, with sasha's ankle front girth narrowed 0.087 to 0.082 to keep her front IoU at 0.8538 (gate 0.85).

**bcf7de2** - Trevor's tee is back at the reference #6B6C66 (all gates pass, goldens unchanged) and the P2 revision, migration notes and "Must land before Task 6" resolution are written up.

## 2026-10-09 (phase 5 nine characters)

**0baf57b** - Characters can select their own hair and head shapes through `hair.style` / `head.style` (files under `registry/bodyparts/<part>/`, `none` for no hair), the face fit reads the character's own skull, and `enabled_by` gates a part on a positive cfg number, with sasha unchanged by default.

**530de88** - Authored hair styles tousled, messy, undercut and receding and head styles angular (with gated stubble), narrow, sharp and long for trevor, neil, lynx and auditor.

**2bd1c07** - Trevor now wears tousled hair, an angular head and stubble (Tier C 6.17/6.00/6.67/7.00, up from 5.67/5.17/6.17/6.50; front IoU 0.8880, side 0.8706), and the migration plan names each remaining character's styles.

**4a170ff** - Rewrote the session handoff for the human call after Phase 5 Task 3 and added the Tasks 1–3 status to CLAUDE.md and the overview tracker, stating that trevor's Tier C is below every bar and non-blocking by ruling.

**1594b3a** - Re-measured the side IoU anchors with right-facing references mirrored (trevor–neil 0.8609, above the 0.84 gate), so side IoU is now documented as a regression floor and the front gate as the identity check; recorded the load_mask key-band problem as a must-land-before-Task-6 item.

**6d158d0** - Scaffold tests now read legacy files frozen at a018a83 (scaffold takes an optional cfg) so Tasks 4–9 cannot break them, and every migrated character is held to sasha's palette ceiling and proportion tolerance, front and side.

**0520a39** - Migrated trevor to the draw engine at head_count 7.40, adding pose.targets for his hands-on-hips stance and five wardrobe pieces (leather_jacket, tshirt, jeans_ripped, boots_combat, belt_holster); front IoU 0.8950, side 0.8725, Tier C 5.67 / 5.17 / 6.17 / 6.50, capped by the shared bob hair and skull.

**1da3c4c** - Added trevor's five wardrobe pieces and had the scaffold write a trousers colour from a look's authored jeans or trousers; scaffold tests that used legacy trevor as a fixture moved to neil, syndicate and auditor.

**3ef6155** - Side IoU now mirrors a side reference drawn facing right (trevor, neil, lynx; pinned to each reference's toe direction), since the engine draws every profile facing left like sasha's.

**6ebd24a** - Added an optional `trousers` palette role (plus its shadow) that falls back to the suit colour, so trevor's slate jeans can differ from his near-black jacket without changing sasha.

**2765616** - Phase 5 Task 3b: added `pose.targets` (joint to anchor plus offset) to the skeleton solver and character schema and wired a character's pose block into build_paths and the assembler, so trevor's hands-on-hips stance is expressible while sasha's goldens stay unchanged.

**5d891ce** - Phase 5 Task 3a: emotion frames 2-6 now key every layer with the first look's front body plus that emotion's face, so the body no longer holds frame 1 by accident and can take per-emotion poses later.

**c64c674** - Phase 5 Task 2 fix: scaffold now folds legacy flat width keys into widths so neutral defaults no longer overwrite them, and a test pins sasha's full resolved widths and girths.

**02df771** - Phase 5 Task 2: moved sasha's measured widths and girths out of the shared archetype file into her own, gave the archetype neutral defaults, made both required by schema and had scaffold emit them, so no future character silently inherits her proportions.

**bcef181** - CLAUDE.md now requires feature branches in the main checkout instead of git worktrees, and the handoff points Phase 5 at the `phase-5-nine-characters` branch.

**eb0f89c** - Phase 5 Task 1: added the per-character migration gate, a per-role colour gate (ROLE_COLOUR_MAX 96.8; sasha's worst role is shirt at 41.7), measurement and scaffold scripts calibrated to registry head-count units, and docs/qa/migration-plan.md recording each character's needs, wardrobe collisions and three plan conflicts.

## 2026-10-04 (phase 4.6 shoulders and collar)

**6701dd8** - Planned Phase 4.6 (sloped shoulders, skin inside the sleeves, a standing shirt collar, then a blind three-scorer before/after checkpoint) and added Phase 5 errata recording the human calls: trevor follows 4.6, head count stays at the reference's 5.65, Task 1 gains a per-role colour gate, and emotion frames key the body from Task 3.

**5eb7f31** - Added shoulder_drop_frac, tube cap_a and sleeve head_cap plus a panel collar point at the neck, all defaulting to today's output so goldens are unchanged.

**5b16e59** - Sloped sasha's shoulders (drop measured at 0.035 from front.jpeg, tuned to 0.025 to hold front IoU) into round sleeve heads and narrowed the skin upper arm inside every sleeve, removing the outline past the front sleeves; front IoU 0.8517, side 0.8502.

**9d42de4** - Added a panel collar_rise (head units, profile included) so sasha's shoulder slope starts above the neck joint as in the reference, with flat sleeve heads under the panel and a no-puff invariant; the neck is shorter in every view and front IoU is 0.8511, side 0.8760.

**7d3742a** - Opened the field vest's neckline (vest collar_rise 0.03, shirt_collar 0) so the field look reads as a vest instead of a funnel collar, and made a negative collar_rise raise; office renders and goldens are unchanged.

**e9188b5** - Recorded that the shirt's neck band cannot read as sasha's collar within width/rise/wrap (the closed panel peak hides any V and the band overhangs the neck), so no band rise was added.

**8cb0960** - Recorded the Phase 4.6 blind checkpoint (18/18 pairwise votes for the change, but it fails its absolute criterion at mean front silhouette 5.83 and turnaround 5.67), the GUI check, the carried findings and the handoff to Phase 5 Task 1 in the amended order.

**9ec4e8e** - Fixed the final-review findings in code: the panel profile collar now follows a dropped shoulder at zero rise (field side golden gains it), and collar_rise raises on non-shoulder panels and when it reaches the chin.

**cb13846** - Corrected the docs: squared sleeve tips are the implementer's finding (all three scorers named only the sleeve-yoke notch), Phase 4.5 side IoU is 0.8636, the new collar_rise raise rules are documented, and the Phase 5 Task 2 note points at the full shared-file list.

**eae6dd0** - Merged Phase 4.6 into master by fast-forward to 354684f, rebuilt every render clean on master (1744 passed, Tier B unchanged), and rewrote the Phase 5 Task 1 handoff for the merged state.

## 2026-10-04 (phase 4.5 shape pass)

**c53fbc8** - Merged Phase 4.5 into master by fast-forward, rebuilt every render clean on master, and rewrote the Phase 5 handoff for the merged state with origin/master corrected to 145a786.

**418a05b** - Wrote the Phase 4.5 plan: a body/garment shape pass and four face blockers before Phase 5, with per-emotion pose carried.

**25ae275** - Overlay roles (.shadow, .hi, glow) now stroke in their own colour, so open seams draw as lines instead of the sliver a fill-only material leaves.

**af7944d** - `panel.hem_at` raises the blazer hem to the reference's 0.51 of the height (hem_flare 0.62 measured from the mask), with the trouser seat widened and side occlusion tolerance raised so the exposed pelvis is not a hole.

**ad6d5a8** - Tests pin the side occlusion band (70% covered stays, 90% hides) and sasha's trouser seat panel, and the seat flare is carried to Phase 5 for syndicate.

**4cf9d4e** - `shade` bands on panel and tube draw a same-outline `.shadow` path along one edge, so sasha's jacket back and trouser leg are shaded in profile (garment_shadow opacity 1.0); side palette 89.30, still xfail.

**7da9217** - A shade with a role that has no .shadow now raises in every view, not only those that draw the band, and a test pins that path_of seams trace only the fill.

**9e5a7dd** - `tube.extend_a` carries a tube past its from-joint along its axis and taper (default 0, byte-identical), so a trouser leg can reach up under the blazer hem instead of meeting the seat at hip height.

**fb998c4** - A tube's `extend_a` extension now holds the from-joint's girth rather than extrapolating the taper, so an extended trouser leg stays inside the blazer hem.

**5fdb9ab** - `notch.length` stretches a lapel vertically down from its gorge (default 1.0, today's shape), so a lapel can run from the collar to the top button.

**0b8ff02** - `notch.inset` moves each lapel's inner edge out from the centre line along world x (default 0, today's shape), so lapels can lie along an open blazer front and the shirt shows between them.

**2743c20** - Sasha's neck (0.35 of the head), tapered legs (ankle/thigh 0.61) that run up under the hem so the trousers read as one garment, lapels from collar (0.24) to top button (0.43) along an open front, heeled shoes in profile, and the profile chest sliver removed; front IoU 0.8603, side 0.8634, override share 20/80.

**2286d19** - `tube.extend_a` < 0, `notch.length` <= 0 and `notch.inset` < 0 now raise ValueError, and the shape-pass log records where Task 4 ran past the four-iteration stop rule.

**f104bc3** - `iris` and `lip` become palette roles and sasha's face colour keys move into her palette (now schema errors), so the iris and lips draw in their own colours instead of borrowing shirt.shadow and hair; the front palette gate flips to 97.55 on its known k-means tipping point.

**08ccf07** - `palette_distance` pairs k-means clusters by optimal colour assignment instead of size rank, ending the 40/97 front flip; threshold re-derived to 15.36, which sasha's front (36.25) does not yet meet.

**03dc8b4** - The palette ceiling stays at 54.21 as a provisional gross-error gate (the halved-anchor 15.36 was rejected: five clusters cannot tell same-style characters apart), and the side palette xfail is lifted.

**d66413a** - Face parts can `clip_to` an earlier blob, so a lowered lid now cuts sasha's iris, pupil and catchlight instead of squashing them.

**aa9f710** - Tests now distinguish a lid cut from a squash on the iris, and clip_to on a non-blob part raises.

**4d823d4** - `seam.span` keeps a stretch of a seam's spine, so the eye gets a heavy upper lid and a light lower one instead of a black ring, and the nose shadow seam stops above the lip.

**b8f1413** - The hair-mass shadow seam is a screen-x-shifted copy of the outline, so its left dash stood outside the bob; it now keeps only the hem stretch.

**b8d7449** - The dashed skin.shadow seams on the eye lid, lips and ear were light beads on black line seams once overlay roles stroked in their own colour, so they are removed.

**14ad800** - Recorded Phase 4.5: the independent Tier C re-score (5.5 / 5.2 / 6.5 / 6.5, all below the bar) shows the shape pass did not lift it, with the objective gains, findings and Phase 5 handoff written up and the BOM stripped from one test file.

**94fbf67** - The heeled shoe's heel blob now spans du 0.02..0.10, so it sits inside the shoe in front and quarter instead of a 0.07 spur, with no new per-view override (share stays 25.0%).

**ecb7ca3** - In side view a strictly nearer closed fill now hides a `.shadow`/`.hi` overlay, so the placket dashes over the near arm and the far trouser outseam no longer draw at full strength in profile.

**79635da** - A front or quarter panel shade band now covers `shade` of the drawn width, matching side panels and tubes.

**eb9935f** - `check_shade` rejects a bare string or an unknown view in `shade_views` instead of silently drawing no band.

**c592e6d** - Tests tie the feature schema's role enum and the palette's propertyNames and required lists to ROLES and BASE_ROLES.

**07441dd** - Recorded the final-review fixes, the GP.Lip legacy collision as a Phase 5 item, and corrected the Phase 4.5 status lines.

## 2026-10-04 (phase 4 record)

**f62f2a4** - The character schema now rejects an unknown face proportion key, which a catch-all patternProperties had let through despite additionalProperties false.

**23b0a0c** - Recorded Phase 4 as done with deferrals: exit criteria ticked or annotated, Phase 4 findings in the overview, and the derived-views GO re-scored and left standing because the front misses the bar too.

**210673c** - Wrote the Phase 5 handoff, naming the unmerged branch, the body/garment shape cap on Tier C and the face blockers that need Python as the calls to make before starting.

**e54cea8** - Phase 4 fast-forwarded into master; CLAUDE.md and the handoff now say so, and the handoff warns that the main checkout's renders stay stale after a merge until build_all reruns.

## 2026-10-03 (phase 4 face rig)

**69ee781** - Added pipeline/draw/face.py with nine feature anchors derived from a seven-block face description, replacing the five-key block and the fixed almond eye unrelated to face proportions.

**9da39fb** - Added registry/features/*.json: the nine face features as primitive stacks with the jaw emitting no contour and the brow and iris scaling from eye width times a registry fraction, fixing two of the three structural faults in the angry render.

**61197ae** - Emotions are now transform sets over nine face anchors rather than re-emitted geometry, with every transform key reaching the control points, the six frames required by schema and a documented default in registry/faces/default.json.

**b0332da** - R-side face blobs now keep the winding of their mirrored L twins, so Grease Pencil v3 cannot invert their fill.

**2c56311** - Added tests/test_draw_emotions.py making the emotion model's guarantees structural: no geometry emitted, constant path count and role order, no contour the head already owns, and no brow wider than its eye.

**029e8d7** - Fixed the nose right nostril, which had +du points and mirror:true and so rendered on top of the left; it now mirrors the left nostril to +du, guarded by a test.

**fe9cf3f** - Wired face features and all six emotion frames through build_paths and the adapter, with six new emotion golden files; emotion frames key only the face layers so Grease Pencil's hold keeps the frame-1 body, verified headless by render.

**1e87b7c** - Face features now sit on an ellipsoid head surface, foreshorten by surface facing off-front and are pulled in to the authored skull outline, so the quarter-view face no longer floats outside the skull (side IoU back to 0.8471); emotion frames now key every face layer.

**a59034e** - Guarded the face foreshortening ratio against a feature edge-on from the front, which had raised ZeroDivisionError for wide eye spacing.

**65cbee9** - Generated an emotions block for the six remaining humanoids from the documented default via scripts/gen_emotions.py, so no humanoid inherits Python emotion constants any more, and removed the last emotions skip from the test suite.

**b5112c4** - Lifted face.py's strict scale_from resolution into pipeline/draw/scaling.py so hair and hands share one implementation with the face, with face output and the six emotion goldens unchanged.

**92b3d02** - Hands gained finger_spread, curl and thumb (with per-hand overrides) resolved by the engine against tagged finger blobs, bit-identical to the old hand at sasha's values, and the dead open_relaxed preset is gone.

**4ea58f7** - Hair became a primitive part list on the back_hair and front_hair layers, completing spec 6.2's schema extensions with the cap-plus-polyline keys now validation errors, and sasha's bob tuned to front IoU 0.868 / side 0.848 so the front palette and shoulder/head gates pass and lose their xfails.

**b180dab** - Added sasha's side Tier B gates at the front's thresholds: side shoulder/head and waist/shoulder are live, and side palette (93.38) is a strict xfail because the render lacks the reference's suit-shading cluster, which no hair or palette value supplies.

**e8bd6e8** - Hands now differ per view: front draws an edge-on hand and side/quarter an open palm hung below the cuff, and a new 'exposed' layer hint lets skin join the garment stack by depth so sasha's near hand shows over the blazer in profile while the far hand stays hidden (front IoU 0.8719).

**9619dc4** - Re-counted the per-view override budget for the GO decision: 19 of 80 parts (23.8%; 15 of 63 bodyparts and wardrobe, 4 of 17 features) carry a views filter or per-view pts, all 14 new ones in face, hair and hands, as spec 12 expected.

**456dda3** - Exposed skin strokes now share their fill's layer rather than drawing above every garment fill, so the far hand's seams no longer leak through the blazer in side and quarter, and float-noise depths tie.

**d1bd4c1** - Sasha's six emotion frames were tuned through registry values alone to an emotion average of 7.03, which passes, though Neutral, Happy and Focused each sit below 7 and technical is 7.5 against a bar of 8.0, with the blockers that need Python named in docs/qa/sasha-emotions-iteration.md.

**a61eac3** - Deleted _EMOTION_SPECS, _resolve_emotion_spec and apply_emotion_specs; emotion data now lives only in the registry, with EMOTION_FRAME_MAP kept until Phase 6 because render_batch imports it, and the eight legacy characters' emotion frames are empty until Phase 5.

**0f35471** - Updated gp-stroke-geometry and gp-character-design for the nine-feature face rig and the emotion transform vocabulary, replacing guidance that pointed at the deleted draw_face() path.

## 2026-10-03 (phase 3 side and quarter)

**c236ec8** - Updated the Phase 4 handoff for the merged state (master 3eb7b90, clean rebuild, GUI check over MCP) and added where the Phase 4 plan predates Phase 3: screen-u, the override budget, face placement in profile, and hair ordering.

**7153a87** - Rewrote the session prompt as the Phase 4 handoff: the side/quarter Tier C re-score the GO decision depends on, the hair xfails, the hidden near hand, and the engine changes the Phase 4 plan predates.

**8ca3934** - Phase 3 complete: girth depths measured, occlusion pass added, every view drawn in its camera's plane, sasha's side (IoU 0.847) and quarter views through their gates with Tier C deferred to Phase 4, the 25 legacy per-view functions deleted and derived views decided GO.

**e07c3d1** - Revised the Tier B thresholds with front and side evidence and a stroke-weight noise floor (the plan's pixel shift is normalised away by the bounding-box crop), setting sasha's side IoU gate at 0.84 and holding the front at 0.85.

**8e10704** - Deleted the 25 per-view side and quarter draw functions from gen_humanoid_template.py (1282 to 796 lines); they existed only because the old 2D landmark solver had no depth axis, and legacy characters' side/quarter frames are empty until Phase 5 migrates them.

**726dee6** - Recorded the derived-views decision as GO in docs/qa/derived-views-decision.md: 8.8% of parts carry a per-view override and every side/quarter gain came from fixing derivation, with Tier C re-scored after Phase 4's hair and face.

**517620a** - Sasha's quarter view passes its objective interpolation checks and reads cleanly (Tier C 6 / 5.5 / 7.5), judged without a reference since none of the nine characters has a quarter image; panel halves now take the depth of their outline so the far half of a jacket still covers what is under it.

**015d87d** - Logged sasha's side iteration (IoU 0.05 to 0.847 over six rebuilds, front held at 0.8554, Tier C 6 / 5.5 / 7.5 capped by the Phase 4 hair and face) and added the side threshold test as a strict xfail until Task 8.
**a9d16d1** - Patches now sit on the body surface and foreshorten by how far they face the camera, and look order became a one-fabric-thickness depth bias, so a vest covers its shirt but not the sleeve hanging in front of it.
**c663d5b** - Added per-joint posture offsets to anatomy (sasha's chest forward, lower legs back, front geometry unchanged), with garments stacking by look order and path_of seams spaced as seen, lifting side IoU to 0.847.
**55d21cd** - Garment panels now span the full front-to-back depth in side view instead of emitting their back half, which left sasha's torso bare in front.
**b750230** - Fixed a Phase 2 bug where the draw engine drew side and quarter frames in the front picture plane, so the orbiting side camera saw sasha edge-on as a line.

**fcef037** - Added a per-view part filter (used by two edge-on torso seams) and side outlines measured from side.jpeg for the skull profile and both stiletto heels, with a test capping per-view filters at 25% of all parts so the fallback cannot quietly become the design.

**b740a7e** - Added pipeline/draw/occlusion.py: in side view a path is dropped only when a nearer closed fill the layer stack draws over it covers most of it, so 'near edge only' becomes one depth decision instead of per-view geometry in every primitive.

**ef7bbc7** - Replaced the Phase 1 seeded girth depths with values measured from characters/sasha/side.jpeg, dividing garment multipliers back out so the side and quarter projections rest on measurement instead of a ratio guess; projected front output is unchanged.

## 2026-10-03 (phase 3 handoff)

**7ce1925** - Rewrote the session prompt as the Phase 3 handoff, flagging that Phase 2's hair-dependent gates need a decision first and where the Phase 3 plan predates Phase 2's changes.

## 2026-10-03 (phase 2 compositor)

**49eede2** - Added per-character palette and style blocks plus pipeline/draw/palette.py, cutting the four competing colour sources down to one and deriving shadow/highlight from a registry shift instead of a hardcoded darken().

**c51d5f8** - Added pipeline/draw/compositor.py with role-to-material-name derivation and a stable layer-then-depth z-order.

**46a67b7** - Line widths now derive centrally from figure height and the four weight classes (21/13/8/5 for a six-head figure), and closed paths are forced to zero taper so the cyclic-seam pinch of spec bug 6 cannot be expressed.

**23c5ebe** - Added layer_for and composite: strokes are assigned to the eleven-layer stack by role and weight rather than body part, closing spec bug 1 by construction, and an unresolved role now raises instead of silently rendering slot 0.

**52320f7** - Fixed spec bug 6: add_curve_stroke's symmetric taper envelope pinched cyclic strokes shut at the seam; cyclic strokes are now uniform and open strokes taper directionally with a lead-in.

**8ba8790** - Added pipeline/draw/adapter.py, fixing spec bug 5: a material-name miss now raises instead of falling back to slot 0, so wrong colours can no longer render as success.

**61af760** - Added four JSON Schemas with numeric ranges and required visual fields, deleted _validate_humanoid_legacy and the gen-block humanoid vocabulary, and made raw line_width in a registry file a validation error.

**3455140** - Routed sasha through the draw engine and deleted the block carrying spec bugs 1-4 on that path, made look frames derive from JSON order instead of hardcoded look names, and migrated sasha's office and field looks to wardrobe JSON.

**f74427f** - Added tests/test_draw_invariants.py: the Tier A gate, with the bug-guarding invariants each proven to fail against its bug deliberately reintroduced.

**d91d81e** - Fixed every render sitting on Blender's default #3F3F3F world: 5.1 ignores World.use_nodes = False, so the flat grey is now set on the world's Background node.

**3cef54a** - Added pipeline/qa/reference_metrics.py and docs/qa/tier-b-baseline.md: silhouette IoU, proportion and palette metrics with thresholds derived from measured baseline and upper bound rather than invented.

**a2b5828** - Base fill materials now outline themselves in the palette line colour (warm for skin and hair), so draw-engine figures get ink lines and the weight-class widths actually render.

**184c681** - Sprite cameras now refresh the depsgraph before reading the GP bounding box, so they frame the figure actually drawn instead of the template's stale bounds.

**2d95d22** - Every GP stroke now gets its own fill_id: a shared id made Blender 5.1 fill overlapping parts as one even-odd shape, cancelling fills wherever parts overlapped.

**e34c0bb** - The sleeve primitive accepts girth_a for its upper tube and shoulder seam, because the shoulder joint's girth is the torso width and made every sleeve a 1.33-wide triangle.

**1c69d38** - Tier B masks now drop detached specks, because the reference art's corner watermark was being keyed as figure and shifted every silhouette comparison sideways.

**8e94f7e** - Tuned sasha's front view through registry values alone from silhouette IoU 0.383 to 0.855, clearing the Tier B IoU gate; the palette and shoulder/head gates wait on Phase 4 hair, and Tier C remains below the bar, as logged in docs/qa/sasha-front-iteration.md.

**e9fa106** - Reconciled the GP skill docs and CLAUDE.md with the code: the eleven-layer stack, 1-6 emotion frames, weight classes, directional taper, self-outlining fills and two Blender 5.1 gotchas.

**51ce8c7** - Phase 2 recorded as done with deferrals: compositor, adapter, palette roles, schemas and look-agnostic routing are in, all six spec bugs are closed for draw-engine characters, and sasha's front IoU is 0.855, with hair-dependent gates waiting on Phase 4.

## 2026-10-03 (phase 2 handoff)

**0bed4d9** - Rewrote the session handoff for Phase 2 and added Phase 1 to CLAUDE.md, flagging that Phase 2 Task 8 cannot draw sasha's real looks until they are migrated to the wardrobe vocabulary.

## 2026-09-20 (phase 1 draw engine core)

**3ebc46b** - Added pipeline/draw/types.py and constants.py: the frozen dataclasses and the eleven-layer stack, weight classes and material roles that every later draw-engine phase binds to.

**702563f** - Added pipeline/draw/projection.py: one azimuth formula derived from SPRITE_ANGLES plus the ellipse support function for projected girth, replacing the need for per-view draw functions.

**f3a4e9d** - Moved catmull_rom/catmull_rom_closed out of the bpy-importing gp_utils into pipeline/draw/curves.py and re-exported them, so primitives can use them without bpy and there is still one source of truth.

**bcc5ce9** - Added registry/anatomy/humanoid.json and pipeline/draw/anatomy.py, giving the draw engine one documented resolution order (archetype defaults then per-character overrides) and the first girth table with a depth axis.

**0938118** - Corrected humanoid.json archetype defaults: face_width 0.85→0.80 and jaw_taper 0.68→0.72 to use geometry.py's generic fallbacks rather than sasha's identity values; all seven humanoid characters override both keys per-character.

**c8d0711** - Added pipeline/draw/skeleton.py: a 25-joint 3D solver where head_count drives every segment proportionally, replacing the 2D compute_landmarks dict and the post-hoc Z scale that made all nine characters one 5-head template.

**f6740f6** - Restored chest_z = (neck_z + armpit_z) * 0.5 in skeleton.py to match compute_landmarks' own "chest" convention (review caught an earlier, wrong deviation); fixed the ordering test to place chest between shoulder and armpit instead, and pinned the convention with an explicit chest assertion in the Step 5 cross-check.

**1b8724d** - Added the tube primitive plus shared primitive test helpers: one closed tapered path per limb segment, with projected width derived from the joint cross-section so all three views come from the same code.

**85567b3** - Fixed tube's round cap to bulge along the joint pair's own 3D axis instead of hardcoded world -z (only looked right because every current limb is near-vertical), and tightened assert_density to floor every path's point count rather than only closed ones, since Tasks 7-13 inherit it and several emit open paths.

**6c852df** - Added the panel primitive: a garment body as two mirrored closed halves with a parametric front opening, hem flare, waist suppression and shoulder slope, replacing the blazer's single closed blob.

**c695c73** - Added catmull_rom_chain so open panel chains reach their final control point, and derived panel depth from the anchoring joints so the two halves sort correctly in quarter view.

**eb72e99** - Added the sleeve primitive: upper-arm and forearm tubes plus a shoulder seam and cuff break at edge and detail weight, replacing the single uniform arm tube.

**8cce485** - Added projection.py's screen_right(view) and pointed tube, sleeve and panel at it instead of each computing cos/sin(VIEW_AZIMUTH[view]) separately, and dropped sleeve's unused side parameter on _shoulder_seam/_cuff.

**d4698df** - Added the band primitive: one closed ring around any joint with a wrap parameter, covering belts, cuffs, collar stands and boot tops.

**322c5f6** - Added the patch primitive (welt, flap, cargo, zip), giving the registry a vocabulary for pockets, flaps and zip pulls that previously had no expression at all.

**80480ae** - Added the notch primitive: a mirrored pair of closed lapel shapes with gorge notch, peak and roll, replacing the blazer's two gorge ticks.

**79e5c0b** - Added the seam primitive: open detail lines between two joints or following a sibling primitive's surface, with offset and dash, supplying the clavicle, sternum, knee and elbow lines the body has never had.

**e1f383e** - Fixed seam's `_dash` dropping trailing points whenever dash didn't divide evenly, leaving dashed seams short of their end joint; also made emit reject a lone from_joint/to_joint given without its pair instead of silently ignoring it alongside path_of.

**9a09d20** - Added the blob primitive, completing all eight: free closed forms from landmark-relative control points with optional per-view overrides and mirroring, for hair, hands, shoes and props.

**ccc19d7** - Added the primitive registry, build_params and emit_part: the boundary where adding a costume piece or body part becomes a JSON change, with unknown keys raising instead of silently defaulting.

**60a4192** - Fixed three registry review findings: build_params now rejects a typo in a primitive_defaults block the same way it rejects one in a part; emit_part stores every path under emitted[id] so a seam's path_of follows all of a multi-path source (e.g. both panel halves), not just the first; and an unsided {side} token now raises naming the key and token instead of surfacing as a confusing skeleton KeyError.

**392df06** - Added registry/bodyparts/*.json: the seven body parts as primitive stacks, data that will replace the hardcoded per-view Python in later phases, giving hands five fingers and feet a heel block for the first time.

**28d1d3e** - Fixed density-floor violations review caught in 392df06's bodypart data: neck's tube, the five finger blobs and the foot's heel blob were all under their primitive's MIN_POINTS, and four dashed seams (head, arm, leg, hand) broke into 2-3-point runs that draw as straight facets instead of curves; raised segments/subdivisions to the smallest values that clear both floors (torso's sternum seam already cleared its floor at the default 32, now made explicit).

**c70d33c** - Added pipeline/draw/engine.py and four wardrobe piece files: a registry look now resolves into Path geometry for all three views against the character's own skeleton, closing the front-view-only and hardcoded-head_count bugs by construction.

**4edb940** - Replaced the ankle-anchored shoe blobs in foot.json and shoes_heeled.json with ankle-to-toe tubes, because the blobs left the whole figure floating 0.46 above the floor and fixed offsets cannot follow head_count.

**59fd100** - Added golden Path lists for sasha front/side/quarter plus scripts/regen_golden.py, making every future art change a reviewable JSON diff and asserting the figure is six heads tall and grounded.

**113a041** - Phase 1 complete: skeleton solver, eight primitives, engine and golden path lists, all pure Python with no bpy anywhere in pipeline/draw; seven carried-forward findings recorded in the overview tracker.

## 2026-09-20 (phase 1 handoff)

**e85a7b8** - Replaced the shipped 2026-09-11 domain-separation handoff with a Phase 1 handoff covering current state, the environment traps (Blender exits 0 even when a --python script raises, the venv path from a worktree, two BOM-carrying test files) and the open decisions; corrected the Phase 0 test count from 638 to 640 in the tracker and CLAUDE.md.

**f93a295** - Committed a dangling working-tree change to attach_accessory that hides every accessory prop unconditionally and drops the hide_mesh check; looks like a debugging experiment and is not covered by Phase 0's render verification, so revert it if the conditional behaviour was wanted.

**40a50c1** - Reverted f93a295 at the user's decision, restoring c64d219's conditional hide (hide_render only when the prop fails to bind to a bone or the registry sets hide_mesh) so accessory props render again.

## 2026-09-20 (phase 0 debt purge)

**c8ae192** - Marked Phase 0 done in the primitive-draw-engine overview tracker (638 tests pass, 782 lines deleted from pipeline/ and tests/, net -525), added a findings section recording four defects fixed beyond the spec and four left unresolved for later phases, corrected the defective "exit code 0" exit criterion, and added one line to CLAUDE.md's Phase Status section.

**4904bba** - Deleted the five pipeline/*.py import shims and repointed CLAUDE.md, README.md, build_all.py, iterate_quality.py and four docs/skill files at the real DDD module paths, also fixing build_all's dead registry/characters.json argument and iterate_quality's pre-existing broken validate_blend_colors.py reference.

**6a8020d** - Untracked pytest_output.txt/test_output.log/test_output.txt and added them to .gitignore so build artifacts stop landing in commits.

**32185c3** - Deleted the four mesh-era modules (uv_tools, greebling, boolean_tools, modeling_operators), their three operators and four test files; nothing in the Grease Pencil pipeline reached them.

**55a9ca2** - Deleted PALETTE_COLORS, get_palette_colors and ApplyFactionPaletteOperator, plus the 22 tests and 2 doc sections that referenced them across 8 files (7 more test/doc files than the original brief scoped); the operator only affected node-based MESH materials and could never reach a Grease Pencil character.

**ec1983e** - Deleted pipeline/test_headless_fill.py, a test file that shipped inside the extension package and was collected by nothing.

**dab84e9** - Added tests/test_debt_ratchet.py: three permanent guards (no sys.path.insert, no star imports, no unreachable modules under pipeline/) that make the Phase 0 cleanup impossible to regress silently.

**71cea92** - Removed the blender_manifest.toml gazu wheel entry naming a file absent from wheels/ (extension install would have failed) and added a test asserting every declared wheel exists.

**d7ea61e** - Added the missing props-library step to build_all so assemble stops dying on the first character with accessories, and added library/.gitkeep so the documented individual build commands work on a clean clone.

**dc2da3b** - Final-review fixes: deleted docs/artist/modeling.md and the stale doc entries for operators and modules this phase removed, re-synced README's build_all step table to the real seven steps, added guard tests for iterate_quality's three command builders, and recorded five findings carried forward in the phase tracker.

**af27300** - The bot and heavy-mech template generators were also missing from build_all's STEPS, so assemble died uncaught on the first bot-archetype character (cryptolocker, then later steve); added both steps and replaced the props-library-only ordering test with a structural one that checks every TEMPLATE_MAP entry has a build step.

**4171d57** - The hair library was the last missing STEPS entry, so assemble died uncaught on the first character with a hairstyle (lynx), blocking every character after it alphabetically; added the step and rewrote the ordering test to discover its required library artifacts from assemble_characters.py's own source instead of a hardcoded list, closing this whole defect class. A real Blender run now completes with 0 tracebacks and renders all nine characters.

## 2026-09-19 (Reference-Calibrated Front View)

**895c04d** - fix: rebuild the front view from proportions pixel-measured off characters/sasha/front.jpeg, routing all body widths through compute_landmarks so the registry's anatomy actually reaches the renderer (the base body was drawn from module globals wider than the costume on top of it), giving the arms their own silhouette shapes attached at the shoulder, and rescaling the face features to a measured canon — front silhouette deviation from reference drops to 0.0099 mean with 92/101 height bands within 0.02.

## 2026-09-19 (Face Expression Quality Pass)

**b466efd** - fix: iris 78% sclera coverage, smooth oval fills — enlarges iris from 55% to 78% of sclera so colored iris area is clearly visible; uses bezier_oval n=24 for iris and n=12 for pupil for smoother fills; keeps show_stroke=false.

**782ba94** - fix: face quality pass — brighter sclera (#E8DED5→#F0EDE8), brow_z 0.62→0.53 (brows now sit 0.14 head-heights above eye not 0.23), iris 55%→78%, nose single nostril arc, Angry inner_dz -0.30→-0.20 (brows no longer plunge through eye area).

## 2026-09-18 (Character Drawing Quality Redesign)

**b685017** - fix: smooth brow curve + open_o mouth + brow dz clamping — _brows() linear interpolation eliminates M-shape zigzag on Happy/Defeated; _mouth(open_o) replaces noisy bezier_oval(n=60) with two clean arcs; sasha.json Stressed/Happy dz values reduced to keep brows visible on face.

**4f90f84** - fix: frames.remove() takes frame_number int not GreasePencilFrame object — corrects TypeError in apply_emotion_specs() that crashed assemble step when redrawing per-character emotion overrides.

**05a5c29** - fix: tighten emotion camera crop to face-only region (top 22% of character height) — changes emotion_center_z from max_z - gp_height * 0.20 to max_z - gp_height * 0.12, and emotion_ortho_scale from gp_height * 0.40 / _FRAME_FILL to gp_height * 0.22 / _FRAME_FILL; new crop shows neck-to-crown with small margin instead of mid-torso-to-crown; updates three related tests to verify new ortho_scale values.

**218ed25** - feat: expand sasha.json with full face and per-emotion spec overrides — adds eye_x, iris_color, lip_color, highlight_color, brow_arch to face block; adds emotions block with per-emotion inner_dz, outer_dz, openness, mouth, brow_arch, brow_weight for all six emotion states (Neutral, Angry, Stressed, Happy, Focused, Defeated); adds test_sasha_json_has_face_and_emotions_blocks() to validate structure.

**dc3f804** - feat: apply per-character iris and lip colour overrides at assemble time — adds apply_face_materials() to read iris_color, lip_color, and highlight_color from character's face config block and apply as fill colours to GP.Eye.Iris, GP.Lip, and GP.Skin.Highlight materials.

**eae1131** - feat: per-character emotion spec overrides applied at assemble time — adds _resolve_emotion_spec() to merge base emotion specs with per-character JSON overrides, and apply_emotion_specs() that clears and redraws face layer frames at assemble time for any emotion listed in a character's emotions_cfg.

**15a1d5f** - feat: add cheekbone skin highlight layer to front-view face — _fill_skin_highlight() draws diagonal diamond fills on each cheek using GP.Skin.Highlight material, called from _draw_front() on shadow frame for semi-transparent overlay effect.

**422c627** - feat: cupid's-bow lips with fill and teeth for open-mouth expressions — rewrites _mouth() to accept the full mi dict, adds _upper_lip_pts()/_lower_lip_pts() helpers, draws GP.Lip fills on all shapes, GP.Eye.White teeth strip for open_o/smile/grimace, and updates all three call sites.

**a498ea7** - feat: add iris colour material and lower eyelid stroke to _eyes() — use GP.Eye.Iris material for iris ring (with GP.Eye.Pupil fallback) and draw lower eyelid arc with thin outline for complete eye expression.

**7ea961a** - feat: tapered arched brows — add arch parameter to _brows() for independent peak height control, switch from polyline to curve_stroke with taper=0.8 for natural brow tapering from thick inner peak to thin outer ends.

**3bb7ee4** - feat: add GP.Eye.Iris, GP.Lip, GP.Skin.Highlight to materials registry — three new face materials available for face expression system in gen_humanoid_template; test validates presence of all three material names.

**6364bb3** - Fix brow position and stroke weights: brow_z raised from 0.49 to 0.62 of head height, upper lid line_width 28→16, brow_weight 35→22 — eyes now visible in all renders instead of hidden under overlapping brow strokes.

**e2a1b8c** - fix: correct hair catmull_rom (no-op), prop hide gating (cross-character regression), arm wrist/quarter consistency, and 5 tests patching the wrong stroke helper after T1/T4 swaps.

**2cc0a9c** - fix: smooth hair bob — switch from add_polyline_stroke to add_curve_stroke with catmull_rom interpolation for rounded crown instead of faceted polygon, passing taper=0.0 to maintain uniform width across 18-point bob outline.

**c64d219** - fix: hide prop meshes from render for GP-superseded accessories — gate hide_render on acc_config hide_mesh flag; add flag to sasha lapel_pin only.

**39eb947** - fix: remove blazer peplum flare — replace params.hip_hw with waist_hw in draw_blazer penultimate control points, keeping hem at waist width instead of flaring outward.

**5e53868** - fix: replace catmull_rom arm fill with trapezoid geometry — eliminates shoulder wings by using 4-point polyline instead of 6-point overshooting curve, and uses anatomy arm_w parameter instead of hard-coded 0.18 for proper arm width.

## 2026-09-13 (Character Drawing Quality Redesign)

**42d28a2** - docs: 10-task implementation plan for character drawing quality overhaul — render resolution, body width, stroke weights, shadow shapes, face feature params, hair volume, costume curves, side-view depth, JSON extension, MCP tuning loop; targets ≥7.0 silhouette/turnaround/emotion and ≥8.0 technical across all 9 characters.

## 2026-09-13 (Tasks 10-17 per-character color tuning)

**3be1649** - fix: color tuning for 8 remaining characters — critical bodysuit red→black fix on Enforcer; correct color override ordering (hoodie/jacket/blazer wins over shared-material entries like jeans/boots/trousers) for Neil, Trevor, Lynx, Syndicate, Auditor; fix spec-matching colors (Auditor trousers #3A3A3A→#7A7A7A, Lynx trousers #2A2E2A→#3A3E36, Syndicate suit #111111→#2A2A2A); add undershirt entries to suppress GP.Shirt default light-blue in side-view for Neil, Lynx, Enforcer; reduce Syndicate aura FX 0.5→0.3 so charcoal suit reads through in all turnaround views.

## 2026-09-13 (Task 9E character quality improvement)

**ce78d9c** - fix: Task 9E -- three root-cause fixes push all Sasha thresholds to pass (sil 7.17, turn 7.0, emo 7.33, tech 8.0): (1) revert _draw_front arms from _fill_arm_quarter back to _fill_arm (Catmull-Rom) — prior session had applied the polyline-based quarter-view helper to front view, creating angular fin shapes; (2) extend _fill_torso_side top +0.20 to close collar/chest junction gap; (3) guard _draw_look with view=="front" — costume fills were being appended to side/quarter frames causing GP v3 even-odd transparent holes (major white-gap root cause); also force layer opacity=1.0 and show_fill=True during silhouette passes; 655 tests pass.

## 2026-09-13 (Task 9D character quality improvement)

**3b047e5** - fix: eliminate sasha GP v3 cage/spike artifacts via six targeted fixes: (1) remove stray hair-highlight call from _draw_front; (2) reduce hair-bob outline 32→8px; (3) add polyline-fill quarter-view leg/shoe helpers; (4) reverse _bob_pts to CCW winding so GP v3 fills interior (CW was filling the exterior, creating an inverted triangle above the head); (5) flatten _bob_pts crown to two-point flat top eliminating miter spike; (6) correct scale_stroke_points_to_head_count to stretch body downward from chin (old formula pushed neck/shoulder above the crown for 6.8-head characters, causing bat-wing cage); also widen side-view body ~1.5x in Y for convincing side profile; 655 tests pass.

## 2026-09-12 (character quality improvement planning)

**8af2215** - fix: GP.Outline fill now transparent (not opaque-black) when fill_color is None, preventing outline strokes from covering all color layers; hair highlight arcs set cyclic=True to close into proper crescent shapes instead of spike artifacts — characters now render with visible skin, suit, and hair colors (Task 9C).

**860305a** - fix: three GP v3 calibration bugs for sasha — (1) hair spike artifacts eliminated by clamping _bob_pts bottom points to z=chin so they stay in head-zone and avoid 1.45x body-scaling misfire; (2) cyan lapel pin in silhouette suppressed by hiding the 'fx' GP layer during silhouette render passes; (3) camera framing tightened via _FRAME_FILL 0.85→0.97, improving character width from ~18% to ~25% of frame; 655 tests pass.

**6507c95** - fix: GP v3 fill_id=-1 makes all fills use material fill_color (was rendering near-black with default fill_id=0); adds emotion_cam bust-crop camera for head+shoulders emotion renders instead of full-body front cam.



**36c2a4e** - feat: reshape hair highlight from diagonal scratch to crown crescent for volume read — primary 5-point crescent (line_width=18) follows crown arc; secondary 3-point accent (line_width=10) for specular pop; increase hair outline from 28→32px; new test verifies both strokes (655 total pass).

**54e236f** - test: update test_draw_blazer_returns_two_panels to expect gorge lines — test now verifies 4 specs (2 cyclic jacket panels + 2 non-cyclic gorge lines) instead of 2 (654 total pass).

**fc73546** - feat: add gorge line to draw_blazer for lapel read clarity — 2-point diagonal strokes position using lapel_width parameter; new test confirms ≥2 gorge line strokes emitted (24 total pass).

**f49be54** - feat: apply three-tier line weight system to costume fill strokes — blazer body 1→16px, lapels 2→14px, hoodie body 1→16px; 3 new tests confirm ≥14/12/14px minimums (653 total pass).

**82e4180** - feat: refine brow arch with 5-point control curve and reduce nose nostril line_width from 15 to 10px for better facial proportions; 2 new tests pass (55 total).

**57b18a6** - feat: add catchlight (12-pt bezier oval at upper-right of iris) to _eyes, raise sclera/iris/pupil/lid stroke weights (8/4/3/28px) for cel-shaded clarity, fix iris material from GP.Hair to GP.Eye.Pupil; 1 new test, 53 total pass.

**35406ff** - fix: raise ValueError for unknown costume pieces instead of silently skipping; draw_look now fails loudly during assembly when costume piece names don't exist in DRAW_REGISTRY; tests updated (647 total pass).

**67c2d72** - fix: draw_shoes_canvas changed from material="GP.Suit" to "GP.Accent" so Neil's sneaker color (#F0EDE8) reaches shoe strokes via HUMANOID_SLOT_MAP; ShoesCanvasParams.resolve now prefers "sneakers" key; 3 new tests (646 total pass).

**fb4e5b2** - fix: remove GP v2 fill_id=1 hack from assemble_characters.py and gen_humanoid_template.py; Neil costume now renders dark olive/indigo instead of white/grey; 2 new tests (643 total pass).

**3f07d77** - fix: correct template head count in apply_scale_to_gp_object (body_top 6.8 → 5.0); add 3 tests validating scaling math; all 10 tests pass.

**7f64aa5** - Add 17-task character quality improvement implementation plan covering scale bug fix, Neil costume diagnosis, drawing code upgrades (catchlight, line weights, gorge line, hair crescent), and per-character tuning loop for all 9 characters.

**a2e492b** - Add character quality improvement design spec covering two-stream architecture (bug-fix + drawing upgrades) converging on per-character MCP visual tuning loop.

## 2026-09-12 (character fill pipeline quality)

**aff2d73** - docs: update all markdown files to reflect DDD registry structure — README, architecture.md, CLAUDE.md, workflow doc, artist/developer docs, and .claude/skills all updated to use registry/characters/<name>.json paths, Blender 5.1, and 638-test count.

**c5b8b70** - refactor: inline all blueprint data (hair_styles, pose_library, base_anatomy, fx_types, accessory_types) into per-character JSON files; each character is now the single self-contained DDD source of truth; 5 blueprint files deleted; 638 tests passing.

**14587e7** - refactor: organise registry into DDD domain folders — scenes/ (shots, layouts, animations) and render/ (render_profiles); update all pipeline callers.

**71aea77** - feat: registry loader supports per-character directory; split monolith characters.json into 9 individual files under registry/characters/; delete monolith.

**1e4d83a** - fix: apply_signature_fx now accepts lm parameter and skips FX entries with an attach field when lm=None, preventing the lapel_glow rect from rendering at world origin (teal floor artifact); call site moved to after compute_landmarks so lm is available.

**fddbcc7** - fix: remove az+0.06 offset from _fill_arm control points so arm fill starts flush at the armpit z-coordinate, eliminating shoulder wing artifacts on both sides.

**0cb8884** - fix: _add_sprite_cameras now measures actual GP bounding box Z-extent and calls compute_ortho_scale(gp_height) = gp_height / 0.85 instead of hardcoded head_count * 1.2; reproduces Sasha's existing correct ortho_scale of ~5.99.

**258b52c** - fix: remove apply_fill_ids from gen_humanoid_template.py — stroke.fill_color is a no-op in GP v3; replace with minimal inline loop that only sets fill_id=1 where show_fill is true.

## 2026-09-11 (pipeline build fixes + quality rebuild)

**20153ca** - fix: add sys.path to all four CLI wrappers so Blender can actually import the pipeline package; remove spurious "6.8" arg from build_all template step (must stay at 5.0 to match camera setup); trim build_all to the three implemented steps.

## 2026-09-11 (test debt cleanup)

**9bcc348** - fix: resolve 8 pre-existing test failures (emotion openness values, shirt lapel width, outline test patches, materials count, blazer two-panel split); suite now 644 passed / 0 failed.

## 2026-09-11 (DDD pipeline migration — shim removal)

**b2b57b5** - refactor: remove 47 backward-compat shims, update all imports to canonical DDD paths across 61 pipeline and test files, fix root __init__.py and CLI wrappers.

## 2026-09-11 (DDD pipeline migration — final review fixes)

**db6e16e** - fix: move bpy-importing files (gen_humanoid_template, gen_bot_template, gen_heavy_mech_template, assemble_characters, stroke_variants, gen_costume_library) from application/ to infrastructure/ and remove private symbol leakage from flat shims.

## 2026-09-11 (DDD pipeline migration — thin __init__ / migration complete)

**e5e2aaa** - refactor: replace pipeline/__init__.py with thin DDD shell — each bounded context infrastructure operators module now exposes _classes; __init__.py imports one module per context, completing the 8-task domain-driven design migration.

## 2026-09-11 (DDD pipeline migration — asset context)

**32d4fed** - refactor: migrate asset context to DDD layers — AssetSpec dataclass extracted into pipeline/asset/domain/types.py; validate_colors (pure Python) moves to asset/application/; gen_library, gen_hair_library, gen_props_library, asset_library, asset_operators, shading, validate_blend_colors move to asset/infrastructure/; flat files become re-export shims and patch targets updated to canonical paths.

## 2026-09-11 (DDD pipeline migration — animation context)

**9ca1d70** - refactor: migrate animation context to DDD layers — AnimationClip dataclass extracted into pipeline/animation/domain/types.py; gen_animation_clips and validate_animation move to animation/infrastructure/ (both import bpy); fcurves, rigging, rigging_operators, drivers, camera_rig, animation_operators move to infrastructure/; flat files become re-export shims and patch targets updated to canonical paths.

## 2026-09-11 (DDD pipeline migration — render context)

**7c7bb0c** - refactor: migrate render context to DDD layers — RenderProfile/RenderJob dataclasses extracted into pipeline/render/domain/types.py; render_utils moves to pipeline/render/application/; render_batch, render_scenes, render_operators move to pipeline/render/infrastructure/; flat files become re-export shims and all patch targets updated to canonical paths.

## 2026-09-11 (DDD pipeline migration — scene context)

**0b2863a** - refactor: migrate scene context to DDD layers — Shot/Layout/Scene dataclasses extracted into pipeline/scene/domain/types.py; shot_expander and shot_utils move to pipeline/scene/application/; scene_builder, shot_builder, inspect_scenes, kitsu, shot_operators move to pipeline/scene/infrastructure/; flat files become re-export shims and all patch targets updated to canonical paths.

## 2026-09-11 (DDD pipeline migration — costume context)

**62ac52f** - refactor: migrate costume context to DDD layers — CostumePiece ABC moves to pipeline/costume/domain/base.py; costume_pieces and bot_pieces move to pipeline/costume/infrastructure/; gen_costume_library moves to pipeline/costume/application/; flat files become re-export shims and domain test added.

## 2026-09-11 (DDD pipeline migration — character context)

**8cfbe49** - refactor: migrate character context to DDD layers — body/geometry, anatomy_profiles, character_schema, gen_params move into pipeline/character/domain/; gen_humanoid_template, gen_bot_template, gen_heavy_mech_template, assemble_characters move into pipeline/character/application/; character_library, registry_loader, character_operators move into pipeline/character/infrastructure/; flat files become re-export shims and all unittest.mock.patch targets updated to canonical paths.

## 2026-09-11 (DDD pipeline migration — gp/ and shared/ contexts)

**058bc76** - refactor: migrate gp and shared contexts to DDD layers — stroke_spec, gp_utils, stroke_variants, draw_registry move into pipeline/gp/domain+application+infrastructure; context, handlers, depsgraph move into pipeline/shared/infrastructure; flat files become re-export shims so existing imports keep working.

## 2026-07-03 (9 invocable Claude Code skills for the GP pipeline)

**b746ede** - feat: add character-registry, pipeline-testing, and gp-character-build (orchestrator) skills — completes the 9-skill system covering registry schema, venv/bpy test boundary, and the end-to-end build + score + iterate loop.

**21ba55d** - feat: add 6 GP skills to project repo + install script — gp-visual-score, gp-character-design, gp-line-quality, gp-material-setup, gp-stroke-geometry, blender-mcp-iteration, each with embedded production-exact values (taper formula, material table, FX thresholds, frame numbering).

**33e2105** - docs: add 9-task implementation plan for skills system with full SKILL.md content (no placeholders) for every task.

**d1e6283** - docs: update skills design spec with production-exact values — 15-row material table, 6 face presets, taper formula, FX shader values (glow.threshold=0.34), frame offsets, and body shadow regions.

**ffb10f6** - docs: add initial DevSecOps GP pipeline skills system design spec.

## 2026-06-28 (Sasha face and line quality — 5 root-cause fixes)

**cbfbdec** - fix: five root-cause bugs in Sasha's render — add GP.Eye.White (warm off-white) and GP.Eye.Pupil materials so eyes show sclera/iris/pupil instead of a dark blue slit; raise GP.Hair.Hi to #8C6640 so the crown highlight is visible; move collar points from x=±0.36 (shoulder-wing artifact) to x=±0.13 (correct lapel-notch position); shrink iris to 72% of sclera so whites show; switch outline strokes in _outline_front to add_curve_stroke with taper 0.4–0.7 for organic line weight variation.

## 2026-06-20 (Sasha render quality fixes — crown, taper, suit shadow)

**919993d** - fix: sasha quarter-view crown coverage, waist taper, and suit shadow continuity — hair far-side column now clears the head oval left edge at every height, two filled quads in the line layer cover the bald upper-left skull zone the hair layer can't reach, blazer waist_suppression=0.88 gives visible shoulder-to-waist taper, and suit shadow polygon runs continuously from shoulder to ankle; all turnaround/silhouette/emotion scores ≥7.0, technical ≥8.5, 616 tests pass.

**a9a1027** - fix: sasha render quality — halve side-view body depth to fix blobby silhouette, widen front bob to clear face oval (fixes pre-existing test failure), rework quarter-view hair with Y-depth offsets so it's visible from 45° camera instead of being occluded by the head layer; all 616 tests pass.

## 2026-06-14 (Sasha quality pass)

**e9c51d6** - feat: Sasha quality pass — restore body-fill rendering via apply_fill_ids() (GP v3 needs stroke.fill_id≠0 to triangulate fills; the earlier CDT-machinery removal had silently disabled all body fills), drop the redundant build-sheared template torso fill that double-printed under the costume blazer, tighten the bob/quarter hair to hug the head, de-mask the face by shrinking skin/hair shadows, enlarge the iris so eyes stop glowing, and switch build to lean + smaller eye_rx; front and quarter now read as a navy-suited professional with correct palette; 616 tests pass.

## 2026-06-14 (GpAdapter layer routing fix)

**7d4bb62** - fix: add "color" alias to layers_dict in assemble_characters.py pointing to the "torso" frame — all costume_pieces.py StrokeSpecs use layer="color" (the default) which silently dropped after the per-body-part layer refactor removed the "color" layer.

## 2026-06-14 (GP fill color investigation — CDT + material node fix)

**d095fe5** - refactor: split the single `color` layer into 12 per-body-part layers (head, hair, neck, torso, arm_l/r, hand_l/r, leg_l/r, shoe_l/r) in gen_humanoid_template.py — mirrors Pepe cutout rig architecture for clean fills and future armature animation; 616 tests pass.

**e190ece** - fix: remove use_nodes=False, CDT workaround machinery (refresh_strokes_for_cdt, propagate_fill_colors), and GREASE_PENCIL_TINT modifier — Tint modifier at factor=0.05 was crushing all GP fill colors to near-black in Blender 5.1; 616 tests pass, fills now render with correct colors.

**aaa018e** - fix: add refresh_strokes_for_cdt() to render pipeline and mat.use_nodes=False to make_gp_material — CDT only fires for strokes created in the current session; Principled BSDF node tree was overriding GP fill_color; full fix pending fresh rebuild to confirm colors render correctly.

## 2026-06-14 (GP quality overhaul — Task 7 continued: FX + color management fixes)

**b2269a9** - fix: remove RimWarm/RimCool shader FX — dominated flat GP fills and made skin appear gray-blue; replaced with single subtle Glow at threshold=0.9.

**112b731** - fix: Standard view transform instead of AgX in assemble_characters.py — AgX crushes flat GP fills.

## 2026-06-14 (GP quality overhaul — Task 7: fill rendering fix + integration test)

**112b731** - fix: restore propagate_fill_colors with show_fill guard — GP v3 requires stroke.fill_id=1 for CDT fill triangulation; guard on show_fill prevents GP.Outline strokes from getting black fills that darkened the entire figure; 619 tests pass, Sasha renders now show colored fills.

## 2026-06-14 (GP quality overhaul — Tasks 5+6: draw_registry + assemble_characters)

**f5f33cd** - test: strengthen 3 test assertions — exact approx checks for color overrides; count("FX_RIM")==2 for dual rim effect; previously passed vacuously on MagicMock.

**f8c1dfd** - Tasks 5+6: draw_look now takes layers dict; costume loop routes to canonical REGULAR layers; add _add_gp_effects/_add_modifiers helpers; 616 tests pass.

## 2026-06-14 (GP quality overhaul — Task 4: costume_pieces & bot_pieces)

**38b7cd6** - feat: remove fill_color from StrokeSpec calls; add layer=color to all costume and bot pieces (59 + 14 specs); add layer field test coverage; all 612 tests pass.

## 2026-06-14 (GP quality overhaul — Task 3: gen_humanoid_template)

**6953188** - feat: replace 16-string LAYERS with 5 canonical tuples (color/shadow/line/face/fx); pass show_fill to make_gp_material; upgrade body helpers (_fill_head/neck/hand/torso/arm/leg) to bezier_oval+catmull_rom; replace all _oval/_oval_side calls with bezier_oval/bezier_oval_side (200pt); update _draw_front/side/quarter to route strokes to canonical layer names; 50/50 tests pass.

## 2026-06-14 (GP quality overhaul — Task 2: stroke_spec)

**b1aafbd** - fix: use explicit dict membership check for layer fallback; add skip test when both spec.layer and "color" are absent.

**daf7799** - feat: add layer + taper to StrokeSpec; remove fill_color; GpAdapter routes to canonical layers; all 8 new tests pass.

## 2026-06-14 (GP quality overhaul — Task 1: gp_utils)

**a85f693** - fix: catmull_rom off-by-one — change range(n) to range(n-1) so open curves with n control points produce n-1 segments, not n; update test assertion from 40 to 30 points; 600/600 tests pass.

**e7e64e5** - feat: fix make_gp_material to set show_stroke/show_fill flags; add bezier_oval, catmull_rom, add_curve_stroke with taper, darken/lighten helpers; remove propagate_fill_colors entirely; 600/600 tests passing.

## 2026-06-14 (GP quality overhaul — research + plan)

**0bb1d1f** - docs: complete MCP reverse-engineering of all 8 example .blend files (hero-p13, walter, brain-graft, pineapple ×4, pepe, tutorial); write full 7-task implementation plan covering make_gp_material fix, bezier_oval/catmull_rom, canonical 5-layer architecture, costume routing, FX_RIM+FX_GLOW; update design spec with revised material findings from Hero/Walter.

## 2026-06-14 (repo cleanup — production-ready housekeeping)

**ea5955a** - docs: delete 47 completed plans/specs; rewrite architecture.md to cover all 3 pipeline phases; update testing.md with all 55 test files; fix Blender 5.0→5.1 and registry path in workflow doc and CLAUDE.md.

## 2026-06-14 (cleanup — diagnostic artifacts removed; render_batch looks fix)

**edef78d** - chore: delete 18 diagnostic pipeline scripts and 55 diagnostic render PNGs accumulated during Task 10 MCP fill investigation; prune 11 stale agent worktrees; fix render_batch.py to read `looks` key instead of dead `costumes` key so costume-variant renders (office/field) are produced correctly.

## 2026-06-13 (registry refactor — anatomy constants migrated to JSON)

**7788850** - fix: close unclosed file handles in `_load_hair_styles` and `apply_signature_fx` using `with open(..., encoding="utf-8")`; move `json`, `make_gp_material`, `add_rect_stroke` imports to module level in assemble_characters.py; replace JSON-structure-only tests with integration tests that patch registry data and assert values flow through to `add_polyline_stroke` and `add_rect_stroke`; 587/587 tests pass.

**6a0d7a8** - feat: hair bob geometry (cap_top_z, cap_bottom_z, cap_half_w, inward_curve, strand_width, highlight_pts, highlight_width) and FX types (default_size, show_fill, show_stroke) now loaded from registry/hair_styles.json and registry/fx_types.json; all hardcoded coordinates removed; 587/587 tests pass.

**bfd03b7** - feat: add Registry integration to assemble_character(); when `anatomy` key present in cfg, resolve anatomy via Registry and build synthetic gen dict for downstream code; add `bodysuit` and `scan_line` to HUMANOID_SLOT_MAP; 585/585 tests pass.

**8d143b3** - fix: add arm_w field to HoodieParams and BodysuitParams (was hard-coded 0.22); add torso_hw_s/arm_w/hip_hw to DressShirtParams and replace magic numbers in draw_dress_shirt; 582/582 tests pass.

**41bd8f1** - feat: remove 4 module-level constants from costume_pieces.py; _draw_jacket_body now takes anatomy values as parameters; BlazerParams/ShirtVParams/TrousersSlimParams/ShoesHeeledParams extended with anatomy fields and safe-override resolve() classmethods; 582/582 tests pass.

**b6c7692** - fix: fix --registry-dir arg parsing in assemble_characters.py so the directory value is excluded from positional args; update default registry paths in render_batch.py, scene_builder.py, and build_all.py to use registry/ subdirectory; 572/572 tests pass.

**0893032** - feat: copy shots/layouts/render_profiles/animations JSON into registry/; update assemble_characters.py __main__ to default to registry/characters.json and support --registry-dir flag; 24/24 registry loader tests pass, 572/572 full suite passes.


**a77e5b1** - feat: anatomy_profiles.py rewrites to load BASE_HUMANOID/GENDER_PRESETS/BUILD_PRESETS/FACE_PRESETS from registry/base_anatomy.json; gen_humanoid_template._load_materials() now reads from registry/materials.json instead of pipeline/humanoid_materials.json; test count updated to 14 entries; 567/567 tests pass.

**339d110** - fix: tighten new schema validation — anatomy.build is now required (not silently defaulted), skin.tone is required in humanoid_new path, looks block is required in bot path; test fixture updated to match; 567/567 tests pass.

**5a45c4d** - feat: add registry/characters.json (all 9 characters in new anatomy-based schema) and refactor character_schema.py to support both legacy gen-block and new anatomy-block schemas via dual validator path; 567/567 tests pass.

**3a8b9e1** - feat: add Registry class (pipeline/registry_loader.py) with resolve_anatomy() and resolve_pose(); removes torso_hw_s from male gender preset so build presets govern torso width; 19/19 tests pass.

**df3e486** - fix: add GP.Chassis, GP.Screen, GP.Cage to materials.json (bot slot map completeness); add accessory_types test; 9/9 registry loader tests pass.

**174d029** - feat: add remaining 5 registry JSON files (materials, hair_styles, pose_library, accessory_types, fx_types) and 4 new tests; all 8 registry loader tests pass.

**4c9d352** - feat: create registry/base_anatomy.json with base proportions, gender/build/face presets, and 4 passing tests; establishes registry/ as single source of truth for visual parameters.

## 2026-06-06 (MCP-first workflow — live diagnosis and layer ordering fixes)

**b5ecd7e** - fix: costume layer reorder condition was inverted (< instead of >), so costume never moved below face; also adds hair-above-costume pass so fill.hair layers render on top of costume collar geometry; face and distinct emotions now visible in all Sasha renders.

## 2026-05-24 (character-build refactor — face anatomy + corp/field/bot pieces)

**ed1d923** - fix: Task 8 complete — full Sasha rebuild + render; material colors render from registry (Fix 1 ✓), shadow strokes suppressed (Fix 3 ✓), face layers above costume in draw order (Fix 4 ✓), flat unlit fills (Fix 2 ✓); front-view face occlusion by collar geometry is a follow-up geometry item.

**963d3d1** - fix: Task 7 complete — raise hair overlay strand/highlight stroke widths from 8/10 to 15 in attach_hair(); near-invisible at 512px render resolution; 1 new test; 545 tests pass.

**31d1c53** - fix: Task 6 complete — extend HUMANOID_SLOT_MAP with shoes/vest/tie, call apply_color_overrides per look in the looks loop, set gp_obj.use_lights=False unconditionally, and reorder costume layers below face.base via DOWN moves; 544 tests pass.

**eec0a9d** - fix: Task 4 complete — `setup_render()` replaces node-based world (use_nodes=True + Background node) with flat world.color=(0.2,0.2,0.2); eliminates ambient emission affecting GP fills; 540 tests pass.

**6704570** - feat: Task 3 complete — `_load_materials()` reads pipeline/humanoid_materials.json; removed 13-line hardcoded MATERIALS tuple; material loop now respects show_stroke flag and hex colors; 45 unit tests pass (3 new).

**6a00c54** - feat: Task 2 complete — `make_gp_material` adds `show_stroke: bool = True` param; callers opt into stroke suppression for shadow materials; all existing callers unaffected.

**019bd86** - feat: Task 1 complete — create pipeline/humanoid_materials.json with 11 material definitions in sRGB hex; shadow slots suppress strokes (show_stroke=false); accurate linear-to-sRGB conversion verified.

**4535b69** - fix: Task 12 complete — template rebuilt at head_count=6.8 to match stroke_variants scaling; all 9 characters assembled and rendered; Sasha/Auditor/Syndicate/Steve meet ≥7.0 quality threshold; 533 tests pass.

**519bbcb** - feat: Task 11 complete — `_brows` takes `line_width`, `_eyes` takes `rx_sclera`/`rz_sclera`, `_draw_front`/`_draw_quarter`/`build_humanoid_template` thread anatomy dict to face helpers; `face_width` from face presets now drives `head_rx`; 533 tests pass.

**1abb2b5** - feat: Task 10 complete — corp pieces (bodysuit_seamless, visor_head, field_vest, shirt_collar, belt_glow), bot pieces (crt_head, box_torso, claw_arms, wheel_base, antenna, chest_display, stickers) implemented in bot_pieces.py and registered in DRAW_REGISTRY; Enforcer + Steve smoke renders clean; 531 tests pass.

## 2026-05-23 (character-build refactor — look dispatch + anatomy cascade)

**a45dc2b** - feat: office costume pieces refactored to StrokeSpec pattern (draw_blazer, draw_shirt_v, draw_lapels, draw_collar_points, draw_trousers_slim, draw_shoes_heeled, draw_cuffs, draw_shirt_buttons×4, draw_lapel_pin); all registered in DRAW_REGISTRY; 511 tests pass.

**68cab30** - refactor: `assemble_characters` now dispatches looks via `draw_registry.draw_look`; `character_schema` and tests accept `look`/`looks`/`costumes` equally; eliminates `build_costume_variants`.

## 2026-05-17 (Sasha visual quality round 3 — bob + emotions + side detail)

**e893605** - feat: face-framing bob (straight curtain sides ±0.72), 70% skin oval reveals hair, taller eye rz compensates face_scale X-stretch, side view shirt collar + suit shadow + hair hang outline, quarter bob polygon, more expressive emotion brow deltas; all quality thresholds met (≥7.0).

## 2026-05-17 (Sasha visual quality round 2)

**32f6bb7** - fix: sRGB-to-linear gamma correction in `hex_to_rgba` — suit now renders dark navy (#2A3447) instead of medium steel-blue; all 9 characters benefit; 485 tests pass.
**baf6cee** - fix: jacket waist nip — 6-point torso polygon (shoulder 0.55 → waist 0.42 → hip 0.45) replaces 4-point trapezoid; 1 new test.
**f289886** - feat: jacket lapels — rename `_fill_shirt_strip` → `_fill_shirt_front` with V-shape (±0.26 at waist); diagonal fold lines in `_outline_front`; 2 new tests.

## 2026-05-16 (Sasha visual geometry)

**8e052a1** - build: geometry fixes verified — hair now frames face (narrow head fill + wide bob ±0.60); arms extend to wrist; smoother head oval (n=24) with bob silhouette outline; 481 tests pass.

## 2026-05-16 (Sasha visual quality)

**e0b3dbf** - fix: increase head outline oval from n=16 to n=24 for smoother silhouette, and add `_outline_hair_bob_front` helper that draws a matching outline stroke over the bob hair fill; 1 new test (38 total in test_gen_humanoid_template.py), 480 tests pass.
**0a62dfc** - fix: extend `_fill_arm` and `_outline_front` arm loop to use the wrist landmark instead of `torso_bot + 0.3` so arms reach wrists (z ≈ 3.40) instead of stopping at waist height (z ≈ 3.85); 2 new tests (37 total in test_gen_humanoid_template.py).
**ca7f5b2** - fix: narrow `_fill_head` to face-only oval (chin→hairline) and widen `_fill_hair_bob` to ±0.60 so the bob hair visibly frames the face instead of being buried under the skin fill; 2 new tests (35 total in test_gen_humanoid_template.py).
**60cf1c8** - refactor: remove dead strand/highlight strokes from `_draw_bob` (bypassed at assembly), fix `strand_count` default from 2→0, drop unused `suit_mat_idx` param from `draw_office_hip_pockets`; 475 tests pass.
**ec054d2** - build: fast rebuild of Sasha template + assemble + render completes cleanly; cuff bands, hand ovals, shirt buttons, and wider shirt panel are all visible in turnaround; 476 tests pass.
**7e8f4d2** - fix: patch `pipeline.stroke_variants.make_gp_material` in test to prevent `gp_utils.bpy` pollution when full suite runs; restores 476 passing, 0 failures.
**cac9e81** - feat: add `_fill_hand` to `gen_humanoid_template.py` drawing 10-point cyclic oval at each wrist; called from `_draw_front` for both sides so skin-tone hand shapes appear below sleeve cuffs; 2 new tests (33 total in test_gen_humanoid_template.py).
**365db50** - feat: extend `attach_hair` bob branch to draw per-strand volume lines and a highlight stroke into a new `detail.hair` layer; 2 new tests (6 total in test_stroke_variants.py).
**fab3cac** - feat: replace oval bob hair fill with 8-point asymmetric curved polyline in `_fill_hair_bob`; eliminates `_oval` call so the bob silhouette better matches the reference illustration.
**f89b2dc** - feat: replace single cuff lines with filled rectangle cuff bands in `draw_office_shirt_detail`; cyclic 4-point rectangles with fill color instead of 2-point strokes.
**49308e1** - feat: allow optional `highlight_color` (hex string) and `strand_count` (positive int) in hair schema; 3 new tests validate optional fields and reject invalid strand_count.

## 2026-05-16 (Phase 3: Solidify)

**e393599** - fix: add `rotation_euler` to `validate_animation.py` sample/diff logic so rotation-only animation clips are detected correctly; strengthen `inspect_scenes` test with `[no animated objects]` assertion; update test count in `vision.md` to 461.
**d32b0ab** - Phase 3 complete: inspect_scenes and validate_animation Blender gates confirm idle animation plays end-to-end; channelbag mock test and slot-assignment warning harden the pipeline.

## 2026-05-16 (Phase 3: Animation validation tooling)

**eaf6223** - feat: add `pipeline/validate_animation.py` — frame-diff animation checker that samples object positions at frames 0 and 24 and exits non-zero if all objects are static; 7 new tests (459 total passing).
**c7397bc** - feat: add `pipeline/inspect_scenes.py` — Blender NLA data reporter that walks .blend files and reports NLA tracks, strips, and fcurve counts per object; 7 new tests (452 total passing).

## 2026-05-16 (Phase 3: Config-driven scenes)

**0ffde00** - docs: updated CHANGELOG, CLAUDE.md, README.md, ISSUES.md for Phase 3 completion; plan checkboxes marked done.
**fe44e51** - fix: `scene.view_settings` is on scene not `scene.render` in Blender 5.0; fix `sys.path.insert` placement in scene_builder so `pipeline.shot_expander` imports correctly in Blender headless execution.
**4b7a5c7** - feat: bake render engine (EEVEE), view transform (Standard), file format (PNG), and fps into scene .blend via scene_builder — restores settings removed from render_scenes.
**79931e6** - feat: pass `layouts_registry.json` and `render_profiles.json` to scene_builder in build_all.py pipeline step.
**57001d0** - feat: simplify render_scenes — all render settings now baked into scene .blend by scene_builder; render_scenes only opens and renders.
**6228ea0** - feat: refactor scene_builder to consume concrete shot dicts with inlined render profiles; camera/resolution/world baked into .blend at assembly time.
**dee7d40** - feat: add `pipeline/shot_expander.py` — pure Python cartesian-product vary expansion; 9 tests.
**bcc18c7** - feat: add `layouts_registry.json`, `render_profiles.json`; migrate `shots_registry.json` to slot-based cast format with crew_solo vary template.

## 2026-05-16 (Phase 3: Scene renderer)

**56bc033** - Phase 3 scene renderer complete: new `pipeline/render_scenes.py` opens assembled scene .blend files and renders their full frame range as PNG sequences to `output/<shot_name>/`, wired into `build_all.py` as final render step, 5 new tests (439 total passing).

## 2026-05-15 (Phase 2 close)

**d061ef9** - Phase 2 close complete: 20 diag scripts removed, emotion_frames.py deleted (dead code), hair library improved.  
**b4089dc** - Emotion expression redesign: per-region face layers (face.base/brows/eyes/mouth), _EMOTION_SPECS data dict, rewritten _brows/_eyes/_mouth with dramatic offsets and distinct mouth shapes — all 6 emotions now clearly distinct at 512px.  
**8b40a77** - docs: design spec for Phase 2 close — emotion reimagination, hair verification, diagnostic cleanup.

## 2026-05-11 (character registry & pipeline overhaul)

**91bfbac** - Correct all 9 character registry entries to new rich-object schema: hair dicts, accessories as dicts with attach points, signature_fx, costume colors moved into costume blocks, fixed head counts, bot locomotion field replacing wheel_base.  
**85033b8** - Update assembler to consume new schema: validate on entry, read hair/accessories as dicts, apply costume colors from costume block, add apply_signature_fx, bot dispatch on bot_class.  
**785580a** - Add gen_heavy_mech_template.py: safe-chassis body, industrial-lock head, tank treads — Cryptolocker bot template.  
**1395541** - Update attach_hair and attach_accessory to accept rich config dicts ({style,color} and {type,color,attach}).  
**c5a0402** - Add 13 new prop drawers to gen_props_library (hip_pouch, laptop_bag, lanyard, wallet_chain, lapel_pin, glasses, clipboard, compliance_shield, tablet, armor_plating, pitch_device, id_badge, coiled_cable).  
**c5e49f6** - Add tousled, undercut, styled, bob hair drawers to gen_hair_library; rename power_bob→bob.  
**4da24e0** - Extend gen_params: broad_athletic/average build variants, attach→bone map replacing old accessory bones, new hair styles, locomotion replacing wheel_base.  
**b4f3ce4** - Add character schema validation module with VALID_* constants and validate_character() for humanoid and bot archetypes.  

## 2026-05-11

**045df70** - Proportional template segments, retire gen_sasha_body, add skin_tone + face_scale params (Sasha pilot); fix layer.name in apply_face_scale.  
**0be09e6** - Fix costume layer empty frames at side/quarter angles and re-centre cameras at Z=2.5 so the character fills the frame correctly.  
**4064c5e** - Fix silhouette override to material level (was zeroing stroke fill_opacity, killing emotions and field fills); add fill frames at field costume positions 31/40/50.  
**cbe9151** - Fix layer order (hair behind skin), costume landmarks at 5.0 heads, ortho_scale 7.0.  
**0a441b3** - Fix assembler slot map, template routing, emotion guard; registry Sasha to humanoid_template.  
**7e1b610** - render_batch: per-angle frame scrubbing (front=base, side=base+9, quarter=base+19).  
**b748b4f** - Rewrite gen_humanoid_template with 8-layer GP, per-angle frames, face expressions.

## 2026-05-03

**f52bf20** - Merge Sasha V2: landmark-driven body, office/field costume variants with layer-based switching, per-emotion face drawings, fixed render pipeline (EEVEE world background, orthographic cameras, duplicate GP object cleanup).

## 2026-04-29

**c4819fc** - Add `build_costume_variants()` to assembler, costumes block to Sasha registry, and costume_library build step.

## 2026-04-28

**cf04e0e** - Add costume variant system and clean reference images for Sasha

## 2026-04-27

**54f5c41** - Update CHANGELOG with recent commits  
**2b31a3e** - Add CHANGELOG workflow to CLAUDE.md  
**551d0ef** - Add self to CHANGELOG  
**b3b39bb** - Update CHANGELOG with all recent commits  
**7d7355a** - Reorganize world references into environments/ and add CHANGELOG  
**5352ce3** - Add comprehensive environment and character profiles for DEVSECOPS  
**9ba8a12** - Add visual quality feedback system and character references

**b640b4a** - Add Sasha visual quality implementation plan — 9-task plan covering organic body geometry, jacket lapel architecture, cel shadows, hair volume, face features, and hard quality-gate iteration loop
**84b7aaa** - Fix GP v3 fill rendering: propagate_fill_colors() pushes mat fill colors into stroke.fill_id and stroke.fill_color; removes deprecated show_fill/show_stroke no-ops; all character renders now show skin/hair/costume color fills


**f60f0cd** - Added the M12 core (stage headers and cached results keyed on the registry hash, metric and aid plugin loading, registry key access) plus a ratchet test banning character names, reference file names, view lists and image sizes in measurement code.

**29a0261** - Added the M2 annotation format (schema, `load_annotation` that raises `StaleAnnotation` on any image hash change and migrates points to the current vocabulary, checked-point and missing-landmark queries, region label images, and the `measure_overlay` check over the image's own size and mode).

**ca8423a** - Fixed the M2 annotation review findings: head-aligned units need only face and head landmarks, region label values are capped at 255, a landmark in both points and not_visible is rejected, and the greyscale overlay conversion is pinned by a test.
