# Cryptolocker — Phase 5 Migration Log

**Reference art:** `front.png` only (1792 × 2400, clean white background, added 2026-10-10 after `3e29a8f` replaced
the bot model sheet with a hooded human). No side, back, silhouette, expressions or MP4. `character_spec.md` was
empty and was written from this image in this task.
**Emotions judged against:** not applicable. Cryptolocker is a masked humanoid (human ruling, 2026-10-10): the Guy
Fawkes mask is the `mask_fawkes` wardrobe piece, and he has no `face` or `emotions` block. He is in `FACELESS`.
**Side view judged against:** no reference. The quarter interpolation checks and the depth band in
`tests/test_draw_quarter.py`, plus Tier C against the front reference and the spec.

**Target, written before rendering:** a hooded figure standing square, arms hanging slightly away from the body. A
black hood pulled up and forward with a black void around a pale grey-white Guy Fawkes mask (arched brows, narrow
eyes, upturned moustache, pointed beard). A black padded zip jacket with ribbed cuffs and waistband, two slanted zip
pockets, drawstrings, and a sling bag strapped from his left shoulder (image right) to his right hip. A USB pouch on
his right hip (image left), a red-glowing device on his left wrist (image right), fingerless gloves, straight black
cargo trousers with thigh pockets, black lace-up combat boots.

## The art change

The plan's Task 7 was a bot ("safe-on-legs"). `3e29a8f` replaced the art with a human and emptied the spec; the
human call made cryptolocker a masked humanoid. The new art first arrived as a composed server-room scene, and a
hand matte was built for it (`54009ca`); clean white-background art then replaced the scenes and the matte was
reverted (`33b1eb9`). No bot code or bot piece from Task 10 is used.

## Measured

`measure_character.py cryptolocker`: head_count 6.72 (neck row, which here is the raised hood), head 0.481,
shoulder 0.986, waist 1.182, hip 1.148, knee 0.626, ankle 0.388 (head units, arms included); ratios shoulder/head
2.108, waist/shoulder 1.167, height/width 2.681; colours #191A1D #25292C #030304 #32363A #5B6162 #AFB3B5.

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | 6.72 (hood as head) | ~6'0" | 7.45 to the crown (7.4 until Task 9, nudged so no two humanoids share one); the hood rises to about 7.66 |
| build | — | average, athletic | widths from lynx, widened for the padded jacket |
| shoulder half-width | 0.986 (with arms) | — | `torso_hw_s` 1.00 |
| waist half-width | 1.182 (with arms) | — | `jacket_waist_hw` 0.95 |
| hip half-width | 1.148 (with arms) | — | `hip_hw` 0.85 |
| depth girths | archetype ratios | — | lynx's, with ankle, chest and waist deepened into the measured depth band |

Palette sampled from the reference: suit #25292C, trousers #1C1D20, shirt (the mask) #B7BEBF, skin #846560, accent and
glow #C13B41 (the device; the plan's corp magenta does not appear in the art), hair (the hood's void) #050506, line
#16110E (the warm near-black gate; the reference ink is neutral).

## Wardrobe pieces created by this task

- `hood_up` — raised hood (per-view blob that drapes onto the shoulders below the neck notch), black void opening on
  the `hair` role, drawstrings
- `mask_fawkes` — the mask on the `shirt` role (the one pale colour he has), brows, eyes, cheek lines, moustache and
  beard on `line`
- `zip_jacket` — closed bomber: panel, sleeves, rib cuffs, centre zip, two zip pockets
- `sling_bag` — strap and bag (front and quarter), a flat profile in side view
- `usb_pouch` — hip pouch on `hip.L` (image left) with two USB-stick patches
- `wrist_device` — strap on `wrist.R` (image right) and a `glow` screen on `fx`

Reused unchanged: lynx's `cargo_joggers`, trevor's `boots_combat` (with his toe offset `[0.15, 0.258, 0.2]`).

## Roles that read oddly

`shirt` is the mask and `hair` is the hood's interior void. He has no visible shirt or hair; forking the role
vocabulary would fork the interface (the same ruling as steve's casing on `skin`).

## New primitives needed

None.

## Iterations

| # | Change | front IoU | Silhouette | Turnaround | Emotions | Technical |
|---|---|---|---|---|---|---|
| 1 | first build from lynx's anatomy | 0.7062 | — | — | n/a | — |
| 2 | widths up, arms swung out, hood ×0.88 | 0.7703 | — | — | n/a | — |
| 3 | thigh and arm girths, flat sleeve caps, hood ×0.93 | 0.7826 | — | — | n/a | — |
| 4 | shoulder drop 0.08 (rejected: shoulder below chest) | — | — | — | n/a | — |
| 5 | head_count 7.4, legs spread, hood ×0.94 | 0.8295 | — | — | n/a | — |
| 6 | hands lower, boots apart | 0.8395 | — | — | n/a | — |
| 7 | thick forearms, hood drape | 0.8669 | — | — | n/a | — |
| 8 | drape starts below the neck notch (restores the proportion ratios) | 0.8677 | — | — | n/a | — |
| 9–10 | warm line, blob density, depth band, profile mask into the hood | 0.8677 | 6.5 | 6.0 | n/a | 7.0 |

Final: front IoU 0.8677 at head_count 7.4, 0.8715 at 7.45 after the Task 9 nudge (gate 0.85); palette 12.17 (ceiling 54.21); role colours suit 7.1, trousers 1.4,
suit.shadow 41.1 (gate 96.8); proportion ratios head_count −3.9%, shoulder/head +10.9%, waist/shoulder −0.5%,
height/width −1.9% (gate ±12%; shoulder/head is the tightest).

**Tier C (self-scored, one pass) is below the bar in every scored category:** silhouettes 6.5 (front 7, side 6,
quarter 6.5), turnarounds 6.0 (front 6.5, side 5.5, quarter 6), technical 7.0. Emotions are not scored: the face is a
fixed mask. Under ruling 1 this does not block landing. What limits it:
- boxy tube sleeves with square cuffs, and small hands under them; no fingerless gloves are drawn;
- the jacket has no ribbed waistband and the zip pockets are straight, not slanted;
- the bag and pouch are flat shapes with no strap hardware or USB detail;
- the cuff bands draw hairline ends past the sleeve in front view.

## Reductions accepted

Gloves (the hands draw bare), the molle grid on the pouch, the sleeve pocket and the bag's glyphs are not drawn.

## Other characters checked for regression

No shared file changed: `cargo_joggers` and `boots_combat` are reused as they are, and the schema and test changes
only widen what a humanoid may omit. Every other character's goldens show no content change (CRLF only, restored),
and the full suite (all migrated characters' Tier A and B gates) passes: 2502 passed, 28 skipped.
