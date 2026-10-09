# Trevor — Phase 5 Migration Log

**Reference art:** `front.jpeg`, `side.jpeg`, `back.jpeg`, `character_spec.md`. No silhouette, no expressions, no MP4.
**Emotions judged against:** `character_spec.md` plus the structural tests (six distinct emotions, face-only frames,
not a copy of sasha's block). Trevor has no `expressions.jpeg`.
**Side view judged against:** `side.jpeg`, mirrored. Trevor's side reference faces right and the engine draws every
profile facing left, as sasha's does; `SIDE_FACES_RIGHT` (commit `3ef6155`) mirrors it before the IoU.

**Target, written before rendering:** broad-shouldered, athletic, 7 heads; hands on hips with elbows out (front only:
side and back hang the arms), wide stance with feet turned out. Open near-black biker jacket over a grey-sage tee,
slate jeans ripped at both knees, belt, olive pouch on his right hip (image left), heavy brown boots. Half-smirk under
one raised brow; narrow eyes; stubble; tousled dark hair swept back.

## Measured

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | 6.97 to the neck row; 7.40 registry units (×6.0/5.65) | 7.0 | 7.40 (the reference wins) |
| build | — | broad, athletic | `broad_athletic` |
| shoulder half-width | 1.024 (`measure_character`, includes the raised upper arms); row profile: jacket ±0.93 at z 5.9 | — | shoulder girth w 0.92, `torso_hw_s` 0.84 |
| waist half-width | 1.129 (includes the elbows); row profile: torso ±0.73 at z 4.3 | — | waist girth w 0.70 |
| hip half-width | 0.99; row profile ±0.80–0.84 at z 3.1–3.4 | — | hip girth w 0.40 (leg tubes) + jeans seat blob ±0.84 |
| depth girths | `measure_depth.py` side half-widths × 7.4/6 (the script divides by six heads): shoulder 0.567, armpit 0.631, chest 0.642, waist 0.604, hip 0.632 (outline), knee 0.386, ankle 0.323 (single limb) | — | shoulder 0.55, armpit 0.60, chest 0.60, waist 0.55, hip 0.35, knee 0.16, ankle 0.13 (jeans tube `taper` 2.0 doubles it), crown 0.50, head 0.53; tuned against side IoU |

Other measured values (head units, figure height / 7.4 = 134.6 px):
- Legs splay: leg centre 0.48 at the crotch, 0.67 at the knee, 0.85 at the ankle → `crotch_x` 0.45, `knee_x` 0.66,
  `ankle_x` 0.85. Jeans half-width 0.42 at the top, 0.21 at the ankle.
- Belt and jeans waistband at z 3.85, crotch at z 3.0 → `segments.torso_to_waist_frac` 0.33,
  `waist_to_hip_frac` 0.10 (trevor's waist joint sits at his belt). Collar at z ~6.1 → `neck_frac` 0.05.
- Hands-on-hips, from the front reference: elbow outer edge ±1.42 at z 4.72, hands at x 0.5–0.95, z 3.95–4.35.
- Profile posture from `side.jpeg`: shoulders and armpits sit behind the head line, the calves behind the thighs →
  `offsets` neck/shoulder +0.08, armpit +0.04, waist −0.04, ankle +0.12 (toe +0.258 keeps the shared foot tube inside
  the boot).
- Reference colours (median of a patch): jacket #262826, tee #6B6C66, jeans #36414A, face #A7856F–#B58A72, hair
  #342C24, boots #342F27, pouch #3B372F.

## Pose targets (`pose.targets`, all anchored at `waist`, L mirrors R)

| Joint | du | dv | dy |
|---|---|---|---|
| elbow | ±1.18 | 0.88 | +0.10 (behind) |
| wrist | ±0.84 | 0.30 | −0.35 (in front, so the hand draws over the jacket) |
| hand | ±0.80 | 0.10 | −0.40 |

The hand blob anchors at the wrist, so `hand.*` is targeted only to keep the joint with its wrist.

## Palette

| Role | Used | Reference | Spec |
|---|---|---|---|
| suit (jacket, boots, belt, pouch) | #24261F | #262826 | #181C14 |
| shirt (tee) | #6B6C66 | #6B6C66 | #747A6A |
| trousers (jeans) | #3A4550 | #36414A | #4A5575 |
| skin | #B08A70 | #A7856F–#B58A72 | #B8926A |
| hair | #342A20 | #342C24 | #2A1A0A |

The tee was darkened to #5C6254 while the render background (#7C7C7C) sat inside `load_mask`'s key band. Task P2 keys flat renders at
tolerance 1, so it is back at the reference colour #6B6C66 (role distance to the reference tee 44.5, gate 96.8).

**New role:** `trousers` (commit `6ebd24a`). Sasha's trousers take `suit` because her suit is one colour; trevor's
jeans under a near-black jacket would put the jeans ~100 from their reference colour. The role is optional and falls
back to `suit`, so sasha and every scaffold are unchanged.

## Wardrobe pieces created by this task

- `registry/wardrobe/leather_jacket.json` — open shoulder-to-hip panel (`open_front` 0.36, `collar_rise` 0.15), sleeves
  with `head_cap: round`, lapels as notches hugging the opening, chest zip pocket, two hem strap flaps, side shade band.
- `registry/wardrobe/tshirt.json` — tucked shoulder-to-waist panel, crew-neck band, a dashed centre seam.
- `registry/wardrobe/jeans_ripped.json` — per-view seat blob, splayed leg tubes (`extend_a` 0.37 so the leg top sits
  under the jacket), waistband, thigh cargo pockets, skin-coloured knee rips, leg seams; all on `trousers`.
- `registry/wardrobe/boots_combat.json` — one blob per side with per-view outlines generated as the convex hull of a
  3D boot (shaft ring plus a toe-out footprint), L and R both clockwise; boot-top band; outline seams.
- `registry/wardrobe/belt_holster.json` — belt band and buckle at the waist, pouch flap on `hip.L` (image left).

## New primitives needed

None. Two engine-side changes, both small and TDD'd, landed as their own commits: the optional `trousers` role
(`6ebd24a`) and the side-reference mirror (`3ef6155`).

## Iterations

Iteration 0 cannot be rendered: the scaffold names five wardrobe pieces that did not exist. With first-draft pieces
and the scaffold's own widths, the pure-Python preview gave front 0.729, side 0.761 (mirrored).

| # | Change | front IoU | side IoU | Silhouette | Turnaround | Emotions | Technical |
|---|---|---|---|---|---|---|---|
| 1 | own face/palette/girths, five pieces, hands-on-hips targets, seat blob, hull boots | 0.8793 | 0.8769 | — | — | — | — |
| 2 | waist resegmented to the belt, belt and pouch moved, ankle/toe posture | 0.8786 | 0.8780 | — | — | — | — |
| 3 | toe offset hides the foot tube, fringe 0.36, mass 1.08, round sleeve heads | 0.8896 | 0.8836 | — | — | — | — |
| 4 | brow length 1.0 (brow ≤ eye test) | 0.8896 | 0.8836 | — | — | — | — |
| 5 | narrower armpit/waist girths, neck column, crew-neck band, sleeve 0.20 — Tier C baseline | 0.8948 | 0.8838 | 5.50 | 5.00 | 6.00 | 6.50 |
| 6 | Tier C 1 (turnarounds): collar-hugging lapels, `open_front` 0.36, Stressed mouth | 0.8950 | 0.8805 | 5.67 | 5.17 | 6.00 | 6.50 |
| 7 | Tier C 2 (turnarounds): slimmer profile seat, larger knee rips | 0.8950 | 0.8725 | 5.67 | 5.17 | 6.00 | 6.50 |
| 8 | Tier C 3 (emotions): nose 0.285, mouth 0.135, Stressed openness 1.0 | 0.8950 | 0.8725 | 5.67 | 5.17 | 6.17 | 6.50 |
| 9 | P1: `hair.style` tousled (`mass.width` 0.95), `head.style` angular, stubble on (`face.detail.stubble` 0.6) | **0.8880** | **0.8706** | **6.17** | **6.00** | **6.67** | **7.00** |

Role colour distances on the final front render: skin 22.6, suit 11.7, shirt 21.8, trousers 21.4 (gate 96.8).
Palette distance: front 13.03, side 15.32. Every build log had 0 Tracebacks.

**Every Tier C category is below its bar**: silhouettes 5.67, turnarounds 5.17 and emotions 6.17 against 7.0,
technical 6.50 against 8.0. Under the Task 3 ruling (Tier A and B gate landing; Tier C is scored and reported) this
is non-blocking, and it is evidence for the human call after Task 3.

Final Tier C, per item:
- Silhouettes: front 6.5 (the hands-on-hips T-shape and wide stance read), side 5.5 (boxy jacket, seat step), quarter
  5.0 (seat bulge, legs cross awkwardly).
- Turnarounds: front 5.5, side 5.0, quarter 5.0. Proportions, colour blocking and the jacket/tee/jeans/boots read;
  hair, face and the jeans yoke line pull them down.
- Emotions: Neutral 6.5 (half-smirk under a raised right brow, per spec), Angry 6.5, Stressed 6.0, Happy 6.0,
  Focused 6.0, Defeated 6.0. Face-only, no pose change.
- Technical: 6.5. Clean strokes, no stray geometry; the seat's lower edge reads as a yoke line, the neck is a plain
  column, the chin shadow is a pale band.

**The hands-on-hips pose reads in the front view**: elbows out to the reference's width, forearms back to the hips,
hands in front of the jacket hem. Hands are the shared hanging-hand blob, so they rest beside the hips rather than
wrapping them. In profile the forearm comes forward to the hip, where the reference hangs the arm.

### Iteration 9 (Task P1: hair, head and stubble)

Role colour distances on the fresh front render: skin 28.1, suit 11.7, shirt 16.1, trousers 20.7 (gate 96.8).
Palette distance: front 13.43, side 14.67 (gate 54.21). Build logs: 0 Tracebacks. `mass.width` 1.08 → 0.95: the
taller tousled crown otherwise shrinks the height-normalised body (preview front IoU 0.860 at 1.08, 0.884 at 0.95).

Tier C, per item (before → after):
- Silhouettes 5.67 → 6.17: front 6.5 → 7.0 (tufted crown, masculine head), side 5.5 → 6.0 (swept-back mass with a
  nape), quarter 5.0 → 5.5. Body shapes unchanged and still the cap.
- Turnarounds 5.17 → 6.00: front 5.5 → 6.5, side 5.0 → 6.0, quarter 5.0 → 5.5. The head no longer reads feminine;
  hair colour, hairline and stubble match the reference; the crown highlight is a flat band.
- Emotions 6.17 → 6.67: every frame +0.5 (Neutral 7.0, Angry 7.0, Stressed/Happy/Focused/Defeated 6.5). The jaw and
  stubble carry the "rugged" read; expressions themselves unchanged.
- Technical 6.50 → 7.00: clean hair and stubble fills, no stray geometry; the emotion close-up crops the hair tips
  (camera framing, pre-existing), and the front jaw still rounds off under Catmull-Rom smoothing.

Still below every bar (7.0 / 8.0); non-blocking under the Task 3 ruling.

## Reductions accepted

- ~~Hair is sasha's bob~~ and ~~skull and jaw are shared~~: resolved in Task P1 (iteration 9). `jaw_width` is still
  unconsumed; the jaw lives in `registry/bodyparts/head/angular.json`. Stubble has no density control: any
  `detail.stubble > 0` draws the same patch.
- **Hands** are the shared hanging blob, not hands wrapped over the hips.
- **One pose for every view.** `pose.targets` has no per-view form, so side and quarter also show hands on hips;
  the side and back references hang the arms.
- **No epaulettes, cuff zips, scuffs or the cyan device**; the pouch is a flap patch on the suit colour.

## Other characters checked for regression

sasha, rebuilt and re-rendered after trevor's last change: front IoU 0.8511, side IoU 0.8760, palettes 35.96 / 33.20 —
unchanged. Her goldens show no content change after `regen_golden.py` (CRLF-only noise restored). No shared
archetype, bodypart, feature or sasha wardrobe value was changed.


## Task P2 (2026-10-10): tee restored

Flat renders are keyed at tolerance 1 (`docs/qa/tier-b-baseline.md`, P2 revision), and the tee returned to #6B6C66.
Goldens did not change (colour only). Rebuilt and re-rendered, 0 tracebacks. Gates, all passing: front IoU 0.8887
(0.85), side IoU 0.8763 (0.84), front palette 11.66 and side 23.01 (54.21), roles skin 28.1, suit 11.7, shirt 44.5,
trousers 20.7 (96.8), proportions within �12% (front 2.352 / 1.070 / 2.632 against the reference 2.318 / 1.056 /
2.614).

The tee's role distance (44.5 against 16.1 with the darkened #5C6254) reflects region misalignment between the render
and the reference under that role's eroded region, not a wrong colour: #6B6C66 is the reference tee colour (the visible
tee strip's median measures about #6A6B65).
