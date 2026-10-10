# Phase 5 — Per-Character Migration Requirements

Measured 2026-10-09. `scripts/measure_character.py` output plus each character's
`character_spec.md` and existing `looks` block.

**Head count units.** `measure_proportions` counts heads to the reference's neck row (the Tier B `head_count`
ratio). That is not `anatomy.head_count`: sasha's registry 6.0 renders to a measured 5.64 against her reference's
5.65. `scaffold` converts with sasha's factor, 6.0 / 5.65 = 1.062; the "registry units" column is what it writes.
Per the human ruling after Phase 4.5, the reference wins over `character_spec.md`.

| Character | Archetype | Measured head_count (registry units) | Spec | Wardrobe pieces its looks name | Pieces that do not exist yet | Reference for emotions |
|---|---|---|---|---|---|---|
| sasha | humanoid | 5.65 (6.00) | 6.8 | blazer, shirt_v, trousers_slim, shoes_heeled, field_vest, shirt_collar, cargo_trousers, boots_tactical, belt_glow | — | expressions.jpeg |
| trevor | humanoid | 6.97 (7.40) | 7.0 | leather_jacket, tshirt, jeans_ripped, boots_combat, belt_holster | all five | character_spec.md |
| neil | humanoid | 7.29 (7.74) | 6.5 | hoodie, jeans_slim, shoes_canvas, glasses_thick | all four | character_spec.md |
| lynx | humanoid | 6.70 (7.12; registry 6.92 plus hair, see migration-lynx.md) | 6.7 | hoodie, cargo_joggers, boots_ankle | cargo_joggers, boots_ankle (Task 5) | character_spec.md + profile.md + spec.md |
| auditor | humanoid | 7.70 (8.18; mis-measured, registry 6.84 from landmarks, see migration-auditor.md) | 6.6 | dress_shirt, tie, trousers_wide, shoes_dress, glasses_wire | all five (Task 6) | character_spec.md |
| cryptolocker | humanoid, masked (art changed in `3e29a8f`) | 6.72 (registry 7.4 to the crown; the hood is the measured head) | ~6'0" | cargo_joggers, zip_jacket, usb_pouch, sling_bag, wrist_device, boots_combat, hood_up, mask_fawkes | zip_jacket, usb_pouch, sling_bag, wrist_device, hood_up, mask_fawkes (Task 7) | n/a — fixed mask, `FACELESS` |
| enforcer | humanoid, faceless (art changed in `3e29a8f`) | 8.58 (registry 8.0, see migration-enforcer.md) | 6.8 | cargo_joggers, zip_jacket, plate_carrier, duty_belt, armour_guards, boots_combat, helmet_visor | helmet_visor, plate_carrier, armour_guards, duty_belt (Task 8) | n/a — spec says no facial expressions; `FACELESS` |
| syndicate | humanoid (art changed 2026-10-10) | 7.39 (7.85) | ~6'1" | dress_shirt, trousers_slim, shoes_dress, waistcoat, tie, overcoat | overcoat, waistcoat (Task 9); lapels made for the old design, unused | character_spec.md |
| steve | bot | 3.46 (3.67) | ~4'8" | crt_head, box_torso, claw_arms, wheel_base, antenna, chest_display, stickers | all seven | n/a — bot |

**Model sheets.** cryptolocker, enforcer and syndicate share one `reference_mockup.jpeg`, a composed model sheet
of all four antagonists, which `measure_proportions` still refuses ("no isolable figure"). Task P3 cut each main
figure out with `scripts/crop_model_sheet.py` into `characters/<name>/front.png` (flat #A1A1A1 background, Lanczos
upscale), which `REFERENCE_FILES` now names, so their Tier B silhouette, proportion and role-colour gates run. The
sheet is low resolution: the figures are 240 (enforcer), 258 (syndicate) and 170 (cryptolocker) source pixels high,
so the head and neck rows behind the measured `head_count` are only a few source pixels and the number is coarse.
Dominant colours: enforcer #393B3C, #292B2D, #1B1D1E, #4E4E50, #080A0B, #787175 (the red scan line is too small to
cluster); syndicate #34393D, #24282C, #0B0C0F, #837574, #5B4F58, #BD9D88; cryptolocker #4D4C54, #34333A, #131318,
#6B6972 with the cage at #C786CD / #8E488F. cryptolocker is not a humanoid, so its measured head_count and width
bands are not used. The IoU of each crop against the other references is in `tier-b-baseline.md`.

**Measured against spec.** neil (7.74 against 6.5) and auditor (8.18 against 6.6) differ most. auditor's figure
starts at row 170 of 1024, so check its crop before trusting the number. Checked in Task 6: the face and hands are
within 28 of the light reference background (#B4B4B4) and key out of the reference mask, so the neck-row search
lands in the face hole; landmarks (skull top, chin, floor) give 6.84 registry units, used.

## Wardrobe pieces needed, and which character task creates each

- `leather_jacket`, `tshirt`, `jeans_ripped`, `boots_combat`, `belt_holster`: Task 3 (trevor).
- `hoodie`: Task 4 (neil); Task 5 (lynx) uses it. neil's is "relaxed, slightly oversized", lynx's "slightly
  fitted": the fit has to be a parameter, not a second file. Done in Task 4 through the look's piece params: neil
  wears `{"type": "hoodie", "params": {"hem_flare": 0.35, "waist_suppression": 1.0}}`; lynx passes smaller values
  (both keys reach only the body panel). The piece carries the pushed-up sleeves (upper-sleeve tube, bunched cuff
  blob at the elbow, an `exposed` skin forearm), hood, kangaroo pocket, hem rib and drawstrings; no undershirt.
- `jeans_slim`, `shoes_canvas`, `glasses_thick`: Task 4 (neil). Task 4 also added `tee_crew` (the white tee collar
  inside neil's hood opening), kept out of `hoodie` because lynx's opening shows skin.
- `dress_shirt`, `tie`, `trousers_wide`, `shoes_dress`, `glasses_wire`: Task 6 (auditor).
- `box_torso`, `chest_display`, `wheel_base`: Task 7 (cryptolocker) as the plan orders it; Task 10 (steve) uses
  them. See the first collision below.
- `bodysuit_seamless`, `visor_head`: Task 8 (enforcer).
- `lapels`: Task 9 (syndicate). syndicate's spec also names a crimson tie, which its look does not list; Task 6's
  `tie` would serve.
- `crt_head`, `claw_arms`, `antenna`, `stickers`: Task 10 (steve).

lynx's look named sasha's field `cargo_trousers` and `boots_tactical`. Task 5 added lynx's own `cargo_joggers`
(same shape on the `trousers` role, legs extended to the hoodie hem, outer-thigh cargo pockets) and `boots_ankle`
(per-view ankle-boot blobs anchored at the toe), so sasha's field piece and goldens are untouched. lynx wears the
hoodie with `{"hem_flare": 0.3, "waist_suppression": 0.96, "scale": 0.92, "hem_at": 0.6}`: `scale` reaches every
hoodie blob (cuffs, rib, pocket, hood) and `hem_at` keeps the panel hem on the scaled rib; `hoodie.json` is unchanged.

Task 6 added auditor's five pieces. `tie` (blade and knot blobs on `shirt.shadow` with `line` seams, all three
views) is the one syndicate may reuse; its blobs are anchored at the neck and sized to auditor's skeleton, so a
second wearer re-checks the blade length. `trousers_wide` draws each leg as one per-view blob from the belt to the
hem (no tube), because a tube ends at the ankle joint and the shared foot's heel blob needs the ankle at ~0.57.

## Hair and head styles (Task P1)

A character selects `hair.style` (`registry/bodyparts/hair/<style>.json`) and `head.style`
(`registry/bodyparts/head/<style>.json`); naming neither keeps `hair.json` / `head.json` (sasha's bob and skull).
`hair.style: "none"` draws no hair. Stubble is the `stubble` part of a head style, gated by `face.detail.stubble > 0`
(only `angular` carries one). `jaw_width`/`chin_width` stay unconsumed: the jaw is authored in the head file.

| Character | hair.style | head.style | Notes |
|---|---|---|---|
| trevor | `tousled` | `angular` | applied in P1; `face.detail.stubble` 0.6, `mass.width` 0.95 |
| neil | `messy` | `narrow` | applied in Task 4; `mass.width` 0.96; crown lowered, fringe raised 0.04 so the brows clear the glasses, back of the profile mass scaled 1.25; `narrow` profile nose deepened (neil is the only user of both) |
| lynx | `undercut` | `sharp` | applied in Task 5 (lynx is the only user of both, adjusted in place): front/quarter mass redrawn from front.jpeg (sweep over image-left to the jaw, ragged crown, shaved band only on image-right), profile mass deeper at the back with hair to the nape and the shaved patch hidden in profile; `sharp` front narrowed to 0.82 of its width, quarter 0.85 |
| auditor | `receding` | `long` | applied in Task 6 (auditor is the only user of both, adjusted in place): front control points ×0.8 in width, quarter ×0.85, so the skull is the reference's 0.64 head heights wide; profile unchanged |
| syndicate | none named (default bob) | none named (default skull) | sleek dark chin-length bob: sasha's `hair.json` with `mass.width` ~1.0 and `fringe.side` set to the model sheet's parting |
| enforcer | `none` | none named | the visor helmet is a wardrobe piece (Task 8) |

## Parallelisation collisions

- `hoodie.json`: Tasks 4 and 5.
- `box_torso.json`, `chest_display.json`, `wheel_base.json`: Tasks 7 and 10.
- `tie.json`: Tasks 6 and 9, if syndicate takes the spec's tie.
- `blazer.json`, `shirt_v.json`, `trousers_slim.json`, `shoes_heeled.json`: Task 9 reuses sasha's office pieces,
  so any change to them is a regression risk for sasha (front IoU margin 0.0011).
- `cargo_trousers.json`, `boots_tactical.json`: Task 5 reuses sasha's field pieces.

## Plan conflicts for the human call after Task 3

- **cryptolocker is a bot.** Its registry `archetype` is `bot`, not `humanoid`, but the plan runs it as Task 7
  through the humanoid template, before Task 10 builds the bot path. Either Task 7 moves after Task 10, or Task 10's
  bot work moves first. *Superseded 2026-10-10:* new art (`3e29a8f`) makes cryptolocker a masked human; he migrated
  as a humanoid with no face or emotions (see migration-cryptolocker.md).
- **enforcer has no face.** Its spec says "no facial expressions", but the gate requires every humanoid to declare
  six distinct emotions. Either enforcer gets a non-humanoid archetype, or the emotion tests need an exemption the
  plan does not define. *Resolved 2026-10-10 (`88c6454`):* a humanoid declares face and emotions together or not at
  all, and only the `FACELESS` humanoids (cryptolocker, enforcer) may omit them.
- **Task 8's preferred visor option is stale.** A look-level `colors` block is a schema error for a draw-engine
  character, which takes all colour from `palette`. The visor needs a palette role.
  *Resolved 2026-10-10:* in the new art the visor is black and only its HUD is crimson, so the visor is `hair`
  and the HUD `glow`; no role was added (see migration-enforcer.md).

## Shared-file values after Task 2

Phase 4.6 put sasha-tuned values into shared files. Task 2 classifies them and moves none.

- `registry/anatomy/humanoid.json` `segments.shoulder_drop_frac` 0.03: shared (a segment fraction). Sasha-tuned, and
  opposite in sign to the measured -0.021. A character may override it through its own `segments` only if it measures
  differently.
- `primitive_defaults` tube `cap_a` "flat", panel `collar_rise` 0.0, sleeve `head_cap` "flat": shared neutral defaults.
- `registry/bodyparts/arm.json` upper arm `girth_a` 0.13, `taper` 0.90: stays, since it is bodypart geometry and no
  per-character bodypart override exists. Sasha-tuned; trevor re-checks.
- `registry/wardrobe/blazer.json` collar_rise 0.25, shoulder_slope 0.19, sleeve girth_a 0.14; `shirt_v.json`
  collar_rise 0.25; `field_vest.json` collar_rise 0.03; `shirt_collar.json` sleeve girth_a 0.14: the garment's own.
  Syndicate (blazer, shirt_v) re-checks.

## Must land before Task 6: RESOLVED (Task P2, 2026-10-10)

**The render background sat inside `load_mask`'s key band.** `load_mask` keyed the border colour with `tol` 28, so any
fill within 28 of the flat #7C7C7C render background was keyed out (trevor #6B6C66, auditor #8A8A7A and #7A7A7A, steve
#8B8B7A) and `role_colour_distances` dropped the role silently.

Resolved by candidate 1: a flat non-JPEG render (border within 1 of its median) is keyed at tolerance 1; reference JPEGs
keep 28. Regression tests pin a role 4 off the background, auditor's #7A7A7A on a flat #7C7C7C image through
`role_colour_distances`, a noisy border and a clean-border JPEG. Trevor's tee is back at #6B6C66 (role distance 44.5).
The measurement moved sasha's front IoU from 0.8511 to 0.8497, so a sasha-only ankle-girth tweak restored it to 0.8538;
numbers, candidates and the anchor re-runs are in `docs/qa/tier-b-baseline.md`, "Revision � Phase 5 Task P2".
Auditor's #7A7A7A is only 2 off the background, so it survives at tolerance 1 with no margin for colour drift.
