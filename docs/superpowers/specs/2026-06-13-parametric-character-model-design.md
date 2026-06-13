# Parametric Character Model — Design Spec

**Date:** 2026-06-13
**Scope:** Redesign the character pipeline around a central `registry/` folder that is the single source of truth for all configuration. Every visual property of every character is a parameter in a JSON file. Python is a pure rendering engine — zero visual constants in code.

---

## Problem

The current pipeline has two separate failures that share the same root cause:

**Visual failures (Sasha renders):**
- No face — blazer collar geometry covers the head
- Hands and limbs are malformed rectangles
- Colors don't match registry values
- Emotions are pixel-identical across all 6 variants
- Wire artefacts above the head

**Architectural failure (root cause of all of the above):**
- Visual properties are split between JSON (some params) and Python (most params)
- `anatomy_profiles.py` hardcodes `BASE_HUMANOID`, `GENDER_PRESETS`, `FACE_PRESETS` as Python constants
- `costume_pieces.py` has module-level constants `_TORSO_HW_S = 0.50`, `_ARM_W = 0.22` etc. that are never overridable
- `gen_humanoid_template.py` hardcodes the `MATERIALS` list
- `stroke_variants.py` hardcodes hair strand coordinates
- Config files are scattered at repo root with no coherent structure

The result: changing any visual property requires a Python edit. The pipeline is a generator with fixed options, not a parametric model.

---

## Solution

**One `registry/` folder. All config lives there. Python touches nothing visual.**

A character is a complete parametric model — every degree of freedom is a number in a JSON file. Python reads the registry and draws. Adding a new character, hair style, pose, accessory type, or material slot requires only a JSON edit.

---

## Registry Structure

```
registry/
├── characters.json        # all character definitions — full parametric model
├── shots.json             # shot templates (moved from shots_registry.json)
├── layouts.json           # scene layout slot positions (moved from layouts_registry.json)
├── render_profiles.json   # camera, resolution, engine settings (moved)
├── animations.json        # animation clip definitions (moved from animations_registry.json)
├── materials.json         # ALL GP material slots — fill, stroke, shadow, show flags
├── base_anatomy.json      # BASE_HUMANOID defaults + gender presets + face shape presets
├── hair_styles.json       # geometry params per hair style
├── pose_library.json      # named stance/pose definitions
├── accessory_types.json   # geometry params per accessory type
└── fx_types.json          # FX type definitions
```

All pipeline scripts that currently accept registry paths as CLI args are updated to accept `--registry-dir` pointing at this folder. The `character_library.load_registry()` function is updated to load from `registry/characters.json` by default.

---

## Schema Migration

The current registry uses a single `gen` block containing `head_count`, `build`, `face_scale`, `skin_tone`, `hair`, `accessories`, `signature_fx`, `gender`, `face_shape`, `body_template`, and `silhouette`. This block is **replaced** by the new namespaced structure:

| Old `gen` field | New location |
|---|---|
| `head_count` | `anatomy.head_count` |
| `build` | `anatomy.build` |
| `gender` | `anatomy.gender` |
| `face_scale` | `face.scale` |
| `face_shape` | `face.preset` |
| `skin_tone` | `skin.tone` |
| `hair` | `hair` block |
| `accessories` | `accessories` list |
| `signature_fx` | `fx` list |
| `body_template` | Removed — always derived from archetype |
| `silhouette` | Removed — silhouette is an output, not an input |

All 9 character entries in `registry/characters.json` are migrated to the new schema as part of Phase 1. The old `characters/characters_registry.json` is kept as a reference until Phase 2 visual gate passes, then deleted.

---

## Character Parameter Graph

A character entry is a graph of bounded parameter namespaces. Each namespace controls one aspect of the character. Changing params in one namespace cannot affect another namespace.

```json
{
  "sasha": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",

    "anatomy": {
      "build": "athletic",
      "gender": "female",
      "head_count": 6.8,
      "torso_hw_s": 0.44,
      "hip_hw": 0.68,
      "waist_pinch": 0.80,
      "arm_w": 0.20,
      "leg_w": 0.30,
      "neck_frac": 0.072,
      "shoulder_slope": 0.04
    },

    "face": {
      "preset": "oval_sharp",
      "scale": 1.15,
      "eye_rx": 0.165,
      "eye_rz": 0.090,
      "brow_weight": 35,
      "jaw_taper": 0.68,
      "face_width": 0.78,
      "lip_fullness": 0.8,
      "nose_length": 0.12,
      "cheekbone_height": 0.6,
      "shadow_jaw": true,
      "shadow_nose": true
    },

    "skin": {
      "tone": "#B89870",
      "shadow_intensity": 0.65,
      "highlight": false
    },

    "pose": {
      "preset": "neutral_a",
      "weight_shift": 0.0,
      "hip_tilt": 0.0,
      "shoulder_lean": 0.0,
      "head_tilt": 0.0,
      "spine_curve": 0.0
    },

    "hands": {
      "left":  {"preset": "open_relaxed", "finger_curl": 0.0, "thumb_out": 0.3},
      "right": {"preset": "open_relaxed", "finger_curl": 0.0, "thumb_out": 0.3}
    },

    "hair": {
      "style": "bob",
      "color": "#3D2B1A",
      "shadow_color": "#1E150D",
      "volume": 1.0,
      "length": 0.9,
      "shadow_intensity": 0.6,
      "highlight_color": null,
      "strand_count": 0
    },

    "accessories": [
      {
        "type": "lapel_pin",
        "color": "#00FFFF",
        "attach": "chest_left",
        "size": 0.04,
        "offset": [0.0, 0.0, 0.0],
        "rotation": 0.0
      }
    ],

    "fx": [
      {
        "type": "lapel_glow",
        "color": "#00FFFF",
        "intensity": 0.8,
        "size": 0.06,
        "pulse": false
      }
    ],

    "looks": {
      "office": {
        "pieces": [
          {
            "type": "blazer",
            "params": {
              "lapel_width": 0.14,
              "lapel_style": "notched",
              "button_count": 2,
              "waist_suppression": 0.88,
              "sleeve_taper": 0.85,
              "cuff_visible": true,
              "pocket_flaps": true,
              "shoulder_slope": 0.04
            }
          },
          {
            "type": "shirt_v",
            "params": {
              "collar_spread": 0.10,
              "collar_open": true,
              "visible_buttons": 3,
              "tuck": true
            }
          },
          {
            "type": "trousers_slim",
            "params": {
              "waist_rise": "mid",
              "leg_taper": 0.90,
              "centre_crease": true
            }
          },
          {
            "type": "shoes_heeled",
            "params": {
              "heel_height": 0.12,
              "toe_shape": "rounded_closed",
              "ankle_height": 0.08
            }
          },
          "lapels",
          "collar_points",
          "cuffs",
          "shirt_buttons",
          "lapel_pin"
        ],
        "colors": {
          "blazer":   "#2A3447",
          "shirt":    "#B8D0E4",
          "trousers": "#2A3447",
          "shoes":    "#1E2535",
          "accent":   "#00FFFF"
        }
      },
      "field": {
        "pieces": [
          {
            "type": "field_vest",
            "params": {"pocket_count": 4, "collar_style": "stand"}
          },
          "shirt_collar",
          {
            "type": "cargo_trousers",
            "params": {"cargo_pockets": true, "leg_taper": 0.85}
          },
          "boots_tactical",
          {
            "type": "belt_glow",
            "params": {"glow_color": "#00FFFF", "buckle_size": 0.08}
          }
        ],
        "colors": {
          "vest":     "#2A3447",
          "shirt":    "#B8D0E4",
          "trousers": "#3A4A5A"
        }
      }
    }
  }
}
```

Bare string pieces (`"lapels"`, `"cuffs"`) continue to work — they use all defaults from anatomy and colors. The `params` block is additive, not required.

---

## base_anatomy.json

Replaces `BASE_HUMANOID`, `GENDER_PRESETS`, and `FACE_PRESETS` in `anatomy_profiles.py`. Python loads this file; the `resolve_anatomy()` function reads from it rather than from Python constants.

```json
{
  "base": {
    "head_count":          5.0,
    "head_w":              0.80,
    "head_h":              1.0,
    "neck_frac":           0.066,
    "torso_h_frac":        0.310,
    "torso_to_waist_frac": 0.208,
    "waist_to_hip_frac":   0.102,
    "hip_to_crotch_frac":  0.064,
    "thigh_frac":          0.192,
    "shin_frac":           0.192,
    "armpit_drop_frac":    0.093,
    "shoe_frac":           0.093,
    "torso_hw_s":          0.50,
    "torso_hw_w":          0.42,
    "arm_w":               0.22,
    "jacket_waist_hw":     0.46,
    "hip_hw":              0.62,
    "leg_w":               0.34,
    "waist_pinch":         0.95,
    "shoulder_slope":      0.03,
    "eye_rx":              0.155,
    "eye_rz":              0.090,
    "brow_weight":         30,
    "jaw_taper":           0.75,
    "face_width":          0.80
  },
  "gender_presets": {
    "female":  {"hip_hw": 0.68, "torso_hw_s": 0.44, "waist_pinch": 0.80, "leg_w": 0.30},
    "male":    {"hip_hw": 0.58, "torso_hw_s": 0.52, "waist_pinch": 0.95},
    "neutral": {}
  },
  "face_presets": {
    "oval_sharp":   {"jaw_taper": 0.68, "face_width": 0.78, "brow_weight": 35, "eye_rx": 0.165},
    "square_jaw":   {"jaw_taper": 0.90, "face_width": 0.86, "brow_weight": 38, "eye_rx": 0.150},
    "round_soft":   {"jaw_taper": 0.82, "face_width": 0.84, "brow_weight": 24, "eye_rx": 0.175},
    "narrow_aged":  {"jaw_taper": 0.70, "face_width": 0.74, "brow_weight": 26, "eye_rx": 0.145},
    "angular_lean": {"jaw_taper": 0.72, "face_width": 0.78, "brow_weight": 32, "eye_rx": 0.158},
    "blank_visor":  {"jaw_taper": 0.95, "face_width": 0.82, "brow_weight": 30}
  },
  "build_presets": {
    "lean":           {"shoulder_scale": 0.88, "torso_hw_s": 0.46, "hip_hw": 0.58},
    "athletic":       {"shoulder_scale": 1.00, "torso_hw_s": 0.50, "hip_hw": 0.62},
    "broad_athletic": {"shoulder_scale": 1.10, "torso_hw_s": 0.54, "hip_hw": 0.64},
    "heavy":          {"shoulder_scale": 1.18, "torso_hw_s": 0.58, "hip_hw": 0.68},
    "average":        {"shoulder_scale": 0.95, "torso_hw_s": 0.48, "hip_hw": 0.60}
  }
}
```

---

## materials.json

Replaces the `MATERIALS` list in `gen_humanoid_template.py`. All GP material slot definitions — name, fill color, stroke color, show_stroke, show_fill. Adding a new material slot or changing a shadow tone requires only a JSON edit.

```json
[
  {"name": "GP.Outline",     "fill": null,      "stroke": "#000000", "show_stroke": true,  "show_fill": false},
  {"name": "GP.Skin",        "fill": "#C49D6C", "stroke": "#000000", "show_stroke": true,  "show_fill": true},
  {"name": "GP.Skin.Shadow", "fill": "#7D5A37", "stroke": "#000000", "show_stroke": false, "show_fill": true},
  {"name": "GP.Shirt",       "fill": "#A2CFFE", "stroke": "#000000", "show_stroke": true,  "show_fill": true},
  {"name": "GP.Suit",        "fill": "#1A3466", "stroke": "#000000", "show_stroke": true,  "show_fill": true},
  {"name": "GP.Suit.Shadow", "fill": "#0E1C37", "stroke": "#000000", "show_stroke": false, "show_fill": true},
  {"name": "GP.Hair",        "fill": "#3D2B13", "stroke": "#000000", "show_stroke": true,  "show_fill": true},
  {"name": "GP.Hair.Shadow", "fill": "#1A0E06", "stroke": "#000000", "show_stroke": false, "show_fill": true},
  {"name": "GP.Hair.Hi",     "fill": "#423026", "stroke": "#000000", "show_stroke": true,  "show_fill": true},
  {"name": "GP.Accent",      "fill": "#00FFFF", "stroke": "#000000", "show_stroke": true,  "show_fill": true},
  {"name": "GP.Glow",        "fill": "#00FFFF", "stroke": null,      "show_stroke": false, "show_fill": true}
]
```

---

## hair_styles.json

Geometry params per hair style. Procedural styles (bob) define strand and highlight geometry. Library-loaded styles (tousled, undercut, styled) define attachment and scale params for the Blender object appended from `hair_library.blend`.

```json
{
  "bob": {
    "mode": "procedural",
    "cap_top_z":      5.05,
    "cap_bottom_z":   4.15,
    "cap_half_w":     0.38,
    "inward_curve":   0.05,
    "strand_count":   0,
    "strand_width":   15,
    "highlight_pts":  [[-0.05, 5.10], [0.18, 5.08], [0.30, 4.90]],
    "highlight_width": 15
  },
  "tousled": {
    "mode": "library",
    "library_object": "tousled",
    "scale": 1.0,
    "offset_z": 0.0
  },
  "undercut": {
    "mode": "library",
    "library_object": "undercut",
    "scale": 1.0,
    "offset_z": 0.0
  },
  "styled": {
    "mode": "library",
    "library_object": "styled",
    "scale": 1.0,
    "offset_z": 0.0
  },
  "visor": {
    "mode": "none"
  },
  "none": {
    "mode": "none"
  }
}
```

---

## pose_library.json

Named stance definitions. The `pose` block in a character entry can reference a preset and then override individual values. All values are floats in normalised units (-1.0 to 1.0) unless noted.

```json
{
  "neutral_a": {
    "weight_shift":   0.0,
    "hip_tilt":       0.0,
    "shoulder_lean":  0.0,
    "head_tilt":      0.0,
    "spine_curve":    0.0,
    "arm_spread_l":   0.15,
    "arm_spread_r":   0.15,
    "elbow_bend_l":   0.0,
    "elbow_bend_r":   0.0
  },
  "command": {
    "weight_shift":   0.0,
    "hip_tilt":       0.02,
    "shoulder_lean":  0.0,
    "head_tilt":      0.0,
    "spine_curve":    0.05,
    "arm_spread_l":   0.10,
    "arm_spread_r":   0.10,
    "elbow_bend_l":   0.0,
    "elbow_bend_r":   0.0
  },
  "relaxed": {
    "weight_shift":   0.08,
    "hip_tilt":       0.04,
    "shoulder_lean":  0.03,
    "head_tilt":      0.02,
    "spine_curve":    0.0,
    "arm_spread_l":   0.18,
    "arm_spread_r":   0.12,
    "elbow_bend_l":   0.0,
    "elbow_bend_r":   0.0
  }
}
```

---

## accessory_types.json

Geometry params per accessory type. Supplements the `attach` point and `color` already in each character's `accessories` list. Library-loaded accessories reference their Blender object name. Future procedurally-drawn accessories define their geometry params here.

```json
{
  "lapel_pin": {
    "mode": "procedural",
    "default_size":   0.04,
    "shape":          "circle",
    "z_offset":       0.02
  },
  "glasses": {
    "mode": "library",
    "library_object": "glasses",
    "default_scale":  1.0
  },
  "lanyard": {
    "mode": "library",
    "library_object": "lanyard",
    "default_scale":  1.0
  },
  "laptop_bag": {
    "mode": "library",
    "library_object": "laptop_bag",
    "default_scale":  1.0
  },
  "hip_pouch": {
    "mode": "library",
    "library_object": "hip_pouch",
    "default_scale":  1.0
  },
  "tablet": {
    "mode": "library",
    "library_object": "tablet",
    "default_scale":  1.0
  },
  "clipboard": {
    "mode": "library",
    "library_object": "clipboard",
    "default_scale":  1.0
  }
}
```

---

## fx_types.json

Signature FX type definitions. Replaces the hardcoded rect geometry in `apply_signature_fx()`.

```json
{
  "lapel_glow": {
    "shape":       "circle",
    "attach":      "chest_left",
    "default_size": 0.06,
    "show_fill":   true,
    "show_stroke": false
  },
  "screen_glow": {
    "shape":       "rect",
    "attach":      "torso_front",
    "default_size": 0.10,
    "show_fill":   true,
    "show_stroke": false
  },
  "scanning_line": {
    "shape":       "line_h",
    "attach":      "face_centre",
    "default_size": 0.20,
    "show_fill":   false,
    "show_stroke": true
  },
  "aura": {
    "shape":       "ellipse",
    "attach":      "body_centre",
    "default_size": 0.50,
    "show_fill":   true,
    "show_stroke": false
  },
  "cage": {
    "shape":       "rect",
    "attach":      "body_centre",
    "default_size": 0.60,
    "show_fill":   false,
    "show_stroke": true
  }
}
```

---

## Parametric Piece Contract

Every drawable unit (body part, costume piece, face feature, hair style, accessory, FX) follows this contract. No exceptions.

### Rule 1 — Params dataclass owns all defaults
```python
@dataclass
class BlazerParams:
    fill_color:        tuple  = (0.16, 0.20, 0.28, 1.0)
    shadow_color:      tuple  = (0.08, 0.10, 0.14, 1.0)
    torso_hw_s:        float  = 0.50    # from anatomy — shoulder half-width
    arm_w:             float  = 0.22    # from anatomy — arm width
    jacket_waist_hw:   float  = 0.46    # from anatomy
    hip_hw:            float  = 0.62    # from anatomy
    shoulder_slope:    float  = 0.03    # from anatomy
    lapel_width:       float  = 0.12
    lapel_style:       str    = "notched"
    button_count:      int    = 2
    waist_suppression: float  = 0.92
    sleeve_taper:      float  = 0.88
    cuff_visible:      bool   = True
    pocket_flaps:      bool   = False
```

No module-level constants (`_TORSO_HW_S`, `_ARM_W`, etc.) anywhere in the codebase.

### Rule 2 — resolve() builds from the hierarchy
```python
    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict) -> "BlazerParams":
        return cls(
            fill_color      = hex_to_rgba(colors.get("blazer", "#2A3447")),
            shadow_color    = hex_to_rgba(colors.get("blazer_shadow", "#151B26")),
            torso_hw_s      = anatomy["torso_hw_s"],
            arm_w           = anatomy["arm_w"],
            jacket_waist_hw = anatomy["jacket_waist_hw"],
            hip_hw          = anatomy["hip_hw"],
            shoulder_slope  = anatomy.get("shoulder_slope", 0.03),
            **overrides,
        )
```

### Rule 3 — draw function takes only landmarks + params
```python
def draw_blazer(lm: dict, p: BlazerParams) -> list[StrokeSpec]:
    ...
    # reads p.torso_hw_s, p.lapel_width, etc. — never a module constant
```

### Resolution hierarchy (later overrides earlier)
```
base_anatomy.json["base"]
  → build preset (from anatomy.build)
    → gender preset (from anatomy.gender or gen.gender)
      → face preset (from face.preset)
        → per-character anatomy/face/pose block (inline overrides)
          → per-piece params block (costume-level overrides)
            → per-look colors block (color properties only)
```

---

## Pipeline Architecture

### Registry loader — `pipeline/registry_loader.py` (new)

```python
class Registry:
    def __init__(self, registry_dir: str):
        self.characters    = _load("characters.json")
        self.base_anatomy  = _load("base_anatomy.json")
        self.materials     = _load("materials.json")
        self.hair_styles   = _load("hair_styles.json")
        self.pose_library  = _load("pose_library.json")
        self.accessory_types = _load("accessory_types.json")
        self.fx_types      = _load("fx_types.json")
        self.shots         = _load("shots.json")
        self.layouts       = _load("layouts.json")
        self.render_profiles = _load("render_profiles.json")
        self.animations    = _load("animations.json")

    def resolve_anatomy(self, char_cfg: dict) -> dict:
        # base → build preset → gender preset → per-character overrides
        ...

    def resolve_face(self, char_cfg: dict) -> dict:
        # base face values → face preset → per-character face overrides
        ...

    def resolve_pose(self, char_cfg: dict) -> dict:
        # pose preset → per-character pose overrides
        ...
```

### assemble_characters.py — updated flow

```
Registry.load(registry_dir)
  └─ for each character:
       anatomy  = registry.resolve_anatomy(cfg)
       face     = registry.resolve_face(cfg)
       pose     = registry.resolve_pose(cfg)
       landmarks = compute_landmarks(anatomy, pose)
       for each look:
           apply_color_overrides(look.colors)
           for each view frame:
               for each piece:
                   params = PieceParams.resolve(anatomy, look.colors, piece.params)
                   specs  = draw_piece(landmarks, params)
                   adapter.apply(frame, specs, gp_data)
```

---

## MCP Iteration Loop

All visual fixes are developed in the live Blender session, not headless. For each piece:

1. Open `characters/sasha/sasha.blend` in Blender 5.1
2. Execute piece assembly via MCP `execute_blender_code`
3. Inspect result in viewport immediately — no render needed for geometry check
4. Compare viewport against `characters/sasha/front.jpeg` reference
5. Adjust params in `registry/characters.json`
6. Re-execute via MCP
7. Trigger a viewport render (512px PNG) only when geometry looks correct
8. Score against quality checklist (silhouette/turnaround/emotion ≥7.0, technical ≥8.0)
9. Only full headless rebuild when all pieces pass

---

## Implementation Phases

### Phase 1 — Registry folder + core infrastructure
- Create `registry/` folder; move existing JSON files; update all CLI args
- Write `registry_loader.py` with `resolve_anatomy`, `resolve_face`, `resolve_pose`
- Write `registry/base_anatomy.json` — migrate `BASE_HUMANOID`, `GENDER_PRESETS`, `FACE_PRESETS`, `BUILD_PRESETS` from `anatomy_profiles.py`
- Write `registry/materials.json` — migrate `MATERIALS` from `gen_humanoid_template.py`
- Write `registry/hair_styles.json`, `pose_library.json`, `accessory_types.json`, `fx_types.json`
- Update `anatomy_profiles.resolve_anatomy()` to load from registry
- Update `gen_humanoid_template.py` to load materials from registry
- All existing tests must still pass

### Phase 2 — Parametric piece migration (Sasha proving ground, MCP loop)
Fix geometry failures and migrate all Sasha costume pieces to full Params contract:

- Remove all module-level constants from `costume_pieces.py`; move into Params dataclasses
- Migrate: `blazer`, `shirt_v`, `lapels`, `collar_points`, `trousers_slim`, `shoes_heeled`, `cuffs`, `shirt_buttons`, `lapel_pin`
- Fix layer ordering (costume below face) — already partially done, verify via MCP
- Fix color override chain — look colors reach GP material fills
- Fix `apply_signature_fx` — read from `fx_types.json` instead of hardcoded rect
- Fix hair bob — read geometry from `hair_styles.json`
- Update `registry/characters.json` with full Sasha entry (all namespaces)
- Visual gate: Sasha office_front render scores ≥7.0 on all checklist categories

### Phase 3 — Remaining pieces + all 9 characters
- Migrate all remaining costume pieces to Params contract
- Update all 9 character registry entries with full anatomy/face/pose/hands/hair/fx params
- Review each character's reference images; set params to match
- Visual gate: all 9 characters pass quality threshold

### Phase 4 — Pose and hands
- Implement pose landmark computation from `pose_library.json` params
- Implement hand pose drawing from `hands` block params
- Emotion expressions driven by face params per emotion frame (not hardcoded geometry)
- Named poses (`command`, `relaxed`, `analytical`) usable by any character

### Phase 5 — Extensibility
- Background/crowd character generation: sample from parameter space
- New antagonist = new `registry/characters.json` entry only
- New costume piece = new entry in draw registry + Params class; no changes to assembler

---

## Files Changed

| File | Change |
|---|---|
| `registry/` | **New folder** — single source of truth for all config |
| `registry/characters.json` | Moved + restructured from `characters/characters_registry.json` |
| `registry/shots.json` | Moved from `shots_registry.json` |
| `registry/layouts.json` | Moved from `layouts_registry.json` |
| `registry/render_profiles.json` | Moved from `render_profiles.json` |
| `registry/animations.json` | Moved from `animations_registry.json` |
| `registry/materials.json` | **New** — migrated from `gen_humanoid_template.py` MATERIALS list |
| `registry/base_anatomy.json` | **New** — migrated from `anatomy_profiles.py` |
| `registry/hair_styles.json` | **New** — migrated from `stroke_variants.py` hardcoded geometry |
| `registry/pose_library.json` | **New** — named stance definitions |
| `registry/accessory_types.json` | **New** — accessory geometry params |
| `registry/fx_types.json` | **New** — FX type definitions |
| `pipeline/registry_loader.py` | **New** — unified registry loader with param resolution |
| `pipeline/anatomy_profiles.py` | Updated — loads from `registry/base_anatomy.json`; remove Python constants |
| `pipeline/gen_humanoid_template.py` | Updated — loads materials from `registry/materials.json` |
| `pipeline/assemble_characters.py` | Updated — uses `registry_loader`; updated CLI args |
| `pipeline/costume_pieces.py` | Updated — remove all module-level constants; all values from Params |
| `pipeline/stroke_variants.py` | Updated — hair geometry from `registry/hair_styles.json` |
| `pipeline/gp_utils.py` | Add `show_stroke` param to `make_gp_material` |
| All pipeline CLI scripts | Updated — accept `--registry-dir` |

---

## Out of Scope

- Bot archetype (Steve, Cryptolocker) parametric expansion — bots follow the same pattern but are deferred to Phase 3 to keep the proving-ground scope tight
- Per-look GP material system (two looks requiring different fills on the same slot) — flagged as known limitation, addressable post-Phase 2
- Kitsu integration, video export, Phase 4 production tooling
- Replacing the GP drawing approach with a curve/spline system — the parametric model is architecture-agnostic; drawing method is separate concern
