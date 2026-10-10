# Enforcer — Phase 5 Migration Log

**Reference art:** `front.png` only (765 × 1024, clean white background, added 2026-10-10 after `3e29a8f`). The
new art is an armoured SECURECORP trooper (helmet with a black visor and red HUD text, plate carrier, pauldrons,
forearm and knee guards, duty belt, thigh holster, combat boots), not the old "seamless bodysuit". No side, back,
silhouette, expressions or MP4. `character_spec.md` (blank visor, red scan line, no expressions, matte black armour,
no crew cyan) still describes it and is unchanged.
**Emotions judged against:** not applicable. Enforcer is in `FACELESS`: no `face` or `emotions` block (spec: "no
facial expressions").
**Side view judged against:** no reference. The quarter interpolation checks and the depth band, plus Tier C.

**Target, written before rendering:** a broad, square figure standing still with arms hanging slightly away from
the body. A rounded helmet with a large black visor and faint red HUD text. A plate carrier over the chest with a
SECURECORP logo and a silver badge, rounded pauldrons, bulky forearm guards, black gloves. A duty belt at the hips
with pouches, a holster on the image-left thigh, cuffs and a radio on the right. Straight tactical trousers with knee
pads, lace-up combat boots.

## The visor colour (Task 8 Step 1)

The plan expected a crimson visor that differs from the corp accent, needing either a look-level colour (now a
schema error for a draw character) or a new palette role (the human call's default). In the new art the visor is
black and only the HUD text and scan line are crimson. So the visor takes the `hair` role (black, #0B0D10), the HUD
takes `glow` (#DC143C from the spec, since the HUD strokes are too small to sample at this resolution), and **no new
role is added**. Ruling: the default "visor gets its own palette role" answered a conflict the new art no longer has.

## Measured

`measure_character.py enforcer`: head_count 8.58 (neck row, under the helmet), head 0.676, shoulder 1.462, waist
1.576, hip 1.486, knee 0.819, ankle 0.51 (head units, arms included); ratios shoulder/head 1.932, waist/shoulder
1.054, height/width 2.496; colours #2A3135 #1C2023 #050709 #3A4347 #5C686A #BCBCBD.

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | 8.58 (neck row) | 6.8 | 8.0 (landmarks gave ~7.2; raised so the fixed-size skull and helmet are small enough for the head ratio) |
| build | — | manufactured, intimidating | cryptolocker's widths ×1.06 |
| shoulder half-width | 1.462 (with arms) | — | `torso_hw_s` 0.975 |
| waist half-width | 1.576 (with arms) | — | `jacket_waist_hw` 1.007 |
| hip half-width | 1.486 (with arms) | — | `hip_hw` 0.901 |
| depth girths | archetype ratios | — | cryptolocker's ×1.06, with chin, hand, toe and wrist set inside the depth band |

Palette: suit #2C3438 (sleeves, helmet), shirt #272E34 (armour plates), trousers #22282B, skin #1C2023 (the gloves; no
skin shows), hair #0B0D10 (visor, belt, holster), glow and accent #DC143C, iris #A9B0B2 (the silver logo and badge),
line #16110E (warm near-black gate).

## Wardrobe pieces created by this task

- `helmet_visor` — shell (covers the skull), black visor, three red HUD lines on `fx`
- `plate_carrier` — carrier with a neck cut, two plate panels, silver logo and badge; front and back plates in profile
- `armour_guards` — pauldrons, forearm and elbow guards, knee pads (mirrored, symmetric shapes)
- `duty_belt` — belt band at `hip.C`, buckle, thigh holster on `hip.L`, cuffs and radio on `hip.R`, hip pouches

Reused: cryptolocker's `zip_jacket` as the long-sleeved base layer (look params `hem_at` 0.62, `hem_flare` 0.0), lynx's
`cargo_joggers`, trevor's `boots_combat` with his toe offset. `belt_holster` (trevor's) sits at the waist joint, which
is mid-vest on enforcer, so `duty_belt` replaces it.

## Roles that read oddly

`hair` is the visor and belt, `iris` the silver logo and badge, `skin` the gloves. Enforcer has no hair, eyes or bare
skin; the role vocabulary is not forked.

## New primitives needed

None.

## Iterations

| # | Change | front IoU | palette | head ratio | Silhouette | Turnaround | Technical |
|---|---|---|---|---|---|---|---|
| 1 | first build from cryptolocker's anatomy, head_count 7.2 | 0.8668 | 52.49 | −22.8% | — | — | — |
| 2 | helmet ×0.82, pauldrons lower, duty_belt, short jacket | 0.8548 | 52.88 | −15.5% | — | — | — |
| 3 | head_count 7.5, helmet ×0.93, legs in, arms out | 0.8545 | 53.47 | −11.0% | — | — | — |
| 4 | belt pouches, narrower shoulders, thick forearms, longer hem | 0.8460 | 52.58 | −11.0% | — | — | — |
| 5 | hands in and lower, wider chest and waist | 0.8681 | 52.18 | −11.0% | — | — | — |
| 6–7 | head_count 7.7, then 7.6 | 0.8655 | 53.05 | −10.3% | — | — | — |
| 8–9 | skull poked out of the helmet: helmet ×1.12 and wider | 0.8715 | 52.18 | −14.8% | — | — | — |
| 10 | head_count 8.0, every width ×1.06 | 0.8677 | 59.94 | −10.9% | — | — | — |
| 11–12 | silver logo and badge on `iris`; depth band; per-view budget | 0.8677 | 18.12 | −10.9% | 6.5 | 6.0 | 7.0 |

Final: front IoU 0.8677 (gate 0.85); palette 18.12 (ceiling 54.21); role colours suit 24.4, shirt 4.6, trousers 2.4
(gate 96.8); ratios head_count −10.9%, shoulder/head −3.2%, waist/shoulder +8.2%, height/width +1.1% (gate ±12%; the
head ratio is the tightest, because the default skull is a fixed 1.0 × 0.84 blob that the helmet must cover).

The palette fell from 59.94 to 18.12 once the logo and badge were drawn: the reference's clusters include its light
greys (#5C686A, #BCBCBD), which an all-dark render cannot match.

**Tier C (self-scored, one pass) is below the bar in every scored category:** silhouettes 6.5 (front 7, side 6,
quarter 6.5), turnarounds 6.0 (front 6.5, side 5.5, quarter 6), technical 7.0. Emotions are not scored. Under
ruling 1 this does not block landing. What limits it:
- tube limbs and box torso: the reference's armour is layered and rounded;
- small gloved hands; no radio antenna or shoulder radio;
- the holster and cuffs are flat patches; the HUD is three red bars;
- the cuff bands draw hairline ends past the sleeve, and the profile carrier plate leaves a small step.

## Reductions accepted

The shoulder radio and antenna, the handcuffs' shape, the molle webbing and the SECURECORP lettering are reduced to
flat shapes or omitted.

## Per-view filter budget

Enforcer's and cryptolocker's pieces pushed the `views` filter share to 70 of 248 parts (cap 25%). Cryptolocker's
mask features, drawstrings, sling bag and USB pouch now carry a profile shape instead of a filter, which brings it
back under the cap.

## Other characters checked for regression

No shared file changed except cryptolocker's own pieces (profile shapes added; his front IoU stays 0.8677). Every
other character's goldens show no content change (CRLF only), and the full suite passes: 2565 passed, 25 skipped.
