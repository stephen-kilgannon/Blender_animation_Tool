# Phase 2: Procedural Character Generation Pipeline — Design Spec

**Date:** 2026-04-26
**Phase:** 2 — Procedural Asset Generation (Grease Pencil 2D + headless Blender)
**Revision:** 2 — switched from 3D mesh/Eevee to Grease Pencil v3/Workbench to match the Crisp-Line Satirical Sci-Fi art style in the character mockups

---

## Goal

Generate all show-ready character assets procedurally using Python and Blender's headless mode. This tool is both the developer and the artist. A single entry-point command (`blender --background --python pipeline/build_all.py`) produces all Grease Pencil `.blend` files, renders, and validation reports for all 9 characters — matching the flat 2D illustrated look of the reference mockups.

---

## Art Style Contract

Sourced from `characters/sasha/spec.md` (applies to all characters):

- Outer contour stroke: **2.5pt solid black**
- Internal detail strokes: **1.0pt**
- Fill: flat colour, no gradients
- Glow elements: emission fill, no soft bloom
- Silhouette must read before interior detail

Grease Pencil v3 (Blender 4.3+ / 5.0) is the correct tool for this style. All character objects are GP objects, not mesh objects. Render engine: **Workbench** (fast, crisp GP output, consistent flat-colour rendering).

---

## Scope

**In scope:**
- `characters/characters_registry.json` — extended with `gen` block per character
- `pipeline/gen_humanoid_template.py` — GP humanoid template generator
- `pipeline/gen_bot_template.py` — GP bot template generator
- `pipeline/gen_library.py` — GP materials + VFX node groups
- `pipeline/gen_hair_library.py` — 5 GP hair stroke variants
- `pipeline/gen_props_library.py` — GP prop stroke variants
- `pipeline/gen_params.py` — vocabulary → stroke operation translation layer
- `pipeline/assemble_characters.py` — per-character assembler
- `pipeline/stroke_variants.py` — GP stroke point manipulation (build, scale, silhouette)
- `pipeline/emotion_frames.py` — per-emotion GP frame keyframe tables
- `pipeline/render_batch.py` — headless Blender render runner
- `pipeline/validate_colors.py` — dominant color extractor + ΔE validator
- `pipeline/build_all.py` — top-level orchestrator

**Out of scope:**
- 3D mesh geometry or Principled BSDF materials
- Scene `.blend` files (brutalist_office, legacy_maze, war_room) — Phase 3
- Animation loops (walk, run, action) — Phase 3
- Kitsu integration — Phase 3

---

## Architecture

Layered generation pipeline — unchanged from Revision 1:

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

Each character entry gains a `gen` block. The vocabulary describes visual attributes; `stroke_variants.py` translates them into GP stroke point operations.

**Humanoid example:**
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

**Humanoid `gen` vocabulary:**

| Key | Valid values |
|---|---|
| `head_count` | float 4.5–6.0 — scales body stroke points relative to head stroke group |
| `build` | `"athletic"`, `"lean"`, `"stocky"`, `"heavy"` — adjusts shoulder/hip stroke width ratio |
| `hair` | `"power_bob"`, `"buzzcut"`, `"braids"`, `"hood"`, `"none"` |
| `accessories` | list of accessory IDs (see props library) |
| `silhouette` | `"clean_severe"`, `"relaxed"`, `"compact"`, `"imposing"` — validation label, no stroke op |

**Bot `gen` vocabulary:**

| Key | Valid values |
|---|---|
| `display_type` | `"crt_boxy"` |
| `wheel_base` | `"gyro_single"`, `"tank_quad"` |
| `antenna_style` | `"dual_bent"`, `"none"` |
| `detail_stickers` | boolean |

### `pipeline/gen_params.py`

Pure Python dicts mapping vocabulary strings to stroke operation parameters (scale ratios, point offset vectors, layer slot names). No bpy dependency.

---

## Section 2: Template Generators

All five scripts are invoked headlessly: `blender --background --python pipeline/<script>.py`

All character objects are Grease Pencil v3 objects (`bpy.ops.object.grease_pencil_add`). Armature objects use the same bone naming contract as Revision 1 — GP supports armature deformation via the Armature modifier.

---

### `gen_humanoid_template.py` → `library/humanoid_template.blend`

**GP Object:** `HUM.GP`

**GP Layers (draw order bottom → top):**

| Layer name | Stroke type | Line weight | Purpose |
|---|---|---|---|
| `fill.suit` | Fill strokes | — | Suit/clothing flat colour zone |
| `fill.skin` | Fill strokes | — | Skin flat colour zone |
| `fill.hair` | Fill strokes | — | Hair flat colour zone |
| `fill.accent` | Fill strokes | — | Accent detail fills |
| `fill.glow` | Fill strokes, emission | — | Glow zones (lapel pin, terminal screens) |
| `detail` | Open strokes | 1.0pt | Internal fold lines, seams, tech detail |
| `outline` | Closed strokes | 2.5pt | Full outer contour |
| `face` | Open + fill strokes | 1.0pt | Face features — animated per emotion |

**Base silhouette geometry (stroke point arrays):**
- Head: circular closed stroke, 1.0 unit diameter
- Neck: two vertical strokes
- Torso: trapezoidal closed stroke, shoulder wider than hip
- Arms L/R: 3-segment polyline strokes (upper arm, forearm, hand mitten)
- Legs L/R: 3-segment polyline strokes (thigh, shin, foot block)

Body proportions default to 5 heads tall. `stroke_variants.py` scales from this base.

**GP Materials (6):**

| Name | Fill colour | Stroke colour | Stroke width |
|---|---|---|---|
| `GP.Suit` | faction primary (placeholder) | `#000000` | 2.5pt outer / 1.0pt inner |
| `GP.Skin` | neutral skin tone | `#000000` | 1.0pt |
| `GP.Hair` | neutral (overridden per character) | `#000000` | 1.0pt |
| `GP.Accent` | faction accent (placeholder) | `#000000` | 1.0pt |
| `GP.Glow` | faction glow (placeholder) | none | none |
| `GP.Outline` | none | `#000000` | 2.5pt |

**Armature — bone naming contract (same as Revision 1):**
```
spine → chest → neck → head
              → shoulder.L → upper_arm.L → forearm.L → hand.L → prop.L
              → shoulder.R → upper_arm.R → forearm.R → hand.R → prop.R
spine → thigh.L → shin.L → foot.L
      → thigh.R → shin.R → foot.R
```
GP armature deformation via Armature modifier, vertex groups assigned per layer zone.

**Emotion frames on `face` layer:**

| Frame | State |
|---|---|
| 1 | Neutral (base frame) |
| 2 | Angry |
| 3 | Stressed |
| 4 | Happy |
| 5 | Focused |
| 6 | Defeated |

All frames at zero delta at template stage. `emotion_frames.py` writes the stroke point offsets during assembly.

**Collection:** `HUM_Template`

---

### `gen_bot_template.py` → `library/bot_template.blend`

**GP Object:** `BOT.GP`

**GP Layers:**

| Layer name | Purpose |
|---|---|
| `fill.chassis` | Main body flat colour |
| `fill.screen` | CRT screen face — expression layer |
| `fill.glow` | Power core, eye glow |
| `fill.accent` | Sticker areas, detail fills |
| `detail` | Panel lines, rivets, wire bundles (1.0pt) |
| `outline` | Outer contour (2.5pt) |

**Base geometry:**
- Head: rectangular closed stroke (CRT monitor box), inset screen rectangle inside
- Torso: box with panel line detail strokes, chest window rectangle
- Arms L/R: 3-segment cylinder silhouettes → trapezoid strokes tapering to 3-finger claw
- Wheel: ellipse stroke at base
- Antennas: two short vertical strokes from head top

**Screen expression frames on `fill.screen` layer** (8-bit emoticon, no mouth/nose geometry):

| Frame | Expression | Fill pattern |
|---|---|---|
| 1 | Default smile | `^_^` stroke path in cyan |
| 2 | Confused | `?_?` stroke path + tilt offset |
| 3 | Sad | `._.' stroke path |
| 4 | Glitch | fragmented stroke points |
| 5 | Error/Anger | `X_X` stroke path, fill switches to red `#FF0000` |

**GP Materials:** `GP.Chassis`, `GP.Screen`, `GP.Glow`, `GP.Accent`, `GP.Outline`

**Armature:**
```
torso → arm_upper.L → arm_lower.L → claw.L
      → arm_upper.R → arm_lower.R → claw.R
      → head_tilt
wheel_spin (independent root)
```

**Collection:** `BOT_Template`

---

### `gen_library.py` → `library/devsecops_library.blend`

**GP Materials (shared across characters, linked into character files):**

| Name | Fill | Stroke | Notes |
|---|---|---|---|
| `crew_suit` | `#2C2C2C` dark charcoal | `#000000` | Fabric detail via 1.0pt internal strokes |
| `crew_glow` | `#00FFFF` cyan | none | Emission fill, glow focal points |
| `corp_suit` | `#1A1A1A` near-black | `#000000` | Polished — fewer detail strokes than crew |
| `corp_glow` | `#FF0080` magenta | none | Per character: enforcer uses `#FF0000` crimson |
| `skin_base` | `#F5CBA7` neutral | `#000000` | Used for all humanoid skin zones |
| `metal_worn` | `#A0A0A0` mid-grey | `#000000` | Steve chassis, bot parts |
| `plastic_worn` | `#C8B8A2` beige | `#000000` | Office-world objects, worn surfaces |

**VFX node groups (Geometry Nodes, used in scene files Phase 3):**

| Name | Description |
|---|---|
| `data_steam_blue` | Upward-drifting cyan point cloud, loops at frame 12 |
| `laser_grid_red` | Red emission grid planes with scan-line sweep |

*Note: VFX node groups are authored for Phase 3 scene files, included here so the library file is complete.*

---

### `gen_hair_library.py` → `library/hair_library.blend`

Each hair variant is a GP object with `outline` and `fill.hair` layers.

| ID | Description |
|---|---|
| `power_bob` | Symmetrical closed stroke capping at jaw level, clean contour (Sasha) |
| `buzzcut` | Tight scalp-hugging closed stroke, low point count (Trevor, Neil) |
| `braids` | Two elongated teardrop strokes descending from crown |
| `hood` | Fabric hood closed stroke covering head and neck — covers hair slot (Lynx head) |
| `none` | Empty GP object (bots, corp humanoids with no visible hair) |

---

### `gen_props_library.py` → `library/props_library.blend`

Each prop is a GP object appended during assembly and parented to the named bone.

| Accessory ID | Description | Parent bone |
|---|---|---|
| `executive_tablet` | Thin rectangle, emission screen fill, bezel outline strokes | `prop.R` |
| `lapel_pin_cyan` | Small disc, cyan emission fill | `chest` |
| `hoodie_overlay` | Closed stroke over torso — separate from `hood` hair mesh (Lynx torso only) | `chest` |
| `tool_belt` | Loop of pouch rectangles around waist (Trevor, Neil) | `spine` |
| `usb_tail` | Retractable cable stroke from torso back (Steve) | `torso` |
| `cup_holder` | Side-mounted cylinder stroke (Steve) | `torso` |

---

## Section 3: Character Assembler

**`pipeline/assemble_characters.py`** — iterates all 9 registry entries.

**Per-character sequence:**

1. Copy appropriate template `.blend` to `characters/{name}/{name}.blend`
2. Open file headlessly via `bpy.ops.wm.open_mainfile`
3. Append (not link) GP template collection so stroke data is locally editable
4. Call Phase 1 operators:
   - `ApplyFactionPaletteOperator` — overrides GP material fill colours from registry `colors`
   - `BuildEmotionMapOperator` — triggers `emotion_frames.py` to write face layer keyframes
   - `SetupSpriteCamerasOperator` — creates 3 cameras, sets 512×512 / 12 frames
   - `LinkLibraryVFXOperator` — links VFX node groups from library
5. Apply `gen` block via `stroke_variants.py`:
   - `scale_to_head_count(gp_obj, n)` — scales body stroke points so total height = n × head stroke height
   - `apply_build_variant(gp_obj, build)` — adjusts shoulder/hip width ratio on torso stroke points
   - `attach_hair(gp_obj, style, hair_library_path)` — appends hair GP object, parents to `head` bone
   - `attach_accessory(scene, acc_id, props_library_path)` — appends prop GP object, parents to named bone
6. Apply emotion frame stroke offsets via `emotion_frames.py`:
   - Writes stroke point offset tables to `face` layer frames 1–6
   - Offsets are pre-computed per emotion and scale with head stroke bounding box
7. Override GP material fill colours: assigns each `colors` hex value to the correct named GP material
8. Save file

**`pipeline/stroke_variants.py`** — GP stroke point operations, no bpy.ops dependency. Operates directly on `bpy.data.grease_pencils[name]` stroke point arrays.

**`pipeline/emotion_frames.py`** — stroke point offset tables for humanoid `face` layer:

| Frame | Emotion | Key stroke operations |
|---|---|---|
| 1 | Neutral | Zero delta — base frame, no offsets applied |
| 2 | Angry | Brow inner corners down, outer brow raised, mouth corners down |
| 3 | Stressed | Brow inner corners raised and together, upper eyelids lowered |
| 4 | Happy | Mouth corners up, cheek strokes raised, slight brow lift |
| 5 | Focused | One brow slightly down, eye strokes narrowed, jaw stroke set forward |
| 6 | Defeated | Brow outer corners down, mouth corners neutral-low, eyelid strokes heavy |

For bots: `fill.screen` layer frames are already authored in the template by `gen_bot_template.py`. No per-character override needed unless `detail_stickers: true`, in which case sticker overlay strokes are appended.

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
| Silhouette | Same 3 cameras, all GP fills set to black, strokes hidden | 3 | `renders/{name}/silhouette_{angle}.png` |
| Emotion map | `{name}_front_cam`, GP timeline scrubbed to frames 1–6 | 6 | `renders/{name}/emotion_{state}.png` |

**Render settings:**
- Engine: **Workbench** (correct for flat GP rendering — no lighting calculation needed)
- Colour mode: Material colours
- Resolution: 512×512
- Background: white (matches spec sheet convention)
- Silhouette pass: all GP material fills temporarily overridden to `#000000`, strokes disabled, restored post-render

---

### `pipeline/validate_colors.py`

Pure Python (no bpy). Dependencies: `Pillow`, `scikit-learn`.

**Per character:**
1. Load `renders/{name}/turnaround_front.png`
2. Mask out white background pixels
3. K-means cluster remaining pixels into N=5 dominant colours
4. For each `colors` hex in registry, find closest cluster centroid in CIE Lab space
5. Compute ΔE — pass threshold: ΔE < 10 (tighter than Revision 1's 15 — flat GP fills should be exact)

**Output:**
- `validation/{name}_report.json` — per-colour pass/fail, ΔE value, closest cluster hex
- `validation/{name}_comparison.png` — render | registry swatches | cluster swatches
- `validation/summary.json` — overall pass/fail per character

`build_all.py` exits with code 1 if `summary.json` contains any failure.

---

### `pipeline/build_all.py`

Dependency-ordered orchestrator via `subprocess`. Fails fast on non-zero exit:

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

---

## File Structure

```
pipeline/
  gen_humanoid_template.py
  gen_bot_template.py
  gen_library.py
  gen_hair_library.py
  gen_props_library.py
  gen_params.py
  assemble_characters.py
  stroke_variants.py
  emotion_frames.py
  render_batch.py
  validate_colors.py
  build_all.py

library/                      # gitignored — generated binaries
  humanoid_template.blend
  bot_template.blend
  devsecops_library.blend
  hair_library.blend
  props_library.blend

characters/{name}/
  {name}.blend                # gitignored — generated
  spec.md
  {mockup}.jpeg

renders/{name}/               # gitignored — generated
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

validation/                   # gitignored — generated
  {name}_report.json
  {name}_comparison.png
  summary.json
```

`.gitignore` additions: `library/*.blend`, `characters/**/*.blend`, `renders/`, `validation/`

---

## Registry `gen` Blocks — All 9 Characters

```json
"sasha":        { "head_count": 5.5, "build": "athletic", "hair": "power_bob",  "accessories": ["executive_tablet", "lapel_pin_cyan"], "silhouette": "clean_severe" }
"trevor":       { "head_count": 5.0, "build": "lean",     "hair": "buzzcut",    "accessories": ["tool_belt"],                          "silhouette": "relaxed"      }
"neil":         { "head_count": 4.8, "build": "stocky",   "hair": "buzzcut",    "accessories": ["tool_belt"],                          "silhouette": "compact"      }
"lynx":         { "head_count": 5.0, "build": "lean",     "hair": "hood",       "accessories": ["hoodie_overlay"],                     "silhouette": "relaxed"      }
"steve":        { "display_type": "crt_boxy", "wheel_base": "gyro_single", "antenna_style": "dual_bent", "detail_stickers": true  }
"enforcer":     { "head_count": 5.5, "build": "heavy",    "hair": "none",       "accessories": [],                                     "silhouette": "imposing"     }
"cryptolocker": { "display_type": "crt_boxy", "wheel_base": "tank_quad",   "antenna_style": "none",       "detail_stickers": false }
"syndicate":    { "head_count": 5.5, "build": "lean",     "hair": "none",       "accessories": [],                                     "silhouette": "clean_severe" }
"auditor":      { "head_count": 5.0, "build": "stocky",   "hair": "none",       "accessories": [],                                     "silhouette": "imposing"     }
```

---

## Acceptance Criteria

Phase 2 is complete when all of the following pass:

1. `blender --background --python pipeline/build_all.py` exits with code 0
2. All 9 `characters/{name}/{name}.blend` files exist and open without errors in Blender 5.0
3. `validation/summary.json` shows all 9 characters passing (ΔE < 10 for all registry colour entries)
4. All 108 render PNGs exist (12 per character × 9 characters)
5. Silhouette renders read clearly in flat black — human spot-check
6. Outer contour strokes read as 2.5pt black; internal detail as 1.0pt — human spot-check against spec
7. All existing Phase 1 tests pass: `pytest tests/ -v`

---

## Dependencies

New additions to `requirements-dev.txt`: `Pillow`, `scikit-learn`

Pre-compiled `.whl` files for both added to `wheels/` for Blender's bundled Python.

Blender version requirement: **5.0+** (Grease Pencil v3 API — introduced in 4.3, stable in 5.0).
