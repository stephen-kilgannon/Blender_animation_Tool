---
name: character-registry
description: Use when adding a new character, adding a look (costume variant), or modifying character parameters in registry/characters/<name>.json — covers where each block lives, which file is the authority for each field, required vs optional blocks, crew vs corp conventions, and look rules.
---

# Character Registry

## The authority is the schema, not this page

`registry/schemas/character.schema.json` is the definition of a character file. It is enforced by
`tests/test_draw_schema.py` and `tests/test_character_migration.py`, and at build time by
`pipeline/character/domain/character_schema.validate_character` (skipped inside Blender, which has no
`jsonschema`). `additionalProperties` is `false` at the top level and in most blocks: an unknown key
is an error, not a no-op. When this page and the schema disagree, the schema wins. Read it before
adding a field.

## One file per character

`registry/characters/<name>.json` holds a character's whole visual identity. Mechanical constants
shared by every character live elsewhere, with one resolution order: the archetype file provides
defaults, the character file overrides key by key, and nothing else contributes.

```
registry/anatomy/<archetype>.json    humanoid.json, bot.json: segment fractions, girth defaults,
                                     primitive defaults
registry/wardrobe/<piece>.json       garments as primitive stacks (a look names these)
registry/bodyparts/<part>.json       head, neck, torso, arm, hand, leg, foot
registry/features/<feature>.json     face features
registry/faces/default.json          the documented emotion default
registry/characters/<name>.json      identity + overrides
```

Adding a character, a look, a garment or a body part is a JSON change. Only a new shape primitive
is Python.

## Top-level blocks

| Block | Required | What it is |
|---|---|---|
| `archetype` | yes | `humanoid` or `bot`; selects `registry/anatomy/<archetype>.json` |
| `faction` | — | `crew` or `corp` |
| `anatomy` | yes | `head_count`, `head_h`, `widths`, `girths` required; `segments`, `offsets`, `build` optional. Overrides the archetype file key by key. `build` is read by nothing |
| `palette` | yes | role → hex. The **one colour source**: requires `skin`, `hair`, `suit`, `shirt`, `accent`, `glow`, `line`, `line.warm`, `iris`, `lip`; `trousers` and the `.shadow` / `.hi` variants are optional (derived by `style` when absent) |
| `style` | yes | `base_radius_frac`, `weights` (silhouette / contour / edge / detail), `shadow_shift`, `highlight_shift` |
| `looks` | yes | look name → `{"pieces": [...]}`; each piece names a `registry/wardrobe/<piece>.json`. A look carries **no** `colors` block |
| `face` + `emotions` | together or not at all (humanoid) | `face`: `proportions`, `eyes`, `brows`, `nose`, `mouth`, `ears`, `detail`, optional `styles` (`{feature: style}` → `features/<feature>/<style>.json`). `emotions`: all six of Neutral, Angry, Stressed, Happy, Focused, Defeated, as transform sets over face anchors |
| `hair` | — | `style` (or `none`), `parts`, `volume` |
| `head` | — | `style`: a head shape |
| `hands` | — | `finger_spread`, `curl`, `thumb`, optional per-side overrides |
| `pose` | — | `targets` for the skeleton solver; the legacy posture scalars beside it are read by nothing |
| `skin` | — | `tone`, `shadow_intensity` (both read by nothing; skin colour is `palette.skin`) |
| `gen` | bots only, required | bot identity: `bot_class`, `display_type`, `locomotion`, `antenna_style`, `detail_stickers`, `signature_fx`, each an enum in the schema. A humanoid may not carry it |
| `accessories`, `fx` | — | arrays; validated as arrays only and **not drawn by anything today** |

**Accepted is not live.** The schema accepts many keys no code reads (most `face.*` sizes,
`anatomy.build`, the legacy pose scalars, `accessories`, `fx`). The list, with the reason for
each, is `registry/measurement/dead_keys.json`; `face-construction` tabulates the live face
keys. Check it before tuning a value, and invoke `draw-engine-guardrails` before any edit.

There is no `engine` flag and no top-level `colors` block: both were deleted in Phase 6 and a file
carrying either fails validation.

## Rules the tests enforce

- A humanoid declares `face` and `emotions` together or neither. Only the `FACELESS` humanoids
  (cryptolocker's mask, enforcer's visor) omit them. A bot (steve) carries neither.
- No two humanoids share a `head_count`, and no character's `face` or `emotions` block is a copy of
  sasha's.
- Every piece a look names has a wardrobe file (`tests/test_no_legacy_costume_path.py`).
- Front IoU ≥ 0.85, side IoU ≥ 0.84 where side art exists, per-role colour, palette ceiling and
  proportions ±12% against the reference: `tests/test_character_migration.py`, thresholds in
  `docs/qa/tier-b-baseline.md`.

## Looks

A look is a named entry in `looks`; frames follow the order the block lists them in (the build is
look-agnostic). By convention the variant prefix matches the reference art in `characters/<name>/`:
`office_*` and `field_*`. Two looks of one character share anatomy and palette and differ only in
`pieces`.

## Crew vs corp

**Crew** (`faction: "crew"`): accent cyan `#00FFFF`; silhouettes read as individuals.
**Corp** (`faction: "corp"`): accent magenta `#FF00FF`; silhouettes read as a role at a glance.

## The nine

Current values live in the files; CLAUDE.md "Phase Status" carries the IoU per character.
Per-character build logs are `docs/qa/migration-<name>.md`.
