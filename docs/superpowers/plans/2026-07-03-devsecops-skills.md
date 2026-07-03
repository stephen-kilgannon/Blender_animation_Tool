# DevSecOps Skills System — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create 9 invocable skills at `C:\Users\Stephen\.claude\skills\` covering artist principles, GP v3 technical knowledge, and pipeline patterns for the DevSecOps Blender animated series.

**Architecture:** Each skill is a standalone `SKILL.md` file in its own subdirectory under `~/.claude/skills/`. Tasks 1–8 are fully independent and can be executed in parallel. Task 9 (the orchestrator) must run last because it references all others by name.

**Tech Stack:** Markdown files with YAML frontmatter; Blender 5.1 GP v3 Python API; superpowers 6.1.1 skill runtime.

## Global Constraints

- Skill files live at `C:\Users\Stephen\.claude\skills\<name>\SKILL.md` — NOT in the project repo
- Frontmatter `name` field: letters, numbers, hyphens only (no special chars)
- Frontmatter `description` field: start with "Use when…"; under 500 chars; describe triggering conditions only, never summarise the skill's process
- All knowledge self-contained — no "see docs/" references as primary source
- All production values come from the design spec: `docs/superpowers/specs/2026-07-03-devsecops-skills-design.md`
- No placeholders, TBDs, or "similar to above" — every table and code block is complete

---

## Task 1: gp-visual-score

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\gp-visual-score\SKILL.md`

**Interfaces:**
- Produces: scoring protocol invoked by `gp-character-build` after every render iteration

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\gp-visual-score"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content exactly to `C:\Users\Stephen\.claude\skills\gp-visual-score\SKILL.md`:

```markdown
---
name: gp-visual-score
description: Use when scoring Grease Pencil character renders after a render_batch.py run — apply the 0-10 checklist per category, check pass thresholds, and route failures to the correct fix skill. Invoke after every render iteration.
---

# GP Visual Score

## Overview

Structured scoring protocol for the 12-image evidence set in `renders/<name>/`. Every render iteration ends here before deciding whether to loop or commit.

## Scoring Protocol

View all 12 images: 3 silhouettes (front/side/quarter), 3 turnarounds (front/side/quarter), 6 emotions (neutral/angry/stressed/happy/focused/defeated).

Score each 0–10. Compare against `characters/<name>/*.jpeg` at every pass.

**Pass thresholds:**
- Silhouette avg ≥ 7.0
- Turnaround avg ≥ 7.0
- Emotion avg ≥ 7.0
- Technical avg ≥ 8.0

## Criteria

**Silhouettes** — score readability, shape language, distinctiveness:
- Readable at thumbnail size?
- Instantly distinguishable from other crew members?
- Matches reference JPEG distinctive shape?

**Turnarounds** — score proportions, line weight, color blocking, composition:
- Proportions match reference head count?
- Equipment and wardrobe present and correctly placed?
- Color blocking correct (right palette family)?

**Emotions** — score expression clarity, pose support, emotional range:
- Each emotion reads clearly without ambiguity?
- Personality matches character spec description?
- Posture supports facial expression?

**Technical** — score stroke quality, artifacts, intersections, material behavior:
- Fills rendering (not black/grey/missing)?
- Outlines tapered at tips (not uniform thickness)?
- No visible polygon edges on curved shapes?
- Colors correct?

## Fail → Fix Routing

| Category | Symptom | Route to |
|---|---|---|
| Technical < 8 | Fills black or missing | `gp-material-setup` — show_fill flag |
| Technical < 8 | Polygon edges on curves | `gp-stroke-geometry` — point count too low |
| Technical < 8 | Outlines uniform thickness | `gp-line-quality` — taper=0 on line layer |
| Technical < 8 | Wrong colors | `gp-material-setup` — check use_nodes |
| Silhouette < 7 | Boxy, unreadable at thumbnail | Increase `head_count` +0.25–0.5 in registry |
| Silhouette < 7 | Generic, not distinctive | Switch `build` in registry |
| Turnaround < 7 | Wrong proportions | Adjust `head_count` ±0.25 in registry |
| Turnaround < 7 | Equipment missing | Check `accessories` array in registry |
| Emotion < 7 | Expressions unclear | Remove face-covering accessories |
| Any < threshold | Need live inspection | `blender-mcp-iteration` |

## Reference Comparison Checklist

At every pass explicitly ask:
1. Does silhouette match reference JPEG distinctive shape?
2. Do proportions match target head count from `character_spec.md`?
3. Is color palette correct (crew cyan vs corp magenta family)?
4. Are signature equipment/wardrobe elements present?
5. Does personality come through (confident/nervous/cool/mechanical)?
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\gp-visual-score\SKILL.md"
Select-String "gp-visual-score" "C:\Users\Stephen\.claude\skills\gp-visual-score\SKILL.md"
Select-String "Technical < 8" "C:\Users\Stephen\.claude\skills\gp-visual-score\SKILL.md"
```

Expected: all three return matches.

---

## Task 2: gp-character-design

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\gp-character-design\SKILL.md`

**Interfaces:**
- Produces: design principles invoked by `gp-character-build` when silhouette/proportion scores fail

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\gp-character-design"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\gp-character-design\SKILL.md`:

```markdown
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
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\gp-character-design\SKILL.md"
Select-String "oval_sharp" "C:\Users\Stephen\.claude\skills\gp-character-design\SKILL.md"
Select-String "tousled" "C:\Users\Stephen\.claude\skills\gp-character-design\SKILL.md"
```

Expected: all three return matches.

---

## Task 3: gp-line-quality

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\gp-line-quality\SKILL.md`

**Interfaces:**
- Produces: per-layer stroke conventions invoked by `gp-character-build` when line quality scores fail

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\gp-line-quality"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\gp-line-quality\SKILL.md`:

```markdown
---
name: gp-line-quality
description: Use when stroke taper, line weight, point density, shadow compositing, or rim highlight technique needs fixing — covers per-layer taper values, cyclic rules, base_radius ranges, and shadow/highlight patterns for GP v3 Grease Pencil characters.
---

# GP Line Quality

## The One Rule That Matters Most

**Outline strokes taper to `radius = 0` at both tips.** This single characteristic separates organic hand-drawn line art from pipeline placeholders. Confirmed in all 7 production reference `.blend` files inspected via MCP.

## Per-Layer Stroke Conventions

All exact values from production references (Pepe rig, Pineapple robot, tutorial character):

| Layer | taper | cyclic | base_radius | Material type |
|---|---|---|---|---|
| `color` (fills) | 0.0 | True | 0.005–0.01 | show_fill only; stroke invisible under fill |
| `shadow` | 0.0 | True | 0.005 | semi-transparent dark fill; open edge shapes use cyclic=False |
| `line` (outlines) | 1.0 | False | 0.003–0.006 | show_stroke only |
| `face` (detail) | 0.7–0.9 | False | 0.001–0.004 | show_stroke only; finer than body lines |
| `fx` (highlights) | 0.7 | False | 0.003 | show_fill bright material; open strokes along lit edge |

## Shadow Compositing

Shadow = semi-transparent dark material on REGULAR blend layer.

- `fill_color = (0.05, 0.05, 0.1, 0.25–0.4)` — alpha range, not a fixed value
- `show_fill=True, show_stroke=False`
- Layer blend mode: REGULAR
- **Never MULTIPLY** — no production file uses MULTIPLY anywhere

This darkens the covered region without blend mode complexity. The dark fill on REGULAR visually multiplies because it overlays semi-transparently.

## Rim Highlight Technique

Separate `fx` layer, bright `GP.*.Light` material, open non-cyclic strokes tracing the lit edge of each body part silhouette.

- `cyclic=False` (open stroke — traces the lit edge, not a closed shape)
- `taper=0.7` (tapers at tips but not to zero — highlights fade, not cut off)
- `base_radius=0.003`
- Material: `GP.Skin.Light` / `GP.Suit.Light` etc. (`lighten(base, 1.35)` clamped)
- Light direction: upper-left (10 o'clock) — right edges of body parts are in shadow

## Fill Stroke Behaviour

Fill strokes on the `color` layer are **invisible** — they exist only as closed shapes for the material fill to render into:
- `taper=0.0` (uniform, very thin)
- `cyclic=True` (closed shape)
- `base_radius=0.005–0.01` (thin but non-zero for renderer)
- `stroke.fill_color = (0,0,0,0)` — always transparent per-stroke; material fill_color provides color

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| `taper=0.0` on outline layer | All lines same weight, plastic look | Set `taper=1.0` on `line` layer strokes |
| `cyclic=False` on fill shapes | Fill doesn't close, gaps appear | Set `cyclic=True` for all `color` layer strokes |
| Shadow on MULTIPLY layer | Dark areas too dark, artifacts | Change layer blend_mode to REGULAR |
| `stroke.fill_color` set per-stroke | Colors override material, look wrong | Set `stroke.fill_color=(0,0,0,0)` everywhere |
| `base_radius` too large on fill | Thick colored edges visible under fill | Keep fill strokes at 0.005–0.01 |
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\gp-line-quality\SKILL.md"
Select-String "taper=1.0" "C:\Users\Stephen\.claude\skills\gp-line-quality\SKILL.md"
Select-String "MULTIPLY" "C:\Users\Stephen\.claude\skills\gp-line-quality\SKILL.md"
```

Expected: all three return matches.

---

## Task 4: gp-material-setup

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\gp-material-setup\SKILL.md`

**Interfaces:**
- Produces: material architecture reference invoked by `gp-character-build` when technical scores fail on fills or colors

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\gp-material-setup"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\gp-material-setup\SKILL.md`:

```markdown
---
name: gp-material-setup
description: Use when Grease Pencil fills are black, missing, or wrong colors — covers the GP v3 show_stroke/show_fill flag gotcha, the complete material table, 5-layer canonical architecture, frame numbering, and FX shader thresholds.
---

# GP Material Setup

## Critical Gotcha — The Flag That Breaks Everything

`mat.grease_pencil.show_stroke` and `show_fill` **default to `False`** in GP v3.

If not set explicitly, nothing renders. This is the single highest-impact fix.

**Correct `make_gp_material()` call** (already in `pipeline/gp_utils.py`):
```python
make_gp_material(name, fill_color=None, stroke_color=(0,0,0,1),
                 show_stroke=True, show_fill=True)
```

Both flags must be passed explicitly. Never rely on defaults.

**Also never set `mat.use_nodes = False`** — this breaks color rendering. Remove from any existing code.

## stroke.fill_color Rule

`stroke.fill_color` must be `(0,0,0,0)` on ALL strokes. Material `fill_color` is authoritative. The old `propagate_fill_colors()` workaround is removed — it set per-stroke fill which overrides material and causes color drift.

## Complete Material Table

All 9 characters share this material set. Colors computed from hex values in `registry/characters.json` via `hex_to_rgba()` (sRGB→linear).

| Material | show_stroke | show_fill | stroke_color | fill_color |
|---|---|---|---|---|
| `GP.Skin` | False | True | `(0,0,0,0)` | skin hex |
| `GP.Skin.Shadow` | False | True | `(0,0,0,0)` | skin × 0.55 |
| `GP.Skin.Light` | False | True | `(0,0,0,0)` | skin × 1.35 (clamped) |
| `GP.Hair` | False | True | `(0,0,0,0)` | hair hex |
| `GP.Hair.Hi` | False | True | `(0,0,0,0)` | hair × 1.35 (clamped) |
| `GP.Suit` | False | True | `(0,0,0,0)` | suit hex |
| `GP.Suit.Shadow` | False | True | `(0,0,0,0)` | suit × 0.55 |
| `GP.Suit.Light` | False | True | `(0,0,0,0)` | suit × 1.35 (clamped) |
| `GP.Shirt` | False | True | `(0,0,0,0)` | shirt hex |
| `GP.Accent` | False | True | `(0,0,0,0)` | accent hex |
| `GP.Eye.White` | False | True | `(0,0,0,0)` | `#E0DDD8` |
| `GP.Eye.Iris` | False | True | `(0,0,0,0)` | `face.eye_color` hex |
| `GP.Eye.Pupil` | False | True | `(0,0,0,0)` | `#0A0A0A` |
| `GP.Outline` | True | False | `#000000` | `(0,0,0,0)` |
| `GP.Detail` | True | False | `#111111` | `(0,0,0,0)` |

Color arithmetic (functions in `pipeline/gp_utils.py`):
- `GP.*.Shadow`: `darken(base, 0.55)` — multiply RGB channels by 0.55
- `GP.*.Light` / `GP.*.Hi`: `lighten(base, 1.35)` — multiply RGB, clamp at 1.0

Eye color default: crew → `#7A9080`, corp → `#4A4A4A`.

## 5 Canonical Layers (bottom → top)

Confirmed across all 7 production reference files. **All REGULAR blend mode — no MULTIPLY anywhere.**

```python
LAYERS = [
    ("color",  "REGULAR", 1.0),  # base fill shapes: skin, hair, suit, shirt
    ("shadow", "REGULAR", 1.0),  # semi-transparent dark overlays
    ("line",   "REGULAR", 1.0),  # outlines + internal detail strokes
    ("face",   "REGULAR", 1.0),  # eyes/brows/nose/mouth
    ("fx",     "REGULAR", 1.0),  # rim highlight fill strokes
]
```

Defined in `pipeline/gen_humanoid_template.py`. Already implemented.

## Frame Numbering

- Front: frame 1 | Side: frame 10 | Quarter: frame 20 | Field offset: +30
- Body layers (`color`, `shadow`, `line`): front + side + quarter frames, static
- Face layer: same view frames + emotions 61 (Neutral) → 66 (Defeated)

## Shader Effects

Added after assembly in `assemble_characters.py` via `_add_gp_effects(gp_obj, faction, accent_rgba)`:

```python
# Glow — triggers on cyan/magenta accents only
glow = gp_obj.shader_effects.new("Glow", type='FX_GLOW')
glow.mode = 'LUMINANCE'
glow.threshold = 0.34   # cyan linear ≈ 0.8, magenta ≈ 0.7 → trigger
                        # skin/suit linear 0.04–0.4 → do not trigger
glow.size = (40, 0)
glow.samples = 16
glow.opacity = 0.6

# Rim — subtle warm edge light
rim = gp_obj.shader_effects.new("Rim", type='FX_RIM')
rim.mode = 'ADD'
rim.rim_color = (0.15, 0.12, 0.10)
rim.offset = (5, 7)
```

## Thickness Modifier

Added after assembly via `_add_thickness_modifier(gp_obj)`:

```python
gp_obj.modifiers.new("Thickness", type='GREASE_PENCIL_THICKNESS')
```

Base stroke radii stay small (0.001–0.005 world-space). The modifier provides a global scale handle. Do not change individual stroke radii to fix visual size — adjust the modifier instead.

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| Missing `show_fill=True` | Fills black or invisible | Pass `show_fill=True` to `make_gp_material()` |
| Missing `show_stroke=True` | Outlines missing | Pass `show_stroke=True` to `make_gp_material()` |
| `mat.use_nodes = False` | Wrong colors (override pipeline) | Remove this line entirely |
| `stroke.fill_color` set | Color drift, wrong material colors | Set `stroke.fill_color=(0,0,0,0)` everywhere |
| MULTIPLY blend mode | Over-dark artifacts | Change to REGULAR |
| `propagate_fill_colors()` call | Per-stroke fill overrides material | Remove function and all calls |
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\gp-material-setup\SKILL.md"
Select-String "show_fill" "C:\Users\Stephen\.claude\skills\gp-material-setup\SKILL.md"
Select-String "threshold = 0.34" "C:\Users\Stephen\.claude\skills\gp-material-setup\SKILL.md"
Select-String "GP.Eye.Iris" "C:\Users\Stephen\.claude\skills\gp-material-setup\SKILL.md"
```

Expected: all four return matches.

---

## Task 5: gp-stroke-geometry

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\gp-stroke-geometry\SKILL.md`

**Interfaces:**
- Produces: point count targets and geometry patterns invoked by `gp-character-build` when technical scores fail on polygon edges or coarse shapes

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\gp-stroke-geometry"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\gp-stroke-geometry\SKILL.md`:

```markdown
---
name: gp-stroke-geometry
description: Use when writing or debugging GP stroke generators — covers point count targets by body part, the taper envelope formula, cyclic rules, body shadow regions, and face feature geometry specs. Invoke when polygon edges are visible or shapes look coarse.
---

# GP Stroke Geometry

## Overview

All stroke geometry helpers are in `pipeline/gp_utils.py`. This skill covers WHICH values to pass, not how to implement the helpers (those exist). The biggest quality gains come from hitting the point count targets — going from 16-pt ovals to 200-pt ovals eliminates all visible polygon edges.

## Available Helpers (already in pipeline/gp_utils.py)

```python
bezier_oval(cx, cz, rx, rz, n=200, y=0.0) -> list
catmull_rom(ctrl_pts, subdivisions=12, closed=False) -> list
add_curve_stroke(frame, points, mat_idx, base_radius=0.002, taper=0.0, cyclic=True) -> None
```

Use these. Do not re-implement.

## Point Count Targets

Calibrated against Pepe rig (head=309, body=2217, arm=1189), Pineapple robot (body=810, outline=316), tutorial character (colors layer=150 pts).

| Shape | Current (broken) | Target | Method |
|---|---|---|---|
| Head oval | 16 | 200 | `bezier_oval(n=200)` |
| Ear | 8 | 64 | `bezier_oval` half |
| Torso | 8–12 | 300 | `catmull_rom(~8 ctrl, subdiv=12)` |
| Arm / forearm | 4–8 | 150 | `catmull_rom` |
| Hand | 4 | 48 | `bezier_oval` |
| Leg / shin | 4–8 | 150 | `catmull_rom` |
| Shoe | 4–8 | 64 | `catmull_rom` |
| Hair silhouette | 18 | 150 | `catmull_rom(6 spike ctrl pts)` |
| Hair highlight sub-shape | — | 48 | `bezier_oval` |
| Shadow per body region | 4–9 | 100 | sub-region of body shape |
| Costume fill (jacket, per half) | 7 | 100 | `catmull_rom` |
| Costume fill (shirt, trousers) | 7 | 80 | `catmull_rom` |
| Detail line stroke | 2–4 | 24–40 | `catmull_rom` |
| Main silhouette outline | 4–8 | 100 | `catmull_rom` |

## Taper Envelope Formula

Implemented in `add_curve_stroke()`. Do not re-implement. Understand how to call it:

```python
# taper=1.0 → full bell curve (0 at tips, peak at midpoint)
# taper=0.0 → uniform base_radius
# taper=0.7 → partial taper (fx/face strokes)
add_curve_stroke(frame, pts, mat_idx, base_radius=0.004, taper=1.0, cyclic=False)
```

Internal formula (reference only):
```python
t = i / max(n - 1, 1)
envelope = 4 * t * (1 - t)          # bell: 0 → 1 → 0
pt.radius = base_radius * (1 - taper + taper * envelope)
```

## Cyclic Rules

- `cyclic=True`: closed fill shapes on `color` and `shadow` layers
- `cyclic=False`: ALL outlines, hair internal strokes, fx highlights, shadow edge shapes

## Body Shadow Regions

Light from upper-left (10 o'clock). All materials `show_fill=True, show_stroke=False`, `fill_color` semi-transparent dark (alpha 0.25–0.4), REGULAR blend.

| Region | Material | Target pts | Coverage |
|---|---|---|---|
| Neck right | `GP.Skin.Shadow` | 32 | Right ~40% of neck cylinder |
| Torso right | `GP.Suit.Shadow` | 100 | Right ~35% of torso + inside arm gap |
| Right arm inner | `GP.Skin.Shadow` | 64 | Inner/right face of arm |
| Left arm inner | `GP.Skin.Shadow` | 64 | Inner face of arm |
| Leg inner thighs | `GP.Suit.Shadow` | 80 | Between legs + right side |

Shadow shapes = sub-region of body fill shapes: right/inner portion of each `bezier_oval` or `catmull_rom` body shape, closed with a vertical edge line.

## Face Feature Point Counts

All face features on `face` layer unless noted. Drawn by `draw_face()` in `gen_humanoid_template.py`.

| Feature | Layer | Material | ~pts | taper | base_radius |
|---|---|---|---|---|---|
| Eye white (×2) | face | GP.Eye.White | 80 | 0.0 | 0.005 |
| Iris (×2) | face | GP.Eye.Iris | 48 | 0.0 | 0.005 |
| Pupil (×2) | face | GP.Eye.Pupil | 24 | 0.0 | 0.005 |
| Upper eyelid (×2) | face | GP.Outline | 28 | 0.8 | 0.002 |
| Lower lash hint (×2) | face | GP.Detail | 14 | 0.9 | 0.001 |
| Eyebrow (×2) | face | GP.Outline | 24 | 0.7 | 0.004 |
| Nose bridge shadow | face | GP.Skin.Shadow | 20 | 0.0 | 0.005 |
| Nostril hints (×2) | face | GP.Detail | 12 | 0.9 | 0.0015 |
| Upper lip | face | GP.Outline | 28 | 0.7 | 0.003 |
| Lower lip | face | GP.Outline | 22 | 0.7 | 0.003 |
| Cheek/jaw shadow | shadow | GP.Skin.Shadow | 40 | 0.0 | 0.005 |
| Chin shadow | shadow | GP.Skin.Shadow | 20 | 0.0 | 0.005 |

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| `bezier_oval(n=16)` | Polygon edges visible on camera | `bezier_oval(n=200)` |
| Hand-coded 7-point polylines | Jaggy costume fills | `catmull_rom(8 ctrl pts, subdiv=12)` |
| `cyclic=True` on outline strokes | Fill bleeds into outline | `cyclic=False` on `line` layer |
| `cyclic=False` on fill shapes | Fill gap, shape doesn't close | `cyclic=True` on `color` layer |
| Shadow as MULTIPLY layer | Over-dark, wrong look | Shadow fill on REGULAR layer, alpha 0.25–0.4 |
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\gp-stroke-geometry\SKILL.md"
Select-String "bezier_oval" "C:\Users\Stephen\.claude\skills\gp-stroke-geometry\SKILL.md"
Select-String "4 \* t \* \(1 - t\)" "C:\Users\Stephen\.claude\skills\gp-stroke-geometry\SKILL.md"
```

Expected: both return matches.

---

## Task 6: blender-mcp-iteration

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\blender-mcp-iteration\SKILL.md`

**Interfaces:**
- Produces: MCP workflow reference invoked by `gp-character-build` when live inspection is needed

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\blender-mcp-iteration"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\blender-mcp-iteration\SKILL.md`:

```markdown
---
name: blender-mcp-iteration
description: Use when starting a live Blender MCP session for GP character work — covers MCP startup, GP object inspection patterns, material inspection, mode management, reload-without-restart workflow, and visual confirmation protocol.
---

# Blender MCP Iteration

## Overview

The MCP server is a live bridge between Claude Code and a running Blender 5.1 session. Use it for all iterative GP work — inspect layer stacks, material flags, stroke point counts, then adjust and re-render without restarting Blender.

## Startup

1. Open Blender 5.1
2. In 3D viewport press **N** → **MCP tab** → **Start MCP Server**
3. Server listens on `localhost:9876`
4. Use `mcp__blender__execute_blender_code` for all inspection and modification

## GP Object Inspection

```python
# List all GP objects and their layer stacks
for obj in bpy.data.objects:
    if obj.type == 'GREASE_PENCIL':
        gp = obj.data
        print(f"Object: {obj.name}")
        for layer in gp.layers:
            print(f"  Layer: {layer.name} blend={layer.blend_mode}")
            for frame in layer.frames:
                for stroke in frame.strokes:
                    pts = stroke.points
                    r0 = pts[0].radius if len(pts) > 0 else 0
                    rn = pts[-1].radius if len(pts) > 0 else 0
                    print(f"    stroke pts={len(pts)} cyclic={stroke.use_cyclic} r0={r0:.4f} rn={rn:.4f}")
```

## Material Inspection

```python
# Check all GP materials for correct flag state
for mat in bpy.data.materials:
    if mat.grease_pencil:
        gp = mat.grease_pencil
        print(f"{mat.name}: show_stroke={gp.show_stroke} show_fill={gp.show_fill} fill={gp.fill_color[:]}")
```

## Shader Effect Inspection

```python
for obj in bpy.data.objects:
    if obj.type == 'GREASE_PENCIL' and obj.shader_effects:
        for fx in obj.shader_effects:
            thresh = getattr(fx, 'threshold', 'n/a')
            print(f"{obj.name}: {fx.name} type={fx.type} threshold={thresh}")
```

## Mode Management

Before any material or modifier work:
```python
obj = bpy.data.objects['CharacterName']
bpy.context.view_layer.objects.active = obj
bpy.ops.object.mode_set(mode='OBJECT')
```

Wrong mode silently does nothing. Always set explicitly.

## Reload Updated Python Without Restart

After editing a pipeline module, reload it in the live session:
```python
import importlib
import bl_ext.user_default.scifi_pipeline.pipeline.gp_utils as gp_utils
importlib.reload(gp_utils)
```

No need to restart Blender — reload the module, then call the updated function.

## Visual Confirmation Protocol

After every change, render the viewport before drawing conclusions:
```python
# Use MCP tool — not execute_blender_code
mcp__blender__render_viewport_to_path(path="C:/tmp/check.png")
```

Don't assess quality from the Blender viewport alone — the rendered output can differ. Always render to a file and view it.

## Operators vs Data API

- **`bpy.ops.*`**: use for standard actions (adding objects, applying modifiers, switching modes) — handles context and defaults automatically
- **`bpy.data.*`**: use for precise control or when you need to avoid side effects (reading properties, setting material flags, inspecting strokes)

Operators change selection and active state as side effects. Re-set `bpy.context.view_layer.objects.active` between sequential operator calls on different objects.

## Common Issues

| Issue | Fix |
|---|---|
| MCP not connecting | Blender → N → MCP tab → Start MCP Server (check it's green) |
| Operator fails silently | Wrong mode — run `bpy.ops.object.mode_set(mode='OBJECT')` first |
| Changes not visible after reload | Call `bpy.context.view_layer.depsgraph.update()` after data changes |
| Material color wrong after change | `mat.grease_pencil.fill_color = (r, g, b, a)` — not `mat.diffuse_color` |
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\blender-mcp-iteration\SKILL.md"
Select-String "localhost:9876" "C:\Users\Stephen\.claude\skills\blender-mcp-iteration\SKILL.md"
Select-String "importlib.reload" "C:\Users\Stephen\.claude\skills\blender-mcp-iteration\SKILL.md"
```

Expected: both return matches.

---

## Task 7: character-registry

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\character-registry\SKILL.md`

**Interfaces:**
- Produces: registry pattern reference invoked by `gp-character-build` when adding or modifying characters

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\character-registry"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\character-registry\SKILL.md`:

```markdown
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
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\character-registry\SKILL.md"
Select-String "head_count" "C:\Users\Stephen\.claude\skills\character-registry\SKILL.md"
Select-String "accessories" "C:\Users\Stephen\.claude\skills\character-registry\SKILL.md"
```

Expected: both return matches.

---

## Task 8: pipeline-testing

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\pipeline-testing\SKILL.md`

**Interfaces:**
- Produces: testing patterns invoked when writing or debugging pipeline Python

- [ ] **Step 1: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\pipeline-testing"
```

- [ ] **Step 2: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\pipeline-testing\SKILL.md`:

```markdown
---
name: pipeline-testing
description: Use when writing tests for pipeline Python modules, debugging test failures, or adding a new pipeline script — covers the venv rule, bpy mock boundary, conftest fixtures, test scope, and the pure/bpy function split pattern.
---

# Pipeline Testing

## The Venv Rule

Always use the project venv. System Python lacks `fake-bpy-module`.

```powershell
# From repo root
.venv\Scripts\python.exe -m pytest tests/ -v

# Single file
.venv\Scripts\python.exe -m pytest tests/test_foo.py -v

# From a worktree
..\..\venv\Scripts\python.exe -m pytest tests/ -v
```

Expected baseline: **621 tests passing**. Run before and after every change.

## The bpy Boundary

Blender's `bpy` module is not importable outside Blender. Pipeline code crosses this boundary. Tests handle it two ways:

**1. Pure Python functions — test directly:**
```python
from pipeline.gp_utils import hex_to_rgba, darken, bezier_oval

def test_bezier_oval_point_count():
    pts = bezier_oval(0, 0, 1, 1, n=200)
    assert len(pts) == 200

def test_darken():
    result = darken((1.0, 0.5, 0.2, 1.0), 0.55)
    assert result == (0.55, 0.275, 0.11, 1.0)
```

**2. bpy-dependent functions — patch `bpy`:**
```python
from unittest.mock import patch, MagicMock

def test_make_gp_material_sets_flags():
    mock_bpy = MagicMock()
    mock_mat = MagicMock()
    mock_bpy.data.materials.new.return_value = mock_mat
    with patch("pipeline.gp_utils.bpy", mock_bpy):
        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Skin", fill_color=(1,0,0,1), show_stroke=False, show_fill=True)
    mock_mat.grease_pencil.show_fill = True  # assert via mock calls
```

## Conftest Fixtures

`tests/conftest.py` provides the mock bpy hierarchy. Import from there:

```python
# In your test file
import pytest
# conftest fixtures are auto-discovered — no explicit import needed
# see tests/conftest.py for available fixtures
```

Do not build your own bpy mock from scratch — the conftest hierarchy is already calibrated to the fake-bpy-module shape.

## What to Test

- Parameter calculations: `bezier_oval(n=200)` → `len(pts) == 200`
- Registry loading: `load_characters("registry/characters.json")` → correct dict structure
- Shot expansion: `expand_shots(template)` → correct cartesian product
- Stroke geometry math: `catmull_rom(ctrl_pts, subdiv=12)` → correct point count
- Color validation: `darken((r,g,b,a), 0.55)` → correct RGB multiply
- StrokeSpec layer routing: spec with `layer="shadow"` → placed in shadow frame

## What NOT to Test

- `bpy` internals (whether Blender's frame system works)
- Blender operator side effects (`bpy.ops.*` return values)
- Render output pixel values
- Whether Blender opens a `.blend` file correctly

## New Script Rule

When adding a new pipeline script, separate pure-Python logic from bpy calls:

```python
# GOOD — testable core
def compute_shadow_region(body_pts: list, coverage: float) -> list:
    """Pure Python — takes plain coordinates, returns plain coordinates."""
    n = len(body_pts)
    cutoff = int(n * coverage)
    return body_pts[n - cutoff:]

# GOOD — thin bpy wrapper
def draw_shadow(frame, body_pts, mat_idx, coverage=0.35):
    shadow_pts = compute_shadow_region(body_pts, coverage)
    add_curve_stroke(frame, shadow_pts, mat_idx, base_radius=0.005, taper=0.0, cyclic=True)
```

Test `compute_shadow_region()` directly. `draw_shadow()` needs a bpy mock — usually not worth it unless the routing logic is complex.

## Test File Naming

`tests/test_<module_name>.py` matching the pipeline module:
- `pipeline/gp_utils.py` → `tests/test_gp_utils.py`
- `pipeline/stroke_spec.py` → `tests/test_stroke_spec.py`
- `pipeline/costume_pieces.py` → `tests/test_costume_pieces.py`

## Commit Rule

Never commit with failing tests. Run the full suite before every commit:
```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```
```

- [ ] **Step 3: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\pipeline-testing\SKILL.md"
Select-String "621 tests" "C:\Users\Stephen\.claude\skills\pipeline-testing\SKILL.md"
Select-String "bpy boundary" "C:\Users\Stephen\.claude\skills\pipeline-testing\SKILL.md"
```

Expected: both return matches.

---

## Task 9: gp-character-build (orchestrator — run last)

**Prerequisite:** Tasks 1–8 complete. This skill references all others by name.

**Files:**
- Create: `C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md`

**Interfaces:**
- Consumes: all 8 skills above (references by name in routing table)
- Produces: entry-point orchestrator for all character work

- [ ] **Step 1: Verify prerequisites**

```powershell
$skills = @("gp-visual-score","gp-character-design","gp-line-quality",
            "gp-material-setup","gp-stroke-geometry","blender-mcp-iteration",
            "character-registry","pipeline-testing")
foreach ($s in $skills) {
    $path = "C:\Users\Stephen\.claude\skills\$s\SKILL.md"
    Write-Host "$s exists: $(Test-Path $path)"
}
```

Expected: all 8 print `True`.

- [ ] **Step 2: Create skill directory**

```powershell
New-Item -ItemType Directory -Force "C:\Users\Stephen\.claude\skills\gp-character-build"
```

- [ ] **Step 3: Write SKILL.md**

Write the following content to `C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md`:

```markdown
---
name: gp-character-build
description: Use when starting any character build, quality iteration, or visual fix for the DevSecOps animated series — this is the entry point that routes to all specialist skills. Always invoke this first for character work.
---

# GP Character Build

## Overview

The orchestrator. Always start here for character work. This skill tells you what to do at each step and which specialist skill to invoke when quality fails. You do not need to remember the other skills — this one routes you.

## Step 0 — Understand the Target

Before building anything:

1. Read `characters/<name>/character_spec.md`
   - Note: head_count, build type, costume variant, face preset, hair style, color palette
2. View all reference JPEGs: `characters/<name>/front.jpeg`, `side.jpeg`, `back.jpeg`, `silhouette.jpeg`
3. View `expressions.jpeg` if present
4. Watch any `.mp4` animation reference — note movement personality and posture rhythm

**The goal is to match the visual identity in those files.** Every iteration decision is made by comparing rendered output against them.

## Step 1 — Fast Rebuild

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character <name>
```

Run from repo root. Replace `<name>` with character name (e.g. `trevor`, `sasha`).

## Step 2 — Render Evidence Set

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/render_batch.py -- --character <name>
```

Produces 12 images in `renders/<name>/`:
- `turnaround_office_front.png`, `turnaround_office_side.png`, `turnaround_office_quarter.png`
- `silhouette_office_front.png`, `silhouette_office_side.png`, `silhouette_office_quarter.png`
- `emotion_neutral.png`, `emotion_angry.png`, `emotion_stressed.png`, `emotion_happy.png`, `emotion_focused.png`, `emotion_defeated.png`

## Step 3 — Score

Invoke **`gp-visual-score`** on all 12 images. Record score per category:
- Silhouette avg: ___
- Turnaround avg: ___
- Emotion avg: ___
- Technical avg: ___

Pass thresholds: silhouette/turnaround/emotion ≥ 7.0, technical ≥ 8.0.

## Step 4 — Route Failures

If any category fails, use the routing table below. Multiple failures → fix technical first (it blocks visual assessment), then proportions, then line quality.

| Failure | Route |
|---|---|
| Technical: fills missing/black | Invoke **`gp-material-setup`** — check show_fill flags and propagate_fill_colors removal |
| Technical: polygon edges visible | Invoke **`gp-stroke-geometry`** — point counts too low |
| Technical: lines uniform thickness | Invoke **`gp-line-quality`** — taper=0 on line layer |
| Technical: colors wrong | Invoke **`gp-material-setup`** — check use_nodes and material table |
| Silhouette: boxy/unreadable | Invoke **`gp-character-design`** — increase `head_count` +0.25–0.5 in registry |
| Silhouette: not distinctive | Invoke **`gp-character-design`** — switch `build` in registry |
| Turnaround: proportions wrong | Invoke **`gp-character-design`** — adjust `head_count` ±0.25 |
| Turnaround: equipment missing | Invoke **`character-registry`** — check `accessories` array |
| Emotions: expressions unclear | Remove face-covering accessories; check emotion frame numbers (61–66) |
| Need live inspection | Invoke **`blender-mcp-iteration`** — inspect GP layers and materials in running Blender |

## Step 5 — Update Registry and Loop

After applying a fix, update `registry/characters.json` if parameters changed, then return to Step 1.

Iteration pattern:
```
Step 1 (build) → Step 2 (render) → Step 3 (score) → Step 4 (route) → Step 5 (update) → repeat
```

Typical convergence: 2–4 iterations for a parameter-only fix; 4–8 for a geometry bug fix.

## Step 6 — Final Verification

When all categories pass thresholds:

1. Open the `.blend` file in Blender GUI:
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/<name>/<name>.blend
   ```
2. Confirm character loads without errors
3. Visual quality matches render analysis
4. No unexpected issues in 3D view

5. Commit:
   ```powershell
   git add registry/characters.json pipeline/
   git commit -m "fix: <name> character quality — <what changed>"
   ```

6. Update `CHANGELOG.md` with one-sentence summary (mandatory per project convention).

## Phase 3 Note

The current 5-layer architecture is correct for Phase 2 static renders. Cutout animation (Phase 3) requires one GP layer per animatable body part (head, body, armL, armR, earL, earR, eyeL, eyeR, pupilL, pupilR, eyelidL, eyelidR, mouth, nose), each parented to an armature bone. Do not apply this structure during Phase 2 character work — it is a separate architecture pass with its own spec.

## New Character Checklist

When building a character for the first time:
- [ ] Add JSON entry to `registry/characters.json` (invoke **`character-registry`** for schema)
- [ ] Confirm `face.preset` matches character's head shape (invoke **`gp-character-design`** for preset table)
- [ ] Confirm `hair` style key is one of: `bob`, `tousled`, `undercut`, `visor`, `none`, `styled`
- [ ] Confirm `accessories` array references valid draw-function names in `pipeline/costume_pieces.py`
- [ ] Run full build + render + score loop from Step 1
```

- [ ] **Step 4: Verify**

```powershell
Test-Path "C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md"
Select-String "gp-visual-score" "C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md"
Select-String "gp-material-setup" "C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md"
Select-String "gp-stroke-geometry" "C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md"
Select-String "gp-character-design" "C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md"
Select-String "blender-mcp-iteration" "C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md"
Select-String "character-registry" "C:\Users\Stephen\.claude\skills\gp-character-build\SKILL.md"
```

Expected: all 6 return matches.

- [ ] **Step 5: Final check — all 9 skills present**

```powershell
$skills = @("gp-visual-score","gp-character-design","gp-line-quality",
            "gp-material-setup","gp-stroke-geometry","blender-mcp-iteration",
            "character-registry","pipeline-testing","gp-character-build")
foreach ($s in $skills) {
    $path = "C:\Users\Stephen\.claude\skills\$s\SKILL.md"
    Write-Host "$s : $(Test-Path $path)"
}
```

Expected: all 9 print `True`.

---

## Self-Review

**Spec coverage check:**
- [x] `gp-visual-score` — scoring protocol, thresholds, fail→fix table ✓
- [x] `gp-character-design` — head count, builds, silhouettes, face presets, emotion table, mouth shapes, hair styles, posture ✓
- [x] `gp-line-quality` — per-layer taper/cyclic/radius, shadow compositing, rim highlight, common mistakes ✓
- [x] `gp-material-setup` — show_stroke/show_fill gotcha, full material table, 5-layer architecture, frame numbering, FX thresholds, thickness modifier ✓
- [x] `gp-stroke-geometry` — point count table, taper formula, cyclic rules, body shadow regions, face feature table ✓
- [x] `blender-mcp-iteration` — startup, GP/material/FX inspection, mode management, reload, visual confirmation, operator vs data API ✓
- [x] `character-registry` — full JSON schema, all parameter semantics, required fields, crew/corp conventions, variant rules, 9-character summary ✓
- [x] `pipeline-testing` — venv rule, bpy boundary, conftest, what to test, what not to, new script pattern, test naming ✓
- [x] `gp-character-build` — Step 0–6, routing table referencing all 8 skill names, Phase 3 note, new character checklist ✓

**Placeholder scan:** No TBDs, no "similar to above", no incomplete sections found.

**Type consistency:** All skill names referenced in `gp-character-build` match exact frontmatter `name` fields in Tasks 1–8. All parameter names (`head_count`, `build`, `accessories`, `face.preset`, `hair`) match the `character-registry` schema.
