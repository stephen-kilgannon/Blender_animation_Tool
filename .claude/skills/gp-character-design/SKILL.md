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

## Expressions

An emotion is data: a transform set over nine face anchors in the character's `emotions`
block, applied by `pipeline/draw/face.py`. It never emits geometry, so every failure is a
parameter failure. Frames 1 to 6: Neutral, Angry, Stressed, Happy, Focused, Defeated. Brow
drives 60% of the read; mouth 40%.

Sasha's tuned values, as a model (`brow.L` shown; `brow.R` mirrors it):

| Emotion | Brow | Eye | Mouth shape, `corner_turn` |
|---|---|---|---|
| Neutral | `inner_dz` -0.03, `outer_dz` 0.01 | `lid_cover` 0.42 | `parted`, 0.0 |
| Angry | `inner_dz` -0.14, `outer_dz` 0.06, `rot` -0.08 | `squint` 0.36 | `grimace`, -0.14 |
| Stressed | `inner_dz` 0.18, `outer_dz` 0.02 | `lid_cover` 0.02 (wide) | `open_o`, -0.10 |
| Happy | `inner_dz` 0.10, `outer_dz` 0.12 | `squint` 0.68 | `smile`, 0.45 |
| Focused | `inner_dz` -0.12, `rot` -0.03 | `lid_cover` 0.50 | `closed`, -0.05 |
| Defeated | `inner_dz` 0.06, `outer_dz` -0.10 | `lid_cover` 0.48 | `frown`, -0.25 |

| Emotion score failure | Where to fix it |
|---|---|
| All six read the same | `emotions.<name>`: widen the spread of `inner_dz`, `outer_dz` and `lid_cover` between emotions |
| One emotion reads as another | that emotion's `rot`, `corner_turn` and `shape` |
| Expression does not match the character spec | `face.brows`, `face.eyes`: the resting face, not the emotion |
| Eyes look dead | `face.eyes.catchlight` up; confirm the catchlight blob draws above the iris in `registry/features/eye.json` |
| Brows too heavy or too long | `face.brows.thickness` / `.length`: fractions of eye width, never a stroke width |
| Mouth shapes indistinct | `registry/features/mouth.json`, `shapes.<name>` control points |
| Feature sits wrong on the head | `face.proportions.*_line`, not the emotion |
| Asymmetry that should be symmetric | the emotion lists one side and the mirror rule is not firing |

Legacy characters (no `"engine": "draw"`) have empty emotion frames until Phase 5; that is
not a bug.

**Never** fix an expression by editing Python. `tests/test_draw_emotions.py` fails if a mouth
shape name or an emotion constant appears in `pipeline/draw/face.py`.

Generate a missing block rather than authoring one from scratch:

```powershell
.venv\Scripts\python.exe scripts/gen_emotions.py --character <name>
```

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
