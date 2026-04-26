# Phase 2: Procedural Character Generation Pipeline — Design Spec

**Date:** 2026-04-26
**Phase:** 2 — Procedural Asset Generation (Python + Blender headless)

---

## Goal

Generate all show-ready character assets procedurally using Python and Blender's headless mode. This tool is both the developer and the artist. A single entry-point command (`blender --background --python pipeline/build_all.py`) produces all `.blend` files, renders, and validation reports for all 9 characters.

---

## Scope

**In scope:**
- `characters/characters_registry.json` — extended with `gen` block per character
- `pipeline/gen_humanoid_template.py` — bmesh humanoid template generator
- `pipeline/gen_bot_template.py` — bmesh bot template generator
- `pipeline/gen_library.py` — procedural materials + VFX node groups
- `pipeline/gen_hair_library.py` — 5 hair geometry variants
- `pipeline/gen_props_library.py` — per-character prop meshes
- `pipeline/assemble_characters.py` — per-character assembler (calls Phase 1 operators + mesh variants)
- `pipeline/mesh_variants.py` — bmesh operations for build, hair, scale, accessories
- `pipeline/emotion_sculpts.py` — per-emotion vertex offset tables
- `pipeline/render_batch.py` — headless Blender render runner
- `pipeline/validate_colors.py` — dominant color extractor + ΔE validator
- `pipeline/build_all.py` — top-level orchestrator

**Out of scope:**
- Manual mesh sculpting or texture painting
- Scene `.blend` files (brutalist_office, legacy_maze, war_room) — Phase 3
- Animation loops (walk, run, action) — Phase 3
- Kitsu integration — Phase 3

---

## Architecture

Approach B — layered generation pipeline:

```
Layer 1: Template generators (5 scripts, run once)
         ↓
Layer 2: Character assembler (1 script, 9 iterations)
         ↓
Layer 3: Batch renderer + color validator
```

Each layer is independently executable. The registry JSON is the single source of truth throughout.

---

## Section 1: Data Layer

### Registry Extension

Each character entry in `characters/characters_registry.json` gains a `gen` block:

```json
"sasha": {
  "archetype": "humanoid",
  "faction": "crew",
  "palette": "crew_cyan",
  "colors": {"suit": "#2C2C2C", "undershirt": "#A2CFFE", "glow": "#00FFFF"},
  "gen": {
    "head_count": 5.5,
    "build": "athletic",
    "hair": "power_bob",
    "accessories": ["executive_tablet", "lapel_pin_cyan"],
    "silhouette": "clean_severe"
  }
}
```

**Humanoid `gen` block vocabulary:**

| Key | Valid values |
|---|---|
| `head_count` | float 4.5–6.0 (heads tall) |
| `build` | `"athletic"`, `"lean"`, `"stocky"`, `"heavy"` |
| `hair` | `"power_bob"`, `"buzzcut"`, `"braids"`, `"none"` |
| `accessories` | list of accessory IDs (see props library) |
| `silhouette` | `"clean_severe"`, `"relaxed"`, `"compact"`, `"imposing"` — validation label only, no mesh op |

**Bot `gen` block vocabulary:**

| Key | Valid values |
|---|---|
| `display_type` | `"crt_boxy"` |
| `wheel_base` | `"gyro_single"`, `"tank_quad"` |
| `antenna_style` | `"dual_bent"`, `"none"` |
| `detail_stickers` | boolean |

### `pipeline/gen_params.py`

Holds the translation layer: maps vocabulary strings to bmesh operation parameters. No bpy dependency — pure Python dicts. Acts as the contract between registry data and mesh generation functions.

---

## Section 2: Template Generators

All five scripts are invoked headlessly: `blender --background --python pipeline/<script>.py`

### `gen_humanoid_template.py` → `library/humanoid_template.blend`

**Mesh objects (bmesh):**

| Object | Description |
|---|---|
| `HUM.Head` | Subdivided UV sphere, 1.0 unit diameter |
| `HUM.Torso` | Box with shoulder taper, panel loop cuts |
| `HUM.ArmL / ArmR` | 3-segment cylinders: upper arm, forearm, mitten hand |
| `HUM.LegL / LegR` | 3-segment cylinders: thigh, shin, foot block |

**Armature — bone naming contract:**

```
spine → chest → neck → head
              → shoulder.L → upper_arm.L → forearm.L → hand.L → prop.L
              → shoulder.R → upper_arm.R → forearm.R → hand.R → prop.R
spine → thigh.L → shin.L → foot.L
      → thigh.R → shin.R → foot.R
```

**Shape keys on `HUM.Head`:** `Neutral` (Basis), `Angry`, `Stressed`, `Happy`, `Focused`, `Defeated` — all zero delta at template stage, filled by `emotion_sculpts.py` during assembly.

**Material slots:** `MAT.Suit`, `MAT.Skin`, `MAT.Hair`, `MAT.Accent`, `MAT.Glow` — placeholder Principled BSDF, overridden per character.

**Collection:** `HUM_Template`

---

### `gen_bot_template.py` → `library/bot_template.blend`

**Mesh objects (bmesh):**

| Object | Description |
|---|---|
| `BOT.Head` | CRT monitor box, inset front face (screen), beveled edges |
| `BOT.Screen` | Separate flat mesh inside head front face, emission shader |
| `BOT.Torso` | Server chassis box, loop-cut panel lines, chest window cutout |
| `BOT.ArmL / ArmR` | 3-segment hydraulic cylinders, rivet loops at joints, 3-finger claw |
| `BOT.Wheel` | Torus + inner ring |
| `BOT.Ant.Main / BOT.Ant.Bent` | Cylinder antennas on head top |

**Armature:**
```
torso → arm_upper.L → arm_lower.L → claw.L
      → arm_upper.R → arm_lower.R → claw.R
      → head_tilt
wheel_spin (independent root)
```

**Material slots:** `MAT.Chassis`, `MAT.Screen`, `MAT.Glow`, `MAT.Accent`

**Screen expression driver:** `BOT.Screen` emission color driven by custom property `screen_state` on the armature object:
- `0` → cyan smile `#00FFFF`
- `1` → cyan `?_?` (confused)
- `2` → red `XX` (error/anger) `#FF0000`

**Collection:** `BOT_Template`

---

### `gen_library.py` → `library/devsecops_library.blend`

**Materials (7):**

| Name | Description |
|---|---|
| `crew_suit` | Principled BSDF, dark base, roughness noise map for fabric weave |
| `crew_glow` | Emission + Principled mix, crew cyan `#00FFFF`, bloom-ready |
| `corp_suit` | Principled BSDF, charcoal base, higher specular for chrome reads |
| `corp_glow` | Emission, magenta `#FF0080` or crimson `#DC143C` per character |
| `skin_base` | Principled BSDF, subsurface scatter, neutral tone |
| `metal_worn` | Principled metallic, Voronoi + noise scratch mask on roughness |
| `plastic_worn` | Principled low-metallic, noise wear scratches |

**VFX node groups (2):**

| Name | Description |
|---|---|
| `data_steam_blue` | Animated point cloud: upward-drifting cyan particles, fade falloff, loops at frame 12 |
| `laser_grid_red` | Animated red emission grid planes with scan-line sweep driver |

---

### `gen_hair_library.py` → `library/hair_library.blend`

Five hair mesh variants as linked collections:

| ID | Description |
|---|---|
| `power_bob` | Symmetrical bob capping at jaw level, clean contour |
| `buzzcut` | Tight scalp cap, low vertex count |
| `braids` | Two braid cylinders descending from crown |
| `hood` | Fabric hood mesh (Lynx) — covers the head/hair slot only |
| `none` | Empty collection (bots, bald characters) |

---

### `gen_props_library.py` → `library/props_library.blend`

| Accessory ID | Description | Parent bone |
|---|---|---|
| `executive_tablet` | Thin bezel-less slab, emission screen face | `prop.R` |
| `lapel_pin_cyan` | Small disc, emission glow material | `chest` |
| `hoodie_overlay` | Fabric mesh over torso (Lynx) — separate from the `hood` hair mesh which covers the head | `chest` |
| `tool_belt` | Loop of utility pouches around waist | `spine` |
| `usb_tail` | Retractable cable from back panel (BOT) | `torso` |
| `cup_holder` | Side-mounted cylinder (Steve) | `torso` |

---

## Section 3: Character Assembler

**`pipeline/assemble_characters.py`** — iterates all 9 registry entries.

**Per-character sequence:**

1. Copy template `.blend` to `characters/{name}/{name}.blend`
2. Open file headlessly
3. Call Phase 1 operators in sequence:
   - `bpy.ops.wm.append` directly (not `CreateCharacterOperator`) — the assembler appends the template collection so mesh data is local and editable via bmesh. `CreateCharacterOperator` uses `link` (read-only library reference), which is correct for production scene files but not for generation.
   - `ApplyFactionPaletteOperator`
   - `BuildEmotionMapOperator`
   - `SetupSpriteCamerasOperator`
   - `LinkLibraryVFXOperator`
4. Apply `gen` block via `mesh_variants.py`:
   - `scale_to_head_count(armature, n)` — adjusts spine/leg scale
   - `apply_build_variant(mesh, build)` — reshapes torso/shoulder verts
   - `attach_hair_geometry(head_obj, style)` — appends from hair library
   - `attach_accessory(scene, acc_id)` — appends from props library, parents to bone
5. Apply emotion vertex offsets via `emotion_sculpts.py`:
   - Pre-computed offset tables (authored once per emotion, scale with head proportions)
   - Applied to each named shape key on `HUM.Head`
6. Override material colors: assign each `colors` hex value to the correct named material slot
7. Save file

**`pipeline/mesh_variants.py`** — bmesh operations, no bpy.ops dependency.

**`pipeline/emotion_sculpts.py`** — vertex offset tables for 6 emotions:

| Emotion | Key vertex operations |
|---|---|
| `Neutral` | Zero delta — Basis key, no sculpting applied |
| `Angry` | Brow inner corners down, outer brow raised, mouth corners down |
| `Stressed` | Brow inner corners raised and together, upper eyelids lowered |
| `Happy` | Mouth corners up, cheeks raised, slight brow lift |
| `Focused` | One brow slightly down, eyes narrowed, jaw set |
| `Defeated` | Brow outer corners down, mouth corners neutral-low, eyelids heavy |

---

## Section 4: Batch Renderer + Color Validator

### `pipeline/render_batch.py`

**Invocation:**
```bash
blender --background --python pipeline/render_batch.py -- --character sasha
blender --background --python pipeline/render_batch.py -- --all
```

**Render passes per character:**

| Pass | Camera | Count | Output |
|---|---|---|---|
| Turnaround | `{name}_front_cam`, `_side_cam`, `_quarter_cam` | 3 | `renders/{name}/turnaround_{angle}.png` |
| Silhouette | Same 3 cameras, flat black material override | 3 | `renders/{name}/silhouette_{angle}.png` |
| Emotion map | `{name}_front_cam` × 6 shape key states | 6 | `renders/{name}/emotion_{state}.png` |

**Render settings:**
- Engine: Eevee
- Resolution: 512×512
- Samples: 64
- Bloom: enabled
- Silhouette pass: temporary `MAT.Override` flat black applied via Python, removed post-render

---

### `pipeline/validate_colors.py`

Pure Python (no bpy). Dependencies: `Pillow`, `scikit-learn`.

**Per character:**
1. Load `renders/{name}/turnaround_front.png`
2. Mask out background pixels (pure white/black threshold)
3. K-means cluster remaining pixels into N=5 dominant colors
4. For each `colors` hex in registry, find closest cluster centroid in CIE Lab space
5. Compute ΔE distance — pass threshold: ΔE < 15

**Output:**
- `validation/{name}_report.json` — per-color pass/fail, ΔE value, closest cluster hex
- `validation/{name}_comparison.png` — render | registry swatches | cluster swatches side-by-side
- `validation/summary.json` — overall pass/fail per character

`build_all.py` exits with code 1 if `summary.json` contains any failure.

---

### `pipeline/build_all.py`

Top-level orchestrator. Runs all scripts in dependency order via `subprocess`:

```
1. gen_humanoid_template.py
2. gen_bot_template.py
3. gen_library.py
4. gen_hair_library.py
5. gen_props_library.py
6. assemble_characters.py
7. render_batch.py --all
8. validate_colors.py
```

Fails fast: if any step returns non-zero, orchestration stops and reports which step failed.

---

## File Structure

```
pipeline/
  gen_humanoid_template.py
  gen_bot_template.py
  gen_library.py
  gen_hair_library.py
  gen_props_library.py
  assemble_characters.py
  mesh_variants.py
  emotion_sculpts.py
  render_batch.py
  validate_colors.py
  build_all.py
  gen_params.py

library/            # gitignored — generated binaries
  humanoid_template.blend
  bot_template.blend
  devsecops_library.blend
  hair_library.blend
  props_library.blend

characters/{name}/
  {name}.blend      # gitignored — generated
  spec.md
  {mockup}.jpeg

renders/{name}/     # gitignored — generated
  turnaround_front.png
  turnaround_side.png
  turnaround_quarter.png
  silhouette_front.png
  silhouette_side.png
  silhouette_quarter.png
  emotion_neutral.png
  emotion_angry.png
  emotion_stressed.png
  emotion_happy.png
  emotion_focused.png
  emotion_defeated.png

validation/         # gitignored — generated
  {name}_report.json
  {name}_comparison.png
  summary.json
```

`.gitignore` additions: `library/*.blend`, `characters/**/*.blend`, `renders/`, `validation/`

---

## Registry `gen` Blocks — All 9 Characters

```json
"sasha":       { "head_count": 5.5, "build": "athletic",  "hair": "power_bob", "accessories": ["executive_tablet", "lapel_pin_cyan"], "silhouette": "clean_severe" }
"trevor":      { "head_count": 5.0, "build": "lean",      "hair": "buzzcut",   "accessories": ["tool_belt"],                          "silhouette": "relaxed" }
"neil":        { "head_count": 4.8, "build": "stocky",    "hair": "buzzcut",   "accessories": ["tool_belt"],                          "silhouette": "compact" }
"lynx":        { "head_count": 5.0, "build": "lean",      "hair": "hood",      "accessories": ["hoodie_overlay"],                     "silhouette": "relaxed" }
"steve":       { "display_type": "crt_boxy", "wheel_base": "gyro_single", "antenna_style": "dual_bent", "detail_stickers": true }
"enforcer":    { "head_count": 5.5, "build": "heavy",     "hair": "none",      "accessories": [],                                     "silhouette": "imposing" }
"cryptolocker":{ "display_type": "crt_boxy", "wheel_base": "tank_quad",   "antenna_style": "none",     "detail_stickers": false }
"syndicate":   { "head_count": 5.5, "build": "lean",      "hair": "none",      "accessories": [],                                     "silhouette": "clean_severe" }
"auditor":     { "head_count": 5.0, "build": "stocky",    "hair": "none",      "accessories": [],                                     "silhouette": "imposing" }
```

---

## Acceptance Criteria

Phase 2 is complete when all of the following pass:

1. `blender --background --python pipeline/build_all.py` exits with code 0
2. All 9 `characters/{name}/{name}.blend` files exist and open without errors in Blender 5.0
3. `validation/summary.json` shows all 9 characters passing (ΔE < 15 for all registry color entries)
4. All 108 render PNGs exist (12 per character × 9 characters)
5. Silhouette renders read clearly in flat black — human spot-check
6. All existing Phase 1 tests pass: `pytest tests/ -v`

---

## Dependencies

New additions to `requirements-dev.txt`: `Pillow`, `scikit-learn`

Pre-compiled `.whl` files for both added to `wheels/` for Blender's bundled Python.
