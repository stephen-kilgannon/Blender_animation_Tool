# Steve — Phase 5 Migration Log

**Reference art:** `front.jpeg`, `side.jpeg` (faces right, mirrored for the side gate), `back.jpeg` and
`character_spec.md`. No silhouette, no expressions, no MP4.
**Emotions judged against:** not applicable. Steve is a bot: no `face`, no `emotions`, and the schema rejects either
on a bot. His expression is the 8-bit emoticon on his CRT screen, drawn by the `crt_head` piece on the `fx` layer.
**Side view judged against:** `side.jpeg`, mirrored (steve is in `SIDE_FACES_RIGHT`, pinned by the screen's position
because the toe heuristic cannot read a wheel).

**Target:** a three-part vertical stack. A beige CRT monitor head with a cyan screen showing a `:)` smiley with pink
blush marks, and two antennas (one tall and straight, one short and bent). A short cable neck. A tall gunmetal server
chassis with a cyan status slot and cyan badge stickers. Thin beige segmented arms with three-finger claws. One
chunky off-road tyre on a fork below the chassis.

## Measured

`measure_character.py steve`: head_count 3.46 (neck row), head 0.382, shoulder 0.38, waist 0.492, hip 0.601,
ankle 0.266 (head units); ratios shoulder/head 0.994, waist/shoulder 1.428, height/width 2.443; dominant colours
#7A7C78 #565954 #353A35 #0C0E0B #67E2E7 #A9A48D.

| Quantity | Measured | From spec | Used |
|---|---|---|---|
| head_count | 3.46 (neck row, CRT heads) | "~4'8", shorter than all crew" | 5.0 registry units, antenna tip; CRT crown offset to 4.76 |
| build | — | three-part stack | `bot` archetype |
| shoulder half-width | 0.38 | — | `torso_hw_s` 0.60 |
| waist half-width | 0.492 | — | `jacket_waist_hw` 0.70 |
| hip half-width | 0.601 | — | `hip_hw` 0.75 |
| depth girths | estimated from `side.jpeg` by eye (chassis 0.58 deep, tyre 0.66) | — | per-joint in `steve.json` |

The plan's 3.2 head_count predates the height gate: measured against the engine's skeleton, the antenna tip sits at
5.0 and the CRT's crown is offset down 0.24 so the antennas, not the casing, reach it.
`test_steve_solves_to_a_valid_skeleton` asserts `crown <= head_count`.

## Plan rulings logged

- **Roles:** `skin` is the CRT casing and arms, `suit` the chassis, `trousers` the tyre, `hair` the neck. Spec §8.3
  says bots use the same stack "with `body_*` reading as chassis"; forking the role vocabulary for bots would fork the
  interface that rigging and scene assembly bind against.
- **Palette:** read from the reference pixels, not the spec hexes (`#C8B89A`, `#606060`, `#00FFFF`), per ruling 4.
  The JPEG's beige and cyan are desaturated against the spec's. Every colour is clear of the render grey #7C7C7C
  under the P2 mask.
- **Stroke weight:** `base_radius_frac` is 0.0044, not the plan's 0.0060. The plan raised it because steve was 3.2
  units tall; at 5.0 units the humanoid-relative weight is close enough at 0.0044.
- **Wheel on the midline:** `crotch_x`, `knee_x` and `ankle_x` are 0.0, so the single gyro wheel sits dead centre
  (`test_the_single_gyro_wheel_sits_on_the_midline`).
- **No face, no emotions, by design.** The assembler keys only the three view frames for a character without an
  `emotions` block; frames 2–6 stay unkeyed, and `render_batch` still writes the six `emotion_*.png` files from them.
- **The screen glow is on `garment`, the emoticon on `fx`.** Putting the contour-weight glow on `fx` (the plan's
  wording) paints it over the detail-weight emoticon and erases half the face; the test now checks the expression on
  `fx` over a glow inside the head.
- **Legacy bot code paths:** a draw-engine bot validates through the character schema (`_validate_bot`), is routed to
  the draw engine by the assembler, and skips `render_batch`'s legacy `_adjust_cameras_for_bot` (its cameras are
  framed on its strokes at assembly).
- **Scaffold:** `scaffold` now loads `cfg["archetype"]`, so a bot starts from `bot.json`.
- **Schema:** the `widths` minimum in `anatomy.schema.json` relaxed from `exclusiveMinimum: 0` to `minimum: 0`, because
  a midline wheel needs `crotch_x`, `knee_x` and `ankle_x` at 0.

## Reuse for cryptolocker (Task 7)

cryptolocker is also `archetype: "bot"`. It reuses `bot.json`, the three bot bodyparts and the routing above
unchanged. `box_torso` (`neck` to `hip.C`, bands at `neck`, `waist`, `hip.C`) and `chest_display` (`chest`) anchor
only to joints, so a "safe-on-legs" chassis reuses them through its own widths and girths. `wheel_base` is
single-sided: its fork and tyre hang off `hip.R`, `knee.R` and `ankle.R`. cryptolocker's legs therefore need a new
mirrored piece, with non-zero `knee_x`/`ankle_x`, in place of `wheel_base`.

## Wardrobe pieces created by this task

- `crt_head` — casing (per-view blob), shadow side, cable neck, screen glow, bezel, pixel eyes, mouth and blush
- `box_torso` — chassis box, edge shade, panel seam
- `claw_arms` — ball shoulders and elbows, segmented arms, three-finger claws
- `wheel_base` — fork, tyre, hub
- `antenna` — one tall straight and one short bent wire, as blobs above the crown
- `chest_display` — cyan status slot in its bezel
- `stickers` — cyan badge patches

Bodyparts: `chassis`, `claw`, `wheel`. Archetype: `registry/anatomy/bot.json`.

## New primitives needed

None. Every bot shape is a tube, blob, patch, seam or band.

## Iterations

| # | Change | front IoU | side IoU | Silhouette | Turnaround | Emotions | Technical |
|---|---|---|---|---|---|---|---|
| 1 | first draw-engine build | 0.8587 | 0.8596 | — | — | n/a | — |
| 2 | screen glow moved to `fx` | — | — | — | — | n/a | glow erased half the emoticon; reverted |
| 3 | glow back on `garment`, test corrected | 0.8587 | 0.8596 | 6.5 | 6.2 | n/a | 7.0 |

Palette distance 15.41 (ceiling 54.21). Role colours: suit 15.8, glow 9.5, trousers 10.4, hair 4.1, shirt 2.4,
shadows 1.0 (gate 96.8).

**Tier C (self-scored, one pass) is below the bar in every scored category:** silhouettes 6.5 (front 7, side 6.5,
quarter 6), turnarounds 6.2 (front 6.5, side 6.5, quarter 5.5), technical 7.0. Emotions are not scored: a bot has
no face. Under ruling 1 this does not block landing. What limits it:
- stickers are plain squares, where the reference has circular and shield badges with icons;
- no tyre tread, no spoke hub in front view, and no red/blue arm wiring;
- the coffee cup in the right claw is a bump on the chassis side;
- in quarter view the screen sits proud of the casing's front face and the wheel reads as a wide ellipse.

## Reductions accepted

Sticker iconography, tyre tread and arm wiring are reduced to flat shapes (spec §12's guidance on detail at this
scale).

## Other characters checked for regression

sasha, trevor, neil, lynx and auditor were rebuilt and re-rendered after steve's final build, with no tracebacks.
None moved: sasha 0.8562 / 0.8768, trevor 0.8888 / 0.8716, neil 0.8826 / 0.8549, lynx 0.9082 / 0.8750, auditor
0.8890 (front only). Their goldens show no content change (the regen differences are CRLF only, restored). Full suite
2418 passed, 27 skipped.
