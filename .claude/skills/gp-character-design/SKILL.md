---
name: gp-character-design
description: Use when designing or tuning character proportions, silhouette, build type, face preset, expression grids, hair styles, or posture personality — consult before adjusting head_count or build in the registry, and when emotion scores fail.
---

# GP Character Design

## Overview

Design principles for the 9-character DevSecOps roster. All values are production-calibrated against character reference JPEGs and the approved character specs.

## Head Count System

Humanoids range 6.2–7.2 heads (head height = 1 unit):

| Range | Read | Characters |
|---|---|---|
| 7.0+ | Tall, confident | Trevor (7.0) |
| 6.7–6.8 | Proportional, professional | Sasha (6.8), Lynx (6.7), Enforcer (6.8) |
| 6.5–6.6 | Grounded, relatable | Neil (6.5), Auditor (6.6), Syndicate (6.7) |

Steve and Cryptolocker are non-humanoid — separate generators, not head count.

## Build Archetypes

- `lean`: narrow shoulders, elongated limbs, visual tension (Lynx)
- `athletic`: squared shoulders, defined waist, practical confidence (Trevor, Enforcer)
- `stocky`: wide torso, shorter limbs, imposing mass (Cryptolocker)

## Silhouette Rules

- Readable at thumbnail size — no fine detail, only shape
- Each crew member instantly distinguishable from all others
- Each corp archetype readable as their role

Target silhouettes:
- **Sasha**: sharp blazer + upright = inverted triangle anchored at waist
- **Trevor**: wide motorcycle jacket + hip pouch = T-shape with low anchor
- **Lynx**: slim hoodie + wallet chain = precise vertical with single accent
- **Neil**: oversized hoodie + forward-lean = cautious C-curve
- **Steve**: CRT head + server torso + single wheel = unique tri-stack

## Color Palette

- Crew accent: `#00FFFF` (cyan) — glow-eligible in linear RGB ≈ 0.8
- Corp accent: `#FF00FF` (magenta) — glow-eligible in linear RGB ≈ 0.7
- Skin, suit, hair colors in muted support range (linear 0.04–0.4) — do not glow
- All fills flat — no gradients except sky backgrounds
- Shadow = `darken(base, 0.55)`; highlight = `lighten(base, 1.35)` clamped at 1.0

## Face Preset Table

`face.preset` in `registry/characters.json` drives head shape proportions:

| Preset | head_rx/rz | eye_x_offset | jaw_taper | brow_arch | Characters |
|---|---|---|---|---|---|
| `oval_sharp` | 0.80/1.00 | ±0.22 | 0.68 | 1.1 | Sasha |
| `square_jaw` | 0.90/1.00 | ±0.24 | 0.85 | 0.9 | Trevor |
| `round_soft` | 0.88/0.95 | ±0.20 | 0.75 | 0.8 | Neil |
| `angular_lean` | 0.75/1.00 | ±0.21 | 0.62 | 1.2 | Lynx |
| `narrow_aged` | 0.72/1.00 | ±0.19 | 0.70 | 0.7 | Auditor, Syndicate |
| `blank_visor` | 0.88/1.00 | — | 1.00 | — | Enforcer (no face features) |

## Expression Grid — 6 Emotions

Frames 61–66 in the GP timeline. Brow drives 60% of read; mouth drives 40%.

| Emotion | Frame | Brow | Mouth key |
|---|---|---|---|
| Neutral | 61 | level | `closed` |
| Angry | 62 | inner down, outer level | `grimace` |
| Stressed | 63 | inner up, outer down | `open_o` |
| Happy | 64 | slight arch | `smile` |
| Focused | 65 | flat, set low | `closed` |
| Defeated | 66 | outer down, inner up | `frown` |

## Mouth Shape Table

Each key is 4 catmull_rom control points interpolated to ~24 pts:

| Key | Shape |
|---|---|
| `closed` | Neutral Cupid's bow; lips touching |
| `parted` | Cupid's bow upper; relaxed lower; 3mm gap |
| `grimace` | Flat/compressed both lips; no gap |
| `open_o` | Rounded open; lower lip fuller |
| `smile` | Upturned corners; fuller lower |
| `frown` | Downturned corners; lower lip pulled in |

## Hair Styles

All styles emit: `color` layer main fill `GP.Hair` ~150 pts + highlight `GP.Hair.Hi` ~48 pts (upper-left of mass); `face` layer internal strokes `GP.Detail` 3–5 × ~24 pts, `taper=0.8`.

| Style | Characters | Front silhouette | Internal strokes |
|---|---|---|---|
| `bob` | Sasha | Chin-length oval, slightly wider than head | 3 direction strokes, slight taper |
| `tousled` | Trevor, Neil | Jagged catmull_rom, 6 outward spikes | 5 wild internal strokes |
| `undercut` | Lynx | Short flat crown, faded sides | 2 crown strokes |
| `visor` | Enforcer | No hair strokes | — |
| `none` | Auditor | 2 fringe strokes at temples only | — |
| `styled` | Syndicate | Swept back, elongated rearward | 3 smooth direction strokes |

## Personality Through Posture

Register in turnaround poses and animation references:
- **Sasha**: straight spine, weight balanced — occupies space with authority
- **Trevor**: slight backward lean, relaxed arms — "I've seen worse"
- **Lynx**: weight forward, arms close — coiled precision
- **Neil**: shoulders slightly hunched, weight forward — perpetual low-grade alertness
- **Steve**: perfectly rigid, no organic lean — mechanical by design
