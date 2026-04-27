# Phase 2: Procedural Character Generation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate all 9 show-ready Grease Pencil character `.blend` files, render turnaround/emotion/silhouette sheets, and validate faction colors — entirely via headless Blender, driven by a single `build_all.py` entry point.

**Architecture:** Three layers: (1) five generator scripts produce library `.blend` files once; (2) assembler iterates `characters_registry.json` nine times to produce character `.blend` files; (3) `render_batch.py` + `validate_colors.py` produce and gate on PNG outputs. Each layer is independently runnable after its dependencies exist.

**Tech Stack:** Python 3.11, Blender 5.0 (Grease Pencil v3 API — `bpy.ops.object.grease_pencil_add`, `gp_data.layers`, `layer.frames`, `frame.strokes`), Pillow, scikit-learn (K-means), pytest + unittest.mock

---

## File Map

**New files:**
```
pipeline/gen_params.py              pure Python — vocabulary → stroke parameter dicts
pipeline/gp_utils.py                shared GP helpers (hex_to_rgba, make_gp_material, add_rect_stroke)
pipeline/gen_humanoid_template.py   generates library/humanoid_template.blend
pipeline/gen_bot_template.py        generates library/bot_template.blend
pipeline/gen_library.py             generates library/devsecops_library.blend
pipeline/gen_hair_library.py        generates library/hair_library.blend
pipeline/gen_props_library.py       generates library/props_library.blend
pipeline/stroke_variants.py         GP stroke point manipulation (scale, build variant, attach)
pipeline/emotion_frames.py          per-emotion stroke offset tables + frame writer
pipeline/assemble_characters.py     per-character assembler (9 iterations)
pipeline/render_batch.py            headless render runner (Workbench, 512×512)
pipeline/validate_colors.py         dominant colour extractor + ΔE validator
pipeline/build_all.py               top-level orchestrator (subprocess, fail-fast)

tests/test_gen_params.py
tests/test_gp_utils.py
tests/test_stroke_variants.py
tests/test_emotion_frames.py
tests/test_validate_colors.py
tests/test_assemble_characters.py
```

**Modified files:**
```
characters/characters_registry.json   add gen blocks for all 9 characters
requirements-dev.txt                   add Pillow, scikit-learn
.gitignore                             add library/*.blend, characters/**/*.blend, renders/, validation/
wheels/                                add Pillow + scikit-learn .whl files
```

---

## Task 1: Housekeeping — .gitignore, registry gen blocks, requirements

**Files:**
- Modify: `.gitignore`
- Modify: `characters/characters_registry.json`
- Modify: `requirements-dev.txt`

- [ ] **Step 1: Update .gitignore**

Add to `.gitignore`:
```
library/*.blend
characters/**/*.blend
renders/
validation/
```

- [ ] **Step 2: Add gen blocks to characters_registry.json**

Replace the entire file with:
```json
{
  "sasha": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"suit": "#2C2C2C", "undershirt": "#A2CFFE", "glow": "#00FFFF"},
    "gen": {
      "head_count": 5.5, "build": "athletic", "hair": "power_bob",
      "accessories": ["executive_tablet", "lapel_pin_cyan"], "silhouette": "clean_severe"
    }
  },
  "trevor": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"jacket": "#1A1A1A", "terminal": "#39FF14", "boots": "#4B3621"},
    "gen": {
      "head_count": 5.0, "build": "lean", "hair": "buzzcut",
      "accessories": ["tool_belt"], "silhouette": "relaxed"
    }
  },
  "neil": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"jumpsuit": "#BDB76B", "diagnostic": "#00FF41"},
    "gen": {
      "head_count": 4.8, "build": "stocky", "hair": "buzzcut",
      "accessories": ["tool_belt"], "silhouette": "compact"
    }
  },
  "lynx": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"hoodie": "#1A1A1A", "sneakers": "#D32F2F", "gloves": "#00FFFF"},
    "gen": {
      "head_count": 5.0, "build": "lean", "hair": "hood",
      "accessories": ["hoodie_overlay"], "silhouette": "relaxed"
    }
  },
  "steve": {
    "archetype": "bot", "faction": "crew", "palette": "crew_cyan",
    "colors": {"chassis": "#A0A0A0", "display": "#00FFFF"},
    "gen": {
      "display_type": "crt_boxy", "wheel_base": "gyro_single",
      "antenna_style": "dual_bent", "detail_stickers": true
    }
  },
  "enforcer": {
    "archetype": "humanoid", "faction": "corp", "palette": "corp_grey",
    "colors": {"chassis": "#1A1A1A", "visor": "#FF0000"},
    "gen": {
      "head_count": 5.5, "build": "heavy", "hair": "none",
      "accessories": [], "silhouette": "imposing"
    }
  },
  "cryptolocker": {
    "archetype": "bot", "faction": "corp", "palette": "corp_grey",
    "colors": {"chassis": "#2C2C2C", "cage": "#FF0080"},
    "gen": {
      "display_type": "crt_boxy", "wheel_base": "tank_quad",
      "antenna_style": "none", "detail_stickers": false
    }
  },
  "syndicate": {
    "archetype": "humanoid", "faction": "corp", "palette": "corp_grey",
    "colors": {"suit": "#1A1A1A", "accent": "#FF0080"},
    "gen": {
      "head_count": 5.5, "build": "lean", "hair": "none",
      "accessories": [], "silhouette": "clean_severe"
    }
  },
  "auditor": {
    "archetype": "humanoid", "faction": "corp", "palette": "corp_grey",
    "colors": {"suit": "#6B6B6B"},
    "gen": {
      "head_count": 5.0, "build": "stocky", "hair": "none",
      "accessories": [], "silhouette": "imposing"
    }
  }
}
```

- [ ] **Step 3: Add new dependencies to requirements-dev.txt**

Add two lines:
```
Pillow>=10.0.0
scikit-learn>=1.4.0
```

- [ ] **Step 4: Verify existing tests still pass**

```bash
pytest tests/ -v
```
Expected: all previously passing tests still PASS (registry gen blocks are additive, no breaking change).

- [ ] **Step 5: Commit**

```bash
git add .gitignore characters/characters_registry.json requirements-dev.txt
git commit -m "feat: add gen blocks to registry, update gitignore and requirements for Phase 2"
```

---

## Task 2: gen_params.py — vocabulary → stroke parameter dicts

**Files:**
- Create: `pipeline/gen_params.py`
- Create: `tests/test_gen_params.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_gen_params.py`:
```python
import pytest
from pipeline.gen_params import (
    get_build_params,
    get_accessory_bone,
    get_hair_library_name,
    get_bot_wheel_offsets,
)


def test_get_build_params_athletic():
    p = get_build_params("athletic")
    assert p["shoulder_scale"] == pytest.approx(1.4)
    assert p["hip_scale"] == pytest.approx(1.0)
    assert p["waist_pinch"] == pytest.approx(0.85)


def test_get_build_params_heavy():
    p = get_build_params("heavy")
    assert p["shoulder_scale"] > p["hip_scale"]
    assert p["shoulder_scale"] == pytest.approx(1.7)


def test_get_build_params_unknown_raises():
    with pytest.raises(ValueError, match="Unknown build"):
        get_build_params("superhero")


def test_get_accessory_bone_tablet():
    assert get_accessory_bone("executive_tablet") == "prop.R"


def test_get_accessory_bone_lapel_pin():
    assert get_accessory_bone("lapel_pin_cyan") == "chest"


def test_get_accessory_bone_unknown_raises():
    with pytest.raises(ValueError, match="Unknown accessory"):
        get_accessory_bone("jetpack")


def test_get_hair_library_name_power_bob():
    assert get_hair_library_name("power_bob") == "power_bob"


def test_get_hair_library_name_none_returns_none():
    assert get_hair_library_name("none") is None


def test_get_hair_library_name_unknown_raises():
    with pytest.raises(ValueError, match="Unknown hair"):
        get_hair_library_name("mohawk")


def test_get_bot_wheel_offsets_gyro():
    offsets = get_bot_wheel_offsets("gyro_single")
    assert offsets["count"] == 1
    assert "y_offset" in offsets


def test_get_bot_wheel_offsets_tank():
    offsets = get_bot_wheel_offsets("tank_quad")
    assert offsets["count"] == 4


def test_get_bot_wheel_offsets_unknown_raises():
    with pytest.raises(ValueError, match="Unknown wheel_base"):
        get_bot_wheel_offsets("hovercraft")
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_gen_params.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.gen_params'`

- [ ] **Step 3: Create pipeline/gen_params.py**

```python
# Translates registry gen-block vocabulary into numeric stroke operation parameters.
# Pure Python — no bpy dependency.

_BUILD_PARAMS = {
    "athletic": {"shoulder_scale": 1.4, "hip_scale": 1.0, "waist_pinch": 0.85},
    "lean":     {"shoulder_scale": 1.2, "hip_scale": 0.9, "waist_pinch": 0.90},
    "stocky":   {"shoulder_scale": 1.5, "hip_scale": 1.3, "waist_pinch": 1.00},
    "heavy":    {"shoulder_scale": 1.7, "hip_scale": 1.4, "waist_pinch": 1.10},
}

_ACCESSORY_BONES = {
    "executive_tablet": "prop.R",
    "lapel_pin_cyan":   "chest",
    "hoodie_overlay":   "chest",
    "tool_belt":        "spine",
    "usb_tail":         "torso",
    "cup_holder":       "torso",
}

_VALID_HAIR = {"power_bob", "buzzcut", "braids", "hood", "none"}

_BOT_WHEEL_OFFSETS = {
    "gyro_single": {"count": 1, "y_offset": -2.0, "x_spacing": 0.0},
    "tank_quad":   {"count": 4, "y_offset": -1.8, "x_spacing": 0.6},
}


def get_build_params(build: str) -> dict:
    if build not in _BUILD_PARAMS:
        raise ValueError(f"Unknown build: {build!r}. Valid: {list(_BUILD_PARAMS)}")
    return _BUILD_PARAMS[build]


def get_accessory_bone(acc_id: str) -> str:
    if acc_id not in _ACCESSORY_BONES:
        raise ValueError(f"Unknown accessory: {acc_id!r}. Valid: {list(_ACCESSORY_BONES)}")
    return _ACCESSORY_BONES[acc_id]


def get_hair_library_name(style: str):
    if style not in _VALID_HAIR:
        raise ValueError(f"Unknown hair: {style!r}. Valid: {_VALID_HAIR}")
    return None if style == "none" else style


def get_bot_wheel_offsets(wheel_base: str) -> dict:
    if wheel_base not in _BOT_WHEEL_OFFSETS:
        raise ValueError(f"Unknown wheel_base: {wheel_base!r}. Valid: {list(_BOT_WHEEL_OFFSETS)}")
    return _BOT_WHEEL_OFFSETS[wheel_base]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_gen_params.py -v
```
Expected: all 11 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/gen_params.py tests/test_gen_params.py
git commit -m "feat: add gen_params vocabulary translation module with tests"
```

---

## Task 3: gp_utils.py — shared Grease Pencil helpers

**Files:**
- Create: `pipeline/gp_utils.py`
- Create: `tests/test_gp_utils.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_gp_utils.py`:
```python
from unittest.mock import MagicMock, patch, call
import pytest
from pipeline.gp_utils import hex_to_rgba


# ── hex_to_rgba (pure Python, no mock needed) ─────────────────────────────────

def test_hex_to_rgba_black():
    assert hex_to_rgba("#000000") == pytest.approx((0.0, 0.0, 0.0, 1.0))


def test_hex_to_rgba_white():
    assert hex_to_rgba("#FFFFFF") == pytest.approx((1.0, 1.0, 1.0, 1.0))


def test_hex_to_rgba_cyan():
    r, g, b, a = hex_to_rgba("#00FFFF")
    assert r == pytest.approx(0.0)
    assert g == pytest.approx(1.0)
    assert b == pytest.approx(1.0)
    assert a == pytest.approx(1.0)


def test_hex_to_rgba_charcoal():
    r, g, b, a = hex_to_rgba("#2C2C2C")
    assert r == pytest.approx(0x2C / 255)
    assert g == pytest.approx(0x2C / 255)
    assert b == pytest.approx(0x2C / 255)


def test_hex_to_rgba_no_hash():
    assert hex_to_rgba("FF0080") == hex_to_rgba("#FF0080")


# ── make_gp_material (bpy-dependent) ──────────────────────────────────────────

def test_make_gp_material_creates_material_with_fill():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        result = make_gp_material(
            "GP.Suit",
            fill_color=(0.17, 0.17, 0.17, 1.0),
            stroke_color=(0.0, 0.0, 0.0, 1.0),
        )

        mock_bpy.data.materials.new.assert_called_once_with(name="GP.Suit")
        mock_bpy.data.materials.create_gpencil_data.assert_called_once_with(mock_mat)
        assert mock_mat.grease_pencil.show_fill is True
        assert mock_mat.grease_pencil.fill_color == (0.17, 0.17, 0.17, 1.0)
        assert result == mock_mat


def test_make_gp_material_no_fill_disables_fill():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Outline", fill_color=None, stroke_color=(0.0, 0.0, 0.0, 1.0))

        assert mock_mat.grease_pencil.show_fill is False


# ── add_rect_stroke (bpy-dependent) ───────────────────────────────────────────

def test_add_rect_stroke_creates_4_cyclic_points():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.strokes.new.return_value = mock_stroke

    with patch("pipeline.gp_utils.bpy"):
        from pipeline.gp_utils import add_rect_stroke
        add_rect_stroke(mock_frame, x0=-0.5, y0=-1.0, x1=0.5, y1=0.0, mat_idx=0, line_width=25)

    mock_stroke.points.add.assert_called_once_with(count=4)
    assert mock_stroke.use_cyclic is True
    assert mock_stroke.line_width == 25
    assert mock_stroke.material_index == 0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_gp_utils.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.gp_utils'`

- [ ] **Step 3: Create pipeline/gp_utils.py**

```python
import bpy


def hex_to_rgba(hex_str: str) -> tuple:
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (r, g, b, 1.0)


def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    line_width: int = 25,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    if fill_color is not None:
        gp.show_fill = True
        gp.fill_color = fill_color
    else:
        gp.show_fill = False
    gp.show_stroke = True
    gp.color = stroke_color
    return mat


def add_rect_stroke(frame, x0: float, y0: float, x1: float, y1: float,
                    z: float = 0.0, mat_idx: int = 0, line_width: int = 25) -> None:
    stroke = frame.strokes.new()
    stroke.material_index = mat_idx
    stroke.line_width = line_width
    stroke.use_cyclic = True
    stroke.points.add(count=4)
    coords = [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)]
    for i, co in enumerate(coords):
        stroke.points[i].co = co


def add_polyline_stroke(frame, points: list, mat_idx: int = 0,
                        line_width: int = 10, cyclic: bool = False) -> None:
    stroke = frame.strokes.new()
    stroke.material_index = mat_idx
    stroke.line_width = line_width
    stroke.use_cyclic = cyclic
    stroke.points.add(count=len(points))
    for i, co in enumerate(points):
        stroke.points[i].co = co


def new_gp_layer(gp_data, name: str) -> object:
    layer = gp_data.layers.new(name)
    layer.info = name
    return layer


def new_gp_frame(layer, frame_number: int = 1) -> object:
    return layer.frames.new(frame_number=frame_number)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_gp_utils.py -v
```
Expected: all 9 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/gp_utils.py tests/test_gp_utils.py
git commit -m "feat: add gp_utils shared Grease Pencil helpers with tests"
```

---

## Task 4: gen_humanoid_template.py

**Files:**
- Create: `pipeline/gen_humanoid_template.py`
- Create: `library/` directory

The generator runs headlessly and produces `library/humanoid_template.blend`. Unit tests cover the helper functions; integration is verified in Task 15.

- [ ] **Step 1: Create library/ directory**

```bash
mkdir -p library
```

- [ ] **Step 2: Write unit tests for helper functions**

Add to `tests/test_gen_params.py` (append, do not replace):
```python
# ── gen_humanoid_template helpers ─────────────────────────────────────────────

def test_get_build_params_lean_shoulder_narrower_than_athletic():
    lean = get_build_params("lean")
    athletic = get_build_params("athletic")
    assert lean["shoulder_scale"] < athletic["shoulder_scale"]


def test_get_build_params_stocky_hip_wider_than_lean():
    stocky = get_build_params("stocky")
    lean = get_build_params("lean")
    assert stocky["hip_scale"] > lean["hip_scale"]
```

- [ ] **Step 3: Run to verify new tests pass (they exercise existing code)**

```bash
pytest tests/test_gen_params.py -v
```
Expected: all tests PASS.

- [ ] **Step 4: Create pipeline/gen_humanoid_template.py**

```python
"""Generates library/humanoid_template.blend — a 5-head GP humanoid."""
import sys
import bpy
from pipeline.gp_utils import (
    hex_to_rgba, make_gp_material, add_rect_stroke,
    add_polyline_stroke, new_gp_layer, new_gp_frame,
)

# Coordinate system: X = left/right, Y = up/down (Blender Z = depth, kept 0)
# 1 unit = 1 head height. Base template is 5 heads tall.
# All measurements in Blender units (Y increases upward).

HEAD_H = 1.0       # 1 head = 1.0 unit
HEAD_W = 0.85      # head width
NECK_H = 0.25
TORSO_H = 1.8      # torso height in heads
ARM_W = 0.25       # arm width
LEG_W = 0.32       # leg width

LAYER_ORDER = [
    "fill.suit", "fill.skin", "fill.hair", "fill.accent", "fill.glow",
    "detail", "outline", "face",
]

MATERIALS = [
    # (name, fill_rgba, stroke_rgba, line_width)
    ("GP.Suit",    (0.17, 0.17, 0.17, 1.0), (0.0, 0.0, 0.0, 1.0), 10),
    ("GP.Skin",    (0.96, 0.80, 0.65, 1.0), (0.0, 0.0, 0.0, 1.0), 10),
    ("GP.Hair",    (0.20, 0.20, 0.20, 1.0), (0.0, 0.0, 0.0, 1.0), 10),
    ("GP.Accent",  (0.0,  1.0,  1.0,  1.0), (0.0, 0.0, 0.0, 1.0), 10),
    ("GP.Glow",    (0.0,  1.0,  1.0,  1.0), None,                  0),
    ("GP.Outline", None,                     (0.0, 0.0, 0.0, 1.0), 25),
]

EMOTION_FRAMES = {
    1: "Neutral", 2: "Angry", 3: "Stressed",
    4: "Happy",   5: "Focused", 6: "Defeated",
}


def build_template(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # GP object
    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP"
    gp_data = gp_obj.data
    gp_data.name = "HUM.GP"

    # Materials
    mat_index = {}
    for i, (name, fill, stroke, lw) in enumerate(MATERIALS):
        mat = make_gp_material(name, fill_color=fill, stroke_color=stroke or (0,0,0,1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = i

    # Layers
    layers = {}
    for name in LAYER_ORDER:
        layers[name] = new_gp_layer(gp_data, name)

    # Base geometry (frame 1 = Neutral)
    _draw_body(layers, mat_index, frame_number=1)

    # Emotion frames (placeholder — zero-delta, filled by emotion_frames.py)
    for frame_num in range(2, 7):
        face_layer = layers["face"]
        new_gp_frame(face_layer, frame_number=frame_num)

    # Armature
    _build_armature(gp_obj)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_humanoid_template] Saved: {output_path}")


def _draw_body(layers: dict, mat_index: dict, frame_number: int) -> None:
    y_top = 5.0        # top of head (5 heads tall)
    y_chin = y_top - HEAD_H
    y_neck_bot = y_chin - NECK_H
    y_torso_bot = y_neck_bot - TORSO_H
    y_knee = y_torso_bot - 1.4
    y_floor = 0.0

    # outline layer — full body silhouette
    out_frame = new_gp_frame(layers["outline"], frame_number)

    # Head outline (rectangle approximation of circle)
    hw = HEAD_W / 2
    add_rect_stroke(out_frame, -hw, y_chin, hw, y_top,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    # Torso
    tw = 0.55
    add_rect_stroke(out_frame, -tw, y_torso_bot, tw, y_neck_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    # Left arm
    ax = tw + 0.02
    add_rect_stroke(out_frame, ax, y_torso_bot + 1.0, ax + ARM_W, y_neck_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    # Right arm (mirrored)
    add_rect_stroke(out_frame, -(ax + ARM_W), y_torso_bot + 1.0, -ax, y_neck_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    # Legs
    lx = LEG_W / 2 + 0.05
    add_rect_stroke(out_frame, -lx - LEG_W, y_floor, -lx, y_torso_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    add_rect_stroke(out_frame, lx, y_floor, lx + LEG_W, y_torso_bot,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    # fill.suit layer (torso + legs)
    suit_frame = new_gp_frame(layers["fill.suit"], frame_number)
    add_rect_stroke(suit_frame, -tw, y_torso_bot, tw, y_neck_bot,
                    mat_idx=mat_index["GP.Suit"], line_width=1)
    add_rect_stroke(suit_frame, -lx - LEG_W, y_floor, -lx, y_torso_bot,
                    mat_idx=mat_index["GP.Suit"], line_width=1)
    add_rect_stroke(suit_frame, lx, y_floor, lx + LEG_W, y_torso_bot,
                    mat_idx=mat_index["GP.Suit"], line_width=1)

    # fill.skin layer (head + neck)
    skin_frame = new_gp_frame(layers["fill.skin"], frame_number)
    add_rect_stroke(skin_frame, -hw, y_chin, hw, y_top,
                    mat_idx=mat_index["GP.Skin"], line_width=1)
    add_rect_stroke(skin_frame, -0.15, y_neck_bot, 0.15, y_chin,
                    mat_idx=mat_index["GP.Skin"], line_width=1)

    # fill.hair layer (top of head cap)
    hair_frame = new_gp_frame(layers["fill.hair"], frame_number)
    add_rect_stroke(hair_frame, -hw, y_top - 0.4, hw, y_top,
                    mat_idx=mat_index["GP.Hair"], line_width=1)

    # face layer (placeholder eye line — sculpted per emotion by emotion_frames.py)
    face_frame = new_gp_frame(layers["face"], frame_number)
    eye_y = y_top - 0.55
    add_polyline_stroke(face_frame,
                        [(-0.22, 0.0, eye_y), (-0.12, 0.0, eye_y)],
                        mat_idx=mat_index["GP.Outline"], line_width=10)
    add_polyline_stroke(face_frame,
                        [(0.12, 0.0, eye_y), (0.22, 0.0, eye_y)],
                        mat_idx=mat_index["GP.Outline"], line_width=10)


def _build_armature(gp_obj) -> None:
    bpy.ops.object.armature_add(enter_editmode=True)
    arm_obj = bpy.context.active_object
    arm_obj.name = "HUM.Armature"
    arm = arm_obj.data

    # Clear default bone
    bpy.ops.armature.select_all(action="SELECT")
    bpy.ops.armature.delete()

    def add_bone(name, head, tail, parent_name=None):
        bpy.ops.armature.bone_primitive_add(name=name)
        b = arm.edit_bones[name]
        b.head = head
        b.tail = tail
        if parent_name:
            b.parent = arm.edit_bones[parent_name]
        return b

    add_bone("spine",       (0, 0, 1.5),  (0, 0, 3.2))
    add_bone("chest",       (0, 0, 3.2),  (0, 0, 3.7),  "spine")
    add_bone("neck",        (0, 0, 3.7),  (0, 0, 4.0),  "chest")
    add_bone("head",        (0, 0, 4.0),  (0, 0, 5.0),  "neck")
    add_bone("shoulder.L",  (0, 0, 3.5),  (0.55, 0, 3.5), "chest")
    add_bone("upper_arm.L", (0.55, 0, 3.5), (0.55, 0, 2.8), "shoulder.L")
    add_bone("forearm.L",   (0.55, 0, 2.8), (0.55, 0, 2.1), "upper_arm.L")
    add_bone("hand.L",      (0.55, 0, 2.1), (0.55, 0, 1.8), "forearm.L")
    add_bone("prop.L",      (0.55, 0, 1.8), (0.55, 0, 1.5), "hand.L")
    add_bone("shoulder.R",  (0, 0, 3.5),   (-0.55, 0, 3.5), "chest")
    add_bone("upper_arm.R", (-0.55, 0, 3.5), (-0.55, 0, 2.8), "shoulder.R")
    add_bone("forearm.R",   (-0.55, 0, 2.8), (-0.55, 0, 2.1), "upper_arm.R")
    add_bone("hand.R",      (-0.55, 0, 2.1), (-0.55, 0, 1.8), "forearm.R")
    add_bone("prop.R",      (-0.55, 0, 1.8), (-0.55, 0, 1.5), "hand.R")
    add_bone("thigh.L",     (0.22, 0, 1.5), (0.22, 0, 0.8), "spine")
    add_bone("shin.L",      (0.22, 0, 0.8), (0.22, 0, 0.2), "thigh.L")
    add_bone("foot.L",      (0.22, 0, 0.2), (0.22, 0, 0.0), "shin.L")
    add_bone("thigh.R",     (-0.22, 0, 1.5), (-0.22, 0, 0.8), "spine")
    add_bone("shin.R",      (-0.22, 0, 0.8), (-0.22, 0, 0.2), "thigh.R")
    add_bone("foot.R",      (-0.22, 0, 0.2), (-0.22, 0, 0.0), "shin.R")

    bpy.ops.object.mode_set(mode="OBJECT")

    # Parent GP to armature
    gp_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/humanoid_template.blend"
    build_template(output)
```

- [ ] **Step 5: Run the generator headlessly**

```bash
blender --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
```
Expected: `[gen_humanoid_template] Saved: library/humanoid_template.blend` — file created, no errors.

- [ ] **Step 6: Commit**

```bash
git add pipeline/gen_humanoid_template.py
git commit -m "feat: add gen_humanoid_template GP humanoid generator"
```

---

## Task 5: gen_bot_template.py

**Files:**
- Create: `pipeline/gen_bot_template.py`

- [ ] **Step 1: Create pipeline/gen_bot_template.py**

```python
"""Generates library/bot_template.blend — Steve-spec GP bot."""
import sys
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

LAYER_ORDER = ["fill.chassis", "fill.screen", "fill.glow", "fill.accent", "detail", "outline"]

MATERIALS = [
    ("GP.Chassis", (0.63, 0.63, 0.63, 1.0), (0.0, 0.0, 0.0, 1.0), 10),
    ("GP.Screen",  (0.0,  1.0,  1.0,  1.0), (0.0, 0.0, 0.0, 1.0), 5),
    ("GP.Glow",    (0.0,  1.0,  1.0,  1.0), None,                  0),
    ("GP.Accent",  (1.0,  0.0,  0.502, 1.0), (0.0, 0.0, 0.0, 1.0), 5),
    ("GP.Outline", None,                      (0.0, 0.0, 0.0, 1.0), 25),
]

# Screen expression frames: {frame_number: (description, screen_fill_rgba)}
SCREEN_FRAMES = {
    1: ("default_smile", (0.0, 1.0, 1.0, 1.0)),
    2: ("confused",      (0.0, 1.0, 1.0, 1.0)),
    3: ("sad",           (0.0, 1.0, 1.0, 1.0)),
    4: ("glitch",        (0.0, 0.8, 0.8, 1.0)),
    5: ("error",         (1.0, 0.0, 0.0, 1.0)),
}


def build_template(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "BOT.GP"
    gp_data = gp_obj.data
    gp_data.name = "BOT.GP"

    mat_index = {}
    for i, (name, fill, stroke, lw) in enumerate(MATERIALS):
        mat = make_gp_material(name, fill_color=fill, stroke_color=stroke or (0,0,0,1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = i

    layers = {name: new_gp_layer(gp_data, name) for name in LAYER_ORDER}

    _draw_body(layers, mat_index)
    _draw_screen_expressions(layers["fill.screen"], mat_index)
    _build_armature(gp_obj)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_bot_template] Saved: {output_path}")


def _draw_body(layers: dict, mat_index: dict) -> None:
    out_frame = new_gp_frame(layers["outline"], 1)

    # Head (CRT monitor box): y 3.5–5.0, x -0.7–0.7
    add_rect_stroke(out_frame, -0.7, 3.5, 0.7, 5.0,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    # Screen inset
    add_rect_stroke(out_frame, -0.55, 3.65, 0.55, 4.85,
                    mat_idx=mat_index["GP.Outline"], line_width=10)

    # Antennas
    add_polyline_stroke(out_frame,
                        [(-0.3, 0.0, 5.0), (-0.3, 0.0, 5.6)],
                        mat_idx=mat_index["GP.Outline"], line_width=10)
    add_polyline_stroke(out_frame,
                        [(0.25, 0.0, 5.0), (0.35, 0.0, 5.5)],  # bent
                        mat_idx=mat_index["GP.Outline"], line_width=10)

    # Torso: y 1.5–3.3, x -0.6–0.6
    add_rect_stroke(out_frame, -0.6, 1.5, 0.6, 3.3,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    # Chest window
    add_rect_stroke(out_frame, -0.2, 2.3, 0.2, 2.8,
                    mat_idx=mat_index["GP.Outline"], line_width=10)

    # Arms (hydraulic trapezoids)
    add_rect_stroke(out_frame, 0.62, 2.0, 0.9, 3.1,
                    mat_idx=mat_index["GP.Outline"], line_width=25)
    add_rect_stroke(out_frame, -0.9, 2.0, -0.62, 3.1,
                    mat_idx=mat_index["GP.Outline"], line_width=25)

    # Wheel: ellipse approximated as 8-point polyline
    import math
    cx, cy, rx, ry = 0.0, 0.75, 0.55, 0.3
    pts = [(cx + rx * math.cos(2*math.pi*i/8), 0.0,
            cy + ry * math.sin(2*math.pi*i/8)) for i in range(8)]
    add_polyline_stroke(out_frame, pts,
                        mat_idx=mat_index["GP.Outline"], line_width=25, cyclic=True)

    # Chassis fill
    ch_frame = new_gp_frame(layers["fill.chassis"], 1)
    add_rect_stroke(ch_frame, -0.7, 3.5, 0.7, 5.0,
                    mat_idx=mat_index["GP.Chassis"], line_width=1)
    add_rect_stroke(ch_frame, -0.6, 1.5, 0.6, 3.3,
                    mat_idx=mat_index["GP.Chassis"], line_width=1)

    # Glow fill (chest window)
    glow_frame = new_gp_frame(layers["fill.glow"], 1)
    add_rect_stroke(glow_frame, -0.18, 2.32, 0.18, 2.78,
                    mat_idx=mat_index["GP.Glow"], line_width=1)


def _draw_screen_expressions(screen_layer, mat_index: dict) -> None:
    expressions = {
        1: [((-0.3, 0.0, 4.3), (-0.1, 0.0, 4.1)), ((0.1, 0.0, 4.1), (0.3, 0.0, 4.3))],  # ^_^
        2: [((-0.3, 0.0, 4.25), (-0.1, 0.0, 4.25)), ((0.1, 0.0, 4.25), (0.3, 0.0, 4.25))],  # -_-
        3: [((-0.3, 0.0, 4.4), (-0.1, 0.0, 4.4)), ((0.1, 0.0, 4.4), (0.3, 0.0, 4.4)),
            ((-0.2, 0.0, 4.1), (0.2, 0.0, 4.2))],  # sad
        4: [((-0.35, 0.0, 4.3), (-0.05, 0.0, 4.2)), ((0.05, 0.0, 4.2), (0.35, 0.0, 4.3))],  # glitch
        5: [((-0.3, 0.0, 4.4), (-0.1, 0.0, 4.2)), ((-0.1, 0.0, 4.4), (-0.3, 0.0, 4.2)),  # X_X
            ((0.1, 0.0, 4.4), (0.3, 0.0, 4.2)), ((0.3, 0.0, 4.4), (0.1, 0.0, 4.2))],
    }
    for frame_num, strokes in expressions.items():
        frame = new_gp_frame(screen_layer, frame_num)
        for pts in strokes:
            add_polyline_stroke(frame, list(pts),
                                mat_idx=mat_index["GP.Screen"], line_width=15)


def _build_armature(gp_obj) -> None:
    bpy.ops.object.armature_add(enter_editmode=True)
    arm_obj = bpy.context.active_object
    arm_obj.name = "BOT.Armature"
    arm = arm_obj.data
    bpy.ops.armature.select_all(action="SELECT")
    bpy.ops.armature.delete()

    def add_bone(name, head, tail, parent_name=None):
        bpy.ops.armature.bone_primitive_add(name=name)
        b = arm.edit_bones[name]
        b.head = head
        b.tail = tail
        if parent_name:
            b.parent = arm.edit_bones[parent_name]

    add_bone("torso",       (0, 0, 1.5), (0, 0, 3.3))
    add_bone("head_tilt",   (0, 0, 3.3), (0, 0, 5.0), "torso")
    add_bone("arm_upper.L", (0.62, 0, 3.1), (0.62, 0, 2.5), "torso")
    add_bone("arm_lower.L", (0.62, 0, 2.5), (0.62, 0, 2.0), "arm_upper.L")
    add_bone("claw.L",      (0.62, 0, 2.0), (0.62, 0, 1.7), "arm_lower.L")
    add_bone("arm_upper.R", (-0.62, 0, 3.1), (-0.62, 0, 2.5), "torso")
    add_bone("arm_lower.R", (-0.62, 0, 2.5), (-0.62, 0, 2.0), "arm_upper.R")
    add_bone("claw.R",      (-0.62, 0, 2.0), (-0.62, 0, 1.7), "arm_lower.R")
    add_bone("wheel_spin",  (0, 0, 0.75), (0, 0, 1.2))

    bpy.ops.object.mode_set(mode="OBJECT")
    gp_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/bot_template.blend"
    build_template(output)
```

- [ ] **Step 2: Run headlessly**

```bash
blender --background --python pipeline/gen_bot_template.py -- library/bot_template.blend
```
Expected: `[gen_bot_template] Saved: library/bot_template.blend`

- [ ] **Step 3: Commit**

```bash
git add pipeline/gen_bot_template.py
git commit -m "feat: add gen_bot_template GP bot generator"
```

---

## Task 6: gen_library.py, gen_hair_library.py, gen_props_library.py

**Files:**
- Create: `pipeline/gen_library.py`
- Create: `pipeline/gen_hair_library.py`
- Create: `pipeline/gen_props_library.py`

- [ ] **Step 1: Create pipeline/gen_library.py**

```python
"""Generates library/devsecops_library.blend — shared GP materials."""
import sys
import bpy
from pipeline.gp_utils import make_gp_material, hex_to_rgba

SHARED_MATERIALS = [
    ("crew_suit",    "#2C2C2C", "#000000"),
    ("crew_glow",    "#00FFFF", None),
    ("corp_suit",    "#1A1A1A", "#000000"),
    ("corp_glow",    "#FF0080", None),
    ("skin_base",    "#F5CBA7", "#000000"),
    ("metal_worn",   "#A0A0A0", "#000000"),
    ("plastic_worn", "#C8B8A2", "#000000"),
]


def build_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, fill_hex, stroke_hex in SHARED_MATERIALS:
        fill = hex_to_rgba(fill_hex)
        stroke = hex_to_rgba(stroke_hex) if stroke_hex else None
        mat = make_gp_material(name, fill_color=fill, stroke_color=stroke or (0,0,0,1))
        if stroke is None:
            mat.grease_pencil.show_stroke = False
    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_library] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/devsecops_library.blend"
    build_library(output)
```

- [ ] **Step 2: Create pipeline/gen_hair_library.py**

```python
"""Generates library/hair_library.blend — 5 GP hair stroke variants."""
import sys
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

# Each hair variant is a GP object in its own collection.
# Stroke points defined relative to head centre (0,0,5.0 = top of 5-head body).
# head top = y 5.0, chin = y 4.0, jaw = y 4.1

HAIR_VARIANTS = {
    "power_bob": "symmetric bob capping at jaw level",
    "buzzcut":   "tight scalp cap",
    "braids":    "two teardrop braids from crown",
    "hood":      "fabric hood covering head and neck",
}


def _make_hair_mat(name: str) -> tuple:
    mat = make_gp_material(
        name,
        fill_color=(0.15, 0.15, 0.15, 1.0),
        stroke_color=(0.0, 0.0, 0.0, 1.0),
    )
    return mat


def _draw_power_bob(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Bob: rounded rectangle from y=4.1 (jaw) to y=5.0 (top), width=0.9
    add_rect_stroke(frame, -0.45, 4.1, 0.45, 5.0,
                    mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.43, 4.12, 0.43, 4.98,
                    mat_idx=mat_idx, line_width=1)


def _draw_buzzcut(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Buzzcut: thin cap, y=4.65–5.0
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0,
                    mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.41, 4.67, 0.41, 4.98,
                    mat_idx=mat_idx, line_width=1)


def _draw_braids(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Crown cap
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0,
                    mat_idx=mat_idx, line_width=25)
    # Left braid: tapered teardrop from y=4.65 down to y=3.4
    add_polyline_stroke(frame,
                        [(-0.15, 0, 4.65), (-0.25, 0, 4.2), (-0.2, 0, 3.4), (-0.1, 0, 3.4),
                         (-0.05, 0, 4.2), (-0.15, 0, 4.65)],
                        mat_idx=mat_idx, line_width=25, cyclic=True)
    # Right braid
    add_polyline_stroke(frame,
                        [(0.15, 0, 4.65), (0.25, 0, 4.2), (0.2, 0, 3.4), (0.1, 0, 3.4),
                         (0.05, 0, 4.2), (0.15, 0, 4.65)],
                        mat_idx=mat_idx, line_width=25, cyclic=True)


def _draw_hood(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Hood: covers head (y 4.0–5.0) and neck (y 3.7–4.0), width 1.0
    add_rect_stroke(frame, -0.5, 3.7, 0.5, 5.1,
                    mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.48, 3.72, 0.48, 5.08,
                    mat_idx=mat_idx, line_width=1)


_DRAWERS = {
    "power_bob": _draw_power_bob,
    "buzzcut":   _draw_buzzcut,
    "braids":    _draw_braids,
    "hood":      _draw_hood,
}


def build_hair_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    for style_name, drawer in _DRAWERS.items():
        coll = bpy.data.collections.new(style_name)
        bpy.context.scene.collection.children.link(coll)

        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
        gp_obj.name = f"hair.{style_name}"

        # Move to collection
        for c in gp_obj.users_collection:
            c.objects.unlink(gp_obj)
        coll.objects.link(gp_obj)

        mat = _make_hair_mat(f"hair.{style_name}")
        gp_obj.data.materials.append(mat)
        drawer(gp_obj.data, mat_idx=0)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_hair_library] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/hair_library.blend"
    build_hair_library(output)
```

- [ ] **Step 3: Create pipeline/gen_props_library.py**

```python
"""Generates library/props_library.blend — GP prop stroke variants."""
import sys
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame, hex_to_rgba,
)

# Each prop is a GP object in its own named collection.
# Coordinates are in local space (prop origin = parent bone head).

PROPS = {
    "executive_tablet": {"fill": "#1A1A1A", "glow": "#00FFFF",
                         "desc": "thin bezel-less slab"},
    "lapel_pin_cyan":   {"fill": "#00FFFF", "glow": None,
                         "desc": "small cyan disc"},
    "hoodie_overlay":   {"fill": "#1A1A1A", "glow": None,
                         "desc": "fabric torso overlay"},
    "tool_belt":        {"fill": "#4B3621", "glow": None,
                         "desc": "utility pouch loop"},
    "usb_tail":         {"fill": "#A0A0A0", "glow": None,
                         "desc": "retractable cable"},
    "cup_holder":       {"fill": "#808080", "glow": None,
                         "desc": "side cylinder"},
}


def _draw_prop(gp_data, prop_id: str, fill_hex: str, glow_hex) -> None:
    mat = make_gp_material(f"prop.{prop_id}",
                           fill_color=hex_to_rgba(fill_hex),
                           stroke_color=(0.0, 0.0, 0.0, 1.0))
    gp_data.materials.append(mat)
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)

    if prop_id == "executive_tablet":
        add_rect_stroke(frame, -0.25, -0.35, 0.25, 0.35, mat_idx=0, line_width=25)
        if glow_hex:
            gm = make_gp_material(f"prop.{prop_id}.glow",
                                  fill_color=hex_to_rgba(glow_hex), stroke_color=None)
            gm.grease_pencil.show_stroke = False
            gp_data.materials.append(gm)
            glow_layer = new_gp_layer(gp_data, "fill.glow")
            gf = new_gp_frame(glow_layer, 1)
            add_rect_stroke(gf, -0.22, -0.32, 0.22, 0.32, mat_idx=1, line_width=1)
    elif prop_id == "lapel_pin_cyan":
        add_polyline_stroke(frame,
                            [(0.06*i/8, 0, 0.06) for i in range(9)],
                            mat_idx=0, line_width=10, cyclic=True)
    elif prop_id == "hoodie_overlay":
        add_rect_stroke(frame, -0.55, -0.9, 0.55, 0.9, mat_idx=0, line_width=25)
    elif prop_id == "tool_belt":
        add_rect_stroke(frame, -0.5, -0.12, 0.5, 0.12, mat_idx=0, line_width=15)
        for xi in [-0.35, -0.15, 0.05, 0.25]:
            add_rect_stroke(frame, xi, -0.28, xi + 0.12, 0.12, mat_idx=0, line_width=10)
    elif prop_id == "usb_tail":
        add_polyline_stroke(frame,
                            [(0, 0, 0), (0.05, 0, -0.3), (0.1, 0, -0.6)],
                            mat_idx=0, line_width=8)
    elif prop_id == "cup_holder":
        add_rect_stroke(frame, -0.1, -0.15, 0.1, 0.15, mat_idx=0, line_width=15)

    fill_layer = new_gp_layer(gp_data, "fill")
    ff = new_gp_frame(fill_layer, 1)
    # Re-use outline stroke as fill — simplest approach for props
    add_rect_stroke(ff, -0.01, -0.01, 0.01, 0.01, mat_idx=0, line_width=1)


def build_props_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    for prop_id, cfg in PROPS.items():
        coll = bpy.data.collections.new(prop_id)
        bpy.context.scene.collection.children.link(coll)
        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
        gp_obj.name = f"prop.{prop_id}"
        for c in gp_obj.users_collection:
            c.objects.unlink(gp_obj)
        coll.objects.link(gp_obj)
        _draw_prop(gp_obj.data, prop_id, cfg["fill"], cfg.get("glow"))

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_props_library] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/props_library.blend"
    build_props_library(output)
```

- [ ] **Step 4: Run all three generators headlessly**

```bash
blender --background --python pipeline/gen_library.py -- library/devsecops_library.blend
blender --background --python pipeline/gen_hair_library.py -- library/hair_library.blend
blender --background --python pipeline/gen_props_library.py -- library/props_library.blend
```
Expected: three `Saved:` lines, three `.blend` files in `library/`.

- [ ] **Step 5: Commit**

```bash
git add pipeline/gen_library.py pipeline/gen_hair_library.py pipeline/gen_props_library.py
git commit -m "feat: add gen_library, gen_hair_library, gen_props_library generators"
```

---

## Task 7: stroke_variants.py — GP stroke point manipulation

**Files:**
- Create: `pipeline/stroke_variants.py`
- Create: `tests/test_stroke_variants.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_stroke_variants.py`:
```python
from unittest.mock import MagicMock, patch
import pytest
from pipeline.stroke_variants import (
    compute_head_bounds,
    scale_stroke_points_to_head_count,
    shoulder_x_for_build,
)


def test_compute_head_bounds_5_heads():
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    assert bounds["top"] == pytest.approx(5.0)
    assert bounds["chin"] == pytest.approx(4.0)
    assert bounds["centre_y"] == pytest.approx(4.5)


def test_scale_stroke_points_to_head_count_scales_body():
    # 3 points: one in head zone, two in body zone (below chin)
    pts = [(0.0, 0.0, 4.5), (0.0, 0.0, 3.0), (0.0, 0.0, 0.0)]
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    # Scale from 5 heads to 5.5 heads — body points scale, head point stays
    result = scale_stroke_points_to_head_count(pts, bounds, target_head_count=5.5)
    # Head point (y=4.5, in head zone) should not change X or Z
    assert result[0][2] == pytest.approx(4.5)
    # Body points should shift down proportionally
    assert result[1][2] < 3.0 or result[1][2] > 3.0  # scaled, not identical


def test_shoulder_x_for_build_athletic_wider_than_lean():
    from pipeline.stroke_variants import shoulder_x_for_build
    athletic_x = shoulder_x_for_build("athletic", base_x=0.55)
    lean_x = shoulder_x_for_build("lean", base_x=0.55)
    assert athletic_x > lean_x


def test_shoulder_x_for_build_unknown_raises():
    from pipeline.stroke_variants import shoulder_x_for_build
    with pytest.raises(ValueError):
        shoulder_x_for_build("invisible", base_x=0.55)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_stroke_variants.py -v
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Create pipeline/stroke_variants.py**

```python
"""GP stroke point manipulation — scale, build variant, accessory attachment."""
import bpy
from pipeline.gen_params import get_build_params


def compute_head_bounds(body_top: float, head_height: float) -> dict:
    chin = body_top - head_height
    return {
        "top": body_top,
        "chin": chin,
        "centre_y": (body_top + chin) / 2,
        "head_height": head_height,
    }


def scale_stroke_points_to_head_count(
    points: list, bounds: dict, target_head_count: float
) -> list:
    """Scale body stroke points so total height equals target_head_count × head_height.
    Points in the head zone (y > chin) are not moved. Points below chin are scaled."""
    chin = bounds["chin"]
    current_body_h = chin  # body goes from y=0 to y=chin
    target_body_h = (target_head_count - 1.0) * bounds["head_height"]
    if current_body_h == 0:
        return points
    scale = target_body_h / current_body_h
    result = []
    for x, y, z in points:
        if z >= chin:
            result.append((x, y, z))  # head zone — unchanged
        else:
            result.append((x, y, z * scale))  # body zone — scaled
    return result


def shoulder_x_for_build(build: str, base_x: float) -> float:
    params = get_build_params(build)  # raises ValueError on unknown
    return base_x * params["shoulder_scale"]


def apply_scale_to_gp_object(gp_obj, target_head_count: float) -> None:
    """Walk all strokes in all layers/frames and scale body points in-place."""
    gp_data = gp_obj.data
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.strokes:
                pts = [(p.co[0], p.co[1], p.co[2]) for p in stroke.points]
                scaled = scale_stroke_points_to_head_count(pts, bounds, target_head_count)
                for i, co in enumerate(scaled):
                    stroke.points[i].co = co


def apply_build_variant_to_gp_object(gp_obj, build: str) -> None:
    """Scale shoulder-width stroke points based on build variant."""
    params = get_build_params(build)
    scale = params["shoulder_scale"]
    gp_data = gp_obj.data
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.strokes:
                for pt in stroke.points:
                    x, y, z = pt.co
                    # Torso zone: z between 1.5 and 3.3 (template values)
                    if 1.5 <= z <= 3.3:
                        pt.co = (x * scale, y, z)


def attach_hair(scene, gp_obj, hair_style: str, hair_library_path: str) -> None:
    if hair_style == "none":
        return
    section = f"Collection/{hair_style}"
    bpy.ops.wm.append(
        filepath=hair_library_path + "/" + section,
        directory=hair_library_path + "/Collection/",
        filename=hair_style,
    )
    # Parent hair object to character head bone
    hair_name = f"hair.{hair_style}"
    if hair_name in bpy.data.objects:
        hair_obj = bpy.data.objects[hair_name]
        hair_obj.parent = gp_obj
        hair_obj.parent_type = "BONE"
        hair_obj.parent_bone = "head"


def attach_accessory(scene, gp_obj, acc_id: str, props_library_path: str) -> None:
    from pipeline.gen_params import get_accessory_bone
    bone_name = get_accessory_bone(acc_id)
    section = f"Collection/{acc_id}"
    bpy.ops.wm.append(
        filepath=props_library_path + "/" + section,
        directory=props_library_path + "/Collection/",
        filename=acc_id,
    )
    prop_name = f"prop.{acc_id}"
    if prop_name in bpy.data.objects:
        prop_obj = bpy.data.objects[prop_name]
        prop_obj.parent = gp_obj
        prop_obj.parent_type = "BONE"
        prop_obj.parent_bone = bone_name
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_stroke_variants.py -v
```
Expected: all 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/stroke_variants.py tests/test_stroke_variants.py
git commit -m "feat: add stroke_variants GP point manipulation module with tests"
```

---

## Task 8: emotion_frames.py

**Files:**
- Create: `pipeline/emotion_frames.py`
- Create: `tests/test_emotion_frames.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_emotion_frames.py`:
```python
import pytest
from pipeline.emotion_frames import get_emotion_offsets, EMOTION_FRAME_MAP


def test_emotion_frame_map_has_6_entries():
    assert len(EMOTION_FRAME_MAP) == 6


def test_emotion_frame_map_neutral_is_frame_1():
    assert EMOTION_FRAME_MAP["Neutral"] == 1


def test_emotion_frame_map_all_states_present():
    expected = {"Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"}
    assert set(EMOTION_FRAME_MAP.keys()) == expected


def test_get_emotion_offsets_neutral_is_empty():
    offsets = get_emotion_offsets("Neutral")
    assert offsets == []


def test_get_emotion_offsets_angry_has_brow_offset():
    offsets = get_emotion_offsets("Angry")
    labels = [o["label"] for o in offsets]
    assert "brow_inner" in labels


def test_get_emotion_offsets_happy_mouth_corners_positive():
    offsets = get_emotion_offsets("Happy")
    mouth = next(o for o in offsets if o["label"] == "mouth_corner")
    assert mouth["dz"] > 0  # corners lift (z = vertical in our coord system)


def test_get_emotion_offsets_unknown_raises():
    with pytest.raises(ValueError, match="Unknown emotion"):
        get_emotion_offsets("Furious")
```

- [ ] **Step 2: Run to verify they fail**

```bash
pytest tests/test_emotion_frames.py -v
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Create pipeline/emotion_frames.py**

```python
"""Per-emotion stroke offset tables and GP frame writer.

Offsets are in local character units (1 unit = 1 head height).
Coordinate convention: x = left/right, z = up/down (matches GP stroke point .co layout).
Each offset entry: {"label": str, "dx": float, "dz": float, "region": str}
"""
import bpy
from pipeline.gp_utils import add_polyline_stroke

EMOTION_FRAME_MAP = {
    "Neutral":  1,
    "Angry":    2,
    "Stressed": 3,
    "Happy":    4,
    "Focused":  5,
    "Defeated": 6,
}

# Offsets applied to face layer stroke points (relative to Neutral base positions).
# Regions: "brow_inner", "brow_outer", "eyelid", "mouth_corner", "cheek"
_EMOTION_OFFSETS = {
    "Neutral":  [],
    "Angry":    [
        {"label": "brow_inner", "dx": 0.04, "dz": -0.06, "region": "brow_inner"},
        {"label": "brow_outer", "dx": 0.0,  "dz":  0.04, "region": "brow_outer"},
        {"label": "mouth_corner", "dx": 0.0, "dz": -0.04, "region": "mouth_corner"},
    ],
    "Stressed": [
        {"label": "brow_inner", "dx": -0.03, "dz": 0.05, "region": "brow_inner"},
        {"label": "eyelid",     "dx": 0.0,   "dz": -0.04, "region": "eyelid"},
    ],
    "Happy":    [
        {"label": "mouth_corner", "dx": 0.0,  "dz":  0.06, "region": "mouth_corner"},
        {"label": "cheek",        "dx": 0.0,  "dz":  0.03, "region": "cheek"},
        {"label": "brow_outer",   "dx": 0.0,  "dz":  0.02, "region": "brow_outer"},
    ],
    "Focused":  [
        {"label": "brow_inner", "dx": 0.0,   "dz": -0.03, "region": "brow_inner"},
        {"label": "eyelid",     "dx": 0.0,   "dz": -0.02, "region": "eyelid"},
    ],
    "Defeated": [
        {"label": "brow_outer",   "dx": 0.0,  "dz": -0.05, "region": "brow_outer"},
        {"label": "mouth_corner", "dx": 0.0,  "dz": -0.02, "region": "mouth_corner"},
        {"label": "eyelid",       "dx": 0.0,  "dz": -0.04, "region": "eyelid"},
    ],
}


def get_emotion_offsets(emotion: str) -> list:
    if emotion not in _EMOTION_OFFSETS:
        raise ValueError(f"Unknown emotion: {emotion!r}. Valid: {list(_EMOTION_OFFSETS)}")
    return _EMOTION_OFFSETS[emotion]


def write_emotion_frames(gp_obj, head_top: float = 5.0, head_height: float = 1.0) -> None:
    """Write face layer frames 2–6 based on Neutral base frame + offsets."""
    gp_data = gp_obj.data
    face_layer = next((l for l in gp_data.layers if l.info == "face"), None)
    if face_layer is None:
        return

    neutral_frame = next((f for f in face_layer.frames if f.frame_number == 1), None)
    if neutral_frame is None:
        return

    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        if emotion == "Neutral":
            continue
        offsets = get_emotion_offsets(emotion)
        # Find or create frame
        existing = next((f for f in face_layer.frames if f.frame_number == frame_num), None)
        if existing is None:
            existing = face_layer.frames.new(frame_number=frame_num)

        # Copy neutral strokes and apply offsets
        for src_stroke in neutral_frame.strokes:
            dst_stroke = existing.strokes.new()
            dst_stroke.material_index = src_stroke.material_index
            dst_stroke.line_width = src_stroke.line_width
            dst_stroke.use_cyclic = src_stroke.use_cyclic
            dst_stroke.points.add(count=len(src_stroke.points))
            for i, src_pt in enumerate(src_stroke.points):
                x, y, z = src_pt.co
                for offset in offsets:
                    x += offset["dx"]
                    z += offset["dz"]
                dst_stroke.points[i].co = (x, y, z)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_emotion_frames.py -v
```
Expected: all 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/emotion_frames.py tests/test_emotion_frames.py
git commit -m "feat: add emotion_frames offset tables and GP frame writer with tests"
```

---

## Task 9: assemble_characters.py

**Files:**
- Create: `pipeline/assemble_characters.py`
- Create: `tests/test_assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_assemble_characters.py`:
```python
import pytest
from unittest.mock import patch, MagicMock, call
from pipeline.assemble_characters import (
    get_template_path,
    get_output_path,
    apply_color_overrides,
)


def test_get_template_path_humanoid():
    path = get_template_path("humanoid", library_dir="library")
    assert path == "library/humanoid_template.blend"


def test_get_template_path_bot():
    path = get_template_path("bot", library_dir="library")
    assert path == "library/bot_template.blend"


def test_get_template_path_unknown_raises():
    with pytest.raises(ValueError, match="Unknown archetype"):
        get_template_path("alien", library_dir="library")


def test_get_output_path():
    path = get_output_path("sasha", base_dir="characters")
    assert path == "characters/sasha/sasha.blend"


def test_apply_color_overrides_sets_fill_on_matching_material():
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.assemble_characters.bpy") as mock_bpy:
        from pipeline.assemble_characters import apply_color_overrides
        apply_color_overrides(
            mock_gp_data,
            colors={"suit": "#2C2C2C"},
            slot_map={"suit": "GP.Suit"},
        )
        assert mock_mat.grease_pencil.fill_color == pytest.approx(
            (0x2C/255, 0x2C/255, 0x2C/255, 1.0), abs=1e-3
        )
```

- [ ] **Step 2: Run to verify they fail**

```bash
pytest tests/test_assemble_characters.py -v
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Create pipeline/assemble_characters.py**

```python
"""Per-character assembler — iterates registry, produces 9 character .blend files."""
import json
import shutil
import sys
import os
import bpy
from pipeline.gp_utils import hex_to_rgba
from pipeline.stroke_variants import (
    apply_scale_to_gp_object,
    apply_build_variant_to_gp_object,
    attach_hair,
    attach_accessory,
)
from pipeline.emotion_frames import write_emotion_frames
from pipeline.character_library import load_registry

# Maps registry colors keys to GP material names
HUMANOID_SLOT_MAP = {
    "suit":       "GP.Suit",
    "jacket":     "GP.Suit",
    "jumpsuit":   "GP.Suit",
    "hoodie":     "GP.Suit",
    "chassis":    "GP.Suit",
    "undershirt": "GP.Skin",
    "glow":       "GP.Glow",
    "display":    "GP.Glow",
    "accent":     "GP.Accent",
    "visor":      "GP.Accent",
    "cage":       "GP.Accent",
    "terminal":   "GP.Glow",
    "diagnostic": "GP.Glow",
    "sneakers":   "GP.Accent",
    "gloves":     "GP.Accent",
    "boots":      "GP.Suit",
}

TEMPLATE_MAP = {
    "humanoid": "humanoid_template.blend",
    "bot":      "bot_template.blend",
}


def get_template_path(archetype: str, library_dir: str) -> str:
    if archetype not in TEMPLATE_MAP:
        raise ValueError(f"Unknown archetype: {archetype!r}. Valid: {list(TEMPLATE_MAP)}")
    return os.path.join(library_dir, TEMPLATE_MAP[archetype])


def get_output_path(name: str, base_dir: str) -> str:
    return os.path.join(base_dir, name, f"{name}.blend")


def apply_color_overrides(gp_data, colors: dict, slot_map: dict) -> None:
    for color_key, hex_val in colors.items():
        mat_name = slot_map.get(color_key)
        if mat_name is None:
            continue
        rgba = hex_to_rgba(hex_val)
        for mat in gp_data.materials:
            if mat and mat.name == mat_name:
                mat.grease_pencil.fill_color = rgba
                break


def assemble_character(name: str, cfg: dict, library_dir: str, output_dir: str) -> None:
    archetype = cfg["archetype"]
    gen = cfg.get("gen", {})
    template_path = get_template_path(archetype, library_dir)
    output_path = get_output_path(name, output_dir)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy(template_path, output_path)
    bpy.ops.wm.open_mainfile(filepath=output_path)

    # Append template collection (local, editable)
    collection_name = "HUM_Template" if archetype == "humanoid" else "BOT_Template"
    bpy.ops.wm.append(
        filepath=template_path + f"/Collection/{collection_name}",
        directory=template_path + "/Collection/",
        filename=collection_name,
    )

    gp_name = "HUM.GP" if archetype == "humanoid" else "BOT.GP"
    gp_obj = bpy.data.objects.get(gp_name)

    if gp_obj and archetype == "humanoid":
        head_count = gen.get("head_count", 5.0)
        build = gen.get("build", "lean")
        hair_style = gen.get("hair", "none")
        accessories = gen.get("accessories", [])
        hair_lib = os.path.join(library_dir, "hair_library.blend")
        props_lib = os.path.join(library_dir, "props_library.blend")

        apply_scale_to_gp_object(gp_obj, head_count)
        apply_build_variant_to_gp_object(gp_obj, build)
        attach_hair(bpy.context.scene, gp_obj, hair_style, hair_lib)
        for acc_id in accessories:
            attach_accessory(bpy.context.scene, gp_obj, acc_id, props_lib)
        write_emotion_frames(gp_obj)
        apply_color_overrides(gp_obj.data, cfg.get("colors", {}), HUMANOID_SLOT_MAP)

    # Sprite cameras: front, side, quarter at 512×512 / 12 frames
    scene = bpy.context.scene
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_end = 12
    _add_sprite_cameras(scene, name)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[assemble] {name} → {output_path}")


def _add_sprite_cameras(scene, char_name: str) -> None:
    angles = {
        "front":   (1.5708, 0.0, 0.0),
        "side":    (1.5708, 0.0, 1.5708),
        "quarter": (1.5708, 0.0, 0.7854),
    }
    for angle_name, rot in angles.items():
        bpy.ops.object.camera_add(rotation=rot, location=(0, -5, 2.5))
        cam = bpy.context.active_object
        cam.name = f"{char_name}_{angle_name}_cam"


def main(registry_path: str, library_dir: str, output_dir: str) -> None:
    registry = load_registry(registry_path)
    for name, cfg in registry.items():
        assemble_character(name, cfg, library_dir, output_dir)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reg   = args[0] if len(args) > 0 else "characters/characters_registry.json"
    lib   = args[1] if len(args) > 1 else "library"
    out   = args[2] if len(args) > 2 else "characters"
    main(reg, lib, out)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_assemble_characters.py -v
```
Expected: all 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git commit -m "feat: add character assembler with color overrides and gen-block support"
```

---

## Task 10: render_batch.py

**Files:**
- Create: `pipeline/render_batch.py`

- [ ] **Step 1: Create pipeline/render_batch.py**

```python
"""Headless render runner. Renders turnaround, silhouette, and emotion passes."""
import argparse
import json
import os
import sys
import bpy
from pipeline.character_library import load_registry
from pipeline.emotion_frames import EMOTION_FRAME_MAP

RENDER_DIR = "renders"


def setup_workbench(scene) -> None:
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512


def render_pass(scene, camera_name: str, filepath: str) -> None:
    cam = bpy.data.objects.get(camera_name)
    if cam is None:
        print(f"[render_batch] WARNING: camera {camera_name!r} not found, skipping")
        return
    scene.camera = cam
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"[render_batch] Rendered: {filepath}")


def override_all_fills_black(gp_objects: list) -> list:
    """Temporarily set all GP material fills to black. Returns original fill colours."""
    saved = []
    for gp_obj in gp_objects:
        for mat in gp_obj.data.materials:
            if mat and mat.grease_pencil:
                saved.append((mat, tuple(mat.grease_pencil.fill_color)))
                mat.grease_pencil.fill_color = (0.0, 0.0, 0.0, 1.0)
    return saved


def restore_fills(saved: list) -> None:
    for mat, colour in saved:
        mat.grease_pencil.fill_color = colour


def render_character(name: str, blend_path: str) -> None:
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    setup_workbench(scene)
    out_dir = os.path.join(RENDER_DIR, name)
    os.makedirs(out_dir, exist_ok=True)

    gp_objects = [o for o in bpy.data.objects if o.type == "GREASEPENCIL"]

    # Turnaround passes
    for angle in ("front", "side", "quarter"):
        render_pass(scene, f"{name}_{angle}_cam",
                    os.path.join(out_dir, f"turnaround_{angle}.png"))

    # Silhouette passes
    saved = override_all_fills_black(gp_objects)
    for angle in ("front", "side", "quarter"):
        render_pass(scene, f"{name}_{angle}_cam",
                    os.path.join(out_dir, f"silhouette_{angle}.png"))
    restore_fills(saved)

    # Emotion map passes (scrub timeline to frames 1–6)
    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        scene.frame_set(frame_num)
        state_slug = emotion.lower()
        render_pass(scene, f"{name}_front_cam",
                    os.path.join(out_dir, f"emotion_{state_slug}.png"))

    scene.frame_set(1)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--character", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--registry", default="characters/characters_registry.json")
    parser.add_argument("--characters-dir", default="characters")
    args = parser.parse_args(argv)

    registry = load_registry(args.registry)

    if args.all:
        names = list(registry.keys())
    elif args.character:
        names = [args.character]
    else:
        print("Specify --character NAME or --all")
        sys.exit(1)

    for name in names:
        blend_path = os.path.join(args.characters_dir, name, f"{name}.blend")
        if not os.path.exists(blend_path):
            print(f"[render_batch] SKIP {name}: {blend_path} not found")
            continue
        render_character(name, blend_path)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add pipeline/render_batch.py
git commit -m "feat: add render_batch headless Workbench render runner"
```

---

## Task 11: validate_colors.py

**Files:**
- Create: `pipeline/validate_colors.py`
- Create: `tests/test_validate_colors.py`

- [ ] **Step 1: Install test dependencies**

```bash
pip install Pillow scikit-learn
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_validate_colors.py`:
```python
import json
import os
import tempfile
import pytest

from pipeline.validate_colors import (
    hex_to_lab,
    delta_e,
    dominant_colors_from_image,
    validate_character,
)


def test_hex_to_lab_black():
    lab = hex_to_lab("#000000")
    assert lab[0] == pytest.approx(0.0, abs=1.0)
    assert lab[1] == pytest.approx(0.0, abs=1.0)
    assert lab[2] == pytest.approx(0.0, abs=1.0)


def test_hex_to_lab_white():
    lab = hex_to_lab("#FFFFFF")
    assert lab[0] == pytest.approx(100.0, abs=1.0)


def test_delta_e_same_colour_is_zero():
    lab = hex_to_lab("#00FFFF")
    assert delta_e(lab, lab) == pytest.approx(0.0, abs=0.01)


def test_delta_e_black_vs_white_is_large():
    black = hex_to_lab("#000000")
    white = hex_to_lab("#FFFFFF")
    assert delta_e(black, white) > 50.0


def test_delta_e_similar_colours_under_threshold():
    cyan1 = hex_to_lab("#00FFFF")
    cyan2 = hex_to_lab("#00FFFE")  # barely different
    assert delta_e(cyan1, cyan2) < 1.0


def test_dominant_colors_from_image_returns_n_colors():
    from PIL import Image
    import numpy as np
    # Synthetic 2-colour image: left half cyan, right half black
    img = Image.new("RGB", (64, 64), (0, 255, 255))
    for x in range(32, 64):
        for y in range(64):
            img.putpixel((x, y), (0, 0, 0))
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        img.save(f.name)
        path = f.name
    try:
        colors = dominant_colors_from_image(path, n=2)
        assert len(colors) == 2
        # Both colours should appear (cyan and black)
        hexes = set(colors)
        assert len(hexes) == 2
    finally:
        os.unlink(path)


def test_validate_character_passes_when_colors_match():
    from PIL import Image
    # Image filled with the registry color #2C2C2C
    img = Image.new("RGB", (64, 64), (0x2C, 0x2C, 0x2C))
    with tempfile.TemporaryDirectory() as renders_dir:
        char_dir = os.path.join(renders_dir, "sasha")
        os.makedirs(char_dir)
        img.save(os.path.join(char_dir, "turnaround_front.png"))
        colors = {"suit": "#2C2C2C"}
        result = validate_character("sasha", colors, renders_dir, threshold=15)
    assert result["pass"] is True
    assert result["suit"]["delta_e"] < 15


def test_validate_character_fails_when_colors_mismatch():
    from PIL import Image
    # Image filled with red — nothing like #2C2C2C
    img = Image.new("RGB", (64, 64), (255, 0, 0))
    with tempfile.TemporaryDirectory() as renders_dir:
        char_dir = os.path.join(renders_dir, "sasha")
        os.makedirs(char_dir)
        img.save(os.path.join(char_dir, "turnaround_front.png"))
        colors = {"suit": "#2C2C2C"}
        result = validate_character("sasha", colors, renders_dir, threshold=15)
    assert result["pass"] is False
```

- [ ] **Step 3: Run to verify they fail**

```bash
pytest tests/test_validate_colors.py -v
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 4: Create pipeline/validate_colors.py**

```python
"""Dominant colour extractor + ΔE validator. Pure Python — no bpy."""
import json
import os
import numpy as np
from PIL import Image
from sklearn.cluster import KMeans


def hex_to_lab(hex_str: str) -> tuple:
    """Convert hex colour to CIE Lab (D65 illuminant)."""
    h = hex_str.lstrip("#")
    rgb = tuple(int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))
    return _rgb_to_lab(rgb)


def _rgb_to_lab(rgb: tuple) -> tuple:
    def linearise(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linearise(c) for c in rgb)
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505

    # D65 reference white
    x, y, z = x / 0.95047, y / 1.0, z / 1.08883

    def f(t):
        return t ** (1/3) if t > 0.008856 else (7.787 * t + 16 / 116)

    fx, fy, fz = f(x), f(y), f(z)
    L = 116 * fy - 16
    a = 500 * (fx - fy)
    b_val = 200 * (fy - fz)
    return (L, a, b_val)


def delta_e(lab1: tuple, lab2: tuple) -> float:
    """CIE76 ΔE."""
    return float(np.sqrt(sum((a - b) ** 2 for a, b in zip(lab1, lab2))))


def dominant_colors_from_image(img_path: str, n: int = 5) -> list:
    """Return n dominant hex colours from the image (white background masked out)."""
    img = Image.open(img_path).convert("RGB")
    pixels = np.array(img).reshape(-1, 3).astype(np.float32)
    # Mask out near-white background
    mask = ~np.all(pixels > 240, axis=1)
    pixels = pixels[mask]
    if len(pixels) < n:
        n = max(1, len(pixels))
    kmeans = KMeans(n_clusters=n, n_init=10, random_state=42)
    kmeans.fit(pixels)
    centres = kmeans.cluster_centers_.astype(int)
    return [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in centres]


def validate_character(name: str, colors: dict, renders_dir: str,
                       threshold: float = 10.0) -> dict:
    img_path = os.path.join(renders_dir, name, "turnaround_front.png")
    dominant = dominant_colors_from_image(img_path, n=5)
    dominant_labs = [hex_to_lab(h) for h in dominant]

    result = {"pass": True}
    for color_key, registry_hex in colors.items():
        target_lab = hex_to_lab(registry_hex)
        best_de = min(delta_e(target_lab, dl) for dl in dominant_labs)
        passed = best_de < threshold
        result[color_key] = {
            "registry_hex": registry_hex,
            "delta_e": round(best_de, 2),
            "pass": passed,
        }
        if not passed:
            result["pass"] = False
    return result


def run_validation(registry_path: str, renders_dir: str,
                   output_dir: str, threshold: float = 10.0) -> None:
    import json
    from pipeline.character_library import load_registry
    registry = load_registry(registry_path)
    os.makedirs(output_dir, exist_ok=True)
    summary = {}

    for name, cfg in registry.items():
        colors = cfg.get("colors", {})
        img_path = os.path.join(renders_dir, name, "turnaround_front.png")
        if not os.path.exists(img_path):
            print(f"[validate] SKIP {name}: render not found")
            summary[name] = {"pass": False, "reason": "render missing"}
            continue
        result = validate_character(name, colors, renders_dir, threshold)
        summary[name] = {"pass": result["pass"]}

        report_path = os.path.join(output_dir, f"{name}_report.json")
        with open(report_path, "w") as f:
            json.dump(result, f, indent=2)
        print(f"[validate] {name}: {'PASS' if result['pass'] else 'FAIL'}")

    summary_path = os.path.join(output_dir, "summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    all_pass = all(v["pass"] for v in summary.values())
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    reg = args[0] if len(args) > 0 else "characters/characters_registry.json"
    rnd = args[1] if len(args) > 1 else "renders"
    out = args[2] if len(args) > 2 else "validation"
    run_validation(reg, rnd, out)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
pytest tests/test_validate_colors.py -v
```
Expected: all 7 tests PASS.

- [ ] **Step 6: Commit**

```bash
git add pipeline/validate_colors.py tests/test_validate_colors.py
git commit -m "feat: add validate_colors dominant-color extractor and Delta-E validator with tests"
```

---

## Task 12: build_all.py + full test run

**Files:**
- Create: `pipeline/build_all.py`

- [ ] **Step 1: Create pipeline/build_all.py**

```python
"""Top-level orchestrator — runs all generation steps in dependency order."""
import subprocess
import sys
import os

BLENDER = os.environ.get("BLENDER_BIN", "blender")

STEPS = [
    # (description, command_args)
    ("Humanoid template",
     [BLENDER, "--background", "--python", "pipeline/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend"]),
    ("Bot template",
     [BLENDER, "--background", "--python", "pipeline/gen_bot_template.py",
      "--", "library/bot_template.blend"]),
    ("Shared library",
     [BLENDER, "--background", "--python", "pipeline/gen_library.py",
      "--", "library/devsecops_library.blend"]),
    ("Hair library",
     [BLENDER, "--background", "--python", "pipeline/gen_hair_library.py",
      "--", "library/hair_library.blend"]),
    ("Props library",
     [BLENDER, "--background", "--python", "pipeline/gen_props_library.py",
      "--", "library/props_library.blend"]),
    ("Assemble characters",
     [BLENDER, "--background", "--python", "pipeline/assemble_characters.py",
      "--", "characters/characters_registry.json", "library", "characters"]),
    ("Render all",
     [BLENDER, "--background", "--python", "pipeline/render_batch.py",
      "--", "--all"]),
    ("Validate colors",
     [sys.executable, "pipeline/validate_colors.py",
      "characters/characters_registry.json", "renders", "validation"]),
]


def run_step(description: str, cmd: list) -> None:
    print(f"\n{'='*60}")
    print(f"[build_all] {description}")
    print(f"{'='*60}")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"[build_all] FAILED: {description} (exit {result.returncode})")
        sys.exit(result.returncode)


def main() -> None:
    os.makedirs("library", exist_ok=True)
    for description, cmd in STEPS:
        run_step(description, cmd)
    print("\n[build_all] All steps complete.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run the full unit test suite to confirm no regressions**

```bash
pytest tests/ -v
```
Expected: all tests PASS (including Phase 1 tests).

- [ ] **Step 3: Commit**

```bash
git add pipeline/build_all.py
git commit -m "feat: add build_all orchestrator — single entry point for full pipeline"
```

---

## Task 13: Wheels for Pillow + scikit-learn

**Files:**
- Modify: `wheels/` directory

Blender's bundled Python cannot `pip install` at runtime — dependencies must be bundled as `.whl` files and referenced in `blender_manifest.toml`.

- [ ] **Step 1: Download wheels for Blender's Python version**

Blender 5.0 ships Python 3.11. Download wheels for Windows (cp311-win_amd64) and Linux (cp311-linux_x86_64):

```bash
pip download Pillow==10.4.0 --only-binary=:all: --python-version 311 --platform win_amd64 -d wheels/
pip download scikit-learn==1.5.2 --only-binary=:all: --python-version 311 --platform win_amd64 -d wheels/
pip download scipy --only-binary=:all: --python-version 311 --platform win_amd64 -d wheels/
pip download numpy --only-binary=:all: --python-version 311 --platform win_amd64 -d wheels/
pip download joblib --only-binary=:all: --python-version 311 --platform win_amd64 -d wheels/
pip download threadpoolctl --only-binary=:all: --python-version 311 --platform win_amd64 -d wheels/
```

- [ ] **Step 2: Add wheels to blender_manifest.toml**

Read the current `blender_manifest.toml` and add the `.whl` filenames to the `wheels` list. The list should include every `.whl` file now in `wheels/`.

- [ ] **Step 3: Verify Blender can import Pillow**

```bash
blender --background --python-expr "from PIL import Image; print('Pillow OK')"
```
Expected: `Pillow OK`

```bash
blender --background --python-expr "from sklearn.cluster import KMeans; print('sklearn OK')"
```
Expected: `sklearn OK`

- [ ] **Step 4: Commit**

```bash
git add wheels/ blender_manifest.toml
git commit -m "feat: bundle Pillow and scikit-learn wheels for Blender Python"
```

---

## Task 14: End-to-end integration smoke test

This task verifies the full pipeline runs without errors. Run after all previous tasks are complete.

- [ ] **Step 1: Verify library/ is empty (clean run)**

```bash
ls library/
```
Expected: empty or only `.gitkeep`.

- [ ] **Step 2: Run the full pipeline**

Set `BLENDER_BIN` to your Blender 5.0 executable path first:

```bash
export BLENDER_BIN="/path/to/blender-5.0/blender"   # adjust for your system
python pipeline/build_all.py
```
Expected: all 8 steps complete with `[build_all] All steps complete.`

- [ ] **Step 3: Verify output files exist**

```bash
ls library/
```
Expected: `humanoid_template.blend  bot_template.blend  devsecops_library.blend  hair_library.blend  props_library.blend`

```bash
ls characters/sasha/
```
Expected: `sasha.blend  spec.md  95b38790-....jpeg`

```bash
ls renders/sasha/
```
Expected: 12 PNG files (3 turnaround + 3 silhouette + 6 emotion)

- [ ] **Step 4: Verify validation passes**

```bash
cat validation/summary.json
```
Expected: all 9 characters show `"pass": true`.

- [ ] **Step 5: Run unit tests one final time**

```bash
pytest tests/ -v
```
Expected: all tests PASS.

- [ ] **Step 6: Final commit**

```bash
git add .
git commit -m "feat: Phase 2 complete — procedural GP character pipeline end-to-end"
```

---

## Self-Review

**Spec coverage check:**

| Spec requirement | Task |
|---|---|
| Registry gen blocks for all 9 characters | Task 1 |
| gen_params.py vocabulary translation | Task 2 |
| gp_utils.py shared helpers | Task 3 |
| gen_humanoid_template.py | Task 4 |
| gen_bot_template.py | Task 5 |
| gen_library.py, gen_hair_library.py, gen_props_library.py | Task 6 |
| stroke_variants.py | Task 7 |
| emotion_frames.py | Task 8 |
| assemble_characters.py | Task 9 |
| render_batch.py (Workbench, 3 passes) | Task 10 |
| validate_colors.py (ΔE < 10, K-means) | Task 11 |
| build_all.py orchestrator | Task 12 |
| Pillow + scikit-learn wheels | Task 13 |
| End-to-end validation | Task 14 |

All spec requirements covered. No gaps found.

**Type/signature consistency check:**

- `hex_to_rgba` defined in `gp_utils.py` (Task 3), used in `assemble_characters.py` (Task 9) and `validate_colors.py` (Task 11) — consistent.
- `load_registry` from `pipeline.character_library` (Phase 1, unchanged) — used in Tasks 9, 10, 11 — consistent.
- `EMOTION_FRAME_MAP` defined in `emotion_frames.py` (Task 8), imported in `render_batch.py` (Task 10) — consistent.
- `get_build_params` defined in `gen_params.py` (Task 2), imported in `stroke_variants.py` (Task 7) — consistent.
- `apply_scale_to_gp_object`, `apply_build_variant_to_gp_object`, `attach_hair`, `attach_accessory` defined in `stroke_variants.py` (Task 7), imported in `assemble_characters.py` (Task 9) — consistent.
