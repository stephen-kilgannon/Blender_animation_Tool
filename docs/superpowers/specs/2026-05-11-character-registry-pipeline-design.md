# Character Registry & Pipeline Design
**Date:** 2026-05-11
**Status:** Approved

## Problem

The registry (`characters/characters_registry.json`) is incomplete and misaligned with the character specs:
- Most characters are missing required fields (`skin_tone`, `face_scale`, `body_template`)
- `head_count` is dramatically wrong for most characters (e.g. Trevor: 5.0 → 7.0, Neil: 4.8 → 6.5)
- `hair` and `accessories` are bare strings with no color or placement data
- Bot colors use a single `chassis` key instead of structural part zones
- Corp characters have no parameterised visual effects (scanning lines, cages, shields)
- The pipeline has hardcoded visual logic that should come from config

## Principle

**The pipeline is a rendering engine. It has no visual opinions. Every visual decision — colors, proportions, hair, accessories, effects, costume pieces — lives in the registry JSON.**

- Config drives output; the pipeline only interprets and renders
- Complexity is encapsulated at the archetype level (movement, rigging, rendering sub-processes)
- New character = new JSON entry only, no Python changes needed
- Missing required fields fail fast with a clear error — no silent defaults

---

## Implementation Plan — Approach B

Three phases grouped by pipeline responsibility, not by character grouping:

1. **Schema + archetype systems** — define the contract, extend the humanoid and bot templates
2. **Assembler pipeline** — extend `assemble_characters.py` to consume the full schema
3. **Registry population** — correct all 9 character entries; each is independent data work

---

## Section 1 — Registry Schema

### Humanoid archetype

```json
{
  "archetype": "humanoid",
  "faction": "crew | corp",
  "palette": "crew_cyan | corp_grey",
  "gen": {
    "head_count": 7.0,
    "build": "lean | athletic | broad_athletic | stocky | heavy | average",
    "face_scale": 1.0,
    "body_template": "humanoid_template",
    "skin_tone": "#B8926A",
    "hair": {
      "style": "bob | tousled | undercut | buzzcut | styled | visor | none",
      "color": "#4A4830"
    },
    "silhouette": "clean_severe | broad | lean_hunched | imposing | hunched | relaxed",
    "accessories": [
      {
        "type": "hip_pouch | laptop_bag | lanyard | wallet_chain | lapel_pin | glasses | clipboard | compliance_shield | tablet | armor_plating | pitch_device | id_badge | coiled_cable",
        "color": "#535C38",
        "attach": "belt_right | shoulder_left | neck | face | chest_left | forearm_left | hand_right | hand_left | full_body | chest | cargo_right"
      }
    ],
    "signature_fx": [
      {
        "type": "scanning_line | cage | shield | aura | screen_glow | lapel_glow | denied_stamp | terminal_data",
        "color": "#DC143C"
      }
    ]
  },
  "costumes": {
    "default": {
      "frame": 1,
      "pieces": ["piece_name"],
      "colors": {
        "jacket": "#181C14"
      }
    }
  }
}
```

**Rules:**
- All fields under `gen` are required for humanoids. Missing fields cause an immediate error at assembly time.
- `costumes` must have at least one entry. Characters with one look use `"default"`.
- Costume piece colors live inside the costume block — not at top level. The `colors` top-level key is removed for humanoids.
- `accessories` and `signature_fx` may be empty arrays but must be present.

### Bot archetype

`companion` class (Steve):
```json
{
  "archetype": "bot",
  "faction": "crew | corp",
  "palette": "crew_cyan | corp_grey",
  "colors": {
    "head_casing": "#C8B89A",
    "torso_casing": "#606060",
    "arm_casing": "#C8B89A",
    "display": "#00FFFF",
    "wheel": "#2A2A2A"
  },
  "gen": {
    "bot_class": "companion",
    "display_type": "crt_boxy",
    "locomotion": "gyro_single",
    "antenna_style": "dual_bent | none",
    "detail_stickers": true,
    "signature_fx": [{ "type": "screen_glow", "color": "#00FFFF" }]
  }
}
```

`heavy_mech` class (Cryptolocker):
```json
{
  "archetype": "bot",
  "faction": "crew | corp",
  "palette": "crew_cyan | corp_grey",
  "colors": {
    "chassis": "#1A1A1A",
    "secondary": "#3A3A3A"
  },
  "gen": {
    "bot_class": "heavy_mech",
    "display_type": "industrial_lock",
    "locomotion": "tank_quad",
    "antenna_style": "none",
    "detail_stickers": false,
    "signature_fx": [
      { "type": "cage", "color": "#FF00FF" },
      { "type": "terminal_data", "color": "#00FF00" }
    ]
  }
}
```

**Rules:**
- Bot `colors` stays top-level — bot colors are structural body zones, not costume-based.
- Color keys are `bot_class`-dependent: `companion` uses `head_casing`, `torso_casing`, `arm_casing`, `display`, `wheel`; `heavy_mech` uses `chassis`, `secondary`.
- `wheel_base` is renamed to `locomotion` for semantic clarity.
- `bot_class` is required and drives which rendering sub-process handles assembly.

---

## Section 2 — Archetype Systems

### Humanoid template (`gen_humanoid_template.py`)

New build variants to add:
- `broad_athletic` — wide shoulder T-shape (Trevor)
- `average` — intentionally unremarkable, unassuming (Auditor)

New hair styles to add:
- `bob` — chin-length, slight inward curve on side view
- `tousled` — medium-length, swept back, high volume at crown
- `undercut` — sides faded, long sweep on top falling to one side
- `styled` — professional, controlled (Syndicate)
- `visor` — solid matte panel covering face region, used for mechanical characters (Enforcer)

Each hair style is parameterised by `hair.color` — no hardcoded colors in the template.

Named attachment anchors (for accessory placement):
`belt_right`, `shoulder_left`, `neck`, `face`, `chest_left`, `forearm_left`, `hand_right`, `hand_left`, `full_body`, `chest`, `cargo_right`

Dedicated `signature_fx` GP layer on the rig — assembler writes into it based on `signature_fx` config.

### Bot templates

`bot_class` drives which template sub-process is loaded:

**`companion`** (Steve):
- Three-part vertical stack: CRT head, rectangular torso, single wheel
- Pixel emoticon display system on head face
- Wobble-roll locomotion
- Segmented arms with `head_casing`/`arm_casing` color zones
- Torso uses `torso_casing` color zone
- Cup holder bracket on torso right side

**`heavy_mech`** (Cryptolocker):
- Massive safe-chassis body
- Industrial lock mechanism head (no display face)
- Hydraulic limbs, `tank_quad` locomotion
- Two structural color zones: `chassis`, `secondary`

Both bot classes expose the same `signature_fx` layer interface.

---

## Section 3 — Assembler Pipeline

### Principle

Each sub-process is sealed. It receives its config slice and handles everything internally. No visual logic crosses process boundaries.

### Sub-processes

| Sub-process | Input | Responsibility |
|---|---|---|
| `build_hair(config)` | `{ style, color }` | Selects hair asset by style, applies color — complete hair layer |
| `place_accessory(config)` | `{ type, color, attach }` | Selects asset by type, positions at anchor, applies color |
| `render_fx(config)` | `{ type, color }` | Dispatches to effect renderer, writes into fx layer |
| `build_costume(name, config)` | `{ frame, pieces, colors }` | Assembles all pieces, applies per-piece colors from colors dict |
| `assemble_bot(config)` | full bot entry | Dispatches on `bot_class`, hands entire config to companion or heavy_mech sub-process |

### Schema validation

At registry load time, before any assembly begins:
- Validate all required fields exist for the declared archetype
- Validate all `type` values in `accessories` and `signature_fx` against the known type registry
- Validate all `attach` values against the declared attachment anchor list
- Fail immediately with: `[character_name] missing required field: [field_path]`

### Type registries

Two string-keyed dicts in the assembler:
- **Accessory type registry** — maps `type` string → asset loader function
- **FX type registry** — maps `type` string → effect renderer function

Adding a new accessory or effect type requires one entry in the relevant dict and one asset. No other code changes.

### What does not change

- 8-layer Grease Pencil structure
- Camera positioning and lighting
- Emotion rig system
- Costume variant frame offset system (already working for Sasha)
- `render_batch.py` — no changes needed
- `--character` single-character flag

---

## Section 4 — Registry Corrections

All 9 characters corrected to match their `character_spec.md` files.

### Sasha
- `gen.hair`: `"none"` → `{ "style": "bob", "color": "#3D2B1A" }`
- `gen.skin_tone`: `"#7A5C3A"` → `"#B89870"`
- `gen.accessories`: add lapel_pin (chest_left, #00FFFF) and tablet (hand_left, #1A1A2E)
- `gen.signature_fx`: add lapel_glow (#00FFFF)
- `colors` block → `costumes.office.colors`: suit `#2A3447`, undershirt `#B8D0E4`, shoes `#1E2535`

### Trevor
- `gen.head_count`: `5.0` → `7.0`
- `gen.build`: `"lean"` → `"broad_athletic"`
- `gen.hair`: `"buzzcut"` → `{ "style": "tousled", "color": "#2A1A0A" }`
- `gen.skin_tone`: add `#B8926A`
- `gen.face_scale`: add `1.0`
- `gen.body_template`: add `"humanoid_template"`
- `gen.silhouette`: `"relaxed"` → `"broad"`
- `gen.accessories`: replace `["tool_belt"]` → hip_pouch (belt_right, #535C38)
- `gen.signature_fx`: add screen_glow (#00FFFF)
- `costumes.default.colors`: jacket `#181C14`, shirt `#747A6A`, trousers `#4A5575`, boots `#2A2015`. Remove `terminal "#39FF14"`

### Neil
- `gen.head_count`: `4.8` → `6.5`
- `gen.build`: `"stocky"` → `"lean"`
- `gen.hair`: `"buzzcut"` → `{ "style": "tousled", "color": "#2A1A0A" }`
- `gen.skin_tone`: add `#C8A882`
- `gen.face_scale`: add `1.0`
- `gen.body_template`: add `"humanoid_template"`
- `gen.silhouette`: `"compact"` → `"lean_hunched"`
- `gen.accessories`: replace `["tool_belt"]` → glasses (face, #1A1A1A), lanyard (neck, #C8A882), laptop_bag (shoulder_left, #3A3A3A)
- `gen.signature_fx`: add screen_glow (#00FFFF)
- `costumes.default.colors`: hoodie `#454840`, jeans `#1C2040`, sneakers `#F0EDE8`. Remove `jumpsuit` and `diagnostic` entirely

### Lynx
- `gen.head_count`: `5.0` → `6.7`
- `gen.hair`: `"hood"` → `{ "style": "undercut", "color": "#4A4830" }`
- `gen.skin_tone`: add `#C4A882`
- `gen.face_scale`: add `1.0`
- `gen.body_template`: add `"humanoid_template"`
- `gen.accessories`: replace `["hoodie_overlay"]` → wallet_chain (belt_right, #9A9A9A), coiled_cable (cargo_right, #1A1A1A)
- `gen.signature_fx`: add screen_glow (#00FFFF)
- `costumes.default.colors`: hoodie `#0D0D0D`, trousers `#3A3E36`, boots `#151515`. Remove `sneakers "#D32F2F"` and `gloves "#00FFFF"`

### Steve
- `gen.bot_class`: add `"companion"`
- `gen.wheel_base` → `gen.locomotion`: `"gyro_single"`
- `gen.signature_fx`: add screen_glow (#00FFFF)
- `colors`: `"chassis": "#A0A0A0"` → `head_casing "#C8B89A"`, `torso_casing "#606060"`, `arm_casing "#C8B89A"`, `wheel "#2A2A2A"`

### Enforcer
- `gen.head_count`: `5.5` → `6.8`
- `gen.hair`: `"none"` → `{ "style": "visor", "color": "#0A0A0A" }`
- `gen.skin_tone`: add `#0A0A0A` (mechanical)
- `gen.face_scale`: add `1.0`
- `gen.body_template`: add `"humanoid_template"`
- `gen.accessories`: add armor_plating (full_body, #1A1A1A)
- `gen.signature_fx`: add scanning_line (#DC143C)
- `colors.visor`: `"#FF0000"` → `"#DC143C"`

### Cryptolocker
- `gen.bot_class`: add `"heavy_mech"`
- `gen.display_type`: `"crt_boxy"` → `"industrial_lock"`
- `gen.wheel_base` → `gen.locomotion`: `"tank_quad"`
- `gen.signature_fx`: add cage (#FF00FF) and terminal_data (#00FF00)
- `colors.chassis`: `#2C2C2C` → `#1A1A1A`
- `colors.cage`: `#FF0080` → `#FF00FF`
- `colors`: add `secondary "#3A3A3A"`

### Syndicate
- `gen.head_count`: `5.5` → `6.7`
- `gen.hair`: `"none"` → `{ "style": "styled", "color": "#1A1A1A" }`
- `gen.skin_tone`: add `#C8956A`
- `gen.face_scale`: add `1.0`
- `gen.body_template`: add `"humanoid_template"`
- `gen.accessories`: add pitch_device (hand_right, #2A2A2A)
- `gen.signature_fx`: add aura (#FF00FF)
- `costumes.default.colors`: suit `#2A2A2A`, shirt `#F0F0F0`, tie `#DC143C`. `accent "#FF0080"` → `#FF00FF`

### Auditor
- `gen.head_count`: `5.0` → `6.6`
- `gen.build`: `"stocky"` → `"average"`
- `gen.hair`: `"none"` → `{ "style": "none", "color": "#1A1A1A" }`
- `gen.skin_tone`: add `#C8956A`
- `gen.face_scale`: add `1.0`
- `gen.body_template`: add `"humanoid_template"`
- `gen.silhouette`: `"imposing"` → `"hunched"`
- `gen.accessories`: add glasses (face, #1A1A1A), clipboard (hand_right, #D4D4D4), compliance_shield (forearm_left, #FF00FF), id_badge (chest, #7A7A7A)
- `gen.signature_fx`: add shield (#FF00FF) and denied_stamp (#DC143C)
- `costumes.default.colors`: suit `#7A7A7A`, secondary `#D4D4D4`

---

## Out of Scope

- Hacker directory (`characters/hacker/`) — stub with no spec, excluded until spec is written
- Phase 3 (scene assembly, animation loops, Kitsu integration) — not started
- Render pipeline changes (`render_batch.py`) — no changes required
- Emotion rig system — unchanged
