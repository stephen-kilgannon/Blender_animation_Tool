# Design: All 9 Characters to Reference Quality

**Date:** 2026-06-14  
**Goal:** All 9 characters render with correct colors, correct proportions, and costume quality matching their reference JPEGs. All render passes score silhouette/turnaround/emotion ≥ 7.0, technical ≥ 8.0.

---

## Qualities Derived from Examples

Six working Blender GP example files were rendered and inspected. Each reveals a distinct quality principle:

**`anim-grease_pencil_basics_tutorial`** — Shows same character with line art only (left) vs. line art + fills (right). Warm skin, brown hair, green shirt all render correctly with `use_nodes=True` + `gp.fill_color`. Confirms the two-layer structure (separate fill layer + line layer) is correct. This is our primary template.

**`anim-hero-p13`** — Action scene, multiple characters. Flat base color fills with semi-transparent dark shadow fills layered on top. Shows shadow layers need to be visible and tuned — not just present. Our pipeline already has `GP.Skin.Shadow` / `GP.Suit.Shadow` materials; this confirms they are the right approach but must actually read in the final render.

**`anim-walter-test_v12`** — Grey sketch-only monotone. No flat fills — form comes entirely from stroke density and line variation. Teaches **line weight**: strokes taper at ends and vary in thickness. Our uniform-width polylines look robotic by comparison. Outer silhouette strokes should be thicker than interior detail strokes.

**`cutout-rig-pepe`** — Flat fills rendering perfectly with only 349 strokes for a full rigged character. Teaches **stroke economy**: fewer, better-placed strokes produce a cleaner, more readable result than many approximate polygon outlines. Steve and Cryptolocker generators should follow this principle explicitly.

**`still-replicant`** — Red/blue semi-transparent fills used as stylized light and shadow volume. Shows coloured shadow layers (not just dark overlays) create depth efficiently. Reinforces shadow layer tuning importance.

**`still-sketch-2-demo`** — Pure anatomy linework study. Stroke pressure variation and taper create life in figure outlines. Reference for how body outline strokes should feel — not mechanical, slightly curved even on "straight" body segments.

### Four Principles These Examples Add to the Design

1. **Stroke shape IS the fill shape.** Pepe's head is a single oval stroke — the fill is exactly what the stroke encloses. There is no approximation. If a body part's stroke shape is wrong, the fill will be wrong. Adding more strokes does not fix a badly shaped stroke. Every body part stroke must be redesigned to match the reference silhouette precisely.

2. **One stroke per body part, in its own layer.** Pepe uses 15 layers (head, body, armL, armR, eyeL, eyeR, pupilL, pupilR, eyelidL, eyelidR, earL, earR, mouth, nose, bg) — each controlled by an armature bone for animation. Our current pipeline merges everything into one `color` layer. Splitting to per-part layers is required for animation and makes fills cleaner.

3. **Shadow layer must do visible work.** The Hero's `shadow` layer is clearly visible — faces and clothing have real depth. Shadow fills should be semi-transparent dark (alpha 0.35–0.5), clearly reading against the base fill. If shadows are invisible or too subtle, the character looks flat.

4. **Line weight variation**: The line layer uses heavier strokes on outer body silhouette edges and lighter strokes for interior costume details. All our strokes currently use similar widths — this is why the output looks mechanically uniform.

---

## Root Cause Analysis

### Fill Color Bug
Every working Blender 5.1 GP v3 example (`anim-grease_pencil_basics_tutorial.blend`, `anim-hero-p13.blend`, `cutout-rig-pepe-by-daniel-martinez-lara-pepeland.blend`) uses `mat.use_nodes = True` with `gp.fill_color` set. Our pipeline sets `mat.use_nodes = False`. This is the sole cause of the blue-gray rendering. The CDT workaround machinery built to compensate (`refresh_strokes_for_cdt`, `propagate_fill_colors`, `stroke.fill_id`) is unnecessary and should be removed.

### Shape Quality Gap
Current renders are blocky polygon approximations. The reference JPEGs are smooth illustrated characters. The costume piece geometry and body part stroke paths need improvement to match reference silhouettes and proportions.

### Non-Humanoid Characters
Steve (TV-headed robot on a wheel) and Cryptolocker (server cage on mechanical legs) cannot use the humanoid template. They need dedicated generators.

---

## Reference Files

| Character | References |
|-----------|-----------|
| Sasha | `characters/sasha/front.jpeg`, `side.jpeg`, `back.jpeg`, `silhouette.jpeg`, `expressions.jpeg` |
| Trevor | `characters/trevor/front.jpeg`, `side.jpeg`, `back.jpeg` |
| Neil | `characters/neil/front.jpeg`, `side.jpeg`, `back.jpeg` |
| Lynx | `characters/lynx/front.jpeg`, `side.jpeg`, `back.jpeg` |
| Steve | `characters/steve/front.jpeg` |
| Hacker | `characters/hacker/front.jpeg` |
| Auditor | `characters/auditor/front.jpeg` |
| Enforcer | `characters/enforcer/reference_mockup.jpeg` |
| Cryptolocker | `characters/cryptolocker/reference_mockup.jpeg` |
| Syndicate | `characters/syndicate/reference_mockup.jpeg` |

---

## Workstream A — Color Fix (Universal)

**Files changed:** `pipeline/gp_utils.py`, `pipeline/render_batch.py`, `pipeline/assemble_characters.py`

### Changes
1. Remove `mat.use_nodes = False` from `make_gp_material` in `gp_utils.py`. The default (`True`) is correct.
2. Remove `refresh_strokes_for_cdt` function from `gp_utils.py` (and its call in `render_batch.py` and `assemble_characters.py`).
3. Remove `propagate_fill_colors` function from `gp_utils.py` (and its call in `render_batch.py`).
4. Remove `stroke.fill_id` and `stroke.fill_color` setting — `gp.fill_color` on the material renders directly when `use_nodes=True`.
5. Full rebuild of all characters, verify warm skin / navy suit / distinct palette appear.

### Success Criterion
`renders/sasha/turnaround_office_front.png` shows warm tan skin and dark navy suit — visually distinct from each other.

---

## Workstream B — Human Character Tuning

Applies to: Sasha, Trevor, Neil, Lynx, Hacker, Auditor, Syndicate, Enforcer.

All costume piece geometry already exists in `pipeline/costume_pieces.py`. Work is:
1. Set correct `build` and `head_count` in `registry/characters.json` per character
2. Wire the correct costume pieces for each look
3. Score rendered output against reference JPEG
4. Adjust stroke geometry in `costume_pieces.py` / `gen_humanoid_template.py` until score ≥ 7.0

### Per-Character Summary

| Character | Build | Key Costume | Primary Gap |
|-----------|-------|-------------|-------------|
| Sasha | lean female | blazer, slim trousers, heeled shoes | Lapels, bob hair shape |
| Trevor | stocky male | leather jacket, ripped jeans, combat boots | Shoulder width, jacket bulk |
| Neil | lean male | hoodie, slim jeans, canvas shoes, thick glasses | Hoodie volume, glasses fit |
| Lynx | athletic male | hoodie, cargo trousers, tactical boots | Undercut hair, cargo pockets |
| Hacker | athletic male | tactical hoodie, cargo trousers, wrist devices | Wrist device costume piece (new — does not exist yet); **confirm whether hacker is one of the 9 or needs registry entry** |
| Auditor | average male | dress shirt, tie, wide trousers, wire glasses | Tie shape, shirt collar |
| Syndicate | lean female | dark power suit | Similar to Sasha, darker palette |
| Enforcer | athletic male | bodysuit, matte visor | Rigid posture, visor coverage |

### Layer Architecture Change (Required)
Current pipeline merges all fills into one `color` layer. Per the Pepe cutout example, each body part must move to its own named layer:

`head`, `hair`, `neck`, `torso`, `arm_l`, `arm_r`, `hand_l`, `hand_r`, `leg_l`, `leg_r`, `shoe_l`, `shoe_r`, `shadow`, `face`, `line`

This enables clean per-part fill shapes and future armature animation. The `gen_humanoid_template.py` layer creation logic must be updated to produce this structure.

### Iteration Loop (per character)
1. Open character in MCP (live Blender session)
2. For each body part: adjust stroke shape to match reference silhouette precisely
3. Check shadow layer visibility — adjust alpha if fills look flat
4. Check line weight — outer silhouette strokes should read heavier than interior detail
5. Render viewport via MCP, read image, score 0–10 against reference JPEG
6. Repeat until front view ≥ 7.0
7. Then side, quarter, emotions

---

## Workstream C — Non-Humanoid Characters

### Steve (TV Robot)
Reference: `characters/steve/front.jpeg` — retro TV head (CRT monitor with pixel face), rectangular metal box body, mechanical arms with claw hands, single large wheel base.

**New file:** `pipeline/gen_steve.py`

Structure:
- Head layer: rectangle with rounded screen bezel, antenna, pixel face (eyes + smile drawn as GP strokes)
- Body layer: tall metal box with panel lines, stickers (Security icons as simple GP shapes), power button
- Arms layer: segmented mechanical arms, claw grippers
- Wheel layer: large single tread wheel with tread pattern

Each body part is a separate GP layer (following the cutout rig pattern from `cutout-rig-pepe.blend`). Colors: beige/tan casing, cyan screen, metal grey body.

`assemble_characters.py` detects `"type": "robot"` in registry and calls `gen_steve` instead of the humanoid template.

### Cryptolocker
Reference: `characters/cryptolocker/reference_mockup.jpeg` — black safe/server box body with magenta `#FF00FF` encryption cage/lock, mechanical safe legs, magenta glowing elements.

**New file:** `pipeline/gen_cryptolocker.py`

Structure:
- Body: large rectangular safe/server box (black)
- Cage overlay: magenta lattice pattern on body surface
- Legs: short mechanical safe-door legs (2–3 per side)
- Glow: magenta accent on cage bars

`assemble_characters.py` detects `"type": "safe"` in registry and calls `gen_cryptolocker`.

---

## Workstream D — Final Quality Pass

After all characters pass front-view scoring:
1. Side view pass for all characters with side references
2. Quarter view pass
3. All emotion frames for characters with expression references (Sasha minimum)
4. Full headless render: `render_batch.py --all`
5. Read and score every output PNG against its reference
6. Commit once all characters pass thresholds

---

## Implementation Order

1. A: Color fix → rebuild all → confirm colors work  
2. B: Sasha first (most references, expressions) → Trevor → Neil → Lynx → Hacker → Auditor → Syndicate → Enforcer  
3. C: Steve → Cryptolocker (parallel if possible, independent generators)  
4. D: Full final render + scoring pass → commit

---

## Open Questions

- **Hacker character**: `characters/hacker/` exists with a reference JPEG but "hacker" is not in the 9-character CLAUDE.md list. Resolve before implementation: is Hacker the 10th character and needs a registry entry, or is it an alias for one of the existing 9?
- **Wrist device**: Hacker's wrist-mounted devices are not yet implemented in `costume_pieces.py`. Needs a new `draw_wrist_device` function.
- **Steve registry entry**: Currently shows no `build` or `costume` in `registry/characters.json`. Needs a `"type": "robot"` discriminator field so `assemble_characters.py` can route to `gen_steve.py`.
- **Cryptolocker registry entry**: Same — needs `"type": "safe"` discriminator.

---

## Out of Scope

- Scene assembly, shot rendering, animation clips
- Phase 3/4 pipeline work
- Characters not in `registry/characters.json`
