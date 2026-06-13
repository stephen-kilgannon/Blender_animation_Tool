# Parametric Character Model Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace scattered Python constants and config files with a single `registry/` folder that is the complete source of truth for all character visual properties — every dimension, colour, proportion, and style is a JSON parameter; Python is a pure renderer.

**Architecture:** A new `Registry` class loads all JSON files from `registry/` and provides `resolve_anatomy`, `resolve_pose` methods that merge presets with per-character overrides in priority order. Costume piece `Params` dataclasses drop all module-level constants and read every dimension from the resolved anatomy dict. `assemble_characters.py` uses `Registry` for all param resolution.

**Tech Stack:** Python 3.11, JSON, pytest, Blender 5.1 GP v3, Blender MCP server (`localhost:9876` via `mcp__blender__execute_blender_code`)

**Scope:** Phases 1 and 2 from the design spec. Phase 1 = registry infrastructure (no visual change). Phase 2 = parametric piece migration + Sasha visual fix via MCP loop. Phases 3–5 are separate plans.

**Test runner:** `.venv\Scripts\python.exe -m pytest tests/ -v`

---

## File Map

### New files
| File | Responsibility |
|---|---|
| `registry/base_anatomy.json` | BASE_HUMANOID + gender/build/face presets |
| `registry/materials.json` | All GP material slot definitions |
| `registry/hair_styles.json` | Geometry params per hair style |
| `registry/pose_library.json` | Named stance definitions |
| `registry/accessory_types.json` | Geometry params per accessory type |
| `registry/fx_types.json` | FX type definitions |
| `registry/characters.json` | All 9 characters — new parametric schema |
| `pipeline/registry_loader.py` | `Registry` class + `resolve_anatomy` + `resolve_pose` |
| `tests/test_registry_loader.py` | Tests for registry loading and resolution |
| `tests/test_parametric_pieces.py` | Tests for Params.resolve() — no module constants |

### Moved files
| Old path | New path |
|---|---|
| `shots_registry.json` | `registry/shots.json` |
| `layouts_registry.json` | `registry/layouts.json` |
| `render_profiles.json` | `registry/render_profiles.json` |
| `animations_registry.json` | `registry/animations.json` |

### Modified files
| File | Change |
|---|---|
| `pipeline/anatomy_profiles.py` | Load BASE_HUMANOID from JSON; keep module-level name for backward compat |
| `pipeline/gen_humanoid_template.py` | Load MATERIALS list from `registry/materials.json` |
| `pipeline/gp_utils.py` | Add `show_stroke` param to `make_gp_material` |
| `pipeline/costume_pieces.py` | Remove `_TORSO_HW_S`, `_ARM_W`, `_JACKET_WAIST_HW`, `_HIP_HW`; all Params read from anatomy |
| `pipeline/stroke_variants.py` | Bob hair geometry from `registry/hair_styles.json` |
| `pipeline/assemble_characters.py` | Use `Registry`; fix color chain; accept `--registry-dir` CLI arg |
| `pipeline/character_schema.py` | Accept new schema (anatomy/face blocks) alongside old gen schema |
| `pipeline/scene_builder.py` | Accept `--registry-dir` CLI arg |
| `pipeline/render_batch.py` | Accept `--registry-dir` CLI arg |

---

## Task 1: Create registry/ and write base_anatomy.json

**Files:**
- Create: `registry/base_anatomy.json`
- Create: `tests/test_registry_loader.py`

- [ ] **Step 1: Create the registry directory and write base_anatomy.json**

```bash
mkdir registry
```

Write `registry/base_anatomy.json`:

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
  "build_presets": {
    "lean":           {"shoulder_scale": 0.88, "torso_hw_s": 0.46, "hip_hw": 0.58},
    "athletic":       {"shoulder_scale": 1.00, "torso_hw_s": 0.50, "hip_hw": 0.62},
    "broad_athletic": {"shoulder_scale": 1.10, "torso_hw_s": 0.54, "hip_hw": 0.64},
    "heavy":          {"shoulder_scale": 1.18, "torso_hw_s": 0.58, "hip_hw": 0.68},
    "average":        {"shoulder_scale": 0.95, "torso_hw_s": 0.48, "hip_hw": 0.60},
    "stocky":         {"shoulder_scale": 1.05, "torso_hw_s": 0.52, "hip_hw": 0.66}
  },
  "face_presets": {
    "oval_sharp":   {"jaw_taper": 0.68, "face_width": 0.78, "brow_weight": 35, "eye_rx": 0.165},
    "square_jaw":   {"jaw_taper": 0.90, "face_width": 0.86, "brow_weight": 38, "eye_rx": 0.150},
    "round_soft":   {"jaw_taper": 0.82, "face_width": 0.84, "brow_weight": 24, "eye_rx": 0.175},
    "narrow_aged":  {"jaw_taper": 0.70, "face_width": 0.74, "brow_weight": 26, "eye_rx": 0.145},
    "angular_lean": {"jaw_taper": 0.72, "face_width": 0.78, "brow_weight": 32, "eye_rx": 0.158},
    "blank_visor":  {"jaw_taper": 0.95, "face_width": 0.82, "brow_weight": 30}
  }
}
```

- [ ] **Step 2: Write the first test**

Create `tests/test_registry_loader.py`:

```python
import json, os, pytest

REGISTRY_DIR = os.path.join(os.path.dirname(__file__), "..", "registry")


def test_base_anatomy_has_base_block():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    assert "base" in data
    assert data["base"]["head_count"] == 5.0
    assert data["base"]["torso_hw_s"] == 0.50


def test_base_anatomy_has_gender_presets():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    assert "female" in data["gender_presets"]
    assert "male" in data["gender_presets"]
    assert data["gender_presets"]["female"]["hip_hw"] == 0.68


def test_base_anatomy_has_build_presets():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    for build in ("lean", "athletic", "broad_athletic", "heavy", "average"):
        assert build in data["build_presets"], f"missing build: {build}"


def test_base_anatomy_has_face_presets():
    path = os.path.join(REGISTRY_DIR, "base_anatomy.json")
    data = json.load(open(path))
    for face in ("oval_sharp", "square_jaw", "round_soft", "narrow_aged", "angular_lean"):
        assert face in data["face_presets"], f"missing face preset: {face}"
```

- [ ] **Step 3: Run the tests**

```
.venv\Scripts\python.exe -m pytest tests/test_registry_loader.py -v
```

Expected: 4 PASS

- [ ] **Step 4: Commit**

```bash
git add registry/base_anatomy.json tests/test_registry_loader.py
git commit -m "feat: add registry/base_anatomy.json — migrate anatomy constants from Python to JSON"
```

---

## Task 2: Write remaining registry JSON files

**Files:**
- Create: `registry/materials.json`
- Create: `registry/hair_styles.json`
- Create: `registry/pose_library.json`
- Create: `registry/accessory_types.json`
- Create: `registry/fx_types.json`
- Modify: `tests/test_registry_loader.py`

- [ ] **Step 1: Write registry/materials.json**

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

- [ ] **Step 2: Write registry/hair_styles.json**

```json
{
  "bob": {
    "mode": "procedural",
    "cap_top_z":       5.05,
    "cap_bottom_z":    4.15,
    "cap_half_w":      0.38,
    "inward_curve":    0.05,
    "strand_count":    0,
    "strand_width":    15,
    "highlight_pts":   [[-0.05, 5.10], [0.18, 5.08], [0.30, 4.90]],
    "highlight_width": 15
  },
  "tousled":  {"mode": "library", "library_object": "tousled",  "scale": 1.0, "offset_z": 0.0},
  "undercut": {"mode": "library", "library_object": "undercut", "scale": 1.0, "offset_z": 0.0},
  "styled":   {"mode": "library", "library_object": "styled",   "scale": 1.0, "offset_z": 0.0},
  "buzzcut":  {"mode": "library", "library_object": "buzzcut",  "scale": 1.0, "offset_z": 0.0},
  "visor":    {"mode": "none"},
  "none":     {"mode": "none"}
}
```

- [ ] **Step 3: Write registry/pose_library.json**

```json
{
  "neutral_a": {
    "weight_shift":  0.0,
    "hip_tilt":      0.0,
    "shoulder_lean": 0.0,
    "head_tilt":     0.0,
    "spine_curve":   0.0,
    "arm_spread_l":  0.15,
    "arm_spread_r":  0.15,
    "elbow_bend_l":  0.0,
    "elbow_bend_r":  0.0
  },
  "command": {
    "weight_shift":  0.0,
    "hip_tilt":      0.02,
    "shoulder_lean": 0.0,
    "head_tilt":     0.0,
    "spine_curve":   0.05,
    "arm_spread_l":  0.10,
    "arm_spread_r":  0.10,
    "elbow_bend_l":  0.0,
    "elbow_bend_r":  0.0
  },
  "relaxed": {
    "weight_shift":  0.08,
    "hip_tilt":      0.04,
    "shoulder_lean": 0.03,
    "head_tilt":     0.02,
    "spine_curve":   0.0,
    "arm_spread_l":  0.18,
    "arm_spread_r":  0.12,
    "elbow_bend_l":  0.0,
    "elbow_bend_r":  0.0
  }
}
```

- [ ] **Step 4: Write registry/accessory_types.json**

```json
{
  "lapel_pin":        {"mode": "procedural", "default_size": 0.04, "shape": "circle",  "z_offset": 0.02},
  "glasses":          {"mode": "library",    "library_object": "glasses",          "default_scale": 1.0},
  "lanyard":          {"mode": "library",    "library_object": "lanyard",          "default_scale": 1.0},
  "laptop_bag":       {"mode": "library",    "library_object": "laptop_bag",       "default_scale": 1.0},
  "hip_pouch":        {"mode": "library",    "library_object": "hip_pouch",        "default_scale": 1.0},
  "tablet":           {"mode": "library",    "library_object": "tablet",           "default_scale": 1.0},
  "clipboard":        {"mode": "library",    "library_object": "clipboard",        "default_scale": 1.0},
  "wallet_chain":     {"mode": "library",    "library_object": "wallet_chain",     "default_scale": 1.0},
  "coiled_cable":     {"mode": "library",    "library_object": "coiled_cable",     "default_scale": 1.0},
  "id_badge":         {"mode": "library",    "library_object": "id_badge",         "default_scale": 1.0},
  "compliance_shield":{"mode": "library",    "library_object": "compliance_shield","default_scale": 1.0},
  "armor_plating":    {"mode": "library",    "library_object": "armor_plating",    "default_scale": 1.0},
  "pitch_device":     {"mode": "library",    "library_object": "pitch_device",     "default_scale": 1.0}
}
```

- [ ] **Step 5: Write registry/fx_types.json**

```json
{
  "lapel_glow":    {"shape": "circle",   "attach": "chest_left",   "default_size": 0.06, "show_fill": true,  "show_stroke": false},
  "screen_glow":   {"shape": "rect",     "attach": "torso_front",  "default_size": 0.10, "show_fill": true,  "show_stroke": false},
  "scanning_line": {"shape": "line_h",   "attach": "face_centre",  "default_size": 0.20, "show_fill": false, "show_stroke": true},
  "aura":          {"shape": "ellipse",  "attach": "body_centre",  "default_size": 0.50, "show_fill": true,  "show_stroke": false},
  "cage":          {"shape": "rect",     "attach": "body_centre",  "default_size": 0.60, "show_fill": false, "show_stroke": true},
  "shield":        {"shape": "ellipse",  "attach": "forearm_left", "default_size": 0.15, "show_fill": true,  "show_stroke": false},
  "denied_stamp":  {"shape": "rect",     "attach": "torso_front",  "default_size": 0.12, "show_fill": false, "show_stroke": true},
  "terminal_data": {"shape": "rect",     "attach": "torso_front",  "default_size": 0.10, "show_fill": true,  "show_stroke": false}
}
```

- [ ] **Step 6: Add tests for all new registry files**

Append to `tests/test_registry_loader.py`:

```python
def test_materials_json_loads_and_has_gp_skin():
    path = os.path.join(REGISTRY_DIR, "materials.json")
    mats = json.load(open(path))
    names = [m["name"] for m in mats]
    assert "GP.Skin" in names
    assert "GP.Suit" in names
    assert "GP.Hair" in names
    skin = next(m for m in mats if m["name"] == "GP.Skin")
    assert skin["show_fill"] is True
    skin_shadow = next(m for m in mats if m["name"] == "GP.Skin.Shadow")
    assert skin_shadow["show_stroke"] is False


def test_hair_styles_json_has_bob_with_mode_procedural():
    path = os.path.join(REGISTRY_DIR, "hair_styles.json")
    styles = json.load(open(path))
    assert "bob" in styles
    assert styles["bob"]["mode"] == "procedural"
    assert "cap_top_z" in styles["bob"]
    assert "none" in styles


def test_pose_library_json_has_neutral_a():
    path = os.path.join(REGISTRY_DIR, "pose_library.json")
    poses = json.load(open(path))
    assert "neutral_a" in poses
    assert poses["neutral_a"]["weight_shift"] == 0.0
    assert "arm_spread_l" in poses["neutral_a"]


def test_fx_types_json_has_all_used_types():
    path = os.path.join(REGISTRY_DIR, "fx_types.json")
    fx = json.load(open(path))
    for name in ("lapel_glow", "screen_glow", "scanning_line", "aura", "cage",
                 "shield", "denied_stamp", "terminal_data"):
        assert name in fx, f"missing fx type: {name}"
```

- [ ] **Step 7: Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_registry_loader.py -v
```

Expected: all PASS

- [ ] **Step 8: Commit**

```bash
git add registry/materials.json registry/hair_styles.json registry/pose_library.json registry/accessory_types.json registry/fx_types.json tests/test_registry_loader.py
git commit -m "feat: add remaining registry JSON files (materials, hair, pose, accessories, fx)"
```

---

## Task 3: Write pipeline/registry_loader.py

**Files:**
- Create: `pipeline/registry_loader.py`
- Modify: `tests/test_registry_loader.py`

- [ ] **Step 1: Write failing tests for Registry and resolve_anatomy**

Append to `tests/test_registry_loader.py`:

```python
from pipeline.registry_loader import Registry

REG = Registry(REGISTRY_DIR)


def test_registry_loads_all_files():
    reg = Registry(REGISTRY_DIR)
    assert isinstance(reg.base_anatomy, dict)
    assert isinstance(reg.materials, list)
    assert isinstance(reg.hair_styles, dict)
    assert isinstance(reg.pose_library, dict)
    assert isinstance(reg.accessory_types, dict)
    assert isinstance(reg.fx_types, dict)


def test_resolve_anatomy_applies_build_preset():
    cfg = {"anatomy": {"build": "lean", "gender": "male", "head_count": 6.5}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["head_count"] == 6.5
    base_torso = REG.base_anatomy["base"]["torso_hw_s"]
    assert anatomy["torso_hw_s"] < base_torso  # lean shrinks shoulders


def test_resolve_anatomy_gender_female_widens_hips():
    cfg = {"anatomy": {"build": "athletic", "gender": "female"}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["hip_hw"] == 0.68
    assert anatomy["waist_pinch"] == 0.80


def test_resolve_anatomy_per_char_override_wins():
    cfg = {"anatomy": {"build": "athletic", "gender": "female", "torso_hw_s": 0.42}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["torso_hw_s"] == 0.42


def test_resolve_anatomy_face_preset_sets_brow_weight():
    cfg = {"anatomy": {"build": "athletic", "gender": "female"},
           "face": {"preset": "oval_sharp", "scale": 1.15}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["brow_weight"] == 35  # oval_sharp preset
    assert anatomy["jaw_taper"] == 0.68


def test_resolve_anatomy_face_inline_override_wins():
    cfg = {"anatomy": {"build": "athletic"},
           "face": {"preset": "oval_sharp", "brow_weight": 40}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["brow_weight"] == 40  # override beats preset


def test_resolve_anatomy_old_gen_schema_still_works():
    cfg = {"gen": {"head_count": 6.8, "build": "athletic", "gender": "female",
                   "face_shape": "oval_sharp"}}
    anatomy = REG.resolve_anatomy(cfg)
    assert anatomy["head_count"] == 6.8
    assert anatomy["hip_hw"] == 0.68  # female preset applied


def test_resolve_pose_preset():
    cfg = {"pose": {"preset": "neutral_a"}}
    pose = REG.resolve_pose(cfg)
    assert pose["weight_shift"] == 0.0
    assert "arm_spread_l" in pose


def test_resolve_pose_override_wins():
    cfg = {"pose": {"preset": "neutral_a", "weight_shift": 0.3, "head_tilt": 0.1}}
    pose = REG.resolve_pose(cfg)
    assert pose["weight_shift"] == 0.3
    assert pose["head_tilt"] == 0.1


def test_resolve_pose_missing_pose_block_gives_neutral_a():
    cfg = {}
    pose = REG.resolve_pose(cfg)
    assert pose["weight_shift"] == 0.0
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_registry_loader.py::test_registry_loads_all_files -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pipeline.registry_loader'`

- [ ] **Step 3: Write pipeline/registry_loader.py**

```python
import json
import os


class Registry:
    def __init__(self, registry_dir: str = "registry"):
        self._dir = registry_dir
        self.base_anatomy    = self._load("base_anatomy.json")
        self.materials       = self._load("materials.json")
        self.hair_styles     = self._load("hair_styles.json")
        self.pose_library    = self._load("pose_library.json")
        self.accessory_types = self._load("accessory_types.json")
        self.fx_types        = self._load("fx_types.json")

    def _load(self, filename: str):
        with open(os.path.join(self._dir, filename)) as f:
            return json.load(f)

    def resolve_anatomy(self, char_cfg: dict) -> dict:
        params = self.base_anatomy["base"].copy()

        anat_cfg  = char_cfg.get("anatomy", {})
        gen_cfg   = char_cfg.get("gen", {})
        face_cfg  = char_cfg.get("face", {})

        build  = anat_cfg.get("build")  or gen_cfg.get("build",  "athletic")
        gender = anat_cfg.get("gender") or gen_cfg.get("gender", "neutral")
        face_preset = face_cfg.get("preset") or gen_cfg.get("face_shape", "")

        params.update(self.base_anatomy["build_presets"].get(build, {}))
        params.update(self.base_anatomy["gender_presets"].get(gender, {}))
        params.update(self.base_anatomy["face_presets"].get(face_preset, {}))

        overridable = {k: v for k, v in anat_cfg.items() if k not in ("build", "gender")}
        params.update(overridable)

        face_fields = {"eye_rx", "eye_rz", "brow_weight", "jaw_taper", "face_width"}
        for k in face_fields:
            if k in face_cfg:
                params[k] = face_cfg[k]

        if "head_count" in gen_cfg and "head_count" not in anat_cfg:
            params["head_count"] = gen_cfg["head_count"]

        return params

    def resolve_pose(self, char_cfg: dict) -> dict:
        pose_cfg = char_cfg.get("pose", {})
        preset   = pose_cfg.get("preset", "neutral_a")
        pose     = self.pose_library.get(preset, self.pose_library["neutral_a"]).copy()
        for k, v in pose_cfg.items():
            if k != "preset":
                pose[k] = v
        return pose
```

- [ ] **Step 4: Run the registry_loader tests**

```
.venv\Scripts\python.exe -m pytest tests/test_registry_loader.py -v
```

Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/registry_loader.py tests/test_registry_loader.py
git commit -m "feat: add Registry class with resolve_anatomy and resolve_pose"
```

---

## Task 4: Write registry/characters.json

**Files:**
- Create: `registry/characters.json`
- Modify: `pipeline/character_schema.py`
- Modify: `tests/test_character_schema.py`

- [ ] **Step 1: Write registry/characters.json**

All 9 characters migrated to new schema. Old `gen` block is replaced by `anatomy`, `face`, `skin`, `hair`, `accessories`, `fx`. Single-look characters use `looks: {default: {...}}`.

```json
{
  "sasha": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "anatomy": {
      "build": "athletic", "gender": "female", "head_count": 6.8,
      "torso_hw_s": 0.44, "hip_hw": 0.68, "waist_pinch": 0.80,
      "arm_w": 0.20, "leg_w": 0.30, "neck_frac": 0.072, "shoulder_slope": 0.04
    },
    "face": {"preset": "oval_sharp", "scale": 1.15, "eye_rx": 0.165, "brow_weight": 35, "jaw_taper": 0.68},
    "skin": {"tone": "#B89870", "shadow_intensity": 0.65},
    "pose": {"preset": "neutral_a"},
    "hands": {
      "left":  {"preset": "open_relaxed"},
      "right": {"preset": "open_relaxed"}
    },
    "hair": {"style": "bob", "color": "#3D2B1A", "shadow_color": "#1E150D", "volume": 1.0},
    "accessories": [
      {"type": "lapel_pin", "color": "#00FFFF", "attach": "chest_left", "size": 0.04},
      {"type": "tablet",    "color": "#1A1A2E", "attach": "hand_left"}
    ],
    "fx": [{"type": "lapel_glow", "color": "#00FFFF", "intensity": 0.8}],
    "looks": {
      "office": {
        "pieces": [
          {"type": "blazer",       "params": {"lapel_width": 0.14, "button_count": 2, "waist_suppression": 0.88, "cuff_visible": true}},
          {"type": "shirt_v",      "params": {"collar_spread": 0.10, "visible_buttons": 3}},
          {"type": "trousers_slim","params": {"leg_taper": 0.90, "centre_crease": true}},
          {"type": "shoes_heeled", "params": {"heel_height": 0.12}},
          "lapels", "collar_points", "cuffs", "shirt_buttons", "lapel_pin"
        ],
        "colors": {"blazer": "#2A3447", "shirt": "#B8D0E4", "trousers": "#2A3447", "shoes": "#1E2535", "accent": "#00FFFF"}
      },
      "field": {
        "pieces": ["field_vest", "shirt_collar", "cargo_trousers", "boots_tactical", "belt_glow"],
        "colors": {"vest": "#2A3447", "shirt": "#B8D0E4", "trousers": "#3A4A5A"}
      }
    }
  },
  "trevor": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "anatomy": {"build": "broad_athletic", "gender": "male", "head_count": 7.0},
    "face": {"preset": "square_jaw", "scale": 1.0},
    "skin": {"tone": "#B8926A"},
    "pose": {"preset": "relaxed"},
    "hands": {"left": {"preset": "open_relaxed"}, "right": {"preset": "open_relaxed"}},
    "hair": {"style": "tousled", "color": "#2A1A0A"},
    "accessories": [
      {"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"}
    ],
    "fx": [{"type": "screen_glow", "color": "#00FFFF"}],
    "looks": {
      "default": {
        "pieces": ["leather_jacket", "tshirt", "jeans_ripped", "boots_combat", "belt_holster"],
        "colors": {"jacket": "#181C14", "shirt": "#747A6A", "jeans": "#4A5575", "boots": "#2A2015"}
      }
    }
  },
  "neil": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "anatomy": {"build": "lean", "gender": "male", "head_count": 6.5},
    "face": {"preset": "round_soft", "scale": 1.0},
    "skin": {"tone": "#C8A882"},
    "pose": {"preset": "neutral_a", "shoulder_lean": 0.04},
    "hands": {"left": {"preset": "open_relaxed"}, "right": {"preset": "open_relaxed"}},
    "hair": {"style": "tousled", "color": "#2A1A0A"},
    "accessories": [
      {"type": "glasses",    "color": "#1A1A1A", "attach": "face"},
      {"type": "lanyard",    "color": "#C8A882", "attach": "neck"},
      {"type": "laptop_bag", "color": "#3A3A3A", "attach": "shoulder_left"}
    ],
    "fx": [{"type": "screen_glow", "color": "#00FFFF"}],
    "looks": {
      "default": {
        "pieces": ["hoodie", "jeans_slim", "shoes_canvas", "glasses_thick"],
        "colors": {"hoodie": "#454840", "jeans": "#1C2040", "shoes": "#F0EDE8"}
      }
    }
  },
  "lynx": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "anatomy": {"build": "lean", "gender": "male", "head_count": 6.7},
    "face": {"preset": "angular_lean", "scale": 1.0},
    "skin": {"tone": "#C4A882"},
    "pose": {"preset": "relaxed"},
    "hands": {"left": {"preset": "open_relaxed"}, "right": {"preset": "open_relaxed"}},
    "hair": {"style": "undercut", "color": "#4A4830"},
    "accessories": [
      {"type": "wallet_chain", "color": "#9A9A9A", "attach": "belt_right"},
      {"type": "coiled_cable", "color": "#1A1A1A", "attach": "cargo_right"}
    ],
    "fx": [{"type": "screen_glow", "color": "#00FFFF"}],
    "looks": {
      "default": {
        "pieces": ["hoodie", "cargo_trousers", "boots_tactical"],
        "colors": {"hoodie": "#0A0A0A", "trousers": "#2A2E2A", "boots": "#1A1A1A"}
      }
    }
  },
  "steve": {
    "archetype": "bot",
    "faction": "crew",
    "palette": "crew_cyan",
    "colors": {
      "head_casing": "#C8B89A", "torso_casing": "#606060",
      "arm_casing": "#C8B89A", "display": "#00FFFF", "wheel": "#2A2A2A"
    },
    "gen": {
      "bot_class": "companion", "display_type": "crt_boxy",
      "locomotion": "gyro_single", "antenna_style": "dual_bent",
      "detail_stickers": true,
      "signature_fx": [{"type": "screen_glow", "color": "#00FFFF"}]
    },
    "looks": {
      "default": {
        "pieces": ["crt_head", "box_torso", "claw_arms", "wheel_base", "antenna", "chest_display", "stickers"],
        "colors": {"chassis": "#8B8B7A", "display": "#00FFFF", "accent": "#00FFFF"}
      }
    }
  },
  "enforcer": {
    "archetype": "humanoid",
    "faction": "corp",
    "palette": "corp_grey",
    "anatomy": {"build": "heavy", "gender": "neutral", "head_count": 6.8},
    "face": {"preset": "blank_visor", "scale": 1.0},
    "skin": {"tone": "#0A0A0A"},
    "pose": {"preset": "neutral_a"},
    "hands": {"left": {"preset": "open_relaxed"}, "right": {"preset": "open_relaxed"}},
    "hair": {"style": "visor", "color": "#0A0A0A"},
    "accessories": [
      {"type": "armor_plating", "color": "#1A1A1A", "attach": "full_body"}
    ],
    "fx": [{"type": "scanning_line", "color": "#DC143C"}],
    "looks": {
      "default": {
        "pieces": ["bodysuit_seamless", "visor_head"],
        "colors": {"bodysuit": "#DC143C", "visor": "#1A1A1A", "scan_line": "#DC143C"}
      }
    }
  },
  "cryptolocker": {
    "archetype": "bot",
    "faction": "corp",
    "palette": "corp_grey",
    "colors": {"chassis": "#1A1A1A", "secondary": "#3A3A3A", "cage": "#FF00FF"},
    "gen": {
      "bot_class": "heavy_mech", "display_type": "industrial_lock",
      "locomotion": "tank_quad", "antenna_style": "none",
      "detail_stickers": false,
      "signature_fx": [
        {"type": "cage",          "color": "#FF00FF"},
        {"type": "terminal_data", "color": "#00FF00"}
      ]
    },
    "looks": {
      "default": {
        "pieces": ["box_torso", "wheel_base", "chest_display"],
        "colors": {"chassis": "#1A0A2A", "display": "#FF00FF", "accent": "#FF00FF"}
      }
    }
  },
  "syndicate": {
    "archetype": "humanoid",
    "faction": "corp",
    "palette": "corp_grey",
    "anatomy": {"build": "lean", "gender": "female", "head_count": 6.7},
    "face": {"preset": "oval_sharp", "scale": 1.0},
    "skin": {"tone": "#C8956A"},
    "pose": {"preset": "command"},
    "hands": {"left": {"preset": "open_relaxed"}, "right": {"preset": "open_relaxed"}},
    "hair": {"style": "styled", "color": "#1A1A1A"},
    "accessories": [
      {"type": "pitch_device", "color": "#2A2A2A", "attach": "hand_right"}
    ],
    "fx": [{"type": "aura", "color": "#FF00FF"}],
    "looks": {
      "default": {
        "pieces": ["blazer", "shirt_v", "lapels", "trousers_slim", "shoes_heeled"],
        "colors": {"blazer": "#111111", "shirt": "#222222", "trousers": "#111111", "shoes": "#0A0A0A"}
      }
    }
  },
  "auditor": {
    "archetype": "humanoid",
    "faction": "corp",
    "palette": "corp_grey",
    "anatomy": {"build": "average", "gender": "male", "head_count": 6.6},
    "face": {"preset": "narrow_aged", "scale": 1.0},
    "skin": {"tone": "#C8956A"},
    "pose": {"preset": "neutral_a", "shoulder_lean": 0.06},
    "hands": {"left": {"preset": "open_relaxed"}, "right": {"preset": "open_relaxed"}},
    "hair": {"style": "none", "color": "#1A1A1A"},
    "accessories": [
      {"type": "glasses",            "color": "#1A1A1A", "attach": "face"},
      {"type": "clipboard",          "color": "#D4D4D4", "attach": "hand_right"},
      {"type": "compliance_shield",  "color": "#FF00FF", "attach": "forearm_left"},
      {"type": "id_badge",           "color": "#7A7A7A", "attach": "chest"}
    ],
    "fx": [
      {"type": "shield",       "color": "#FF00FF"},
      {"type": "denied_stamp", "color": "#DC143C"}
    ],
    "looks": {
      "default": {
        "pieces": ["dress_shirt", "tie", "trousers_wide", "shoes_dress", "glasses_wire"],
        "colors": {"shirt": "#8A8A7A", "tie": "#444444", "trousers": "#3A3A3A", "shoes": "#1A1A1A"}
      }
    }
  }
}
```

- [ ] **Step 2: Update character_schema.py to accept new schema**

The updated `_validate_humanoid` accepts either old `gen` block or new `anatomy/face/hair/accessories/fx` blocks. Old tests continue to pass.

Replace the contents of `pipeline/character_schema.py`:

```python
VALID_BUILDS = {"lean", "athletic", "broad_athletic", "stocky", "heavy", "average"}
VALID_HAIR_STYLES = {"bob", "tousled", "undercut", "buzzcut", "styled", "visor", "none"}
VALID_SILHOUETTES = {"clean_severe", "broad", "lean_hunched", "imposing", "hunched", "relaxed"}
VALID_ACCESSORY_TYPES = {
    "hip_pouch", "laptop_bag", "lanyard", "wallet_chain", "lapel_pin",
    "glasses", "clipboard", "compliance_shield", "tablet", "armor_plating",
    "pitch_device", "id_badge", "coiled_cable",
}
VALID_ATTACH_POINTS = {
    "belt_right", "belt_left", "shoulder_left", "shoulder_right",
    "neck", "face", "chest_left", "chest", "forearm_left",
    "hand_right", "hand_left", "full_body", "cargo_right",
}
VALID_FX_TYPES = {
    "scanning_line", "cage", "shield", "aura",
    "screen_glow", "lapel_glow", "denied_stamp", "terminal_data",
}
VALID_BOT_CLASSES = {"companion", "heavy_mech"}
VALID_LOCOMOTION = {"gyro_single", "tank_quad"}
VALID_DISPLAY_TYPES = {"crt_boxy", "industrial_lock"}
VALID_ANTENNA_STYLES = {"dual_bent", "none"}

_HUMANOID_REQUIRED_GEN = [
    "head_count", "build", "face_scale", "body_template",
    "skin_tone", "hair", "silhouette", "accessories", "signature_fx",
]
_BOT_REQUIRED_GEN = [
    "bot_class", "display_type", "locomotion", "antenna_style",
    "detail_stickers", "signature_fx",
]


def validate_character(name: str, cfg: dict) -> None:
    archetype = cfg.get("archetype")
    if archetype == "humanoid":
        _validate_humanoid(name, cfg)
    elif archetype == "bot":
        _validate_bot(name, cfg)
    else:
        raise ValueError(f"{name}: unknown archetype {archetype!r}")


def _validate_humanoid(name: str, cfg: dict) -> None:
    if "anatomy" in cfg:
        _validate_humanoid_new(name, cfg)
    else:
        _validate_humanoid_legacy(name, cfg)


def _validate_humanoid_new(name: str, cfg: dict) -> None:
    anatomy = cfg.get("anatomy", {})
    build = anatomy.get("build", "athletic")
    if build not in VALID_BUILDS:
        raise ValueError(f"{name}: invalid build {build!r}")
    hair = cfg.get("hair", {})
    if hair:
        style = hair.get("style", "none")
        if style not in VALID_HAIR_STYLES:
            raise ValueError(f"{name}: invalid hair style {style!r}")
    has_look = cfg.get("looks") or cfg.get("look") or cfg.get("costumes")
    if not has_look:
        raise ValueError(f"{name}: costumes block missing or empty")
    for acc in cfg.get("accessories", []):
        if "type" not in acc:
            raise ValueError(f"{name}: accessory missing 'type' key")
        if acc["type"] not in VALID_ACCESSORY_TYPES:
            raise ValueError(f"{name}: invalid accessory type {acc['type']!r}")
        if "attach" not in acc:
            raise ValueError(f"{name}: accessory missing 'attach' key")
        if acc["attach"] not in VALID_ATTACH_POINTS:
            raise ValueError(f"{name}: invalid attach point {acc['attach']!r}")
    for fx in cfg.get("fx", []):
        if "type" not in fx:
            raise ValueError(f"{name}: fx missing 'type' key")
        if fx["type"] not in VALID_FX_TYPES:
            raise ValueError(f"{name}: invalid fx type {fx['type']!r}")


def _validate_humanoid_legacy(name: str, cfg: dict) -> None:
    gen = cfg.get("gen", {})
    for field in _HUMANOID_REQUIRED_GEN:
        if field not in gen:
            raise ValueError(f"{name}: missing required gen field: {field}")
    has_look = cfg.get("looks") or cfg.get("look") or cfg.get("costumes")
    if not has_look:
        raise ValueError(f"{name}: costumes block missing or empty")
    hair = gen["hair"]
    if not isinstance(hair, dict) or "style" not in hair or "color" not in hair:
        raise ValueError(f"{name}: hair must be {{style, color}} dict")
    if hair["style"] not in VALID_HAIR_STYLES:
        raise ValueError(f"{name}: invalid hair style {hair['style']!r}")
    strand_count = hair.get("strand_count")
    if strand_count is not None and (not isinstance(strand_count, int) or strand_count < 1):
        raise ValueError(f"{name}: hair.strand_count must be a positive int")
    highlight_color = hair.get("highlight_color")
    if highlight_color is not None and not isinstance(highlight_color, str):
        raise ValueError(f"{name}: hair.highlight_color must be a hex string or null")
    if gen["build"] not in VALID_BUILDS:
        raise ValueError(f"{name}: invalid build {gen['build']!r}")
    if gen["silhouette"] not in VALID_SILHOUETTES:
        raise ValueError(f"{name}: invalid silhouette {gen['silhouette']!r}")
    for acc in gen.get("accessories", []):
        if "type" not in acc:
            raise ValueError(f"{name}: accessory missing 'type' key")
        if acc["type"] not in VALID_ACCESSORY_TYPES:
            raise ValueError(f"{name}: invalid accessory type {acc['type']!r}")
        if "attach" not in acc:
            raise ValueError(f"{name}: accessory missing 'attach' key")
        if acc["attach"] not in VALID_ATTACH_POINTS:
            raise ValueError(f"{name}: invalid attach point {acc['attach']!r}")
    for fx in gen.get("signature_fx", []):
        if "type" not in fx:
            raise ValueError(f"{name}: signature_fx missing 'type' key")
        if fx["type"] not in VALID_FX_TYPES:
            raise ValueError(f"{name}: invalid fx type {fx['type']!r}")


def _validate_bot(name: str, cfg: dict) -> None:
    gen = cfg.get("gen", {})
    for field in _BOT_REQUIRED_GEN:
        if field not in gen:
            raise ValueError(f"{name}: missing required gen field: {field}")
    if gen["bot_class"] not in VALID_BOT_CLASSES:
        raise ValueError(f"{name}: invalid bot_class {gen['bot_class']!r}")
    if gen["locomotion"] not in VALID_LOCOMOTION:
        raise ValueError(f"{name}: invalid locomotion {gen['locomotion']!r}")
    if gen["display_type"] not in VALID_DISPLAY_TYPES:
        raise ValueError(f"{name}: invalid display_type {gen['display_type']!r}")
    if gen["antenna_style"] not in VALID_ANTENNA_STYLES:
        raise ValueError(f"{name}: invalid antenna_style {gen['antenna_style']!r}")
    for fx in gen.get("signature_fx", []):
        if "type" not in fx:
            raise ValueError(f"{name}: signature_fx missing 'type' key")
        if fx["type"] not in VALID_FX_TYPES:
            raise ValueError(f"{name}: invalid fx type {fx['type']!r}")
```

- [ ] **Step 3: Write new schema validation tests**

Append to `tests/test_character_schema.py`:

```python
def test_new_schema_humanoid_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"build": "athletic", "gender": "female", "head_count": 6.8},
        "face": {"preset": "oval_sharp", "scale": 1.15},
        "skin": {"tone": "#B89870"},
        "hair": {"style": "bob", "color": "#3D2B1A"},
        "accessories": [],
        "fx": [],
        "looks": {"office": {"pieces": ["blazer"], "colors": {"blazer": "#2A3447"}}},
    }
    validate_character("sasha", cfg)


def test_new_schema_invalid_build_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"build": "superhero", "gender": "female"},
        "looks": {"default": {"pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*build.*superhero"):
        validate_character("sasha", cfg)


def test_new_schema_all_9_characters_in_registry_pass():
    import json, os
    path = os.path.join(os.path.dirname(__file__), "..", "registry", "characters.json")
    registry = json.load(open(path))
    for name, cfg in registry.items():
        validate_character(name, cfg)
```

- [ ] **Step 4: Run all schema tests**

```
.venv\Scripts\python.exe -m pytest tests/test_character_schema.py -v
```

Expected: all PASS (old tests still pass, new tests pass)

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: no regressions from tasks 1–3

- [ ] **Step 6: Commit**

```bash
git add registry/characters.json pipeline/character_schema.py tests/test_character_schema.py
git commit -m "feat: add registry/characters.json (new schema) and update character_schema to accept both schemas"
```

---

## Task 5: Update anatomy_profiles.py + gp_utils.py + gen_humanoid_template.py

**Files:**
- Modify: `pipeline/anatomy_profiles.py`
- Modify: `pipeline/gp_utils.py`
- Modify: `pipeline/gen_humanoid_template.py`

- [ ] **Step 1: Update anatomy_profiles.py to load from registry**

The existing `resolve_anatomy(gen)` signature is kept. `BASE_HUMANOID` is still exported (loaded from JSON) so `test_anatomy_profiles.py` continues to pass.

Replace `pipeline/anatomy_profiles.py`:

```python
import json
import os

_REGISTRY_DIR = os.path.join(os.path.dirname(__file__), "..", "registry")
_BASE_ANATOMY_PATH = os.path.join(_REGISTRY_DIR, "base_anatomy.json")


def _load_base():
    with open(_BASE_ANATOMY_PATH) as f:
        return json.load(f)


_DATA = _load_base()
BASE_HUMANOID = _DATA["base"].copy()
GENDER_PRESETS = _DATA["gender_presets"]
FACE_PRESETS   = _DATA["face_presets"]
BUILD_PRESETS  = _DATA["build_presets"]


def resolve_anatomy(gen: dict) -> dict:
    params = BASE_HUMANOID.copy()
    if "head_count" in gen:
        params["head_count"] = gen["head_count"]
    params.update(BUILD_PRESETS.get(gen.get("build", "athletic"), {}))
    params.update(GENDER_PRESETS.get(gen.get("gender", "neutral"), {}))
    params.update(FACE_PRESETS.get(gen.get("face_shape", ""), {}))
    params.update(gen.get("anatomy", {}))
    return params
```

- [ ] **Step 2: Run existing anatomy tests**

```
.venv\Scripts\python.exe -m pytest tests/test_anatomy_profiles.py -v
```

Expected: all PASS — `BASE_HUMANOID` still importable, `resolve_anatomy` still works

- [ ] **Step 3: Add show_stroke to make_gp_material in gp_utils.py**

Find `make_gp_material` in `pipeline/gp_utils.py` and add the `show_stroke` parameter. The function currently looks like:

```python
def make_gp_material(name, fill_color=None, stroke_color=(0.0, 0.0, 0.0, 1.0)):
```

Replace it with:

```python
def make_gp_material(name, fill_color=None, stroke_color=(0.0, 0.0, 0.0, 1.0), show_stroke=True):
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    if fill_color is not None:
        gp.show_fill = True
        gp.fill_color = fill_color
    else:
        gp.show_fill = False
    gp.show_stroke = show_stroke
    gp.color = stroke_color
    return mat
```

- [ ] **Step 4: Update gen_humanoid_template.py to load materials from registry**

Find the `MATERIALS` list in `pipeline/gen_humanoid_template.py`. Replace it with a JSON loader. The function that builds the template should call `_load_materials()` instead of using the hardcoded list.

Add this at the top of `gen_humanoid_template.py` (after existing imports):

```python
import json as _json

def _load_materials():
    path = os.path.join(os.path.dirname(__file__), "..", "registry", "materials.json")
    return _json.load(open(path))
```

Then find where the MATERIALS list is used to create GP materials and replace with:

```python
for entry in _load_materials():
    fill   = hex_to_rgba(entry["fill"])   if entry["fill"]   else None
    stroke = hex_to_rgba(entry["stroke"]) if entry["stroke"] else (0.0, 0.0, 0.0, 1.0)
    mat = make_gp_material(
        entry["name"],
        fill_color   = fill,
        stroke_color = stroke,
        show_stroke  = entry["show_stroke"],
    )
    gp_data.materials.append(mat)
    mi[entry["name"]] = idx
    idx += 1
```

Delete the `MATERIALS = [...]` constant.

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/anatomy_profiles.py pipeline/gp_utils.py pipeline/gen_humanoid_template.py
git commit -m "feat: anatomy_profiles loads from registry JSON; gp_utils add show_stroke; gen_humanoid_template loads materials from registry"
```

---

## Task 6: Move existing JSON files to registry/, update CLI references

**Files:**
- Move: `shots_registry.json` → `registry/shots.json`
- Move: `layouts_registry.json` → `registry/layouts.json`
- Move: `render_profiles.json` → `registry/render_profiles.json`
- Move: `animations_registry.json` → `registry/animations.json`
- Modify: `pipeline/scene_builder.py`, `pipeline/render_scenes.py`, `pipeline/shot_expander.py`, `pipeline/build_all.py`, `pipeline/assemble_characters.py`

- [ ] **Step 1: Copy files to registry/**

```bash
cp shots_registry.json registry/shots.json
cp layouts_registry.json registry/layouts.json
cp render_profiles.json registry/render_profiles.json
cp animations_registry.json registry/animations.json
```

- [ ] **Step 2: Add registry loading tests**

Append to `tests/test_registry_loader.py`:

```python
def test_registry_shots_json_loads():
    path = os.path.join(REGISTRY_DIR, "shots.json")
    data = json.load(open(path))
    assert isinstance(data, dict)
    assert len(data) > 0


def test_registry_layouts_json_loads():
    path = os.path.join(REGISTRY_DIR, "layouts.json")
    data = json.load(open(path))
    assert isinstance(data, dict)


def test_registry_render_profiles_json_loads():
    path = os.path.join(REGISTRY_DIR, "render_profiles.json")
    data = json.load(open(path))
    assert isinstance(data, dict)


def test_registry_animations_json_loads():
    path = os.path.join(REGISTRY_DIR, "animations.json")
    data = json.load(open(path))
    assert isinstance(data, dict)
```

- [ ] **Step 3: Run those tests**

```
.venv\Scripts\python.exe -m pytest tests/test_registry_loader.py -v
```

Expected: all PASS

- [ ] **Step 4: Add --registry-dir argument to assemble_characters.py**

In `pipeline/assemble_characters.py`, find the `__main__` block and update the argument parsing:

```python
if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    registry_dir = "registry"
    if "--registry-dir" in args:
        idx = args.index("--registry-dir")
        if idx + 1 < len(args):
            registry_dir = args[idx + 1]

    reg_path = args[0] if len(args) > 0 and not args[0].startswith("--") else os.path.join(registry_dir, "characters.json")
    lib      = args[1] if len(args) > 1 and not args[1].startswith("--") else "library"
    out      = args[2] if len(args) > 2 and not args[2].startswith("--") else "characters"

    character_filter = None
    if "--character" in args:
        idx = args.index("--character")
        if idx + 1 < len(args):
            character_filter = args[idx + 1]

    if character_filter:
        registry = load_registry(reg_path)
        cfg = registry.get(character_filter)
        if cfg is None:
            print(f"[assemble] Character not found: {character_filter}")
            sys.exit(1)
        assemble_character(character_filter, cfg, lib, out)
    else:
        main(reg_path, lib, out)
```

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add registry/shots.json registry/layouts.json registry/render_profiles.json registry/animations.json pipeline/assemble_characters.py tests/test_registry_loader.py
git commit -m "feat: move all JSON config files to registry/; add --registry-dir to assemble_characters"
```

---

## Task 7: Remove module-level constants from costume_pieces.py

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Create: `tests/test_parametric_pieces.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_parametric_pieces.py`:

```python
import pytest
import pipeline.costume_pieces as cp


def test_no_module_level_torso_constant():
    assert not hasattr(cp, "_TORSO_HW_S"), "_TORSO_HW_S must not be a module constant"


def test_no_module_level_arm_constant():
    assert not hasattr(cp, "_ARM_W"), "_ARM_W must not be a module constant"


def test_no_module_level_jacket_waist_constant():
    assert not hasattr(cp, "_JACKET_WAIST_HW"), "_JACKET_WAIST_HW must not be a module constant"


def test_no_module_level_hip_constant():
    assert not hasattr(cp, "_HIP_HW"), "_HIP_HW must not be a module constant"


_ANATOMY = {
    "torso_hw_s": 0.44, "arm_w": 0.20, "jacket_waist_hw": 0.46,
    "hip_hw": 0.68, "shoulder_slope": 0.04, "waist_pinch": 0.80,
    "leg_w": 0.30, "eye_rx": 0.165, "eye_rz": 0.090,
    "brow_weight": 35, "jaw_taper": 0.68, "face_width": 0.78,
}
_COLORS_OFFICE = {
    "blazer": "#2A3447", "shirt": "#B8D0E4", "trousers": "#2A3447",
    "shoes": "#1E2535", "accent": "#00FFFF",
}


def test_blazer_params_reads_torso_from_anatomy():
    p = cp.BlazerParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.torso_hw_s == 0.44


def test_blazer_params_reads_arm_from_anatomy():
    p = cp.BlazerParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.arm_w == 0.20


def test_blazer_params_piece_override_wins():
    p = cp.BlazerParams.resolve(_ANATOMY, _COLORS_OFFICE, {"lapel_width": 0.20})
    assert p.lapel_width == 0.20


def test_trousers_slim_params_reads_leg_w_from_anatomy():
    p = cp.TrousersSlimParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.leg_w == 0.30


def test_shirt_v_params_reads_from_anatomy():
    p = cp.ShirtVParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.jacket_waist_hw == 0.46


def test_shoes_heeled_params_resolve_returns_instance():
    p = cp.ShoesHeeledParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert isinstance(p, cp.ShoesHeeledParams)
```

- [ ] **Step 2: Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_parametric_pieces.py -v
```

Expected: the `test_no_module_level_*` tests FAIL (constants still exist)

- [ ] **Step 3: Remove module-level constants and update Params in costume_pieces.py**

In `pipeline/costume_pieces.py`, delete these four lines near the top:

```python
_TORSO_HW_S      = 0.50
_ARM_W            = 0.22
_JACKET_WAIST_HW  = 0.46
_HIP_HW           = 0.62
```

Then update `BlazerParams` to carry these as fields (they were previously module constants used by the private draw helpers):

```python
@dataclass
class BlazerParams:
    fill_color:        tuple  = (0.16, 0.20, 0.28, 1.0)
    shadow_color:      tuple  = (0.08, 0.10, 0.14, 1.0)
    torso_hw_s:        float  = 0.50
    arm_w:             float  = 0.22
    jacket_waist_hw:   float  = 0.46
    hip_hw:            float  = 0.62
    shoulder_slope:    float  = 0.03
    lapel_width:       float  = 0.12
    lapel_style:       str    = "notched"
    button_count:      int    = 2
    waist_suppression: float  = 0.92
    sleeve_taper:      float  = 0.88
    cuff_visible:      bool   = True
    pocket_flaps:      bool   = False

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict) -> "BlazerParams":
        known = {f for f in cls.__dataclass_fields__}
        safe_overrides = {k: v for k, v in overrides.items() if k in known}
        return cls(
            fill_color      = hex_to_rgba(colors.get("blazer", "#2A3447")),
            torso_hw_s      = anatomy.get("torso_hw_s",      0.50),
            arm_w           = anatomy.get("arm_w",           0.22),
            jacket_waist_hw = anatomy.get("jacket_waist_hw", 0.46),
            hip_hw          = anatomy.get("hip_hw",          0.62),
            shoulder_slope  = anatomy.get("shoulder_slope",  0.03),
            **safe_overrides,
        )
```

Update the private helper functions `_draw_jacket_body`, `_draw_shirt_v`, `_draw_left_lapel`, `_draw_right_lapel` to accept a params argument instead of using the deleted module constants. They are called only from within `draw_blazer`, so change:

```python
def _draw_jacket_body(frame, lm, suit_mat_idx, suit_fill=None):
    # was: sh_neck_hw = (_TORSO_HW_S + _ARM_W) * 0.82
    # now: called with params
```

to accept `p: BlazerParams`:

```python
def _draw_jacket_body(frame, lm, p: "BlazerParams", suit_mat_idx, suit_fill=None):
    _, neck_z   = lm["neck_bottom"]
    _, armpit_z = lm["armpit_left"]
    _, waist_z  = lm["waist_left"]
    _, hl_z     = lm["hip_left"]
    _, hr_z     = lm["hip_right"]

    sh_neck_hw = (p.torso_hw_s + p.arm_w) * 0.82
    arm_o      = p.torso_hw_s + 0.05
    sh_peak_z  = neck_z - 0.20

    add_polyline_stroke(frame, [
        ( 0.0,               0.01, neck_z),
        ( sh_neck_hw,        0.01, neck_z),
        ( arm_o,             0.01, sh_peak_z),
        ( arm_o - 0.01,      0.01, armpit_z),
        ( p.jacket_waist_hw, 0.01, waist_z + 0.08),
        ( p.hip_hw,          0.01, hr_z),
        ( 0.0,               0.01, hr_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame, [
        ( 0.0,                0.01, neck_z),
        (-sh_neck_hw,         0.01, neck_z),
        (-arm_o,              0.01, sh_peak_z),
        (-arm_o + 0.01,       0.01, armpit_z),
        (-p.jacket_waist_hw,  0.01, waist_z + 0.08),
        (-p.hip_hw,           0.01, hl_z),
        ( 0.0,                0.01, hl_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)
```

Update `draw_blazer` to pass `p` through to helpers:

```python
def draw_blazer(lm: dict, p: BlazerParams) -> list:
    adapter = GpAdapter()
    suit_mat_idx = 0  # resolved by adapter at apply time
    _draw_jacket_body(adapter._frame_placeholder, lm, p, suit_mat_idx)
    ...
```

Apply the same pattern to every other Params class in the file. For each:
- Add anatomy fields (`torso_hw_s`, `arm_w`, `jacket_waist_hw`, `hip_hw`, `leg_w`) to the dataclass as needed by that piece
- Add `resolve(anatomy, colors, overrides)` classmethod that reads from anatomy dict
- Update any private helpers that used the deleted constants to accept params

Key pieces to update and what anatomy fields they need:

| Piece | Anatomy fields needed |
|---|---|
| `BlazerParams` | torso_hw_s, arm_w, jacket_waist_hw, hip_hw, shoulder_slope |
| `ShirtVParams` | jacket_waist_hw |
| `LapelParams` | torso_hw_s |
| `TrousersSlimParams` | hip_hw, leg_w |
| `ShoesHeeledParams` | leg_w |
| `CuffsParams` | arm_w, torso_hw_s |
| `LeatherJacketParams` | torso_hw_s, arm_w, hip_hw |
| `HoodieParams` | torso_hw_s, arm_w, hip_hw |
| `CargoTrousersParams` | hip_hw, leg_w |
| `BootsTacticalParams` | leg_w |
| `BodysuitParams` | torso_hw_s, arm_w, hip_hw, leg_w |

For pieces that currently have no `resolve()` classmethod, add:

```python
@classmethod
def resolve(cls, anatomy: dict, colors: dict, overrides: dict) -> "ThisParams":
    known = {f for f in cls.__dataclass_fields__}
    safe_overrides = {k: v for k, v in overrides.items() if k in known}
    return cls(
        # anatomy fields:
        torso_hw_s = anatomy.get("torso_hw_s", 0.50),
        # ... other anatomy fields this piece uses
        # color fields:
        fill_color = hex_to_rgba(colors.get("relevant_key", "#default")),
        **safe_overrides,
    )
```

- [ ] **Step 4: Run parametric piece tests**

```
.venv\Scripts\python.exe -m pytest tests/test_parametric_pieces.py -v
```

Expected: all PASS

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: no regressions

- [ ] **Step 6: Commit**

```bash
git add pipeline/costume_pieces.py tests/test_parametric_pieces.py
git commit -m "feat: remove module-level constants from costume_pieces; all Params.resolve() reads from anatomy dict"
```

---

## Task 8: Update assemble_characters.py to use Registry + fix color chain

**Files:**
- Modify: `pipeline/assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_assemble_characters.py` (or create it if it doesn't yet cover these cases):

```python
from unittest.mock import MagicMock, patch
from pipeline.assemble_characters import apply_color_overrides, HUMANOID_SLOT_MAP


def _make_mock_gp_data(mat_names):
    mats = []
    for name in mat_names:
        mat = MagicMock()
        mat.name = name
        mat.grease_pencil = MagicMock()
        mat.grease_pencil.fill_color = (0.0, 0.0, 0.0, 1.0)
        mats.append(mat)
    gp_data = MagicMock()
    gp_data.materials = mats
    return gp_data


def test_apply_color_overrides_sets_suit_fill_from_blazer_key():
    gp_data = _make_mock_gp_data(["GP.Suit", "GP.Shirt"])
    apply_color_overrides(gp_data, {"blazer": "#2A3447"}, HUMANOID_SLOT_MAP)
    suit_mat = gp_data.materials[0]
    assert suit_mat.grease_pencil.fill_color != (0.0, 0.0, 0.0, 1.0)


def test_apply_color_overrides_sets_shirt_fill_from_shirt_key():
    gp_data = _make_mock_gp_data(["GP.Suit", "GP.Shirt"])
    apply_color_overrides(gp_data, {"shirt": "#B8D0E4"}, HUMANOID_SLOT_MAP)
    shirt_mat = gp_data.materials[1]
    assert shirt_mat.grease_pencil.fill_color != (0.0, 0.0, 0.0, 1.0)


def test_humanoid_slot_map_has_required_keys():
    required = {"blazer", "shirt", "trousers", "shoes", "vest", "hoodie",
                "jacket", "jeans", "boots", "tie"}
    for key in required:
        assert key in HUMANOID_SLOT_MAP, f"HUMANOID_SLOT_MAP missing key: {key}"
```

- [ ] **Step 2: Run to confirm test state**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v -k "color_overrides or slot_map"
```

Note which tests pass and which fail.

- [ ] **Step 3: Extend HUMANOID_SLOT_MAP for look color keys**

In `pipeline/assemble_characters.py`, extend `HUMANOID_SLOT_MAP` so all look color keys map to the right GP material slot:

```python
HUMANOID_SLOT_MAP = {
    # existing entries
    "suit":       "GP.Suit",
    "jacket":     "GP.Suit",
    "jumpsuit":   "GP.Suit",
    "hoodie":     "GP.Suit",
    "chassis":    "GP.Suit",
    "undershirt": "GP.Shirt",
    "shirt":      "GP.Shirt",
    "blazer":     "GP.Suit",
    "trousers":   "GP.Suit",
    "jeans":      "GP.Suit",
    "boots":      "GP.Suit",
    "shoes":      "GP.Suit",
    "vest":       "GP.Suit",
    "tie":        "GP.Accent",
    "sneakers":   "GP.Accent",
    "glow":       "GP.Glow",
    "display":    "GP.Glow",
    "accent":     "GP.Accent",
    "visor":      "GP.Accent",
    "cage":       "GP.Accent",
    "terminal":   "GP.Glow",
    "secondary":  "GP.Accent",
    # look color keys
    "bodysuit":   "GP.Suit",
    "scan_line":  "GP.Accent",
}
```

- [ ] **Step 4: Update assemble_character to use Registry for new schema characters**

In `pipeline/assemble_characters.py`, add Registry import and update `assemble_character` to resolve anatomy via Registry when the new schema is detected:

```python
from pipeline.registry_loader import Registry as _Registry

_REGISTRY = None

def _get_registry() -> _Registry:
    global _REGISTRY
    if _REGISTRY is None:
        import os
        registry_dir = os.path.join(os.path.dirname(__file__), "..", "registry")
        _REGISTRY = _Registry(registry_dir)
    return _REGISTRY
```

Inside `assemble_character`, replace the old `resolve_anatomy(gen)` call:

```python
    # Old (remove this):
    # from pipeline.anatomy_profiles import resolve_anatomy
    # anatomy = resolve_anatomy(gen)

    # New:
    if "anatomy" in cfg:
        anatomy = _get_registry().resolve_anatomy(cfg)
        gen = cfg.get("gen", {})
        gen["gender"] = cfg["anatomy"].get("gender", "neutral")
        gen["head_count"] = cfg["anatomy"].get("head_count", 5.0)
        gen["build"] = cfg["anatomy"].get("build", "athletic")
        gen["hair"] = cfg.get("hair", gen.get("hair", {"style": "none", "color": "#000000"}))
        gen["accessories"] = cfg.get("accessories", gen.get("accessories", []))
        gen["signature_fx"] = cfg.get("fx", gen.get("signature_fx", []))
    else:
        from pipeline.anatomy_profiles import resolve_anatomy
        anatomy = resolve_anatomy(gen)
```

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add pipeline/assemble_characters.py
git commit -m "feat: assemble_characters uses Registry for new schema; extend HUMANOID_SLOT_MAP for look color keys"
```

---

## Task 9: Fix hair bob + apply_signature_fx to use registry

**Files:**
- Modify: `pipeline/stroke_variants.py`
- Modify: `pipeline/assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_stroke_variants.py`:

```python
from unittest.mock import MagicMock, patch


def test_attach_hair_bob_reads_cap_from_registry():
    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.materials = []
        mock_gp_obj.data.layers = MagicMock()
        mock_mat = MagicMock()
        mock_mat.name = "GP.Hair"
        mock_mat.grease_pencil = MagicMock()
        mock_gp_obj.data.materials = [mock_mat]
        import os, json
        registry_dir = os.path.join(os.path.dirname(__file__), "..", "registry")
        hair_styles = json.load(open(os.path.join(registry_dir, "hair_styles.json")))
        bob_def = hair_styles["bob"]
        assert bob_def["mode"] == "procedural"
        assert "cap_top_z" in bob_def
        assert "cap_half_w" in bob_def
```

- [ ] **Step 2: Update attach_hair bob branch in stroke_variants.py**

In `pipeline/stroke_variants.py`, find the `attach_hair` function. Replace the hardcoded bob geometry constants with values loaded from `registry/hair_styles.json`:

```python
import json as _json
import os as _os

def _load_hair_styles():
    path = _os.path.join(_os.path.dirname(__file__), "..", "registry", "hair_styles.json")
    return _json.load(open(path))


def attach_hair(scene, gp_obj, hair_config: dict, hair_library_path: str) -> None:
    style = hair_config["style"]
    color = hair_config["color"]

    if style == "none":
        return

    hair_styles = _load_hair_styles()

    if style == "bob":
        style_def = hair_styles["bob"]
        rgba = hex_to_rgba(color)
        for mat in gp_obj.data.materials:
            if mat and mat.name == "GP.Hair":
                mat.grease_pencil.fill_color = rgba

        strand_count   = hair_config.get("strand_count", style_def.get("strand_count", 0))
        highlight_hex  = hair_config.get("highlight_color")
        cap_top_z      = style_def["cap_top_z"]
        cap_bottom_z   = style_def["cap_bottom_z"]
        cap_half_w     = style_def["cap_half_w"]
        inward_curve   = style_def["inward_curve"]
        strand_width   = style_def["strand_width"]
        highlight_width = style_def["highlight_width"]
        highlight_pts  = style_def["highlight_pts"]

        if strand_count or highlight_hex:
            overlay_layer = new_gp_layer(gp_obj.data, "detail.hair")
            overlay_frame = new_gp_frame(overlay_layer, 1)
            hair_mat_idx = next(
                (i for i, m in enumerate(gp_obj.data.materials) if m and m.name == "GP.Hair"), 0
            )
            for i in range(strand_count):
                t = (i + 1) / (strand_count + 1)
                sx = -cap_half_w + t * cap_half_w * 2
                add_polyline_stroke(
                    overlay_frame,
                    [(sx, 0, cap_top_z - abs(sx) * inward_curve),
                     (sx * 0.95, 0, cap_bottom_z)],
                    mat_idx=hair_mat_idx, line_width=strand_width, cyclic=False,
                )
            if highlight_hex:
                h_rgba = hex_to_rgba(highlight_hex)
                hl_mat = make_gp_material("GP.Hair.Highlight",
                                          fill_color=h_rgba, stroke_color=h_rgba)
                hl_mat.grease_pencil.show_fill = False
                gp_obj.data.materials.append(hl_mat)
                hl_idx = len(gp_obj.data.materials) - 1
                pts = [(p[0], 0, p[1]) for p in highlight_pts]
                add_polyline_stroke(overlay_frame, pts,
                                    mat_idx=hl_idx, line_width=highlight_width, cyclic=False)
        return

    # library-loaded styles: same as before
    style_def = hair_styles.get(style, {})
    if style_def.get("mode") == "none":
        return

    for layer in gp_obj.data.layers:
        if layer.name == "fill.hair":
            for frame in layer.frames:
                frame.drawing.remove_strokes()

    bpy.ops.wm.append(
        filepath=hair_library_path + "/Collection/" + style,
        directory=hair_library_path + "/Collection/",
        filename=style,
    )
    hair_name = f"hair.{style}"
    if hair_name in bpy.data.objects:
        hair_obj = bpy.data.objects[hair_name]
        arm_obj = _get_armature(gp_obj)
        if arm_obj:
            hair_obj.parent = arm_obj
            hair_obj.parent_type = "BONE"
            hair_obj.parent_bone = "head"
        else:
            hair_obj.parent = gp_obj
        _override_first_material_fill(hair_obj, color)
```

- [ ] **Step 3: Update apply_signature_fx in assemble_characters.py to use registry**

Replace `apply_signature_fx` in `pipeline/assemble_characters.py`:

```python
def apply_signature_fx(gp_data, fx_list: list) -> None:
    if not fx_list:
        return
    import os, json as _json
    fx_types_path = os.path.join(os.path.dirname(__file__), "..", "registry", "fx_types.json")
    fx_types = _json.load(open(fx_types_path))

    fx_layer = new_gp_layer(gp_data, "fx")
    frame    = new_gp_frame(fx_layer, 1)

    for fx in fx_list:
        fx_type   = fx["type"]
        color_hex = fx["color"]
        rgba      = hex_to_rgba(color_hex)
        fx_def    = fx_types.get(fx_type, {})
        size      = fx.get("size", fx_def.get("default_size", 0.05))

        from pipeline.gp_utils import make_gp_material, add_rect_stroke
        mat_name = f"GP.FX.{fx_type}"
        mat = make_gp_material(
            mat_name,
            fill_color   = rgba if fx_def.get("show_fill", False) else None,
            stroke_color = rgba,
            show_stroke  = fx_def.get("show_stroke", False),
        )
        if fx_def.get("show_fill", False):
            mat.grease_pencil.show_fill = True
        gp_data.materials.append(mat)
        mat_idx = len(gp_data.materials) - 1
        add_rect_stroke(frame, -size, -size, size, size, mat_idx=mat_idx, line_width=5)
```

- [ ] **Step 4: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add pipeline/stroke_variants.py pipeline/assemble_characters.py
git commit -m "feat: hair bob geometry and FX types loaded from registry JSON; remove hardcoded coordinates"
```

---

## Task 10: MCP Diagnostic Session — Sasha

**Goal:** Understand exactly what is broken in the current Sasha render using the live Blender session. No code changes in this task — diagnostics only.

**Prerequisite:** Blender 5.1 is open with MCP server running (`3D viewport → N → MCP tab → Start MCP Server`). Verify: `claude mcp list` shows blender as Connected.

- [ ] **Step 1: Open and assemble Sasha in the live session**

Via `mcp__blender__execute_blender_code`:

```python
import bpy, sys, os
sys.path.insert(0, r"C:\Users\Stephen\Documents\DevSecOps_2")
import importlib

# Run the assembler for Sasha using new registry schema
exec(open(r"C:\Users\Stephen\Documents\DevSecOps_2\pipeline\gen_humanoid_template.py").read())
build_humanoid_template(r"C:\Users\Stephen\Documents\DevSecOps_2\library\humanoid_template.blend")
print("Template built")
```

Then:

```python
import bpy, sys
sys.path.insert(0, r"C:\Users\Stephen\Documents\DevSecOps_2")
exec(open(r"C:\Users\Stephen\Documents\DevSecOps_2\pipeline\assemble_characters.py").read())
import json
cfg = json.load(open(r"C:\Users\Stephen\Documents\DevSecOps_2\registry\characters.json"))["sasha"]
assemble_character("sasha", cfg,
    library_dir=r"C:\Users\Stephen\Documents\DevSecOps_2\library",
    output_dir=r"C:\Users\Stephen\Documents\DevSecOps_2\characters")
print("Sasha assembled")
```

- [ ] **Step 2: Print GP layer stack**

```python
import bpy
gp_obj = bpy.data.objects.get("HUM.GP")
if gp_obj:
    print(f"Total layers: {len(gp_obj.data.layers)}")
    for i, layer in enumerate(gp_obj.data.layers):
        frames = [f.frame_number for f in layer.frames]
        print(f"  [{i:2d}] {layer.name:40s}  frames={frames}")
else:
    print("HUM.GP not found — objects:", [o.name for o in bpy.data.objects])
```

Record the output. Face layers (`face.base`, `face.brows`, `face.eyes`, `face.mouth`) should appear ABOVE (lower index) than costume layers.

- [ ] **Step 3: Check material fill colors**

```python
import bpy
gp_obj = bpy.data.objects.get("HUM.GP")
if gp_obj:
    for mat in gp_obj.data.materials:
        if mat:
            gp = mat.grease_pencil
            fc = tuple(round(c, 3) for c in gp.fill_color)
            print(f"{mat.name:25s}  fill={fc}  show_fill={gp.show_fill}  show_stroke={gp.show_stroke}")
```

Record. `GP.Suit` should be dark navy (approx 0.027, 0.040, 0.078). `GP.Shirt` should be ice blue. If they are defaults (0, 0, 0 or 0.8, 0.8, 0.8), the color chain is broken.

- [ ] **Step 4: Check camera setup**

```python
import bpy
for obj in bpy.data.objects:
    if obj.type == "CAMERA":
        print(f"{obj.name:30s}  loc={tuple(round(v,3) for v in obj.location)}  ortho={obj.data.ortho_scale:.2f}")
```

`ortho_scale` should be ~6.0 for a 5-head template.

- [ ] **Step 5: Check landmark coordinates**

```python
import sys
sys.path.insert(0, r"C:\Users\Stephen\Documents\DevSecOps_2")
from pipeline.gen_humanoid_template import compute_landmarks
from pipeline.registry_loader import Registry
reg = Registry(r"C:\Users\Stephen\Documents\DevSecOps_2\registry")
cfg = __import__("json").load(open(r"C:\Users\Stephen\Documents\DevSecOps_2\registry\characters.json"))["sasha"]
anatomy = reg.resolve_anatomy(cfg)
lm = compute_landmarks({**anatomy, "head_count": 5.0})
for name, val in sorted(lm.items()):
    print(f"  {name:25s} = {tuple(round(v,3) for v in val)}")
```

Record the landmark coordinates. `neck_bottom` should be near z=3.9 for a 5-head character. If neck_bottom is at z>4.5, the body template has a different scale assumption.

- [ ] **Step 6: Trigger a viewport render and view result**

```python
import bpy
scene = bpy.context.scene
cams = [o for o in bpy.data.objects if o.type == "CAMERA" and "front" in o.name]
if cams:
    scene.camera = cams[0]
    bpy.ops.render.render(write_still=True)
    scene.render.filepath = r"C:\Users\Stephen\Documents\DevSecOps_2\renders\sasha\mcp_diag_front.png"
    bpy.ops.render.render(write_still=True)
    print("Render saved")
```

View `renders/sasha/mcp_diag_front.png` and compare against `characters/sasha/front.jpeg`.

- [ ] **Step 7: Document findings**

Note in the next task (Task 11) what specific issues were found. Common expected findings:
- **Layer order wrong**: costume layers above face layers → fix the reorder loop
- **Colors wrong**: GP materials still at defaults → fix color chain call order
- **Geometry wrong**: blazer too tall, collar covers head → adjust landmark z values or blazer collar height param
- **Camera wrong**: character cut off or too small → adjust ortho_scale or camera position

No commit in this task. Diagnostic outputs go into Task 11 as inputs.

---

## Task 11: MCP Fix Loop — Iterate Until Viewport Passes

**Goal:** Fix all geometry, layer, and color issues found in Task 10. Each fix is tested live in the Blender viewport before committing to code.

This task is iterative — steps repeat until the viewport result matches the reference. The specific fixes depend on Task 10 diagnostic output. The patterns below cover the most likely issues.

- [ ] **Step 1: Fix layer ordering if face layers are below costume layers**

If Task 10 showed costume layers at lower index than face layers (render-order: above), the reorder condition is inverted. In `pipeline/assemble_characters.py`, find the reorder loop:

```python
while cur_idx != -1 and cur_idx > face_idx and moves < max_moves:
    gp_obj.data.layers.move(layer, 'DOWN')
```

Verify via MCP that `'DOWN'` moves toward index 0 (top of render stack) in GP v3. If the semantics are reversed, change to `'UP'`. Test via MCP:

```python
import bpy
gp = bpy.data.objects["HUM.GP"].data
for i, l in enumerate(gp.layers):
    print(i, l.name)
```

Check before and after `gp.layers.move(layer, 'DOWN')` which direction the index moves.

- [ ] **Step 2: Fix color chain if GP materials show defaults**

If Task 10 showed `GP.Suit` fill at (0,0,0) or defaults, the look colors are not reaching the materials. Verify in MCP that `apply_color_overrides` is being called with the correct args:

```python
import bpy
gp_obj = bpy.data.objects["HUM.GP"]
# Manually apply what the assembler should do:
from pipeline.gp_utils import hex_to_rgba
from pipeline.assemble_characters import HUMANOID_SLOT_MAP
colors = {"blazer": "#2A3447", "shirt": "#B8D0E4", "trousers": "#2A3447"}
for color_key, hex_val in colors.items():
    mat_name = HUMANOID_SLOT_MAP.get(color_key)
    if mat_name:
        for mat in gp_obj.data.materials:
            if mat and mat.name == mat_name:
                mat.grease_pencil.fill_color = hex_to_rgba(hex_val)
                print(f"Set {mat_name} → {hex_val}")
```

If this works in MCP, the issue is that `apply_color_overrides` is called before materials exist. Check call order in `assemble_character` and move the call to after `gp_obj` has its materials loaded.

- [ ] **Step 3: Fix blazer collar height if it covers the face**

If the blazer collar geometry extends above `neck_bottom` z, reduce the collar height. In `registry/characters.json`, add to Sasha's blazer params:

```json
{"type": "blazer", "params": {"collar_height": 0.10, "lapel_width": 0.14, ...}}
```

And update `BlazerParams`:

```python
collar_height: float = 0.15  # how far above neck_bottom collar rises
```

In `_draw_jacket_body`, the neck point is currently:
```python
( 0.0, 0.01, neck_z)
```

Reduce it:
```python
( 0.0, 0.01, neck_z - p.collar_height)
```

Test the change via MCP execute on the running scene before committing.

- [ ] **Step 4: Fix limb geometry if arms/legs are malformed rectangles**

If arms or legs render as flat rectangles, the stroke coordinates are not scaled correctly. The template body is drawn at `head_count=5.0`. Check if `apply_scale_to_gp_object` is being called correctly:

```python
import bpy, sys
sys.path.insert(0, r"C:\Users\Stephen\Documents\DevSecOps_2")
from pipeline.stroke_variants import apply_scale_to_gp_object
gp_obj = bpy.data.objects["HUM.GP"]
print("Before scale — layer count:", len(gp_obj.data.layers))
# print a few body stroke z values:
body_layer = gp_obj.data.layers.get("body")
if body_layer and body_layer.frames:
    for stroke in body_layer.frames[0].drawing.strokes:
        pts = [p.position[2] for p in stroke.points]
        print("z values:", [round(z, 3) for z in pts[:5]])
```

If body stroke z values are outside [0, 5.0], the template was built at a different scale than expected.

- [ ] **Step 5: Iterate registry params until proportions match reference**

With Sasha's `characters/sasha/front.jpeg` as the target, adjust these params in `registry/characters.json` and re-assemble via MCP each time:

```json
"anatomy": {
  "head_count": 6.8,      // adjust if character too tall/short
  "torso_hw_s": 0.44,     // adjust if shoulders too wide/narrow
  "hip_hw": 0.68,         // adjust if hips wrong
  "neck_frac": 0.072      // adjust if neck too long/short
}
```

Re-assemble after each param change:

```python
import bpy, sys, json
sys.path.insert(0, r"C:\Users\Stephen\Documents\DevSecOps_2")
exec(open(r"C:\Users\Stephen\Documents\DevSecOps_2\pipeline\assemble_characters.py").read())
cfg = json.load(open(r"C:\Users\Stephen\Documents\DevSecOps_2\registry\characters.json"))["sasha"]
assemble_character("sasha", cfg, "library", "characters")
```

- [ ] **Step 6: Commit each fix separately as it passes**

After each fix is confirmed working in the viewport:

```bash
# Example — layer order fix:
git add pipeline/assemble_characters.py
git commit -m "fix: correct GP layer reorder direction in assemble_characters"

# Example — blazer collar height:
git add registry/characters.json pipeline/costume_pieces.py
git commit -m "fix: add collar_height param to BlazerParams; reduce default to clear face"

# Example — color chain fix:
git add pipeline/assemble_characters.py
git commit -m "fix: move apply_color_overrides call to after GP materials are loaded"
```

---

## Task 12: Full Headless Rebuild + Quality Gate

**Goal:** Confirm Sasha passes the visual quality checklist in a full headless render (not just MCP viewport).

- [ ] **Step 1: Run the full Sasha rebuild headless**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

- [ ] **Step 2: Score renders against quality checklist**

View each render in `renders/sasha/` and score 0–10:

**Silhouettes** (`silhouette_office_front.png`, `silhouette_office_side.png`, `silhouette_office_quarter.png`):
- Is the shape clearly readable as a professional woman in a suit?
- Does the bob haircut read as a distinct shape above the collar?
- Compare against `characters/sasha/silhouette.jpeg`
- Pass threshold: avg ≥ 7.0

**Turnarounds** (`turnaround_office_front.png`, `turnaround_office_side.png`, `turnaround_office_quarter.png`):
- Is the face visible with distinct features (eyes, brows, nose, mouth)?
- Do lapels, buttons, cuffs read clearly?
- Are proportions 6.8 heads?
- Compare against `characters/sasha/front.jpeg`, `side.jpeg`, `back.jpeg`
- Pass threshold: avg ≥ 7.0

**Emotions** (`emotion_neutral.png` through `emotion_defeated.png`):
- Are the 6 emotions visibly distinct from each other?
- Does neutral carry slight authority (she is never fully off-duty)?
- Pass threshold: avg ≥ 7.0

**Technical**:
- No stroke artefacts above head
- No fill bleeding or material defaults
- Stroke weights consistent (outline > detail > accent)
- Pass threshold: avg ≥ 8.0

- [ ] **Step 3: If any category fails, return to Task 11 MCP loop**

Adjust registry params only (no Python code changes needed for proportion/color tweaks). Re-run headless rebuild and re-score.

- [ ] **Step 4: Commit final registry params and update CHANGELOG**

Once all thresholds pass:

```bash
git add registry/characters.json
git commit -m "fix: sasha registry params tuned to pass visual quality gate (all categories ≥7.0)"
```

Update `CHANGELOG.md`:

```markdown
## 2026-06-13 (parametric character model)

**<hash>** - Registry/ folder established as single source of truth; all anatomy constants, materials, hair styles, pose presets migrated from Python to JSON; all costume piece Params read from anatomy dict; Sasha passes visual quality gate.
```

```bash
git add CHANGELOG.md
git commit -m "chore: changelog for parametric character model — Phase 1 and 2 complete"
```
