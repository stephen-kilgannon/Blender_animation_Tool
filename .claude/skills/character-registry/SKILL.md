---
name: character-registry
description: Use when adding a new character, adding a costume variant, or modifying character parameters in registry/characters.json — covers full JSON schema, parameter semantics, required vs optional fields, crew vs corp conventions, and costume variant prefix rules.
---

# Character Registry

## Overview

`registry/characters.json` is the single source of truth for all characters. Adding a character or variant requires only a JSON entry — zero Python changes. The pipeline reads all character data from this file.

## Full JSON Schema

```json
{
  "name": "trevor",
  "faction": "crew",
  "head_count": 7.0,
  "build": "athletic",
  "colors": {
    "primary":   "#181C14",
    "secondary": "#4A5575",
    "accent":    "#00FFFF",
    "skin":      "#B8926A"
  },
  "face": {
    "preset": "square_jaw",
    "eye_color": "#7A9080"
  },
  "hair": "tousled",
  "accessories": ["leather_jacket", "cargo_trousers", "combat_boots", "hip_pouch"]
}
```

## Parameter Semantics

**`head_count`** — humanoid proportions (head height = 1 unit):
- 6.2–6.5: grounded/sturdy
- 6.5–6.8: proportional/professional
- 6.8–7.2: tall/confident

**`build`** — body silhouette archetype:
- `lean`: narrow shoulders, elongated limbs
- `athletic`: squared shoulders, defined waist
- `stocky`: wide torso, shorter limbs

**`colors`**:
- `primary`: largest color block (main garment or suit)
- `secondary`: second major block (trousers, shirt)
- `accent`: faction color — crew `#00FFFF`, corp `#FF00FF` — used on glowing devices/accents ONLY
- `skin`: exposed skin color

**`face.preset`** — head shape (see `gp-character-design` for full table):
- `oval_sharp`, `square_jaw`, `round_soft`, `angular_lean`, `narrow_aged`, `blank_visor`

**`face.eye_color`** — optional; defaults: crew `#7A9080`, corp `#4A4A4A`

**`hair`** — style key: `bob`, `tousled`, `undercut`, `visor`, `none`, `styled`

**`accessories`** — array of draw-function names in `pipeline/costume_pieces.py`. Each name maps to a function like `draw_leather_jacket()`. Zero Python changes for new combinations.

## Required Minimum Fields

```json
{
  "name":       "...",
  "faction":    "crew" | "corp",
  "head_count": 6.2–7.2,
  "build":      "lean" | "athletic" | "stocky",
  "colors": { "primary": "#hex", "secondary": "#hex", "accent": "#hex", "skin": "#hex" },
  "face": { "preset": "..." }
}
```

`hair` and `accessories` are optional (character renders without them; may look incomplete).

## Crew vs Corp Conventions

**Crew:**
- `faction: "crew"`
- Accent: `#00FFFF` (cyan)
- Silhouette: distinct individuality — each member reads differently
- Build: reflects personality (Trevor athletic, Neil lean-slouch, etc.)

**Corp:**
- `faction: "corp"`
- Accent: `#FF00FF` (magenta)
- Silhouette: archetype legibility — reads role at a glance
- Build: reflects threat (Enforcer athletic, Cryptolocker stocky, Auditor lean)

## Costume Variant Rules

Prefix costume variant name to differentiate:
- `office_*`: workplace costume (blazer, dress shirt)
- `field_*`: field/operational costume (jacket, cargo)

Same body geometry, different `accessories` list. Both variants coexist as separate entries under the same character name with variant suffix, or via a `variant` field if the pipeline supports it.

## All 9 Characters — Current Registry Summary

| Name | Faction | head_count | build | hair | Notes |
|---|---|---|---|---|---|
| sasha | crew | 6.8 | athletic | bob | Office + field variants |
| trevor | crew | 7.0 | athletic | tousled | Motorcycle jacket |
| neil | crew | 6.5 | lean | tousled | Hoodie, glasses |
| lynx | crew | 6.7 | lean | undercut | Wallet chain |
| steve | crew | — | — | — | Non-humanoid: CRT+server+wheel |
| enforcer | corp | 6.8 | athletic | visor | Blank matte visor |
| auditor | corp | 6.6 | lean | none | Clipboard |
| cryptolocker | corp | — | stocky | — | Non-humanoid: safe-on-legs |
| syndicate | corp | 6.7 | lean | styled | Business suit |
