# Character Registry & Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the character pipeline so every visual attribute (hair, accessories, effects, costume colors, proportions) is driven entirely by `characters_registry.json`, with complexity encapsulated in archetype templates.

**Architecture:** Three phases — (1) extend the param/library layer to support new schema values; (2) update the assembler to read and apply the new rich-object schema; (3) correct all 9 registry entries to match character specs. Each phase produces passing tests before the next begins.

**Tech Stack:** Python 3.11, Blender 5.0 GP v3 API (mocked in tests via `fake-bpy-module`), pytest, `unittest.mock`

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `pipeline/character_schema.py` | **Create** | Validation constants + `validate_character()` |
| `pipeline/gen_params.py` | **Modify** | Add build variants, hair styles, attach→bone map, locomotion rename |
| `pipeline/gen_hair_library.py` | **Modify** | Add tousled, undercut, styled, visor drawers; rename power_bob→bob |
| `pipeline/gen_props_library.py` | **Modify** | Add prop drawers for all new accessory types |
| `pipeline/stroke_variants.py` | **Modify** | `attach_hair` and `attach_accessory` accept rich dicts; apply color after attach |
| `pipeline/assemble_characters.py` | **Modify** | Validate at load; read new schema fields; costume colors from costume block; signature_fx |
| `pipeline/gen_heavy_mech_template.py` | **Create** | Bot template for Cryptolocker (safe-chassis, industrial-lock head, tank_quad) |
| `characters/characters_registry.json` | **Modify** | All 9 character corrections per spec |
| `tests/test_character_schema.py` | **Create** | Schema validation tests |
| `tests/test_gen_params.py` | **Modify** | Tests for new build variants, hair styles, attach→bone map |
| `tests/test_assemble_characters.py` | **Modify** | Tests for rich-object hair/accessory reading, costume colors from costume block |
| `tests/test_character_registry.py` | **Modify** | Update schema assertions and hex spot-checks to match new values |

---

## Task 1: Schema validation module

**Files:**
- Create: `pipeline/character_schema.py`
- Create: `tests/test_character_schema.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_character_schema.py
import pytest
from pipeline.character_schema import validate_character


def test_valid_humanoid_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    validate_character("sasha", cfg)  # must not raise


def test_missing_gen_field_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic",
            # face_scale missing
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*face_scale"):
        validate_character("sasha", cfg)


def test_invalid_hair_style_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "mohawk", "color": "#000000"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*hair.*mohawk"):
        validate_character("sasha", cfg)


def test_invalid_accessory_type_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe",
            "accessories": [{"type": "jetpack", "color": "#000", "attach": "full_body"}],
            "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*accessory.*jetpack"):
        validate_character("sasha", cfg)


def test_valid_bot_passes():
    cfg = {
        "archetype": "bot", "faction": "crew", "palette": "crew_cyan",
        "colors": {"head_casing": "#C8B89A", "torso_casing": "#606060",
                   "arm_casing": "#C8B89A", "display": "#00FFFF", "wheel": "#2A2A2A"},
        "gen": {
            "bot_class": "companion", "display_type": "crt_boxy",
            "locomotion": "gyro_single", "antenna_style": "dual_bent",
            "detail_stickers": True,
            "signature_fx": [{"type": "screen_glow", "color": "#00FFFF"}],
        },
    }
    validate_character("steve", cfg)  # must not raise


def test_bot_missing_bot_class_raises():
    cfg = {
        "archetype": "bot", "faction": "crew", "palette": "crew_cyan",
        "colors": {},
        "gen": {
            "display_type": "crt_boxy", "locomotion": "gyro_single",
            "antenna_style": "dual_bent", "detail_stickers": True,
            "signature_fx": [],
        },
    }
    with pytest.raises(ValueError, match="steve.*bot_class"):
        validate_character("steve", cfg)


def test_humanoid_missing_costumes_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        # costumes missing
    }
    with pytest.raises(ValueError, match="sasha.*costumes"):
        validate_character("sasha", cfg)
```

- [ ] **Step 2: Run to verify failure**

```
.venv\Scripts\python.exe -m pytest tests/test_character_schema.py -v
```
Expected: `ImportError` or `ModuleNotFoundError` — `character_schema` does not exist yet.

- [ ] **Step 3: Create `pipeline/character_schema.py`**

```python
# pipeline/character_schema.py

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

_HUMANOID_REQUIRED_GEN = {
    "head_count", "build", "face_scale", "body_template",
    "skin_tone", "hair", "silhouette", "accessories", "signature_fx",
}
_BOT_REQUIRED_GEN = {
    "bot_class", "display_type", "locomotion", "antenna_style",
    "detail_stickers", "signature_fx",
}


def validate_character(name: str, cfg: dict) -> None:
    archetype = cfg.get("archetype")
    if archetype == "humanoid":
        _validate_humanoid(name, cfg)
    elif archetype == "bot":
        _validate_bot(name, cfg)
    else:
        raise ValueError(f"{name}: unknown archetype {archetype!r}")


def _validate_humanoid(name: str, cfg: dict) -> None:
    gen = cfg.get("gen", {})
    for field in _HUMANOID_REQUIRED_GEN:
        if field not in gen:
            raise ValueError(f"{name}: missing required gen field: {field}")
    if "costumes" not in cfg or not cfg["costumes"]:
        raise ValueError(f"{name}: costumes block missing or empty")
    hair = gen["hair"]
    if not isinstance(hair, dict) or "style" not in hair or "color" not in hair:
        raise ValueError(f"{name}: hair must be {{style, color}} dict")
    if hair["style"] not in VALID_HAIR_STYLES:
        raise ValueError(f"{name}: invalid hair style {hair['style']!r}")
    if gen["build"] not in VALID_BUILDS:
        raise ValueError(f"{name}: invalid build {gen['build']!r}")
    for acc in gen.get("accessories", []):
        if acc["type"] not in VALID_ACCESSORY_TYPES:
            raise ValueError(f"{name}: invalid accessory type {acc['type']!r}")
        if acc["attach"] not in VALID_ATTACH_POINTS:
            raise ValueError(f"{name}: invalid attach point {acc['attach']!r}")
    for fx in gen.get("signature_fx", []):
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
    for fx in gen.get("signature_fx", []):
        if fx["type"] not in VALID_FX_TYPES:
            raise ValueError(f"{name}: invalid fx type {fx['type']!r}")
```

- [ ] **Step 4: Run to verify passing**

```
.venv\Scripts\python.exe -m pytest tests/test_character_schema.py -v
```
Expected: all 7 tests PASS.

- [ ] **Step 5: Commit**

```
git add pipeline/character_schema.py tests/test_character_schema.py
git commit -m "feat: add character schema validation module"
```

---

## Task 2: Extend `gen_params.py`

**Files:**
- Modify: `pipeline/gen_params.py`
- Modify: `tests/test_gen_params.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_gen_params.py`:

```python
def test_get_build_params_broad_athletic():
    p = get_build_params("broad_athletic")
    assert p["shoulder_scale"] > get_build_params("athletic")["shoulder_scale"]


def test_get_build_params_average():
    p = get_build_params("average")
    assert p["shoulder_scale"] == pytest.approx(1.2)


def test_get_hair_library_name_bob():
    from pipeline.gen_params import get_hair_library_name
    assert get_hair_library_name("bob") == "bob"


def test_get_hair_library_name_tousled():
    from pipeline.gen_params import get_hair_library_name
    assert get_hair_library_name("tousled") == "tousled"


def test_get_hair_library_name_undercut():
    from pipeline.gen_params import get_hair_library_name
    assert get_hair_library_name("undercut") == "undercut"


def test_get_hair_library_name_visor_returns_none():
    # visor is drawn inline, not from a library asset
    from pipeline.gen_params import get_hair_library_name
    assert get_hair_library_name("visor") is None


def test_get_attach_bone_belt_right():
    from pipeline.gen_params import get_attach_bone
    assert get_attach_bone("belt_right") == "spine"


def test_get_attach_bone_face():
    from pipeline.gen_params import get_attach_bone
    assert get_attach_bone("face") == "head"


def test_get_attach_bone_hand_right():
    from pipeline.gen_params import get_attach_bone
    assert get_attach_bone("hand_right") == "prop.R"


def test_get_attach_bone_unknown_raises():
    from pipeline.gen_params import get_attach_bone
    with pytest.raises(ValueError, match="Unknown attach"):
        get_attach_bone("jetpack_mount")


def test_get_bot_locomotion_offsets_gyro():
    from pipeline.gen_params import get_bot_locomotion_offsets
    offsets = get_bot_locomotion_offsets("gyro_single")
    assert offsets["count"] == 1


def test_get_bot_locomotion_offsets_tank():
    from pipeline.gen_params import get_bot_locomotion_offsets
    offsets = get_bot_locomotion_offsets("tank_quad")
    assert offsets["count"] == 4


def test_get_bot_locomotion_offsets_unknown_raises():
    from pipeline.gen_params import get_bot_locomotion_offsets
    with pytest.raises(ValueError, match="Unknown locomotion"):
        get_bot_locomotion_offsets("hovercraft")
```

- [ ] **Step 2: Run to verify failure**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_params.py -v
```
Expected: new tests FAIL with `ImportError` on `get_attach_bone` and `get_bot_locomotion_offsets`, and `ValueError` on unknown build/hair values.

- [ ] **Step 3: Update `pipeline/gen_params.py`**

Replace the entire file content:

```python
# pipeline/gen_params.py
_BUILD_PARAMS = {
    "athletic":       {"shoulder_scale": 1.4, "hip_scale": 1.0, "waist_pinch": 0.85},
    "lean":           {"shoulder_scale": 1.2, "hip_scale": 0.9, "waist_pinch": 0.90},
    "stocky":         {"shoulder_scale": 1.5, "hip_scale": 1.3, "waist_pinch": 1.00},
    "heavy":          {"shoulder_scale": 1.7, "hip_scale": 1.4, "waist_pinch": 1.10},
    "broad_athletic": {"shoulder_scale": 1.6, "hip_scale": 1.0, "waist_pinch": 0.85},
    "average":        {"shoulder_scale": 1.2, "hip_scale": 1.0, "waist_pinch": 0.95},
}

# Maps registry attach point names → armature bone names
_ATTACH_TO_BONE = {
    "belt_right":    "spine",
    "belt_left":     "spine",
    "shoulder_left": "arm_upper.L",
    "shoulder_right":"arm_upper.R",
    "neck":          "head",
    "face":          "head",
    "chest_left":    "chest",
    "chest":         "chest",
    "forearm_left":  "arm_lower.L",
    "hand_right":    "prop.R",
    "hand_left":     "prop.L",
    "full_body":     "torso",
    "cargo_right":   "spine",
}

# Styles that return None are drawn inline (not loaded from the hair library)
_VALID_HAIR = {
    "bob", "tousled", "undercut", "buzzcut", "styled",
    "braids", "hood", "visor", "none",
}
_INLINE_HAIR = {"bob", "visor", "none"}

_BOT_LOCOMOTION = {
    "gyro_single": {"count": 1, "y_offset": -2.0, "x_spacing": 0.0},
    "tank_quad":   {"count": 4, "y_offset": -1.8, "x_spacing": 0.6},
}


def get_build_params(build: str) -> dict:
    if build not in _BUILD_PARAMS:
        raise ValueError(f"Unknown build: {build!r}. Valid: {list(_BUILD_PARAMS)}")
    return dict(_BUILD_PARAMS[build])


def get_attach_bone(attach: str) -> str:
    if attach not in _ATTACH_TO_BONE:
        raise ValueError(f"Unknown attach point: {attach!r}. Valid: {list(_ATTACH_TO_BONE)}")
    return _ATTACH_TO_BONE[attach]


def get_hair_library_name(style: str) -> str | None:
    if style not in _VALID_HAIR:
        raise ValueError(f"Unknown hair: {style!r}. Valid: {_VALID_HAIR}")
    return None if style in _INLINE_HAIR else style


def get_bot_locomotion_offsets(locomotion: str) -> dict:
    if locomotion not in _BOT_LOCOMOTION:
        raise ValueError(f"Unknown locomotion: {locomotion!r}. Valid: {list(_BOT_LOCOMOTION)}")
    return dict(_BOT_LOCOMOTION[locomotion])
```

Note: `get_accessory_bone` and `get_bot_wheel_offsets` are removed. Callers updated in later tasks.

- [ ] **Step 4: Run all gen_params tests**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_params.py -v
```
Expected: all tests PASS (old tests that called `get_accessory_bone` / `get_bot_wheel_offsets` will need updating — fix them now).

Update the old tests in `tests/test_gen_params.py` — replace the `get_accessory_bone` tests with `get_attach_bone`, and replace `get_bot_wheel_offsets` tests with `get_bot_locomotion_offsets`:

```python
# Replace these old tests:
# test_get_accessory_bone_tablet → remove (old API gone)
# test_get_accessory_bone_lapel_pin → remove
# test_get_accessory_bone_unknown_raises → remove
# test_get_bot_wheel_offsets_* → remove

# Also update test_get_hair_library_name_power_bob:
def test_get_hair_library_name_bob():
    assert get_hair_library_name("bob") == "bob"

# Update the unknown raises test:
def test_get_hair_library_name_none_returns_none():
    assert get_hair_library_name("none") is None
```

Re-run: all tests PASS.

- [ ] **Step 5: Commit**

```
git add pipeline/gen_params.py tests/test_gen_params.py
git commit -m "feat: extend gen_params with new build variants, hair styles, attach→bone map"
```

---

## Task 3: Add new hair styles to `gen_hair_library.py`

**Files:**
- Modify: `pipeline/gen_hair_library.py`

Hair library provides geometry only. Colors are overridden at assembly time by the assembler reading `gen.hair.color`.

- [ ] **Step 1: Write a smoke test for the new drawers (pure Python, no bpy)**

Add to `tests/test_gen_params.py` (or create `tests/test_gen_hair_library.py`):

```python
# tests/test_gen_hair_library.py
import pytest
from unittest.mock import MagicMock, patch, call


def _make_mock_gp_data():
    gp = MagicMock()
    gp.materials = []
    gp.layers = MagicMock()
    return gp


def test_hair_library_drawers_registered():
    from pipeline.gen_hair_library import _DRAWERS
    expected = {"bob", "tousled", "undercut", "styled", "braids", "buzzcut", "hood"}
    assert expected.issubset(set(_DRAWERS.keys()))


def test_visor_not_in_drawers():
    # visor is drawn inline by the assembler, not stored in the hair library
    from pipeline.gen_hair_library import _DRAWERS
    assert "visor" not in _DRAWERS


def test_bob_drawer_calls_add_rect_stroke():
    from pipeline.gen_hair_library import _draw_bob
    with patch("pipeline.gen_hair_library.add_rect_stroke") as mock_rect, \
         patch("pipeline.gen_hair_library.new_gp_layer") as mock_layer, \
         patch("pipeline.gen_hair_library.new_gp_frame") as mock_frame:
        mock_layer.return_value = MagicMock()
        mock_frame.return_value = MagicMock()
        gp = MagicMock()
        _draw_bob(gp, mat_idx=0)
        assert mock_rect.call_count >= 1


def test_tousled_drawer_registered():
    from pipeline.gen_hair_library import _draw_tousled
    assert callable(_draw_tousled)


def test_undercut_drawer_registered():
    from pipeline.gen_hair_library import _draw_undercut
    assert callable(_draw_undercut)
```

- [ ] **Step 2: Run to verify failure**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_hair_library.py -v
```
Expected: `ImportError` — `_draw_bob`, `_draw_tousled`, `_draw_undercut` don't exist yet.

- [ ] **Step 3: Update `pipeline/gen_hair_library.py`**

Replace file content:

```python
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

# Coordinates: head top = Z 5.0, chin = Z 4.0
# Colors are placeholder — assembler overrides with gen.hair.color at assembly time


def _make_hair_mat(name: str):
    return make_gp_material(
        name,
        fill_color=(0.15, 0.15, 0.15, 1.0),
        stroke_color=(0.0, 0.0, 0.0, 1.0),
    )


def _draw_bob(gp_data, mat_idx: int) -> None:
    # Chin-length bob; slight volume; inward curve simulated by wider fill
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.45, 4.1, 0.45, 5.0, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.43, 4.12, 0.43, 4.98, mat_idx=mat_idx, line_width=1)


def _draw_tousled(gp_data, mat_idx: int) -> None:
    # Medium-length swept back; high volume at crown (wider at top)
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.48, 4.3, 0.48, 5.15, mat_idx=mat_idx, line_width=25)
    # Swept volume at crown — asymmetric right-leaning peak
    add_polyline_stroke(frame,
        [(-0.48, 0, 5.15), (0.0, 0, 5.3), (0.48, 0, 5.1)],
        mat_idx=mat_idx, line_width=20, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.46, 4.32, 0.46, 5.13, mat_idx=mat_idx, line_width=1)


def _draw_undercut(gp_data, mat_idx: int) -> None:
    # Faded sides, long sweep on top falling to one side
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    # Side fade — thin strip close to head
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0, mat_idx=mat_idx, line_width=15)
    # Top sweep — long single stroke falling rightward
    add_polyline_stroke(frame,
        [(-0.3, 0, 5.0), (0.0, 0, 5.1), (0.4, 0, 4.85)],
        mat_idx=mat_idx, line_width=20, cyclic=False)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.41, 4.67, 0.41, 4.98, mat_idx=mat_idx, line_width=1)


def _draw_styled(gp_data, mat_idx: int) -> None:
    # Professional controlled style — neat, symmetrical
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.42, 4.6, 0.42, 5.05, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.40, 4.62, 0.40, 5.03, mat_idx=mat_idx, line_width=1)


def _draw_buzzcut(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.41, 4.67, 0.41, 4.98, mat_idx=mat_idx, line_width=1)


def _draw_braids(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.43, 4.65, 0.43, 5.0, mat_idx=mat_idx, line_width=25)
    add_polyline_stroke(frame,
                        [(-0.15, 0, 4.65), (-0.25, 0, 4.2), (-0.2, 0, 3.4), (-0.1, 0, 3.4),
                         (-0.05, 0, 4.2), (-0.15, 0, 4.65)],
                        mat_idx=mat_idx, line_width=25, cyclic=True)
    add_polyline_stroke(frame,
                        [(0.15, 0, 4.65), (0.25, 0, 4.2), (0.2, 0, 3.4), (0.1, 0, 3.4),
                         (0.05, 0, 4.2), (0.15, 0, 4.65)],
                        mat_idx=mat_idx, line_width=25, cyclic=True)


def _draw_hood(gp_data, mat_idx: int) -> None:
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)
    add_rect_stroke(frame, -0.5, 3.7, 0.5, 5.1, mat_idx=mat_idx, line_width=25)
    fill_layer = new_gp_layer(gp_data, "fill.hair")
    fill_frame = new_gp_frame(fill_layer, 1)
    add_rect_stroke(fill_frame, -0.48, 3.72, 0.48, 5.08, mat_idx=mat_idx, line_width=1)


_DRAWERS = {
    "bob":      _draw_bob,
    "tousled":  _draw_tousled,
    "undercut": _draw_undercut,
    "styled":   _draw_styled,
    "buzzcut":  _draw_buzzcut,
    "braids":   _draw_braids,
    "hood":     _draw_hood,
}


def build_hair_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    for style_name, drawer in _DRAWERS.items():
        coll = bpy.data.collections.new(style_name)
        bpy.context.scene.collection.children.link(coll)

        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
        gp_obj.name = f"hair.{style_name}"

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

- [ ] **Step 4: Run to verify passing**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_hair_library.py -v
```
Expected: all tests PASS.

- [ ] **Step 5: Commit**

```
git add pipeline/gen_hair_library.py tests/test_gen_hair_library.py
git commit -m "feat: add tousled, undercut, styled, bob hair drawers to hair library"
```

---

## Task 4: Add new props to `gen_props_library.py`

**Files:**
- Modify: `pipeline/gen_props_library.py`

Props use placeholder fill colors — assembler overrides from `acc_config["color"]` at assembly time.

- [ ] **Step 1: Write failing tests**

Create `tests/test_gen_props_library.py`:

```python
# tests/test_gen_props_library.py
import pytest


def test_all_new_prop_types_registered():
    from pipeline.gen_props_library import PROPS
    required = {
        "hip_pouch", "laptop_bag", "lanyard", "wallet_chain", "lapel_pin",
        "glasses", "clipboard", "compliance_shield", "tablet",
        "armor_plating", "pitch_device", "id_badge", "coiled_cable",
    }
    missing = required - set(PROPS.keys())
    assert not missing, f"Missing props: {missing}"


def test_hip_pouch_has_fill():
    from pipeline.gen_props_library import PROPS
    assert "fill" in PROPS["hip_pouch"]


def test_compliance_shield_has_fill():
    from pipeline.gen_props_library import PROPS
    assert "fill" in PROPS["compliance_shield"]
```

- [ ] **Step 2: Run to verify failure**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_props_library.py -v
```
Expected: FAIL — new prop types not in `PROPS`.

- [ ] **Step 3: Update `pipeline/gen_props_library.py`**

Replace `PROPS` dict and add `_draw_prop` cases. Replace entire file:

```python
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame, hex_to_rgba,
)

# Placeholder fill colors — assembler overrides from acc_config["color"] at assembly time.
PROPS = {
    "hip_pouch":         {"fill": "#535C38"},
    "laptop_bag":        {"fill": "#3A3A3A"},
    "lanyard":           {"fill": "#C8A882"},
    "wallet_chain":      {"fill": "#9A9A9A"},
    "lapel_pin":         {"fill": "#00FFFF"},
    "glasses":           {"fill": "#1A1A1A"},
    "clipboard":         {"fill": "#D4D4D4"},
    "compliance_shield": {"fill": "#FF00FF"},
    "tablet":            {"fill": "#1A1A2E"},
    "armor_plating":     {"fill": "#1A1A1A"},
    "pitch_device":      {"fill": "#2A2A2A"},
    "id_badge":          {"fill": "#7A7A7A"},
    "coiled_cable":      {"fill": "#1A1A1A"},
    # Legacy (kept for backward compat with existing blends)
    "executive_tablet":  {"fill": "#1A1A1A", "glow": "#00FFFF"},
    "lapel_pin_cyan":    {"fill": "#00FFFF", "glow": None},
    "hoodie_overlay":    {"fill": "#1A1A1A", "glow": None},
    "tool_belt":         {"fill": "#4B3621", "glow": None},
    "usb_tail":          {"fill": "#A0A0A0", "glow": None},
    "cup_holder":        {"fill": "#808080", "glow": None},
}


def _draw_prop(gp_data, prop_id: str, fill_hex: str, glow_hex=None) -> None:
    mat = make_gp_material(f"prop.{prop_id}",
                           fill_color=hex_to_rgba(fill_hex),
                           stroke_color=(0.0, 0.0, 0.0, 1.0))
    gp_data.materials.append(mat)
    layer = new_gp_layer(gp_data, "outline")
    frame = new_gp_frame(layer, 1)

    if prop_id in ("hip_pouch",):
        # Compact belt pouch — rectangular with zipper line
        add_rect_stroke(frame, -0.12, -0.15, 0.12, 0.15, mat_idx=0, line_width=20)
        add_polyline_stroke(frame, [(-0.12, 0, 0.1), (0.12, 0, 0.1)],
                            mat_idx=0, line_width=8, cyclic=False)
    elif prop_id in ("laptop_bag",):
        # Shoulder bag — taller rectangle with strap stub
        add_rect_stroke(frame, -0.2, -0.25, 0.2, 0.25, mat_idx=0, line_width=20)
        add_polyline_stroke(frame, [(-0.2, 0, 0.25), (-0.3, 0, 0.45)],
                            mat_idx=0, line_width=10, cyclic=False)
    elif prop_id in ("lanyard",):
        # Vertical strip with badge rectangle at bottom
        add_polyline_stroke(frame, [(0, 0, 0.5), (0, 0, -0.1)],
                            mat_idx=0, line_width=8, cyclic=False)
        add_rect_stroke(frame, -0.08, -0.18, 0.08, -0.08, mat_idx=0, line_width=12)
    elif prop_id in ("wallet_chain",):
        # Chain curve from belt loop downward
        add_polyline_stroke(frame,
            [(0, 0, 0.0), (0.08, 0, -0.15), (0.05, 0, -0.3), (-0.05, 0, -0.35)],
            mat_idx=0, line_width=8, cyclic=False)
    elif prop_id in ("lapel_pin",):
        add_polyline_stroke(frame,
                            [(0.06 * i / 8, 0, 0.06) for i in range(9)],
                            mat_idx=0, line_width=10, cyclic=True)
    elif prop_id in ("glasses",):
        # Two lens rectangles connected by bridge
        add_rect_stroke(frame, -0.18, -0.04, -0.04, 0.04, mat_idx=0, line_width=12)
        add_rect_stroke(frame,  0.04, -0.04,  0.18, 0.04, mat_idx=0, line_width=12)
        add_polyline_stroke(frame, [(-0.04, 0, 0.0), (0.04, 0, 0.0)],
                            mat_idx=0, line_width=8, cyclic=False)
    elif prop_id in ("clipboard",):
        add_rect_stroke(frame, -0.18, -0.28, 0.18, 0.28, mat_idx=0, line_width=20)
        add_rect_stroke(frame, -0.05, 0.22, 0.05, 0.32, mat_idx=0, line_width=12)
    elif prop_id in ("compliance_shield",):
        # Shield silhouette: wide top, pointed bottom
        add_polyline_stroke(frame,
            [(-0.2, 0, 0.25), (0.2, 0, 0.25), (0.2, 0, -0.05),
             (0.0, 0, -0.25), (-0.2, 0, -0.05), (-0.2, 0, 0.25)],
            mat_idx=0, line_width=20, cyclic=True)
    elif prop_id in ("tablet",):
        add_rect_stroke(frame, -0.25, -0.35, 0.25, 0.35, mat_idx=0, line_width=25)
        if glow_hex:
            gm = make_gp_material(f"prop.{prop_id}.glow",
                                  fill_color=hex_to_rgba(glow_hex),
                                  stroke_color=(0.0, 0.0, 0.0, 1.0))
            gm.grease_pencil.show_stroke = False
            gp_data.materials.append(gm)
            glow_layer = new_gp_layer(gp_data, "fill.glow")
            gf = new_gp_frame(glow_layer, 1)
            add_rect_stroke(gf, -0.22, -0.32, 0.22, 0.32, mat_idx=1, line_width=1)
    elif prop_id in ("armor_plating",):
        # Full-body overlay — large flat rectangle
        add_rect_stroke(frame, -0.65, 0.0, 0.65, 5.0, mat_idx=0, line_width=10)
    elif prop_id in ("pitch_device",):
        # Handheld pitch device — rounded oblong
        add_rect_stroke(frame, -0.08, -0.2, 0.08, 0.2, mat_idx=0, line_width=20)
    elif prop_id in ("id_badge",):
        add_rect_stroke(frame, -0.06, -0.08, 0.06, 0.08, mat_idx=0, line_width=12)
    elif prop_id in ("coiled_cable",):
        add_polyline_stroke(frame,
            [(0.06 * i / 6, 0, -0.05 * i) for i in range(7)],
            mat_idx=0, line_width=8, cyclic=False)
    # Legacy props
    elif prop_id == "executive_tablet":
        add_rect_stroke(frame, -0.25, -0.35, 0.25, 0.35, mat_idx=0, line_width=25)
    elif prop_id == "hoodie_overlay":
        add_rect_stroke(frame, -0.55, -0.9, 0.55, 0.9, mat_idx=0, line_width=25)
    elif prop_id == "tool_belt":
        add_rect_stroke(frame, -0.5, -0.12, 0.5, 0.12, mat_idx=0, line_width=15)
        for xi in [-0.35, -0.15, 0.05, 0.25]:
            add_rect_stroke(frame, xi, -0.28, xi + 0.12, 0.12, mat_idx=0, line_width=10)
    elif prop_id == "lapel_pin_cyan":
        add_polyline_stroke(frame,
                            [(0.06 * i / 8, 0, 0.06) for i in range(9)],
                            mat_idx=0, line_width=10, cyclic=True)
    elif prop_id == "usb_tail":
        add_polyline_stroke(frame,
                            [(0, 0, 0), (0.05, 0, -0.3), (0.1, 0, -0.6)],
                            mat_idx=0, line_width=8)
    elif prop_id == "cup_holder":
        add_rect_stroke(frame, -0.1, -0.15, 0.1, 0.15, mat_idx=0, line_width=15)

    fill_layer = new_gp_layer(gp_data, "fill")
    ff = new_gp_frame(fill_layer, 1)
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

- [ ] **Step 4: Run to verify passing**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_props_library.py -v
```
Expected: all tests PASS.

- [ ] **Step 5: Commit**

```
git add pipeline/gen_props_library.py tests/test_gen_props_library.py
git commit -m "feat: add new prop drawers for all new accessory types"
```

---

## Task 5: Update `stroke_variants.py` for rich-object API

**Files:**
- Modify: `pipeline/stroke_variants.py`
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_assemble_characters.py`:

```python
def test_attach_hair_bob_overrides_gp_hair_material():
    from pipeline.stroke_variants import attach_hair
    from pipeline.gp_utils import hex_to_rgba

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    hair_mat = MagicMock()
    hair_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [hair_mat]
    mock_gp_obj.parent = None

    with patch("pipeline.stroke_variants.bpy"):
        attach_hair(mock_scene, mock_gp_obj, {"style": "bob", "color": "#3D2B1A"}, "library/hair.blend")

    expected = hex_to_rgba("#3D2B1A")
    assert hair_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)


def test_attach_hair_none_is_noop():
    from pipeline.stroke_variants import attach_hair

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []

    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        attach_hair(mock_scene, mock_gp_obj, {"style": "none", "color": "#000000"}, "lib")
        mock_bpy.ops.wm.append.assert_not_called()


def test_attach_hair_tousled_appends_library_asset():
    from pipeline.stroke_variants import attach_hair

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = None
    mock_gp_obj.data.materials = []

    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {}
        attach_hair(mock_scene, mock_gp_obj, {"style": "tousled", "color": "#2A1A0A"}, "lib/hair.blend")
        mock_bpy.ops.wm.append.assert_called_once()


def test_attach_accessory_appends_and_overrides_color():
    from pipeline.stroke_variants import attach_accessory
    from pipeline.gp_utils import hex_to_rgba

    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_gp_obj.parent = None

    prop_mat = MagicMock()
    prop_obj = MagicMock()
    prop_obj.data.materials = [prop_mat]

    with patch("pipeline.stroke_variants.bpy") as mock_bpy:
        mock_bpy.data.objects = {"prop.hip_pouch": prop_obj}
        attach_accessory(mock_scene, mock_gp_obj,
                         {"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"},
                         "lib/props.blend")
        mock_bpy.ops.wm.append.assert_called_once()

    expected = hex_to_rgba("#535C38")
    assert prop_mat.grease_pencil.fill_color == pytest.approx(expected, abs=1e-3)
```

- [ ] **Step 2: Run to verify failure**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v -k "attach"
```
Expected: FAIL — `attach_hair` doesn't accept a dict yet.

- [ ] **Step 3: Update `pipeline/stroke_variants.py`**

Replace entire file:

```python
import bpy
from pipeline.gen_params import get_build_params, get_attach_bone
from pipeline.gp_utils import hex_to_rgba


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
    chin = bounds["chin"]
    current_body_h = chin
    target_body_h = (target_head_count - 1.0) * bounds["head_height"]
    if current_body_h == 0:
        return points
    scale = target_body_h / current_body_h
    result = []
    for x, y, z in points:
        if z >= chin:
            result.append((x, y, z))
        else:
            result.append((x, y, z * scale))
    return result


def shoulder_x_for_build(build: str, base_x: float) -> float:
    params = get_build_params(build)
    return base_x * params["shoulder_scale"]


def apply_scale_to_gp_object(gp_obj, target_head_count: float) -> None:
    gp_data = gp_obj.data
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                pts = [(p.position[0], p.position[1], p.position[2]) for p in stroke.points]
                scaled = scale_stroke_points_to_head_count(pts, bounds, target_head_count)
                for i, co in enumerate(scaled):
                    stroke.points[i].position = co


def apply_build_variant_to_gp_object(gp_obj, build: str) -> None:
    params = get_build_params(build)
    scale = params["shoulder_scale"]
    gp_data = gp_obj.data
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                for pt in stroke.points:
                    x, y, z = pt.position[0], pt.position[1], pt.position[2]
                    if 1.5 <= z <= 3.3:
                        pt.position = (x * scale, y, z)


def _get_armature(gp_obj):
    p = gp_obj.parent
    return p if (p and p.type == "ARMATURE") else None


def _override_first_material_fill(gp_obj, color_hex: str) -> None:
    rgba = hex_to_rgba(color_hex)
    if gp_obj.data.materials:
        gp_obj.data.materials[0].grease_pencil.fill_color = rgba


def attach_hair(scene, gp_obj, hair_config: dict, hair_library_path: str) -> None:
    """Apply hair from registry gen.hair dict: {style, color}."""
    style = hair_config["style"]
    color = hair_config["color"]

    if style == "none":
        return

    if style == "bob":
        # Bob is drawn by the humanoid template in the fill.hair layer.
        # Just override the GP.Hair material color.
        rgba = hex_to_rgba(color)
        for mat in gp_obj.data.materials:
            if mat and mat.name == "GP.Hair":
                mat.grease_pencil.fill_color = rgba
        return

    # For non-bob styles: clear the template's fill.hair strokes so the bob
    # placeholder does not bleed through, then append the library asset.
    for layer in gp_obj.data.layers:
        if layer.name == "fill.hair":
            for frame in layer.frames:
                frame.drawing.strokes.clear()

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


def attach_accessory(scene, gp_obj, acc_config: dict, props_library_path: str) -> None:
    """Attach and color an accessory from registry accessories list entry: {type, color, attach}."""
    acc_type = acc_config["type"]
    color = acc_config["color"]
    attach = acc_config["attach"]
    bone_name = get_attach_bone(attach)

    bpy.ops.wm.append(
        filepath=props_library_path + "/Collection/" + acc_type,
        directory=props_library_path + "/Collection/",
        filename=acc_type,
    )
    prop_name = f"prop.{acc_type}"
    if prop_name in bpy.data.objects:
        prop_obj = bpy.data.objects[prop_name]
        arm_obj = _get_armature(gp_obj)
        if arm_obj:
            prop_obj.parent = arm_obj
            prop_obj.parent_type = "BONE"
            prop_obj.parent_bone = bone_name
        else:
            prop_obj.parent = gp_obj
        _override_first_material_fill(prop_obj, color)
```

- [ ] **Step 4: Run to verify passing**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v
```
Expected: all tests PASS (old tests still pass, new tests pass).

- [ ] **Step 5: Commit**

```
git add pipeline/stroke_variants.py tests/test_assemble_characters.py
git commit -m "feat: update attach_hair and attach_accessory to accept rich config dicts"
```

---

## Task 6: Update `assemble_characters.py` for new schema

**Files:**
- Modify: `pipeline/assemble_characters.py`
- Modify: `tests/test_assemble_characters.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_assemble_characters.py`:

```python
def test_assemble_reads_hair_as_dict():
    """assemble_character must pass gen.hair dict to attach_hair, not a bare string."""
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"office": {"frame": 1, "pieces": [], "colors": {"blazer": "#2A3447"}}},
    }
    with patch("pipeline.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"), \
         patch("pipeline.assemble_characters.attach_hair") as mock_attach_hair, \
         patch("pipeline.assemble_characters.attach_accessory"), \
         patch("pipeline.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.assemble_characters.write_emotion_frames"), \
         patch("pipeline.assemble_characters.build_costume_variants"):
        mock_bpy.data.objects.get.return_value = MagicMock()
        assemble_character("sasha", cfg, "library", "characters")

    mock_attach_hair.assert_called_once()
    hair_arg = mock_attach_hair.call_args[0][2]
    assert isinstance(hair_arg, dict)
    assert hair_arg["style"] == "bob"
    assert hair_arg["color"] == "#3D2B1A"


def test_assemble_reads_costume_colors_from_costume_block():
    """Colors must be read from costumes.<name>.colors, not top-level colors."""
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"office": {"frame": 1, "pieces": [], "colors": {"blazer": "#2A3447"}}},
    }
    with patch("pipeline.assemble_characters.bpy") as mock_bpy, \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"), \
         patch("pipeline.assemble_characters.attach_hair"), \
         patch("pipeline.assemble_characters.attach_accessory"), \
         patch("pipeline.assemble_characters.apply_scale_to_gp_object"), \
         patch("pipeline.assemble_characters.apply_build_variant_to_gp_object"), \
         patch("pipeline.assemble_characters.write_emotion_frames"), \
         patch("pipeline.assemble_characters.apply_color_overrides") as mock_colors, \
         patch("pipeline.assemble_characters.build_costume_variants"):
        mock_gp_obj = MagicMock()
        mock_bpy.data.objects.get.return_value = mock_gp_obj
        assemble_character("sasha", cfg, "library", "characters")

    # apply_color_overrides must be called with costume colors dict
    calls = mock_colors.call_args_list
    assert any(
        call_args[0][1] == {"blazer": "#2A3447"}
        for call_args in calls
    ), "Expected costume colors to be passed to apply_color_overrides"


def test_assemble_validates_schema_on_entry():
    from pipeline.assemble_characters import assemble_character
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {"head_count": 6.8},  # many missing fields
        "costumes": {},
    }
    with patch("pipeline.assemble_characters.bpy"), \
         patch("pipeline.assemble_characters.shutil"), \
         patch("pipeline.assemble_characters.os.makedirs"):
        with pytest.raises(ValueError, match="missing required gen field"):
            assemble_character("sasha", cfg, "library", "characters")
```

- [ ] **Step 2: Run to verify failure**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v -k "reads_hair or reads_costume or validates_schema"
```
Expected: FAIL — assembler doesn't validate, reads old hair format, reads top-level colors.

- [ ] **Step 3: Update `pipeline/assemble_characters.py`**

Replace entire file:

```python
import os
import shutil
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import hex_to_rgba, new_gp_layer, new_gp_frame
from pipeline.costume_pieces import draw_office_costume, draw_field_costume
from pipeline.stroke_variants import (
    apply_scale_to_gp_object,
    apply_build_variant_to_gp_object,
    attach_hair,
    attach_accessory,
)
from pipeline.emotion_frames import write_emotion_frames
from pipeline.character_library import load_registry
from pipeline.character_schema import validate_character

HUMANOID_SLOT_MAP = {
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
    "sneakers":   "GP.Accent",
    "glow":       "GP.Glow",
    "display":    "GP.Glow",
    "accent":     "GP.Accent",
    "visor":      "GP.Accent",
    "cage":       "GP.Accent",
    "terminal":   "GP.Glow",
    "secondary":  "GP.Accent",
}

TEMPLATE_MAP = {
    "humanoid":          "humanoid_template.blend",
    "humanoid_template": "humanoid_template.blend",
    "bot:companion":     "bot_template.blend",
    "bot:heavy_mech":    "heavy_mech_template.blend",
}

_COSTUME_DRAWERS = {
    "office": draw_office_costume,
    "field":  draw_field_costume,
}

_ANGLE_OFFSETS = (0, 9, 19)


def get_template_path(archetype: str, library_dir: str, body_template: str = None,
                      bot_class: str = None) -> str:
    if archetype == "bot":
        key = f"bot:{bot_class}" if bot_class else "bot:companion"
    else:
        key = body_template if body_template else archetype
    if key not in TEMPLATE_MAP:
        raise ValueError(f"Unknown template key: {key!r}. Valid: {list(TEMPLATE_MAP)}")
    return f"{library_dir}/{TEMPLATE_MAP[key]}"


def get_output_path(name: str, base_dir: str) -> str:
    return f"{base_dir}/{name}/{name}.blend"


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


def apply_skin_tone(gp_data, skin_tone: str) -> None:
    rgba = hex_to_rgba(skin_tone)
    for mat in gp_data.materials:
        if mat and mat.name == "GP.Skin":
            mat.grease_pencil.fill_color = rgba
            break


def apply_face_scale(gp_data, face_scale: float) -> None:
    if face_scale == 1.0:
        return
    for layer in gp_data.layers:
        if layer.name != "face":
            continue
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                for pt in stroke.points:
                    x, y, z = pt.position
                    pt.position = (x * face_scale, y, z)


def apply_signature_fx(gp_data, fx_list: list) -> None:
    if not fx_list:
        return
    fx_layer = new_gp_layer(gp_data, "fx")
    frame = new_gp_frame(fx_layer, 1)
    for fx in fx_list:
        fx_type = fx["type"]
        color_hex = fx["color"]
        rgba = hex_to_rgba(color_hex)
        # Each fx type writes a minimal marker stroke into the fx layer.
        # The render pipeline reads fx layer presence as a signal; full
        # effect geometry is generated by the shot compositor in Phase 3.
        from pipeline.gp_utils import make_gp_material, add_rect_stroke
        mat_name = f"GP.FX.{fx_type}"
        mat = make_gp_material(mat_name, fill_color=rgba, stroke_color=rgba)
        mat.grease_pencil.show_fill = False
        gp_data.materials.append(mat)
        mat_idx = len(gp_data.materials) - 1
        add_rect_stroke(frame, -0.05, -0.05, 0.05, 0.05, mat_idx=mat_idx, line_width=5)


def build_costume_variants(gp_obj, costumes: dict, lm: dict) -> None:
    gp_data = gp_obj.data
    all_frames: set[int] = set()
    for variant_cfg in costumes.values():
        base = variant_cfg["frame"]
        for off in _ANGLE_OFFSETS:
            all_frames.add(base + off)

    for variant_name, variant_cfg in costumes.items():
        drawer = _COSTUME_DRAWERS.get(variant_name)
        if drawer is None:
            continue
        frame_num = variant_cfg["frame"]
        layer = new_gp_layer(gp_data, f"costume.{variant_name}")
        frame = new_gp_frame(layer, frame_num)
        drawer(frame, lm, gp_data)
        for other_frame in sorted(all_frames):
            if other_frame != frame_num:
                new_gp_frame(layer, other_frame)

        # Apply costume-specific colors
        costume_colors = variant_cfg.get("colors", {})
        if costume_colors:
            apply_color_overrides(gp_data, costume_colors, HUMANOID_SLOT_MAP)


def assemble_character(name: str, cfg: dict, library_dir: str, output_dir: str) -> None:
    validate_character(name, cfg)

    archetype = cfg["archetype"]
    gen = cfg.get("gen", {})
    body_template = gen.get("body_template")
    bot_class = gen.get("bot_class")
    template_path = get_template_path(archetype, library_dir, body_template, bot_class)
    output_path = get_output_path(name, output_dir)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy(template_path, output_path)
    bpy.ops.wm.open_mainfile(filepath=output_path)

    collection_name = "HUM_Template" if archetype == "humanoid" else "BOT_Template"
    bpy.ops.wm.append(
        filepath=template_path + f"/Collection/{collection_name}",
        directory=template_path + "/Collection/",
        filename=collection_name,
    )

    gp_name = "HUM.GP" if archetype == "humanoid" else "BOT.GP"
    gp_obj = bpy.data.objects.get(gp_name)
    for suffix in (".001", ".002", ".003"):
        dup = bpy.data.objects.get(f"{gp_name}{suffix}")
        if dup:
            bpy.data.objects.remove(dup, do_unlink=True)

    if gp_obj and archetype == "humanoid":
        head_count = gen["head_count"]
        build = gen["build"]
        hair_config = gen["hair"]
        accessories = gen["accessories"]
        hair_lib = os.path.join(library_dir, "hair_library.blend")
        props_lib = os.path.join(library_dir, "props_library.blend")

        if not body_template:
            apply_scale_to_gp_object(gp_obj, head_count)
            apply_build_variant_to_gp_object(gp_obj, build)

        attach_hair(bpy.context.scene, gp_obj, hair_config, hair_lib)
        for acc_config in accessories:
            attach_accessory(bpy.context.scene, gp_obj, acc_config, props_lib)

        if body_template != "humanoid_template":
            write_emotion_frames(gp_obj)

        apply_skin_tone(gp_obj.data, gen["skin_tone"])
        apply_face_scale(gp_obj.data, gen["face_scale"])
        apply_signature_fx(gp_obj.data, gen.get("signature_fx", []))

        costumes = cfg.get("costumes", {})
        if costumes and body_template == "humanoid_template":
            from pipeline.gen_humanoid_template import compute_landmarks
            lm = compute_landmarks(5.0)
            build_costume_variants(gp_obj, costumes, lm)

    elif gp_obj and archetype == "bot":
        # Bot colors are structural (top-level colors block)
        bot_colors = cfg.get("colors", {})
        apply_color_overrides(gp_obj.data, bot_colors, {
            "head_casing": "GP.Chassis",
            "torso_casing": "GP.Chassis",
            "arm_casing":  "GP.Chassis",
            "chassis":     "GP.Chassis",
            "secondary":   "GP.Accent",
            "display":     "GP.Screen",
        })
        apply_signature_fx(gp_obj.data, gen.get("signature_fx", []))

    scene = bpy.context.scene
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_end = 60
    _add_sprite_cameras(scene, name)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[assemble] {name} → {output_path}")


def _add_sprite_cameras(scene, char_name: str) -> None:
    center_z = 2.5
    positions_rots = {
        "front":   ((0.0,   -6.0, center_z), (1.5708, 0.0, 0.0)),
        "side":    ((6.0,    0.0, center_z), (1.5708, 0.0, 1.5708)),
        "quarter": ((4.243, -4.243, center_z), (1.5708, 0.0, 0.7854)),
    }
    for angle_name, (loc, rot) in positions_rots.items():
        bpy.ops.object.camera_add(rotation=rot, location=loc)
        cam = bpy.context.active_object
        cam.name = f"{char_name}_{angle_name}_cam"
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 7.0


def main(registry_path: str, library_dir: str, output_dir: str) -> None:
    registry = load_registry(registry_path)
    for name, cfg in registry.items():
        assemble_character(name, cfg, library_dir, output_dir)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reg = args[0] if len(args) > 0 else "characters/characters_registry.json"
    lib = args[1] if len(args) > 1 else "library"
    out = args[2] if len(args) > 2 else "characters"
    character_filter = None
    if "--character" in args:
        idx = args.index("--character")
        if idx + 1 < len(args):
            character_filter = args[idx + 1]

    if character_filter:
        registry = load_registry(reg)
        cfg = registry.get(character_filter)
        if cfg is None:
            print(f"[assemble] Character not found: {character_filter}")
            sys.exit(1)
        assemble_character(character_filter, cfg, lib, out)
    else:
        main(reg, lib, out)
```

- [ ] **Step 4: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v
```
Expected: all tests PASS. If `test_get_template_path_bot` fails, update it:

```python
def test_get_template_path_bot():
    path = get_template_path("bot", library_dir="library", bot_class="companion")
    assert path == "library/bot_template.blend"
```

- [ ] **Step 5: Commit**

```
git add pipeline/assemble_characters.py tests/test_assemble_characters.py
git commit -m "feat: update assembler to consume new rich-object schema, validate on entry"
```

---

## Task 7: Add heavy_mech bot template

**Files:**
- Create: `pipeline/gen_heavy_mech_template.py`

- [ ] **Step 1: Write a smoke test**

Create `tests/test_gen_heavy_mech_template.py`:

```python
# tests/test_gen_heavy_mech_template.py
from unittest.mock import patch, MagicMock


def test_build_template_saves_file():
    with patch("pipeline.gen_heavy_mech_template.bpy") as mock_bpy:
        mock_bpy.context.active_object = MagicMock()
        mock_bpy.data.collections.new.return_value = MagicMock()
        from pipeline.gen_heavy_mech_template import build_template
        build_template("library/heavy_mech_template.blend")
        mock_bpy.ops.wm.save_as_mainfile.assert_called_once_with(
            filepath="library/heavy_mech_template.blend"
        )


def test_layer_order_defined():
    from pipeline.gen_heavy_mech_template import LAYER_ORDER
    assert "fill.chassis" in LAYER_ORDER
    assert "outline" in LAYER_ORDER
```

- [ ] **Step 2: Run to verify failure**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_heavy_mech_template.py -v
```
Expected: `ImportError` — file doesn't exist yet.

- [ ] **Step 3: Create `pipeline/gen_heavy_mech_template.py`**

```python
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import math
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_rect_stroke, add_polyline_stroke,
    new_gp_layer, new_gp_frame,
)

# Heavy mech template for Cryptolocker: safe-chassis body, industrial-lock head, tank treads.
# 7'0" height span: Z 0 (floor) to Z 7 (top of lock head).

LAYER_ORDER = ["fill.chassis", "fill.accent", "fill.glow", "detail", "outline"]

MATERIALS = [
    ("GP.Chassis", (0.102, 0.102, 0.102, 1.0), (0.0, 0.0, 0.0, 1.0)),  # #1A1A1A
    ("GP.Accent",  (1.0,   0.0,   1.0,   1.0), (0.0, 0.0, 0.0, 1.0)),  # magenta placeholder
    ("GP.Glow",    (0.0,   1.0,   0.0,   1.0), None),                    # terminal green placeholder
    ("GP.Outline", None,                         (0.0, 0.0, 0.0, 1.0)),
]


def build_template(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "BOT.GP"
    gp_data = gp_obj.data
    gp_data.name = "BOT.GP"

    mat_index = {}
    for i, (name, fill, stroke) in enumerate(MATERIALS):
        mat = make_gp_material(name, fill_color=fill or (0, 0, 0, 1),
                               stroke_color=stroke or (0, 0, 0, 1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = i

    layers = {name: new_gp_layer(gp_data, name) for name in LAYER_ORDER}
    _draw_body(layers, mat_index)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_heavy_mech_template] Saved: {output_path}")


def _draw_body(layers: dict, mat_index: dict) -> None:
    out_frame = new_gp_frame(layers["outline"], 1)
    mi = mat_index

    # Lock-mechanism head: compact box Z 5.5–7.0, wide X -0.8–0.8
    add_rect_stroke(out_frame, -0.8, 5.5, 0.8, 7.0, mat_idx=mi["GP.Outline"], line_width=30)
    # Keyhole slot — centred on face
    add_rect_stroke(out_frame, -0.12, 5.85, 0.12, 6.5, mat_idx=mi["GP.Outline"], line_width=15)
    # Shackle arc above keyhole
    add_polyline_stroke(out_frame,
        [(-0.12, 0, 6.5), (-0.12, 0, 6.8), (0.12, 0, 6.8), (0.12, 0, 6.5)],
        mat_idx=mi["GP.Outline"], line_width=15, cyclic=False)

    # Main body — safe chassis: Z 1.2–5.4, X -1.0–1.0
    add_rect_stroke(out_frame, -1.0, 1.2, 1.0, 5.4, mat_idx=mi["GP.Outline"], line_width=35)
    # Door seam down the centre
    add_polyline_stroke(out_frame,
        [(0, 0, 1.2), (0, 0, 5.4)],
        mat_idx=mi["GP.Outline"], line_width=10, cyclic=False)
    # Locking bars — horizontal lines across door
    for z in (2.2, 3.2, 4.2):
        add_polyline_stroke(out_frame,
            [(-1.0, 0, z), (1.0, 0, z)],
            mat_idx=mi["GP.Outline"], line_width=10, cyclic=False)

    # Hydraulic legs: two thick columns Z 0–1.2
    for sx in (-0.6, 0.6):
        add_rect_stroke(out_frame, sx - 0.22, 0.0, sx + 0.22, 1.2,
                        mat_idx=mi["GP.Outline"], line_width=25)

    # Tank tread base: low flat rectangles under each leg
    for sx in (-0.6, 0.6):
        add_rect_stroke(out_frame, sx - 0.4, -0.25, sx + 0.4, 0.0,
                        mat_idx=mi["GP.Outline"], line_width=20)

    # Chassis fill
    ch_frame = new_gp_frame(layers["fill.chassis"], 1)
    add_rect_stroke(ch_frame, -0.8, 5.5, 0.8, 7.0, mat_idx=mi["GP.Chassis"], line_width=1)
    add_rect_stroke(ch_frame, -1.0, 1.2, 1.0, 5.4, mat_idx=mi["GP.Chassis"], line_width=1)

    # Accent fill — keyhole in accent color (cage/encryption effect zone)
    acc_frame = new_gp_frame(layers["fill.accent"], 1)
    add_rect_stroke(acc_frame, -0.10, 5.87, 0.10, 6.48, mat_idx=mi["GP.Accent"], line_width=1)

    # Glow layer — terminal data readout panel on body
    glow_frame = new_gp_frame(layers["fill.glow"], 1)
    add_rect_stroke(glow_frame, -0.5, 2.8, 0.5, 4.8, mat_idx=mi["GP.Glow"], line_width=1)


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/heavy_mech_template.blend"
    build_template(output)
```

- [ ] **Step 4: Run to verify passing**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_heavy_mech_template.py -v
```
Expected: all tests PASS.

- [ ] **Step 5: Run full test suite to check no regressions**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all tests PASS.

- [ ] **Step 6: Commit**

```
git add pipeline/gen_heavy_mech_template.py tests/test_gen_heavy_mech_template.py
git commit -m "feat: add heavy_mech bot template for Cryptolocker"
```

---

## Task 8: Correct all 9 registry entries + update registry tests

**Files:**
- Modify: `characters/characters_registry.json`
- Modify: `tests/test_character_registry.py`

- [ ] **Step 1: Update the registry tests first (they define the target)**

Replace `tests/test_character_registry.py` entirely:

```python
import json
import os
import pytest

REGISTRY_PATH = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "characters", "characters_registry.json"
))

EXPECTED_CHARACTERS = [
    "sasha", "trevor", "neil", "lynx", "steve",
    "enforcer", "cryptolocker", "syndicate", "auditor",
]

VALID_ARCHETYPES = {"humanoid", "bot"}
VALID_FACTIONS = {"crew", "corp"}
VALID_PALETTES = {"crew_cyan", "corp_grey"}


def _load():
    with open(REGISTRY_PATH, "r") as f:
        return json.load(f)


def test_registry_file_exists():
    assert os.path.isfile(REGISTRY_PATH)


def test_registry_contains_all_nine_characters():
    data = _load()
    for name in EXPECTED_CHARACTERS:
        assert name in data, f"Missing character: {name}"


def test_all_characters_pass_schema_validation():
    from pipeline.character_schema import validate_character
    data = _load()
    for name, cfg in data.items():
        validate_character(name, cfg)  # raises on failure


def test_bot_characters_use_bot_archetype():
    data = _load()
    assert data["steve"]["archetype"] == "bot"
    assert data["cryptolocker"]["archetype"] == "bot"


def test_crew_characters_use_crew_faction():
    data = _load()
    for name in ["sasha", "trevor", "neil", "lynx", "steve"]:
        assert data[name]["faction"] == "crew"


def test_corp_characters_use_corp_faction():
    data = _load()
    for name in ["enforcer", "cryptolocker", "syndicate", "auditor"]:
        assert data[name]["faction"] == "corp"


# ── Humanoid gen field presence ───────────────────────────────────────────────

def test_all_humanoids_have_skin_tone():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        assert "skin_tone" in data[name]["gen"], f"{name} missing skin_tone"


def test_all_humanoids_have_face_scale():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        assert "face_scale" in data[name]["gen"], f"{name} missing face_scale"


def test_all_humanoids_have_hair_dict():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        hair = data[name]["gen"]["hair"]
        assert isinstance(hair, dict), f"{name} hair must be a dict"
        assert "style" in hair and "color" in hair, f"{name} hair missing style or color"


def test_all_humanoids_have_costumes():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        assert "costumes" in data[name], f"{name} missing costumes block"
        assert data[name]["costumes"], f"{name} costumes block is empty"


def test_all_humanoids_accessories_are_dicts():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        for acc in data[name]["gen"]["accessories"]:
            assert isinstance(acc, dict), f"{name} accessory must be dict, got {acc!r}"
            assert "type" in acc and "color" in acc and "attach" in acc


# ── Bot-specific fields ───────────────────────────────────────────────────────

def test_bots_have_bot_class():
    data = _load()
    assert data["steve"]["gen"]["bot_class"] == "companion"
    assert data["cryptolocker"]["gen"]["bot_class"] == "heavy_mech"


def test_bots_use_locomotion_not_wheel_base():
    data = _load()
    for name in ["steve", "cryptolocker"]:
        assert "locomotion" in data[name]["gen"], f"{name} missing locomotion"
        assert "wheel_base" not in data[name]["gen"], f"{name} still has deprecated wheel_base"


def test_steve_has_split_casing_colors():
    data = _load()
    colors = data["steve"]["colors"]
    assert "head_casing" in colors
    assert "torso_casing" in colors
    assert "chassis" not in colors, "Steve must use head_casing/torso_casing, not chassis"


# ── Spec-correct hex spot-checks ──────────────────────────────────────────────

def test_sasha_correct_skin_tone():
    data = _load()
    assert data["sasha"]["gen"]["skin_tone"] == "#B89870"


def test_sasha_correct_hair():
    data = _load()
    assert data["sasha"]["gen"]["hair"] == {"style": "bob", "color": "#3D2B1A"}


def test_trevor_head_count_is_7():
    data = _load()
    assert data["trevor"]["gen"]["head_count"] == pytest.approx(7.0)


def test_neil_build_is_lean():
    data = _load()
    assert data["neil"]["gen"]["build"] == "lean"


def test_enforcer_head_count_is_6_8():
    data = _load()
    assert data["enforcer"]["gen"]["head_count"] == pytest.approx(6.8)


def test_enforcer_visor_color():
    data = _load()
    assert data["enforcer"]["colors"]["visor"] == "#DC143C"


def test_cryptolocker_cage_color():
    data = _load()
    assert data["cryptolocker"]["colors"]["cage"] == "#FF00FF"


def test_auditor_silhouette_is_hunched():
    data = _load()
    assert data["auditor"]["gen"]["silhouette"] == "hunched"


def test_signature_fx_present_for_all():
    data = _load()
    for name, cfg in data.items():
        assert "signature_fx" in cfg["gen"], f"{name} missing signature_fx"
```

- [ ] **Step 2: Run tests to verify they fail against the old registry**

```
.venv\Scripts\python.exe -m pytest tests/test_character_registry.py -v
```
Expected: many failures — the old registry doesn't match.

- [ ] **Step 3: Replace `characters/characters_registry.json` with corrected data**

```json
{
  "sasha": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "gen": {
      "head_count": 6.8,
      "build": "athletic",
      "face_scale": 1.15,
      "body_template": "humanoid_template",
      "skin_tone": "#B89870",
      "hair": {"style": "bob", "color": "#3D2B1A"},
      "silhouette": "clean_severe",
      "accessories": [
        {"type": "lapel_pin", "color": "#00FFFF", "attach": "chest_left"},
        {"type": "tablet",    "color": "#1A1A2E", "attach": "hand_left"}
      ],
      "signature_fx": [
        {"type": "lapel_glow", "color": "#00FFFF"}
      ]
    },
    "costumes": {
      "office": {
        "frame": 1,
        "pieces": ["office_blazer", "office_shirt_detail", "office_trousers",
                   "office_shoes", "office_lapel_pin", "office_tablet"],
        "colors": {
          "blazer":     "#2A3447",
          "undershirt": "#B8D0E4",
          "trousers":   "#2A3447",
          "boots":      "#1E2535"
        }
      },
      "field": {
        "frame": 31,
        "pieces": ["field_shirt", "field_vest", "field_trousers",
                   "field_shoes", "field_belt"],
        "colors": {
          "jacket":   "#2A3447",
          "shirt":    "#B8D0E4",
          "trousers": "#3A4A5A"
        }
      }
    }
  },
  "trevor": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "gen": {
      "head_count": 7.0,
      "build": "broad_athletic",
      "face_scale": 1.0,
      "body_template": "humanoid_template",
      "skin_tone": "#B8926A",
      "hair": {"style": "tousled", "color": "#2A1A0A"},
      "silhouette": "broad",
      "accessories": [
        {"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"}
      ],
      "signature_fx": [
        {"type": "screen_glow", "color": "#00FFFF"}
      ]
    },
    "costumes": {
      "default": {
        "frame": 1,
        "pieces": ["jacket", "shirt", "trousers", "boots"],
        "colors": {
          "jacket":   "#181C14",
          "shirt":    "#747A6A",
          "trousers": "#4A5575",
          "boots":    "#2A2015"
        }
      }
    }
  },
  "neil": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "gen": {
      "head_count": 6.5,
      "build": "lean",
      "face_scale": 1.0,
      "body_template": "humanoid_template",
      "skin_tone": "#C8A882",
      "hair": {"style": "tousled", "color": "#2A1A0A"},
      "silhouette": "lean_hunched",
      "accessories": [
        {"type": "glasses",    "color": "#1A1A1A", "attach": "face"},
        {"type": "lanyard",    "color": "#C8A882", "attach": "neck"},
        {"type": "laptop_bag", "color": "#3A3A3A", "attach": "shoulder_left"}
      ],
      "signature_fx": [
        {"type": "screen_glow", "color": "#00FFFF"}
      ]
    },
    "costumes": {
      "default": {
        "frame": 1,
        "pieces": ["hoodie", "jeans", "sneakers"],
        "colors": {
          "hoodie":   "#454840",
          "jeans":    "#1C2040",
          "sneakers": "#F0EDE8"
        }
      }
    }
  },
  "lynx": {
    "archetype": "humanoid",
    "faction": "crew",
    "palette": "crew_cyan",
    "gen": {
      "head_count": 6.7,
      "build": "lean",
      "face_scale": 1.0,
      "body_template": "humanoid_template",
      "skin_tone": "#C4A882",
      "hair": {"style": "undercut", "color": "#4A4830"},
      "silhouette": "relaxed",
      "accessories": [
        {"type": "wallet_chain", "color": "#9A9A9A", "attach": "belt_right"},
        {"type": "coiled_cable", "color": "#1A1A1A", "attach": "cargo_right"}
      ],
      "signature_fx": [
        {"type": "screen_glow", "color": "#00FFFF"}
      ]
    },
    "costumes": {
      "default": {
        "frame": 1,
        "pieces": ["hoodie", "trousers", "boots"],
        "colors": {
          "hoodie":   "#0D0D0D",
          "trousers": "#3A3E36",
          "boots":    "#151515"
        }
      }
    }
  },
  "steve": {
    "archetype": "bot",
    "faction": "crew",
    "palette": "crew_cyan",
    "colors": {
      "head_casing":  "#C8B89A",
      "torso_casing": "#606060",
      "arm_casing":   "#C8B89A",
      "display":      "#00FFFF",
      "wheel":        "#2A2A2A"
    },
    "gen": {
      "bot_class":      "companion",
      "display_type":   "crt_boxy",
      "locomotion":     "gyro_single",
      "antenna_style":  "dual_bent",
      "detail_stickers": true,
      "signature_fx": [
        {"type": "screen_glow", "color": "#00FFFF"}
      ]
    }
  },
  "enforcer": {
    "archetype": "humanoid",
    "faction": "corp",
    "palette": "corp_grey",
    "colors": {
      "chassis": "#0A0A0A",
      "visor":   "#DC143C"
    },
    "gen": {
      "head_count": 6.8,
      "build": "heavy",
      "face_scale": 1.0,
      "body_template": "humanoid_template",
      "skin_tone": "#0A0A0A",
      "hair": {"style": "visor", "color": "#0A0A0A"},
      "silhouette": "imposing",
      "accessories": [
        {"type": "armor_plating", "color": "#1A1A1A", "attach": "full_body"}
      ],
      "signature_fx": [
        {"type": "scanning_line", "color": "#DC143C"}
      ]
    },
    "costumes": {
      "default": {
        "frame": 1,
        "pieces": ["armor"],
        "colors": {
          "jacket":    "#0A0A0A",
          "secondary": "#1A1A1A"
        }
      }
    }
  },
  "cryptolocker": {
    "archetype": "bot",
    "faction": "corp",
    "palette": "corp_grey",
    "colors": {
      "chassis":   "#1A1A1A",
      "secondary": "#3A3A3A",
      "cage":      "#FF00FF"
    },
    "gen": {
      "bot_class":      "heavy_mech",
      "display_type":   "industrial_lock",
      "locomotion":     "tank_quad",
      "antenna_style":  "none",
      "detail_stickers": false,
      "signature_fx": [
        {"type": "cage",          "color": "#FF00FF"},
        {"type": "terminal_data", "color": "#00FF00"}
      ]
    }
  },
  "syndicate": {
    "archetype": "humanoid",
    "faction": "corp",
    "palette": "corp_grey",
    "gen": {
      "head_count": 6.7,
      "build": "lean",
      "face_scale": 1.0,
      "body_template": "humanoid_template",
      "skin_tone": "#C8956A",
      "hair": {"style": "styled", "color": "#1A1A1A"},
      "silhouette": "clean_severe",
      "accessories": [
        {"type": "pitch_device", "color": "#2A2A2A", "attach": "hand_right"}
      ],
      "signature_fx": [
        {"type": "aura", "color": "#FF00FF"}
      ]
    },
    "costumes": {
      "default": {
        "frame": 1,
        "pieces": ["suit", "shirt", "tie"],
        "colors": {
          "suit":  "#2A2A2A",
          "shirt": "#F0F0F0",
          "tie":   "#DC143C"
        }
      }
    }
  },
  "auditor": {
    "archetype": "humanoid",
    "faction": "corp",
    "palette": "corp_grey",
    "gen": {
      "head_count": 6.6,
      "build": "average",
      "face_scale": 1.0,
      "body_template": "humanoid_template",
      "skin_tone": "#C8956A",
      "hair": {"style": "none", "color": "#1A1A1A"},
      "silhouette": "hunched",
      "accessories": [
        {"type": "glasses",           "color": "#1A1A1A", "attach": "face"},
        {"type": "clipboard",         "color": "#D4D4D4", "attach": "hand_right"},
        {"type": "compliance_shield", "color": "#FF00FF", "attach": "forearm_left"},
        {"type": "id_badge",          "color": "#7A7A7A", "attach": "chest"}
      ],
      "signature_fx": [
        {"type": "shield",       "color": "#FF00FF"},
        {"type": "denied_stamp", "color": "#DC143C"}
      ]
    },
    "costumes": {
      "default": {
        "frame": 1,
        "pieces": ["suit"],
        "colors": {
          "suit":      "#7A7A7A",
          "secondary": "#D4D4D4"
        }
      }
    }
  }
}
```

- [ ] **Step 4: Run registry tests**

```
.venv\Scripts\python.exe -m pytest tests/test_character_registry.py -v
```
Expected: all tests PASS.

- [ ] **Step 5: Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all tests PASS. Fix any regressions before committing.

- [ ] **Step 6: Commit**

```
git add characters/characters_registry.json tests/test_character_registry.py
git commit -m "feat: correct all 9 character registry entries to match character specs"
```

- [ ] **Step 7: Update CHANGELOG**

Add to `CHANGELOG.md`:
```
- [<hash>] 2026-05-11 — Registry & pipeline overhaul: rich-object schema for hair/accessories/fx, all 9 characters corrected to spec
```

```
git add CHANGELOG.md
git commit -m "chore: update CHANGELOG for registry pipeline overhaul"
```

---

## Self-Review

**Spec coverage check:**

| Spec requirement | Covered by task |
|---|---|
| `hair` as `{style, color}` rich object | Task 1 (schema), Task 2 (gen_params), Task 3 (hair lib), Task 5 (stroke_variants), Task 6 (assembler), Task 8 (registry) |
| `accessories` as `[{type, color, attach}]` | Task 1, Task 2, Task 4 (props lib), Task 5, Task 6, Task 8 |
| `signature_fx` as `[{type, color}]` | Task 1, Task 6 (apply_signature_fx), Task 8 |
| New build variants `broad_athletic`, `average` | Task 2 |
| New hair styles: `bob`, `tousled`, `undercut`, `styled`, `visor` | Task 2, Task 3 |
| All new accessory types in props library | Task 4 |
| Costume colors moved into `costumes.<name>.colors` | Task 6 (build_costume_variants), Task 8 |
| Schema validation at load time | Task 1, Task 6 |
| `locomotion` replaces `wheel_base` | Task 2, Task 8 |
| `bot_class` dispatch for `companion` / `heavy_mech` | Task 6 (TEMPLATE_MAP), Task 7 |
| `heavy_mech` template (Cryptolocker) | Task 7 |
| All 9 registry corrections | Task 8 |
| `skin_tone`, `face_scale`, `body_template` for all humanoids | Task 8 |

No gaps found.
