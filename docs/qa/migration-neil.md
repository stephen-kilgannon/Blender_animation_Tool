# Neil — Phase 5 Migration Log

**Reference art:** `front.jpeg`, `side.jpeg`, `side.jpg`, `back.jpeg`, `character_spec.md`. No silhouette, no
expressions, no MP4.
**Duplicate side reference:** `side.jpeg` and `side.jpg` are the same file (42,759 bytes each, identical MD5
`8b5fcb74…`, both 384×1024; added in consecutive commits a minute apart on 2026-05-11). Neither is newer or larger, so
`SIDE_REFERENCE_FILES` keeps `side.jpeg` and was not changed; measurement and scoring both use `side.jpeg`.
**Emotions judged against:** `character_spec.md` ("neutral-to-anxious default", large alert eyes, thick glasses) plus
the structural tests. Neil has no `expressions.jpeg`.
**Side view judged against:** `side.jpeg`, mirrored (`SIDE_FACES_RIGHT`): it faces right, the engine draws profiles
facing left.
**Front gate does not identify neil:** neil's and lynx's front references score 0.8725 IoU against each other, above
the 0.85 gate, so the front IoU cannot tell them apart. Identity rests on the role colours and Tier C (glasses, olive
hoodie with white tee collar, indigo jeans, white sneakers, messy brown hair).

**Target, written before rendering:** tall and lean, arms hanging straight at the sides, feet turned out. Relaxed
olive-charcoal pullover hoodie to the upper thigh: hood lying round the neck as a thick collar (a lump behind the neck
in profile), drawstrings, kangaroo pocket, ribbed hem, sleeves pushed up and bunched below the elbow with bare
forearms. White tee collar in the hood opening. Slim dark indigo jeans, white low-top canvas sneakers. Thick black
rectangular glasses dominating the face; large, slightly wide eyes; small mouth; messy dark-brown hair, wild crown,
fringe to the brows; head pushed forward of the shoulders in profile.

## Measured

`measure_character.py neil`: head_count 7.29 (neck row), shoulder 0.897, armpit 0.952, chest 0.989, waist 1.062, hip
0.949, knee 0.529, ankle 0.412 (head units, arms included); ratios shoulder/head 1.93, waist/shoulder 1.161,
height/width 3.421; colours #383C41 #51514B #292C2F #D8B59B #0D0B09 #9E8D7F.

The neck row was checked on the reference: it falls at row 166 of 1024 (figure rows 30–1021), at the mouth/jaw and
about 6 px above the narrowest neck row. It slightly under-counts the head, so 7.29 is if anything low; the tall
messy hair is inside the head band. The spec's 6.5 disagrees; the reference wins (human ruling).

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | 7.29 to the neck row; 7.74 registry units (×6.0/5.65) | 6.5 | 7.74 |
| build | — | tall and lean | `lean` |
| shoulder half-width | 0.897 (includes the sleeves); row profile: hoodie shoulder ±0.87 at z 6.05, sleeves ±0.97 at z 5.7 | — | shoulder girth w 0.88, `torso_hw_s` 0.74 |
| waist half-width | 1.062 (includes the bunched cuffs); row profile: hoodie body between the arms ±0.72 at z 4.0–4.4 | — | waist girth w 0.76; hem 0.48 × (1 + `hem_flare` 0.35) plus a ±0.70 hem rib |
| hip half-width | 0.949 (includes hands); row profile: jeans ±0.73 at z 3.6, thigh ±0.40 centre, 0.32 half | — | hip girth w 0.32 (leg tubes), jeans seat blob ±0.73 |
| depth girths | `measure_depth.py neil` × 7.74/6: crown 0.54, head 0.57, shoulder 0.76 (with hood), armpit 0.58, chest 0.58, waist 0.55, hip 0.30, knee 0.19, ankle 0.19 | — | shoulder 0.55, armpit 0.54, chest 0.54, waist 0.55, hip 0.44, knee 0.24, ankle 0.15, head 0.50, crown 0.46; tuned against the side IoU and the side `shoulder_over_head` ratio |

Other measured values (registry units, figure height 7.74 = 991 px):
- Landmarks (front): hair top 7.70, chin 6.62, hood collar top 6.45, shoulder point 6.05, armpit ~5.6, sleeve cuffs
  4.45, hoodie hem 3.87, crotch 3.38, knee 1.9, ankle 0.62. Segments: `neck_frac` 0.03, `shoulder_drop_frac` 0.05,
  `armpit_drop_frac` 0.117, `torso_to_waist_frac` 0.255, `waist_to_hip_frac` 0.137, `hip_to_crotch_frac` 0.064,
  `thigh_frac` 0.226, `shin_frac` 0.194.
- Legs: thigh centre ±0.40, knee ±0.43, ankle ±0.42 → `crotch_x` 0.40, `knee_x` 0.43, `ankle_x` 0.42. Shoes toe out to
  ±0.95.
- Arms hang straight: elbow ±0.93 at z 4.85, wrist ±0.97 at z 3.55, hand to z 3.1 (pose targets below).
- Profile posture from `side.jpeg`: head forward of the torso, shoulders and chest behind the waist line, calves
  behind the thighs → `offsets` y: neck +0.08, shoulder +0.20, armpit/chest +0.18, waist +0.10, hip +0.02, knee +0.20,
  ankle +0.22; toe [+0.15, +0.10, 0] keeps the shared foot tube inside the sneaker.
- Reference colours (median of a patch): hoodie #50514C, jeans #313844, cheek #C5A98C, forearm #BEAF91, hair #3D3729,
  tee #A9A999 (shadowed), shoes #B9B3A6–#BEB9AB (shadowed; the reference background is #B7B7B7, so most of the shoe is
  keyed out of the reference mask).

## Pose targets (`pose.targets`, all anchored at `waist`, L mirrors R by sign)

| Joint | du | dv | dy |
|---|---|---|---|
| elbow | ±0.93 | +0.16 | 0.0 |
| wrist | ±0.97 | −1.18 | 0.0 |
| hand | ±0.96 | −1.40 | 0.0 |

## Palette

| Role | Used | Reference | Spec |
|---|---|---|---|
| suit (hoodie) | #4E5049 | #50514C | #454840 |
| shirt (tee collar, sneakers) | #CFCABD | #A9A999 (tee, shadowed), #BCB6A9 (shoes, shadowed) | #F0EDE8 (sneakers) |
| trousers (jeans) | #2F3644 | #313844 | #1C2040 |
| skin | #C6A888 | #C5A98C | #C8A882 |
| hair | #3A3226 | #3D3729 | — |
| iris / lip | #5A4A3A / #A87868 | — | — |

`shirt.shadow` derives to #89857D, 13 from the render background #7C7C7C on every channel. It is used only for the
sneaker soles and the dashed shoe outline, inside the figure, where Task P2's tight render mask keeps it (role and
IoU checked; a sole that overshot the floor in profile was dropped from the side view).

## Wardrobe pieces created by this task

- `registry/wardrobe/hoodie.json` — upper-sleeve tube (`cap_a: round`, listed before the body so the panel covers its
  cap and the shoulder reads dropped), body panel (pullover: `open_front` 0, `hem_at` 0.63), an `exposed` skin forearm
  tube (the sleeves are pushed up; arm skin is otherwise on the body layer under every garment, so it vanished in
  profile), bunched cuff blob at the elbow, hem rib, kangaroo pocket, hood (per-view blob at the neck: a collar ring
  in front, a lump behind the neck in profile), two drawstrings. **Fit is a parameter, not a file:** the look passes
  `{"type": "hoodie", "params": {"hem_flare": 0.35, "waist_suppression": 1.0}}` through the existing look-params
  mechanism; only the body panel accepts those keys, so lynx (Task 5) passes smaller values for "slightly fitted".
- `registry/wardrobe/jeans_slim.json` — seat blob from the waist to the crotch, tapered leg tubes (`girth_a` 0.95,
  `taper` 1.75, `extend_a` 0.30), outer leg seams; on `trousers`.
- `registry/wardrobe/shoes_canvas.json` — one blob per side with per-view outlines (front L/R mirrored with matching
  winding; toe-out front, long low profile), `shirt.shadow` soles (front and quarter), dashed outline seams.
- `registry/wardrobe/glasses_thick.json` — rims, bridge and temple arms as closed `line`-role blobs anchored at the
  `head` joint, placed per view from `face_anchors` (the eye anchors on the head surface) and `_foreshortening`.
  **Layer:** a `line`-role path with `layer_hint: garment` composites to the `line` layer, which sits above
  `face_base`, `face_features` and `front_hair` in `LAYER_STACK`, so the rims draw over the eyes and the fringe on
  every frame, including the emotion frames (which re-key the body, glasses included, with the face). `line` is
  stroke-only, so the lenses stay open and each rim is a thick stroke (silhouette weight).
- `registry/wardrobe/tee_crew.json` (not in the plan) — the white tee collar inside the hood opening (front and
  quarter). Kept out of `hoodie` because lynx's hood opening shows skin.

The coordinates of `glasses_thick` and `shoes_canvas` were generated from neil's skeleton; another wearer needs its own
eye line and ankle height checked.

## New primitives needed

None. No engine code changed.

## Shared style files touched

`registry/bodyparts/hair/messy.json` and `registry/bodyparts/head/narrow.json` were authored in P1 for neil and no other
character uses them, so they were adjusted in place (ruling 3): `messy` — crown peaks lowered by 0.03–0.05, fringe
raised 0.04 (front and quarter cap) so the brows show between fringe and rims, the back of the profile mass and cap
scaled ×1.25 (the side `shoulder_over_head` gate needs a deeper head); `narrow` — the profile nose deepened (tip −0.50
→ −0.56) with a brow/nose notch.

## Iterations

Builds are Blender headless (`neil-build-<n>.log`, 0 Tracebacks each). Between builds a pure-Python preview
rasteriser tracked the Blender IoU within ±0.01. Roles are skin / suit / trousers (the shirt region is under the 2%
minimum).

| # | Change | front IoU | side IoU | Silhouette | Turnaround | Emotions | Technical |
|---|---|---|---|---|---|---|---|
| 0 | scaffolded | — | — | — | — | — | — |
| 1 | own face/palette/girths/segments/offsets, five pieces, hanging-arm targets | 0.8868 | 0.8557 | — | — | — | — |
| 2 | side `shoulder_over_head` failed (+25%): hood back narrower, shoulder/chest depth 0.55/0.54, profile hair mass ×1.25, longer shoes | Tier B 28/28 | | — | — | — | — |
| 3 | sleeves under the panel, lower crown | 0.8780 | 0.8556 | — | — | — | — |
| 4 | rounded sleeve heads, lower hood lump | 0.8801 | 0.8587 | — | — | — | — |
| 5 | brows clear of the rims (brow line 0.60, fringe +0.04, rim height 0.065), larger eyes — Tier C baseline | 0.8801 | 0.8587 | 5.67 | 5.50 | 6.17 | 6.50 |
| 6 | Tier C 1 (turnarounds): profile nose, sneaker soles | 0.8800 | 0.8584 | 5.67 | 5.67 | 6.17 | 6.50 |
| 7 | Tier C 2 (turnarounds): slimmer jeans taper | 0.8826 | 0.8549 | 5.83 | 5.83 | 6.17 | 6.50 |
| 8 | Tier C 3 (emotions): Angry/Focused squint, Defeated/Happy lids | 0.8826 | 0.8549 | 5.83 | 5.83 | 6.25 | 6.50 |
| 9 | density floors (small blobs' subdivisions) | **0.8826** | **0.8549** | **5.83** | **5.83** | **6.25** | **6.50** |

Final gates: front IoU 0.8826 (≥ 0.85), side IoU 0.8549 (≥ 0.84); palette front 17.65, side 22.99 (≤ 54.21); role
colours skin 20.9, suit 1.4, trousers 2.2 (≤ 96.8); proportions within ±12% (side `shoulder_over_head` +8% is the
tightest).

**Every Tier C category is below its bar**: silhouettes 5.83, turnarounds 5.83 and emotions 6.25 against 7.0,
technical 6.50 against 8.0. Under the landing ruling (Tier A and B gate landing; Tier C is scored and reported) this is
non-blocking.

Final Tier C, per item (scored by me against the references and the spec):
- Silhouettes: front 6.0 (lean hoodie block, hanging arms, glasses and hair read), side 6.0 (head forward, hood lump,
  long sneakers), quarter 5.5 (boxy torso, legs overlap stiffly).
- Turnarounds: front 6.0, side 6.0, quarter 5.5. Colour blocking matches closely (olive / white collar / indigo /
  white shoes); the glasses carry identity. Pulled down by the pullover's centre line (reads as a zip), the stick-like
  forearms and small hands, a seat-to-leg V under the hem, plain sneakers.
- Emotions: Neutral 6.5 (wide eyes, worried brows — the anxious default), Angry 6.5, Stressed 6.5, Happy 6.0, Focused
  6.0, Defeated 6.0 (the drooped outer brows tuck under the rims). Face-only, no pose change.
- Technical: 6.5. Clean fills, no stray geometry; thick line.warm skull outline, the emotion close-up crops the hair
  tips (pre-existing framing), the hair strand overlays read as stripes.

## Reductions accepted

- **The pullover has a centre line.** The panel primitive draws two outlined halves; with `open_front` 0 their inner
  edges meet in a visible line that reads as a zip. Removing it needs a one-piece body primitive or an outline-less
  fill (Python).
- **No lanyard, laptop bag, earbuds or phone.** The legacy `lanyard`/`laptop_bag` accessories stay in the file for the
  legacy path only; the forward lean the bag causes is limited to the head offset.
- **Hands** are the shared hanging blob; forearms are plain tubes.
- **Feet are not staggered in profile** (the reference steps one foot forward); `pose.targets` and `offsets` cannot
  give L and R different depths without a per-joint target pair, which was not worth the IoU risk.
- **Knee wear, back pockets, laces** are absent; the sneaker reads by colour and sole only.

## Other characters checked for regression

sasha and trevor rebuilt and re-rendered after neil's final build (`sasha-build-task4.log`, `trevor-build-task4.log`,
0 Tracebacks each): sasha front 0.8562, side 0.8768, palettes 32.24 / 34.14, roles skin 22.8, hair 15.8, suit 9.8,
shirt 41.7; trevor front 0.8888, side 0.8716, palettes 10.81 / 14.69, roles skin 28.1, suit 11.1, shirt 39.8,
trousers 19.7 — unchanged. `regen_golden.py` rewrote their goldens with CRLF only; `git diff --ignore-space-at-eol`
showed no content change, and the noise was restored. No archetype, bodypart default, feature, or sasha/trevor
wardrobe or style value was changed.
