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
| lynx | humanoid | 6.70 (7.12) | 6.7 | hoodie, cargo_trousers, boots_tactical | hoodie | character_spec.md + profile.md + spec.md |
| auditor | humanoid | 7.70 (8.18) | 6.6 | dress_shirt, tie, trousers_wide, shoes_dress, glasses_wire | all five | character_spec.md |
| cryptolocker | **bot** | n/a — model sheet | 7'0" | box_torso, chest_display, wheel_base | all three | n/a — bot |
| enforcer | humanoid | n/a — model sheet | 6.8 | bodysuit_seamless, visor_head | both | n/a — spec says no facial expressions |
| syndicate | humanoid | n/a — model sheet | 6.7 | blazer, lapels, shirt_v, trousers_slim, shoes_heeled | lapels | character_spec.md |
| steve | bot | 3.46 (3.67) | ~4'8" | crt_head, box_torso, claw_arms, wheel_base, antenna, chest_display, stickers | all seven | n/a — bot |

**Model sheets.** cryptolocker, enforcer and syndicate share one `reference_mockup.jpeg`, a composed model sheet
of all four antagonists. Its mask touches all four borders, so `measure_proportions` raises "no isolable figure";
`scaffold` keeps the legacy `head_count` and widths, and their Tier B silhouette and role-colour gates skip. Each
of those tasks has to crop its figure from the sheet, or accept Tier A and C only.

**Measured against spec.** neil (7.74 against 6.5) and auditor (8.18 against 6.6) differ most. auditor's figure
starts at row 170 of 1024, so check its crop before trusting the number.

## Wardrobe pieces needed, and which character task creates each

- `leather_jacket`, `tshirt`, `jeans_ripped`, `boots_combat`, `belt_holster`: Task 3 (trevor).
- `hoodie`: Task 4 (neil); Task 5 (lynx) uses it. neil's is "relaxed, slightly oversized", lynx's "slightly
  fitted": the fit has to be a parameter, not a second file.
- `jeans_slim`, `shoes_canvas`, `glasses_thick`: Task 4 (neil).
- `dress_shirt`, `tie`, `trousers_wide`, `shoes_dress`, `glasses_wire`: Task 6 (auditor).
- `box_torso`, `chest_display`, `wheel_base`: Task 7 (cryptolocker) as the plan orders it; Task 10 (steve) uses
  them. See the first collision below.
- `bodysuit_seamless`, `visor_head`: Task 8 (enforcer).
- `lapels`: Task 9 (syndicate). syndicate's spec also names a crimson tie, which its look does not list; Task 6's
  `tie` would serve.
- `crt_head`, `claw_arms`, `antenna`, `stickers`: Task 10 (steve).

lynx's `cargo_trousers` and `boots_tactical` already exist, tuned on sasha's field look.

## Hair and head styles (Task P1)

A character selects `hair.style` (`registry/bodyparts/hair/<style>.json`) and `head.style`
(`registry/bodyparts/head/<style>.json`); naming neither keeps `hair.json` / `head.json` (sasha's bob and skull).
`hair.style: "none"` draws no hair. Stubble is the `stubble` part of a head style, gated by `face.detail.stubble > 0`
(only `angular` carries one). `jaw_width`/`chin_width` stay unconsumed: the jaw is authored in the head file.

| Character | hair.style | head.style | Notes |
|---|---|---|---|
| trevor | `tousled` | `angular` | applied in P1; `face.detail.stubble` 0.6, `mass.width` 0.95 |
| neil | `messy` | `narrow` | authored, not applied; low fringe to the brows, wild crown |
| lynx | `undercut` | `sharp` | authored, not applied; top sweeps to image-left, shaved sides are a `skin.shadow` body part; the hood is down in the reference, so the hood belongs to the `hoodie` piece, not the hair |
| auditor | `receding` | `long` | authored, not applied; short, neat, high temples |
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
  bot work moves first.
- **enforcer has no face.** Its spec says "no facial expressions", but the gate requires every humanoid to declare
  six distinct emotions. Either enforcer gets a non-humanoid archetype, or the emotion tests need an exemption the
  plan does not define.
- **Task 8's preferred visor option is stale.** A look-level `colors` block is a schema error for a draw-engine
  character, which takes all colour from `palette`. The visor needs a palette role.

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

## Must land before Task 6

**The render background sits inside `load_mask`'s key band.** `load_mask` keys the background colour read from the
image border with `tol` 28 (max channel difference). The render background is #7C7C7C, so any fill within 28 of it on
every channel is keyed out as background:

| Colour | Where | Max channel distance from #7C7C7C | Keyed out |
|---|---|---|---|
| #6B6C66 | trevor's tee, reference colour | 22 | yes |
| #5C6254 | trevor's tee as shipped (darkened to escape the key) | 40 | no |
| #8A8A7A | auditor shirt (legacy look colour) | 14 | yes |
| #7A7A7A | auditor trousers (legacy look colour) | 2 | yes |
| #8B8B7A | steve chassis (legacy look colour) | 15 | yes |

A keyed-out role leaves a hole in the silhouette mask and is also dropped silently by `role_colour_distances`, which
only reports roles whose region survives the mask. Auditor (Task 6) and steve (Task 10) cannot be gated honestly
until this is fixed. Two candidate fixes:

1. Key PNG renders against their exact flat background with a tight tolerance (the render background is a flat
   #7C7C7C; only the JPEG references need the wide band).
2. Move the render background off mid-grey, to a colour no palette role is near.

Either one moves every Tier B number, including sasha's front IoU (margin 0.0011 over 0.85), so the gates need
re-derivation in `docs/qa/tier-b-baseline.md` when it lands. Trevor's tee should then return to its reference colour
#6B6C66.
