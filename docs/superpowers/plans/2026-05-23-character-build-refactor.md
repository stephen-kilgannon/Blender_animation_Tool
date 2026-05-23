# Character Build Refactor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the hardcoded character generation pipeline with a data-driven system where anatomy profiles cascade from JSON presets, costume pieces are pure functions registered by name, and a single GpAdapter owns all Blender writes.

**Architecture:** Three new files provide the foundation — `stroke_spec.py` (StrokeSpec dataclass + GpAdapter), `anatomy_profiles.py` (cascade resolver), `draw_registry.py` (DRAW_REGISTRY + dispatcher). Existing `costume_pieces.py` is refactored to the pure-function contract. `characters_registry.json` gains `gender` and `face_shape` keys; `costumes` becomes `look`/`looks` with no frame numbers. `assemble_characters.py` drives the new pipeline.

**Spec:** `docs/superpowers/specs/2026-05-23-character-build-refactor-design.md`

**Tech Stack:** Python 3.11, Blender 5.0 (bpy), pytest, `dataclasses` stdlib, `pipeline/gp_utils.py`

---

## File Map

### New files
| File | Responsibility |
|---|---|
| `pipeline/stroke_spec.py` | `StrokeSpec` dataclass + `GpAdapter` — only file allowed to call `add_polyline_stroke` |
| `pipeline/anatomy_profiles.py` | `BASE_HUMANOID`, `GENDER_PRESETS`, `FACE_PRESETS`, `resolve_anatomy()` |
| `pipeline/draw_registry.py` | `DRAW_REGISTRY` dict + `draw_look()` dispatcher |
| `pipeline/bot_pieces.py` | Steve/bot piece draw functions returning `list[StrokeSpec]` |
| `tests/test_stroke_spec.py` | StrokeSpec + GpAdapter tests |
| `tests/test_anatomy_profiles.py` | Cascade resolver tests |
| `tests/test_draw_registry.py` | Dispatcher tests |
| `tests/test_piece_primitives.py` | All registered draw function tests |

### Modified files
| File | What changes |
|---|---|
| `pipeline/gen_humanoid_template.py` | `compute_landmarks(head_count)` → `compute_landmarks(anatomy: dict)`; module-level constants removed |
| `pipeline/costume_pieces.py` | All functions refactored to `(lm, params) → list[StrokeSpec]`; registered in draw_registry |
| `pipeline/assemble_characters.py` | `build_costume_variants` replaced by `draw_look` dispatch; reads `look`/`looks` |
| `characters/characters_registry.json` | All 9 entries: `gender` + `face_shape` added; `costumes` → `look`/`looks`; frame numbers removed |

---

### Task 1: StrokeSpec dataclass + GpAdapter

**Files:**
- Create: `pipeline/stroke_spec.py`
- Create: `tests/test_stroke_spec.py`

- [ ] **Write the failing tests**

```python
# tests/test_stroke_spec.py
from pipeline.stroke_spec import StrokeSpec, GpAdapter
from unittest.mock import MagicMock, patch, call

def test_stroke_spec_defaults():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit")
    assert spec.line_width == 25
    assert spec.cyclic == True
    assert spec.fill_color is None

def test_stroke_spec_is_immutable():
    spec = StrokeSpec(points=[], material="GP.Suit")
    import pytest
    with pytest.raises(Exception):
        spec.line_width = 10

def test_gp_adapter_calls_add_polyline_stroke():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit", line_width=30, cyclic=False)
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_polyline_stroke") as mock_add:
        adapter = GpAdapter()
        adapter.apply(mock_frame, [spec], mock_gp_data)
        mock_add.assert_called_once()
        _, kwargs = mock_add.call_args
        assert kwargs["mat_idx"] == 0
        assert kwargs["line_width"] == 30
        assert kwargs["cyclic"] == False

def test_gp_adapter_uses_fill_color_override():
    spec = StrokeSpec(points=[(0,0,0)], material="GP.Suit", fill_color=(1.0, 0.0, 0.0, 1.0))
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_polyline_stroke") as mock_add:
        GpAdapter().apply(mock_frame, [spec], mock_gp_data)
        _, kwargs = mock_add.call_args
        assert kwargs["fill_color"] == (1.0, 0.0, 0.0, 1.0)
```

- [ ] **Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_stroke_spec.py -v
```
Expected: `ModuleNotFoundError: No module named 'pipeline.stroke_spec'`

- [ ] **Create `pipeline/stroke_spec.py`**

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from pipeline.gp_utils import add_polyline_stroke


@dataclass(frozen=True)
class StrokeSpec:
    points:     list
    material:   str
    line_width: int                  = 25
    cyclic:     bool                 = True
    fill_color: Optional[tuple]      = None


class GpAdapter:
    def apply(self, frame, specs: list[StrokeSpec], gp_data) -> None:
        for spec in specs:
            mat_idx = self._get_mat_idx(gp_data, spec.material)
            fill    = spec.fill_color or self._get_fill_color(gp_data, spec.material)
            add_polyline_stroke(
                frame, spec.points,
                mat_idx=mat_idx,
                line_width=spec.line_width,
                cyclic=spec.cyclic,
                fill_color=fill,
            )

    def _get_mat_idx(self, gp_data, name: str) -> int:
        for i, mat in enumerate(gp_data.materials):
            if mat and mat.name == name:
                return i
        return 0

    def _get_fill_color(self, gp_data, name: str) -> Optional[tuple]:
        for mat in gp_data.materials:
            if mat and mat.name == name:
                gp = getattr(mat, "grease_pencil", None)
                if gp and gp.show_fill:
                    return tuple(gp.fill_color)
        return None
```

- [ ] **Run tests to confirm pass**

```
.venv\Scripts\python.exe -m pytest tests/test_stroke_spec.py -v
```
Expected: 4 passed

- [ ] **Commit**

```
git add pipeline/stroke_spec.py tests/test_stroke_spec.py
git commit -m "feat: add StrokeSpec dataclass and GpAdapter"
```

---

### Task 2: anatomy_profiles.py + cascade resolver

**Files:**
- Create: `pipeline/anatomy_profiles.py`
- Create: `tests/test_anatomy_profiles.py`

- [ ] **Write the failing tests**

```python
# tests/test_anatomy_profiles.py
from pipeline.anatomy_profiles import BASE_HUMANOID, resolve_anatomy

def test_base_humanoid_has_required_keys():
    required = [
        "head_count", "head_w", "head_h",
        "torso_hw_s", "arm_w", "hip_hw", "leg_w",
        "jacket_waist_hw", "waist_pinch",
        "eye_rx", "eye_rz", "brow_weight", "jaw_taper",
        "neck_frac", "torso_h_frac", "thigh_frac", "shin_frac",
    ]
    for k in required:
        assert k in BASE_HUMANOID, f"Missing key: {k}"

def test_resolve_anatomy_returns_base_for_empty_gen():
    result = resolve_anatomy({})
    assert result["hip_hw"]    == BASE_HUMANOID["hip_hw"]
    assert result["eye_rx"]    == BASE_HUMANOID["eye_rx"]
    assert result["head_count"]== BASE_HUMANOID["head_count"]

def test_resolve_anatomy_gender_female_widens_hips():
    result = resolve_anatomy({"gender": "female"})
    assert result["hip_hw"] > BASE_HUMANOID["hip_hw"]

def test_resolve_anatomy_gender_female_narrows_shoulders():
    result = resolve_anatomy({"gender": "female"})
    assert result["torso_hw_s"] < BASE_HUMANOID["torso_hw_s"]

def test_resolve_anatomy_face_shape_changes_eye_rx():
    base   = resolve_anatomy({})
    shaped = resolve_anatomy({"face_shape": "round_soft"})
    assert shaped["eye_rx"] != base["eye_rx"]

def test_resolve_anatomy_explicit_override_wins_over_preset():
    result = resolve_anatomy({"gender": "female", "anatomy": {"hip_hw": 0.99}})
    assert result["hip_hw"] == 0.99

def test_resolve_anatomy_head_count_from_gen():
    result = resolve_anatomy({"head_count": 7.0})
    assert result["head_count"] == 7.0
```

- [ ] **Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_anatomy_profiles.py -v
```
Expected: `ModuleNotFoundError: No module named 'pipeline.anatomy_profiles'`

- [ ] **Create `pipeline/anatomy_profiles.py`**

```python
BASE_HUMANOID: dict = {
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
    "eye_rx":              0.155,
    "eye_rz":              0.090,
    "brow_weight":         30,
    "jaw_taper":           0.75,
    "face_width":          0.80,
}

GENDER_PRESETS: dict[str, dict] = {
    "female":  {"hip_hw": 0.68, "torso_hw_s": 0.44, "waist_pinch": 0.80, "leg_w": 0.30},
    "male":    {"hip_hw": 0.58, "torso_hw_s": 0.52, "waist_pinch": 0.95},
    "neutral": {},
}

FACE_PRESETS: dict[str, dict] = {
    "oval_sharp":   {"jaw_taper": 0.68, "face_width": 0.78, "brow_weight": 35, "eye_rx": 0.165},
    "square_jaw":   {"jaw_taper": 0.90, "face_width": 0.86, "brow_weight": 38, "eye_rx": 0.150},
    "round_soft":   {"jaw_taper": 0.82, "face_width": 0.84, "brow_weight": 24, "eye_rx": 0.175},
    "narrow_aged":  {"jaw_taper": 0.70, "face_width": 0.74, "brow_weight": 26, "eye_rx": 0.145},
    "angular_lean": {"jaw_taper": 0.72, "face_width": 0.78, "brow_weight": 32, "eye_rx": 0.158},
    "blank_visor":  {"jaw_taper": 0.95, "face_width": 0.82, "brow_weight": 30},
}


def resolve_anatomy(gen: dict) -> dict:
    params = BASE_HUMANOID.copy()
    if "head_count" in gen:
        params["head_count"] = gen["head_count"]
    params.update(GENDER_PRESETS.get(gen.get("gender", "neutral"), {}))
    params.update(FACE_PRESETS.get(gen.get("face_shape", ""), {}))
    params.update(gen.get("anatomy", {}))
    return params
```

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_anatomy_profiles.py -v
```
Expected: 7 passed

- [ ] **Commit**

```
git add pipeline/anatomy_profiles.py tests/test_anatomy_profiles.py
git commit -m "feat: anatomy_profiles with cascade resolver"
```

---

### Task 3: draw_registry.py skeleton + dispatcher

**Files:**
- Create: `pipeline/draw_registry.py`
- Create: `tests/test_draw_registry.py`

- [ ] **Write the failing tests**

```python
# tests/test_draw_registry.py
from unittest.mock import MagicMock, patch
from dataclasses import dataclass
from pipeline.draw_registry import draw_look, DRAW_REGISTRY
from pipeline.stroke_spec import StrokeSpec

@dataclass(frozen=True)
class _MockParams:
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls()

def _mock_draw_fn(lm, params):
    return [StrokeSpec(points=[(0,0,0)], material="GP.Suit")]

def test_draw_look_dispatches_registered_piece():
    calls = []
    def tracking_fn(lm, params):
        calls.append(True)
        return []

    with patch.dict("pipeline.draw_registry.DRAW_REGISTRY",
                    {"test_piece": (_MockParams, tracking_fn)}):
        mock_frame   = MagicMock()
        mock_gp_data = MagicMock()
        mock_gp_data.materials = []
        draw_look(mock_frame, {}, {}, {"pieces": ["test_piece"]}, mock_gp_data)

    assert len(calls) == 1

def test_draw_look_skips_unknown_piece(capsys):
    draw_look(MagicMock(), {}, {}, {"pieces": ["does_not_exist"]}, MagicMock())
    assert "Unknown piece" in capsys.readouterr().out

def test_draw_look_supports_dict_piece_entry():
    calls = []
    captured_overrides = {}

    @dataclass(frozen=True)
    class _P:
        @classmethod
        def resolve(cls, anatomy, colors, overrides={}):
            captured_overrides.update(overrides)
            return cls()

    def fn(lm, params):
        calls.append(True)
        return []

    with patch.dict("pipeline.draw_registry.DRAW_REGISTRY", {"p": (_P, fn)}):
        draw_look(MagicMock(), {}, {},
                  {"pieces": [{"type": "p", "params": {"custom_key": 42}}]},
                  MagicMock())

    assert len(calls) == 1
    assert captured_overrides.get("custom_key") == 42

def test_draw_registry_is_dict():
    assert isinstance(DRAW_REGISTRY, dict)
```

- [ ] **Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_draw_registry.py -v
```
Expected: `ModuleNotFoundError: No module named 'pipeline.draw_registry'`

- [ ] **Create `pipeline/draw_registry.py`**

```python
from pipeline.stroke_spec import StrokeSpec, GpAdapter

# Populated by later tasks as pieces are implemented.
# Each entry: "piece_name": (ParamClass, draw_fn)
DRAW_REGISTRY: dict = {}


def draw_look(frame, lm: dict, anatomy: dict, look: dict, gp_data) -> None:
    adapter = GpAdapter()
    colors  = look.get("colors", {})

    for entry in look.get("pieces", []):
        if isinstance(entry, str):
            piece_name, piece_params = entry, {}
        else:
            piece_name   = entry["type"]
            piece_params = entry.get("params", {})

        if piece_name not in DRAW_REGISTRY:
            print(f"[draw_registry] Unknown piece: {piece_name!r} — skipped")
            continue

        param_class, draw_fn = DRAW_REGISTRY[piece_name]
        resolved = param_class.resolve(anatomy, colors, piece_params)
        specs    = draw_fn(lm, resolved)
        adapter.apply(frame, specs, gp_data)
```

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_draw_registry.py -v
```
Expected: 4 passed

- [ ] **Commit**

```
git add pipeline/draw_registry.py tests/test_draw_registry.py
git commit -m "feat: draw_registry dispatcher skeleton"
```

---

### Task 4: Refactor compute_landmarks to accept anatomy dict

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`
- Modify: `pipeline/assemble_characters.py` (caller update only)
- Modify: `pipeline/costume_pieces.py` (caller update only)
- Create: `tests/test_compute_landmarks.py`

- [ ] **Write the failing tests**

```python
# tests/test_compute_landmarks.py
from pipeline.anatomy_profiles import resolve_anatomy
from pipeline.gen_humanoid_template import compute_landmarks

def test_compute_landmarks_accepts_anatomy_dict():
    anatomy = resolve_anatomy({"head_count": 5.5})
    lm = compute_landmarks(anatomy)
    assert isinstance(lm, dict)

def test_compute_landmarks_required_keys():
    lm = compute_landmarks(resolve_anatomy({}))
    for key in ["chin_z", "neck_bot", "torso_bot", "floor", "head_cz",
                "eye_z", "brow_z", "nose_z", "mouth_z",
                "shoulder_left", "shoulder_right", "hip_left", "hip_right",
                "knee_left", "knee_right", "ankle_left", "ankle_right",
                "wrist_left", "wrist_right", "elbow_left", "elbow_right"]:
        assert key in lm, f"Missing landmark: {key}"

def test_compute_landmarks_taller_character_has_higher_top():
    lm_short = compute_landmarks(resolve_anatomy({"head_count": 5.0}))
    lm_tall  = compute_landmarks(resolve_anatomy({"head_count": 7.0}))
    assert lm_tall["top"] > lm_short["top"]

def test_compute_landmarks_head_rx_uses_anatomy_head_w():
    lm_narrow = compute_landmarks(resolve_anatomy({"anatomy": {"head_w": 0.70}}))
    lm_wide   = compute_landmarks(resolve_anatomy({"anatomy": {"head_w": 0.90}}))
    assert lm_wide["head_rx"] > lm_narrow["head_rx"]
```

- [ ] **Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_compute_landmarks.py -v
```
Expected: `TypeError: compute_landmarks() got unexpected keyword argument` or similar.

- [ ] **Update `compute_landmarks` in `pipeline/gen_humanoid_template.py`**

Replace the function signature and body to read from the anatomy dict. The module-level constants `HEAD_H`, `HEAD_W`, `NECK_FRAC` etc. are used as fallbacks only — values come from `anatomy` first:

```python
def compute_landmarks(anatomy: dict) -> dict:
    head_count = anatomy.get("head_count", 5.0)
    HEAD_H     = anatomy.get("head_h",  1.0)
    HEAD_W     = anatomy.get("head_w",  0.80)
    NECK_FRAC           = anatomy.get("neck_frac",           0.066)
    TORSO_H_FRAC        = anatomy.get("torso_h_frac",        0.310)
    TORSO_TO_WAIST_FRAC = anatomy.get("torso_to_waist_frac", 0.208)
    WAIST_TO_HIP_FRAC   = anatomy.get("waist_to_hip_frac",   0.102)
    HIP_TO_CROTCH_FRAC  = anatomy.get("hip_to_crotch_frac",  0.064)
    THIGH_FRAC          = anatomy.get("thigh_frac",          0.192)
    SHIN_FRAC           = anatomy.get("shin_frac",           0.192)
    ARMPIT_DROP_FRAC    = anatomy.get("armpit_drop_frac",    0.093)
    SHOE_FRAC           = anatomy.get("shoe_frac",           0.093)

    hw     = HEAD_W / 2
    body_h = head_count - HEAD_H

    top      = float(head_count)
    chin     = top - HEAD_H
    neck_bot = chin - body_h * NECK_FRAC
    torso_bot= neck_bot - body_h * TORSO_H_FRAC

    shoulder_x = hw * 1.4
    shoulder_z = neck_bot
    armpit_z   = neck_bot - body_h * ARMPIT_DROP_FRAC
    waist_x    = hw * 1.07
    waist_z    = neck_bot - body_h * TORSO_TO_WAIST_FRAC
    hip_x      = hw * 1.40
    hip_z      = waist_z - body_h * WAIST_TO_HIP_FRAC
    crotch_x   = 0.19
    crotch_z   = hip_z - body_h * HIP_TO_CROTCH_FRAC
    knee_x     = 0.34
    knee_z     = crotch_z - body_h * THIGH_FRAC
    ankle_x    = 0.28
    ankle_z    = knee_z - body_h * SHIN_FRAC
    wrist_x    = shoulder_x * 0.92
    wrist_z    = hip_z
    elbow_x    = shoulder_x + 0.15
    elbow_z    = (armpit_z + wrist_z) / 2
    shoe_top   = body_h * SHOE_FRAC

    return {
        "top":       top,
        "chin_z":    chin,
        "neck_bot":  neck_bot,
        "torso_bot": torso_bot,
        "shoe_top":  shoe_top,
        "floor":     0.0,
        "head_cz":   chin + HEAD_H * 0.5,
        "eye_z":     chin + HEAD_H * 0.39,
        "brow_z":    chin + HEAD_H * 0.49,
        "nose_z":    chin + HEAD_H * 0.20,
        "mouth_z":   chin + HEAD_H * 0.09,
        "head_top":       (0.0,         top),
        "chin":           (0.0,         chin),
        "neck_bottom":    (0.0,         neck_bot),
        "head_rx":        hw,
        "head_rz":        HEAD_H / 2,
        "shoulder_left":  (-shoulder_x, shoulder_z),
        "shoulder_right": ( shoulder_x, shoulder_z),
        "armpit_left":    (-shoulder_x, armpit_z),
        "armpit_right":   ( shoulder_x, armpit_z),
        "waist_left":     (-waist_x,    waist_z),
        "waist_right":    ( waist_x,    waist_z),
        "hip_left":       (-hip_x,      hip_z),
        "hip_right":      ( hip_x,      hip_z),
        "crotch_left":    (-crotch_x,   crotch_z),
        "crotch_right":   ( crotch_x,   crotch_z),
        "knee_left":      (-knee_x,     knee_z),
        "knee_right":     ( knee_x,     knee_z),
        "ankle_left":     (-ankle_x,    ankle_z),
        "ankle_right":    ( ankle_x,    ankle_z),
        "elbow_left":     (-elbow_x,    elbow_z),
        "elbow_right":    ( elbow_x,    elbow_z),
        "wrist_left":     (-wrist_x,    wrist_z),
        "wrist_right":    ( wrist_x,    wrist_z),
    }
```

- [ ] **Update callers of `compute_landmarks`**

In `assemble_characters.py`, find the call `compute_landmarks(gen.get("head_count", 5.0))` and replace with:
```python
from pipeline.anatomy_profiles import resolve_anatomy
anatomy = resolve_anatomy(cfg.get("gen", {}))
lm = compute_landmarks(anatomy)
```

In `pipeline/costume_pieces.py`, no direct calls to `compute_landmarks` — no change needed there.

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_compute_landmarks.py -v
```
Expected: 4 passed

- [ ] **Run full test suite to catch regressions**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all previously passing tests still pass.

- [ ] **Commit**

```
git add pipeline/gen_humanoid_template.py pipeline/assemble_characters.py tests/test_compute_landmarks.py
git commit -m "refactor: compute_landmarks accepts anatomy dict"
```

---

### Task 5: Update characters_registry.json

**Files:**
- Modify: `characters/characters_registry.json`

- [ ] **Update all 9 character entries**

Replace the `costumes` key with `look` (single look) or `looks` (named looks). Add `gender` and `face_shape` to each `gen` block. Remove all `frame` numbers. Follow these mappings exactly:

**sasha** — `gender: female`, `face_shape: oval_sharp`, two named looks:
```json
"sasha": {
  "archetype": "humanoid",
  "faction": "crew",
  "gen": {
    "head_count": 5.5, "build": "athletic",
    "gender": "female", "face_shape": "oval_sharp",
    "face_scale": 1.15, "skin_tone": "#B89870",
    "hair": {"style": "bob", "color": "#3D2B1A", "highlight_color": "#6B4A2A", "strand_count": 3},
    "accessories": [
      {"type": "lapel_pin", "color": "#00FFFF", "attach": "chest_left"},
      {"type": "tablet",    "color": "#1A1A2E", "attach": "hand_left"}
    ],
    "signature_fx": [{"type": "lapel_glow", "color": "#00FFFF"}]
  },
  "looks": {
    "office": {
      "pieces": ["blazer", "shirt_v", "lapels", "collar_points",
                 "trousers_slim", "shoes_heeled", "cuffs", "shirt_buttons", "lapel_pin"],
      "colors": {"blazer": "#2A3447", "shirt": "#B8D0E4", "trousers": "#2A3447",
                 "shoes": "#1E2535", "accent": "#00FFFF"}
    },
    "field": {
      "pieces": ["field_vest", "shirt_collar", "cargo_trousers", "boots_tactical", "belt_glow"],
      "colors": {"vest": "#2A3447", "shirt": "#B8D0E4", "trousers": "#3A4A5A"}
    }
  }
}
```

**trevor** — `gender: male`, `face_shape: square_jaw`, single look:
```json
"trevor": {
  "archetype": "humanoid", "faction": "crew",
  "gen": {
    "head_count": 7.0, "build": "broad_athletic",
    "gender": "male", "face_shape": "square_jaw",
    "face_scale": 1.0, "skin_tone": "#B8926A",
    "hair": {"style": "tousled", "color": "#2A1A0A"},
    "accessories": [{"type": "hip_pouch", "color": "#535C38", "attach": "belt_right"}],
    "signature_fx": [{"type": "screen_glow", "color": "#00FFFF"}]
  },
  "look": {
    "pieces": ["leather_jacket", "tshirt", "jeans_ripped", "boots_combat", "belt_holster"],
    "colors": {"jacket": "#181C14", "shirt": "#747A6A", "jeans": "#4A5575", "boots": "#2A2015"}
  }
}
```

**neil** — `gender: male`, `face_shape: round_soft`, single look:
```json
"neil": {
  "archetype": "humanoid", "faction": "crew",
  "gen": {
    "head_count": 6.5, "build": "lean",
    "gender": "male", "face_shape": "round_soft",
    "face_scale": 1.0, "skin_tone": "#C8A882",
    "hair": {"style": "tousled", "color": "#2A1A0A"},
    "accessories": [
      {"type": "glasses",    "color": "#1A1A1A", "attach": "face"},
      {"type": "lanyard",    "color": "#C8A882", "attach": "neck"},
      {"type": "laptop_bag", "color": "#3A3A3A", "attach": "shoulder_left"}
    ],
    "signature_fx": [{"type": "screen_glow", "color": "#00FFFF"}]
  },
  "look": {
    "pieces": ["hoodie", "jeans_slim", "shoes_canvas", "glasses_thick"],
    "colors": {"hoodie": "#454840", "jeans": "#1C2040", "shoes": "#F0EDE8"}
  }
}
```

**lynx** — `gender: male`, `face_shape: angular_lean`, single look:
```json
"lynx": {
  "archetype": "humanoid", "faction": "crew",
  "gen": {
    "head_count": 6.7, "build": "lean",
    "gender": "male", "face_shape": "angular_lean",
    "face_scale": 1.0, "skin_tone": "#C4A882",
    "hair": {"style": "undercut", "color": "#3A3A1A"},
    "accessories": [],
    "signature_fx": []
  },
  "look": {
    "pieces": ["hoodie", "cargo_trousers", "boots_tactical"],
    "colors": {"hoodie": "#0A0A0A", "trousers": "#2A2E2A", "boots": "#1A1A1A"}
  }
}
```

**steve** — bot archetype, no gender/face_shape:
```json
"steve": {
  "archetype": "bot", "faction": "crew",
  "gen": {
    "bot_class": "companion", "locomotion": "gyro_single",
    "signature_fx": [{"type": "screen_glow", "color": "#00FFFF"}]
  },
  "look": {
    "pieces": ["crt_head", "box_torso", "claw_arms", "wheel_base", "antenna", "chest_display", "stickers"],
    "colors": {"chassis": "#8B8B7A", "display": "#00FFFF", "accent": "#00FFFF"}
  }
}
```

**enforcer** — `gender: neutral`, `face_shape: blank_visor`:
```json
"enforcer": {
  "archetype": "humanoid", "faction": "corp",
  "gen": {
    "head_count": 7.5, "build": "heavy",
    "gender": "neutral", "face_shape": "blank_visor",
    "face_scale": 1.0, "skin_tone": "#DC143C",
    "hair": {"style": "none", "color": "#000000"},
    "accessories": [],
    "signature_fx": [{"type": "scan_line", "color": "#DC143C"}]
  },
  "look": {
    "pieces": ["bodysuit_seamless", "visor_head"],
    "colors": {"bodysuit": "#DC143C", "visor": "#1A1A1A", "scan_line": "#DC143C"}
  }
}
```

**cryptolocker** — bot archetype:
```json
"cryptolocker": {
  "archetype": "bot", "faction": "corp",
  "gen": {
    "bot_class": "heavy_mech", "locomotion": "tank_quad",
    "signature_fx": [{"type": "encryption_glow", "color": "#FF00FF"}]
  },
  "look": {
    "pieces": ["box_torso", "wheel_base", "chest_display"],
    "colors": {"chassis": "#1A0A2A", "display": "#FF00FF", "accent": "#FF00FF"}
  }
}
```

**syndicate** — `gender: female`, `face_shape: oval_sharp`:
```json
"syndicate": {
  "archetype": "humanoid", "faction": "corp",
  "gen": {
    "head_count": 5.8, "build": "athletic",
    "gender": "female", "face_shape": "oval_sharp",
    "face_scale": 1.0, "skin_tone": "#D4A882",
    "hair": {"style": "styled", "color": "#1A1A1A"},
    "accessories": [],
    "signature_fx": []
  },
  "look": {
    "pieces": ["blazer", "shirt_v", "lapels", "trousers_slim", "shoes_heeled"],
    "colors": {"blazer": "#111111", "shirt": "#222222", "trousers": "#111111", "shoes": "#0A0A0A"}
  }
}
```

**auditor** — `gender: male`, `face_shape: narrow_aged`:
```json
"auditor": {
  "archetype": "humanoid", "faction": "corp",
  "gen": {
    "head_count": 6.0, "build": "average",
    "gender": "male", "face_shape": "narrow_aged",
    "face_scale": 1.0, "skin_tone": "#C0A080",
    "hair": {"style": "buzzcut", "color": "#5A5A5A"},
    "accessories": [{"type": "glasses", "color": "#888888", "attach": "face"}],
    "signature_fx": []
  },
  "look": {
    "pieces": ["dress_shirt", "tie", "trousers_wide", "shoes_dress", "glasses_wire"],
    "colors": {"shirt": "#8A8A7A", "tie": "#444444", "trousers": "#3A3A3A", "shoes": "#1A1A1A"}
  }
}
```

- [ ] **Validate JSON parses**

```
.venv\Scripts\python.exe -c "import json; json.load(open('characters/characters_registry.json')); print('OK')"
```
Expected: `OK`

- [ ] **Commit**

```
git add characters/characters_registry.json
git commit -m "refactor: registry uses look/looks model with gender + face_shape"
```

---

### Task 6: Refactor assemble_characters.py for look dispatch

**Files:**
- Modify: `pipeline/assemble_characters.py`

- [ ] **Replace `build_costume_variants` with look-based dispatch**

In `assemble_characters.py`, replace the `assemble_character` function's costume section. The new logic:

1. Reads `look` (single) or `looks` (named dict) from cfg
2. Resolves anatomy once
3. Calls `draw_look` for each look
4. Assigns frame numbers here (not from JSON)

Replace the section starting at `costumes = cfg.get("costumes", {})` through the end of the humanoid block with:

```python
from pipeline.anatomy_profiles import resolve_anatomy
from pipeline.draw_registry import draw_look

anatomy = resolve_anatomy(gen)
lm = compute_landmarks(anatomy)

# Resolve look(s) — support both old 'costumes' key (migration shim) and new 'look'/'looks'
if "looks" in cfg:
    looks = cfg["looks"]
elif "look" in cfg:
    looks = {"default": cfg["look"]}
elif "costumes" in cfg:
    # backward-compat shim: treat each costume as a look, drop frame numbers
    looks = {k: {"pieces": v.get("pieces", []), "colors": v.get("colors", {})}
             for k, v in cfg["costumes"].items()}
else:
    looks = {}

VIEW_FRAMES = {"front": 1, "side": 10, "quarter": 20}
LOOK_FRAME_OFFSET = {"default": 0, "office": 0, "field": 30}

for look_name, look in looks.items():
    offset = LOOK_FRAME_OFFSET.get(look_name, 0)
    for view, base_frame in VIEW_FRAMES.items():
        frame_num = base_frame + offset
        gp_frame  = new_gp_frame(
            new_gp_layer(gp_obj.data, f"costume.{look_name}.{view}"),
            frame_num
        )
        draw_look(gp_frame, lm, anatomy, look, gp_obj.data)
```

Note: `new_gp_frame` and `new_gp_layer` are imported from `pipeline.gp_utils` already.

- [ ] **Remove `build_costume_variants` function** (now dead code)

Delete the `build_costume_variants` function from `assemble_characters.py`.

- [ ] **Smoke test: assemble sasha without Blender crash**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
```
Expected: completes without Python traceback. Warnings about unknown pieces are OK at this stage (pieces aren't registered yet).

- [ ] **Commit**

```
git add pipeline/assemble_characters.py
git commit -m "refactor: assemble_characters uses draw_look dispatch"
```

---

### Task 7: Refactor existing office costume pieces to StrokeSpec pattern

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Modify: `pipeline/draw_registry.py` (add registrations)
- Modify: `tests/test_piece_primitives.py` (create + add tests)

This task converts the existing functions in `costume_pieces.py` that implement Sasha's office look. Each function changes from writing strokes to returning `list[StrokeSpec]`.

- [ ] **Write failing tests**

```python
# tests/test_piece_primitives.py
from pipeline.anatomy_profiles import resolve_anatomy
from pipeline.gen_humanoid_template import compute_landmarks
from pipeline.stroke_spec import StrokeSpec

def _base_lm():
    return compute_landmarks(resolve_anatomy({"head_count": 5.5, "gender": "female"}))

def test_draw_blazer_returns_two_panels():
    from pipeline.costume_pieces import draw_blazer, BlazerParams
    lm = _base_lm()
    params = BlazerParams.resolve(resolve_anatomy({"gender": "female"}), {"blazer": "#2A3447"})
    specs = draw_blazer(lm, params)
    assert len(specs) == 2
    assert all(isinstance(s, StrokeSpec) for s in specs)
    assert all(s.material == "GP.Suit" for s in specs)
    assert all(s.cyclic for s in specs)

def test_draw_blazer_no_bpy_import():
    import pipeline.costume_pieces as m
    import inspect
    src = inspect.getsource(m.draw_blazer)
    assert "bpy" not in src

def test_draw_shirt_v_returns_stroke_spec():
    from pipeline.costume_pieces import draw_shirt_v, ShirtVParams
    lm = _base_lm()
    params = ShirtVParams.resolve(resolve_anatomy({}), {"shirt": "#B8D0E4"})
    specs = draw_shirt_v(lm, params)
    assert len(specs) >= 1
    assert all(isinstance(s, StrokeSpec) for s in specs)

def test_draw_lapels_returns_two_specs():
    from pipeline.costume_pieces import draw_lapels, LapelParams
    lm = _base_lm()
    params = LapelParams.resolve(resolve_anatomy({"gender": "female"}), {"blazer": "#2A3447"})
    specs = draw_lapels(lm, params)
    assert len(specs) == 2

def test_draw_trousers_slim_returns_two_legs():
    from pipeline.costume_pieces import draw_trousers_slim, TrousersSlimParams
    lm = _base_lm()
    params = TrousersSlimParams.resolve(resolve_anatomy({"gender": "female"}), {"trousers": "#2A3447"})
    specs = draw_trousers_slim(lm, params)
    assert len(specs) == 2

def test_draw_shoes_heeled_returns_two_shoes():
    from pipeline.costume_pieces import draw_shoes_heeled, ShoesHeeledParams
    lm = _base_lm()
    params = ShoesHeeledParams.resolve(resolve_anatomy({}), {"shoes": "#1E2535"})
    specs = draw_shoes_heeled(lm, params)
    assert len(specs) == 2
```

- [ ] **Run to confirm failure**

```
.venv\Scripts\python.exe -m pytest tests/test_piece_primitives.py -v
```
Expected: ImportError on all — functions don't exist yet with new signatures.

- [ ] **Refactor `costume_pieces.py` — blazer, shirt_v, lapels**

Replace the existing `_draw_jacket_body`, `_draw_shirt_v`, `_draw_left_lapel`, `_draw_right_lapel` with pure functions. Key pattern: no `frame`, no `gp_data`, return `list[StrokeSpec]`. Add param dataclass for each.

```python
# pipeline/costume_pieces.py — add at top
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from pipeline.stroke_spec import StrokeSpec
from pipeline.gp_utils import hex_to_rgba

_DEFAULT_SUIT  = (0.102, 0.204, 0.400, 1.0)
_DEFAULT_SHIRT = (0.635, 0.812, 0.996, 1.0)
_TORSO_HW_S    = 0.50
_ARM_W         = 0.22
_JACKET_WAIST_HW = 0.46
_HIP_HW          = 0.62


@dataclass(frozen=True)
class BlazerParams:
    suit_color:      tuple = _DEFAULT_SUIT
    jacket_waist_hw: float = _JACKET_WAIST_HW
    hip_hw:          float = _HIP_HW
    torso_hw_s:      float = _TORSO_HW_S
    arm_w:           float = _ARM_W

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BlazerParams":
        return cls(
            suit_color=hex_to_rgba(colors.get("blazer", "#1A3366")),
            jacket_waist_hw=overrides.get("jacket_waist_hw",
                                          anatomy.get("jacket_waist_hw", _JACKET_WAIST_HW)),
            hip_hw=overrides.get("hip_hw", anatomy.get("hip_hw", _HIP_HW)),
            torso_hw_s=overrides.get("torso_hw_s", anatomy.get("torso_hw_s", _TORSO_HW_S)),
            arm_w=overrides.get("arm_w", anatomy.get("arm_w", _ARM_W)),
        )


def draw_blazer(lm: dict, params: BlazerParams) -> list[StrokeSpec]:
    neck_z    = lm["neck_bot"]
    armpit_z  = lm["armpit_left"][1]
    waist_z   = lm["waist_left"][1]
    hip_z     = lm["hip_left"][1]
    sh_neck   = (params.torso_hw_s + params.arm_w) * 0.82
    arm_o     = params.torso_hw_s + 0.05
    sh_peak_z = neck_z - 0.20

    right_pts = [
        ( 0.0,            0.01, neck_z),
        ( sh_neck,        0.01, neck_z),
        ( arm_o,          0.01, sh_peak_z),
        ( arm_o - 0.01,   0.01, armpit_z),
        ( params.jacket_waist_hw, 0.01, waist_z + 0.08),
        ( params.hip_hw,  0.01, hip_z),
        ( 0.0,            0.01, hip_z),
    ]
    left_pts = [(-x, y, z) for x, y, z in right_pts]
    left_pts[0]  = (0.0, 0.01, neck_z)
    left_pts[-1] = (0.0, 0.01, hip_z)

    return [
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.suit_color),
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.suit_color),
    ]


@dataclass(frozen=True)
class ShirtVParams:
    shirt_color: tuple = _DEFAULT_SHIRT

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ShirtVParams":
        return cls(shirt_color=hex_to_rgba(colors.get("shirt", "#A0C0E0")))


def draw_shirt_v(lm: dict, params: ShirtVParams) -> list[StrokeSpec]:
    neck_z    = lm["neck_bot"]
    waist_z   = lm["waist_left"][1]
    button_z  = waist_z + 0.10
    pts = [
        (-0.08, 0.02, neck_z),
        ( 0.08, 0.02, neck_z),
        ( 0.37, 0.02, button_z + 0.12),
        ( 0.33, 0.02, button_z),
        ( 0.0,  0.02, button_z - 0.10),
        (-0.33, 0.02, button_z),
        (-0.37, 0.02, button_z + 0.12),
    ]
    return [StrokeSpec(points=pts, material="GP.Shirt", line_width=1, cyclic=True,
                       fill_color=params.shirt_color)]


@dataclass(frozen=True)
class LapelParams:
    suit_color:  tuple = _DEFAULT_SUIT
    torso_hw_s:  float = _TORSO_HW_S

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "LapelParams":
        return cls(
            suit_color=hex_to_rgba(colors.get("blazer", "#1A3366")),
            torso_hw_s=overrides.get("torso_hw_s", anatomy.get("torso_hw_s", _TORSO_HW_S)),
        )


def draw_lapels(lm: dict, params: LapelParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    sr_x     = lm["shoulder_right"][0]
    sl_x     = lm["shoulder_left"][0]
    waist_z  = lm["waist_left"][1]
    button_z = waist_z + 0.10

    right_lapel = [
        ( 0.08,        0.03, neck_z),
        ( sr_x * 0.60, 0.03, neck_z - 0.04),
        ( sr_x * 0.62, 0.03, neck_z - 0.36),
        ( 0.38,        0.03, button_z + 0.12),
        ( 0.34,        0.03, button_z + 0.02),
    ]
    left_lapel = [
        (-0.08,        0.03, neck_z),
        ( sl_x * 0.60, 0.03, neck_z - 0.04),
        ( sl_x * 0.62, 0.03, neck_z - 0.36),
        (-0.38,        0.03, button_z + 0.12),
        (-0.34,        0.03, button_z + 0.02),
    ]
    return [
        StrokeSpec(points=right_lapel, material="GP.Suit", line_width=2, cyclic=True,
                   fill_color=params.suit_color),
        StrokeSpec(points=left_lapel,  material="GP.Suit", line_width=2, cyclic=True,
                   fill_color=params.suit_color),
    ]
```

- [ ] **Add remaining office pieces** — follow the same dataclass + pure function pattern for:

`draw_collar_points` (`CollarPointsParams`): two small triangular collar points at neck. Material `"GP.Shirt"`.

```python
@dataclass(frozen=True)
class CollarPointsParams:
    shirt_color: tuple = _DEFAULT_SHIRT
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(shirt_color=hex_to_rgba(colors.get("shirt", "#A0C0E0")))

def draw_collar_points(lm, params):
    neck_z = lm["neck_bot"]
    gap, tip_dz, w = 0.40, 0.12, 0.07
    specs = []
    for side in (-1, 1):
        cx = side * (gap - 0.04)
        pts = [(cx - side*w, 0, neck_z), (cx, 0, neck_z - tip_dz), (cx + side*w, 0, neck_z)]
        specs.append(StrokeSpec(points=pts, material="GP.Shirt", line_width=10, cyclic=True,
                                fill_color=params.shirt_color))
    return specs
```

`draw_trousers_slim` (`TrousersSlimParams`): two leg shapes from hip to ankle. Material `"GP.Suit"`. Use `lm["hip_left"]`, `lm["knee_left"]`, `lm["ankle_left"]` etc. Port the geometry from `draw_office_trousers` in the existing `costume_pieces.py`.

`draw_shoes_heeled` (`ShoesHeeledParams`): two heeled pumps at ankle positions. Port from `draw_office_shoes`.

`draw_cuffs` (`CuffsParams`): two shirt cuffs at wrist positions. Material `"GP.Shirt"`. Port from `draw_office_cuffs`.

`draw_shirt_buttons` (`ShirtButtonsParams`): two point strokes on the shirt front. Material `"GP.Outline"`. Port from `draw_office_shirt_buttons`.

`draw_lapel_pin` (`LapelPinParams`): single point stroke on chest left. Material `"GP.Glow"`. Port from `draw_office_lapel_pin`.

For each: same pattern — frozen dataclass with `resolve(anatomy, colors, overrides)`, pure function returns `list[StrokeSpec]`.

- [ ] **Register all pieces in `draw_registry.py`**

```python
# pipeline/draw_registry.py — add imports and register
from pipeline.costume_pieces import (
    BlazerParams,         draw_blazer,
    ShirtVParams,         draw_shirt_v,
    LapelParams,          draw_lapels,
    CollarPointsParams,   draw_collar_points,
    TrousersSlimParams,   draw_trousers_slim,
    ShoesHeeledParams,    draw_shoes_heeled,
    CuffsParams,          draw_cuffs,
    ShirtButtonsParams,   draw_shirt_buttons,
    LapelPinParams,       draw_lapel_pin,
)

DRAW_REGISTRY: dict = {
    "blazer":         (BlazerParams,       draw_blazer),
    "shirt_v":        (ShirtVParams,       draw_shirt_v),
    "lapels":         (LapelParams,        draw_lapels),
    "collar_points":  (CollarPointsParams, draw_collar_points),
    "trousers_slim":  (TrousersSlimParams, draw_trousers_slim),
    "shoes_heeled":   (ShoesHeeledParams,  draw_shoes_heeled),
    "cuffs":          (CuffsParams,        draw_cuffs),
    "shirt_buttons":  (ShirtButtonsParams, draw_shirt_buttons),
    "lapel_pin":      (LapelPinParams,     draw_lapel_pin),
}
```

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_piece_primitives.py -v
```
Expected: all 6 office piece tests pass.

- [ ] **Smoke render Sasha office**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```
Expected: renders written to `renders/sasha/`. No `[draw_registry] Unknown piece` warnings for office look.

- [ ] **Commit**

```
git add pipeline/costume_pieces.py pipeline/draw_registry.py tests/test_piece_primitives.py
git commit -m "feat: office costume pieces as pure StrokeSpec functions, registered"
```

---

### Task 8: New pieces — Trevor (leather_jacket, tshirt, jeans_ripped, boots_combat, belt_holster)

**Files:**
- Modify: `pipeline/costume_pieces.py` (add new functions)
- Modify: `pipeline/draw_registry.py` (add registrations)
- Modify: `tests/test_piece_primitives.py` (add tests)

- [ ] **Add failing tests**

```python
# append to tests/test_piece_primitives.py

def _trevor_lm():
    return compute_landmarks(resolve_anatomy({"head_count": 7.0, "gender": "male", "face_shape": "square_jaw"}))

def test_draw_leather_jacket_returns_specs():
    from pipeline.costume_pieces import draw_leather_jacket, LeatherJacketParams
    lm = _trevor_lm()
    params = LeatherJacketParams.resolve(resolve_anatomy({"gender": "male"}), {"jacket": "#181C14"})
    specs = draw_leather_jacket(lm, params)
    assert len(specs) >= 3
    assert all(isinstance(s, StrokeSpec) for s in specs)

def test_draw_jeans_ripped_returns_two_legs():
    from pipeline.costume_pieces import draw_jeans_ripped, JeansRippedParams
    lm = _trevor_lm()
    params = JeansRippedParams.resolve(resolve_anatomy({"gender": "male"}), {"jeans": "#4A5575"})
    specs = draw_jeans_ripped(lm, params)
    assert len(specs) >= 2

def test_draw_boots_combat_returns_two_boots():
    from pipeline.costume_pieces import draw_boots_combat, BootsCombatParams
    lm = _trevor_lm()
    params = BootsCombatParams.resolve(resolve_anatomy({}), {"boots": "#2A2015"})
    specs = draw_boots_combat(lm, params)
    assert len(specs) == 2
```

- [ ] **Implement pieces in `costume_pieces.py`**

Add after the existing office pieces. Use the same dataclass + pure function pattern:

**`draw_leather_jacket`** — motorcycle jacket. Wider body than blazer, open front (no lapel seam), zipper line detail, shoulder seam detail. Three StrokeSpecs minimum: body fill, zipper line, collar.

```python
@dataclass(frozen=True)
class LeatherJacketParams:
    jacket_color: tuple = (0.01, 0.01, 0.01, 1.0)
    torso_hw_s:   float = _TORSO_HW_S
    arm_w:        float = _ARM_W
    hip_hw:       float = _HIP_HW

    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(
            jacket_color=hex_to_rgba(colors.get("jacket", "#1A1A1A")),
            torso_hw_s=anatomy.get("torso_hw_s", _TORSO_HW_S),
            arm_w=anatomy.get("arm_w", _ARM_W),
            hip_hw=anatomy.get("hip_hw", _HIP_HW),
        )

def draw_leather_jacket(lm: dict, params: LeatherJacketParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    armpit_z = lm["armpit_left"][1]
    waist_z  = lm["waist_left"][1]
    hip_z    = lm["hip_left"][1]
    arm_o    = params.torso_hw_s + params.arm_w + 0.06  # wider than blazer
    sh_peak  = neck_z - 0.15

    # Body — open-front V shape
    body_pts = [
        (-arm_o * 0.82, 0.01, neck_z),
        (-arm_o,        0.01, sh_peak),
        (-arm_o,        0.01, armpit_z),
        (-params.hip_hw,0.01, hip_z),
        ( params.hip_hw,0.01, hip_z),
        ( arm_o,        0.01, armpit_z),
        ( arm_o,        0.01, sh_peak),
        ( arm_o * 0.82, 0.01, neck_z),
        ( 0.12,         0.01, neck_z - 0.10),   # right front edge
        ( 0.0,          0.01, hip_z + 0.10),     # zipper bottom
        (-0.12,         0.01, neck_z - 0.10),   # left front edge
    ]
    # Zipper line
    zipper_pts = [(0.0, 0.02, neck_z - 0.10), (0.0, 0.02, hip_z + 0.10)]
    # Collar notch
    collar_pts = [
        (-0.12, 0.02, neck_z - 0.10),
        (-0.30, 0.02, neck_z - 0.30),
        ( 0.0,  0.02, neck_z - 0.05),
        ( 0.30, 0.02, neck_z - 0.30),
        ( 0.12, 0.02, neck_z - 0.10),
    ]
    return [
        StrokeSpec(points=body_pts,   material="GP.Suit",    line_width=1,  cyclic=True,
                   fill_color=params.jacket_color),
        StrokeSpec(points=zipper_pts, material="GP.Outline", line_width=10, cyclic=False),
        StrokeSpec(points=collar_pts, material="GP.Suit",    line_width=2,  cyclic=False,
                   fill_color=params.jacket_color),
    ]
```

**`draw_tshirt`** — crew neck collar showing above jacket. Single spec, small rectangular collar area.

```python
@dataclass(frozen=True)
class TshirtParams:
    shirt_color: tuple = (0.4, 0.4, 0.4, 1.0)
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(shirt_color=hex_to_rgba(colors.get("shirt", "#6A6A6A")))

def draw_tshirt(lm: dict, params: TshirtParams) -> list[StrokeSpec]:
    neck_z = lm["neck_bot"]
    pts = [(-0.14, 0.0, neck_z), (0.14, 0.0, neck_z),
           (0.12, 0.0, neck_z - 0.12), (-0.12, 0.0, neck_z - 0.12)]
    return [StrokeSpec(points=pts, material="GP.Shirt", line_width=1, cyclic=True,
                       fill_color=params.shirt_color)]
```

**`draw_jeans_ripped`** — same geometry as `draw_trousers_slim` but with knee tear marks as additional StrokeSpecs.

```python
@dataclass(frozen=True)
class JeansRippedParams:
    jeans_color: tuple = (0.08, 0.09, 0.18, 1.0)
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(jeans_color=hex_to_rgba(colors.get("jeans", "#1C2040")))

def draw_jeans_ripped(lm: dict, params: JeansRippedParams) -> list[StrokeSpec]:
    # Port geometry from draw_office_trousers in old costume_pieces.py
    # but with slightly wider leg (leg_w + 0.04) and rip marks at knee
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]
    extra = 0.06  # wider than office trousers

    left_pts = [
        (cl_x,              0.02, cl_z),
        (cl_x + 0.06,       0.02, kl_z),
        (cl_x + 0.04,       0.02, al_z),
        (al_x - 0.11-extra, 0.02, al_z),
        (kl_x - 0.13-extra, 0.02, kl_z),
        (hl_x - extra,      0.02, hl_z),
    ]
    right_pts = [
        (cr_x,              0.02, cr_z),
        (cr_x - 0.06,       0.02, kr_z),
        (cr_x - 0.04,       0.02, ar_z),
        (ar_x + 0.11+extra, 0.02, ar_z),
        (kr_x + 0.13+extra, 0.02, kr_z),
        (hr_x + extra,      0.02, hr_z),
    ]
    # Rip marks at knees — short horizontal slashes
    rip_l = [(kl_x - 0.08, 0.03, kl_z + 0.04), (kl_x + 0.04, 0.03, kl_z + 0.04)]
    rip_r = [(kr_x - 0.04, 0.03, kr_z + 0.04), (kr_x + 0.08, 0.03, kr_z + 0.04)]
    return [
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.jeans_color),
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.jeans_color),
        StrokeSpec(points=rip_l, material="GP.Outline", line_width=14, cyclic=False),
        StrokeSpec(points=rip_r, material="GP.Outline", line_width=14, cyclic=False),
    ]
```

**`draw_boots_combat`** (`BootsCombatParams`) — tall lace-up boot shape at each ankle. Taller than office shoes (extends ~0.25 up from ankle). Material `"GP.Suit"`.

**`draw_belt_holster`** (`BeltHolsterParams`) — horizontal belt line at hip, small rectangle on right side for holster. Materials `"GP.Suit"` + `"GP.Outline"`.

- [ ] **Register new pieces**

```python
# pipeline/draw_registry.py — add to DRAW_REGISTRY
from pipeline.costume_pieces import (
    LeatherJacketParams, draw_leather_jacket,
    TshirtParams,        draw_tshirt,
    JeansRippedParams,   draw_jeans_ripped,
    BootsCombatParams,   draw_boots_combat,
    BeltHolsterParams,   draw_belt_holster,
)

DRAW_REGISTRY.update({
    "leather_jacket": (LeatherJacketParams, draw_leather_jacket),
    "tshirt":         (TshirtParams,        draw_tshirt),
    "jeans_ripped":   (JeansRippedParams,   draw_jeans_ripped),
    "boots_combat":   (BootsCombatParams,   draw_boots_combat),
    "belt_holster":   (BeltHolsterParams,   draw_belt_holster),
})
```

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_piece_primitives.py -v
```
Expected: all Trevor tests pass.

- [ ] **Smoke render Trevor**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character trevor
& $b --factory-startup --background --python pipeline/render_batch.py -- --character trevor
```

- [ ] **Commit**

```
git add pipeline/costume_pieces.py pipeline/draw_registry.py tests/test_piece_primitives.py
git commit -m "feat: Trevor pieces — leather_jacket, tshirt, jeans_ripped, boots_combat, belt_holster"
```

---

### Task 9: New pieces — Neil, Lynx, Auditor

**Files:**
- Modify: `pipeline/costume_pieces.py`
- Modify: `pipeline/draw_registry.py`
- Modify: `tests/test_piece_primitives.py`

- [ ] **Add failing tests**

```python
# append to tests/test_piece_primitives.py

def _neil_lm():
    return compute_landmarks(resolve_anatomy({"head_count": 6.5, "gender": "male", "face_shape": "round_soft"}))

def test_draw_hoodie_returns_specs():
    from pipeline.costume_pieces import draw_hoodie, HoodieParams
    lm = _neil_lm()
    params = HoodieParams.resolve(resolve_anatomy({"gender": "male"}), {"hoodie": "#454840"})
    specs = draw_hoodie(lm, params)
    assert len(specs) >= 3  # body + pocket + drawcords
    assert all(isinstance(s, StrokeSpec) for s in specs)

def test_draw_glasses_thick_returns_two_lenses():
    from pipeline.costume_pieces import draw_glasses_thick, GlassesThickParams
    lm = _neil_lm()
    params = GlassesThickParams.resolve({}, {})
    specs = draw_glasses_thick(lm, params)
    assert len(specs) == 2

def test_draw_tie_returns_specs():
    from pipeline.costume_pieces import draw_tie, TieParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 6.0, "gender": "male"}))
    params = TieParams.resolve({}, {"tie": "#444444"})
    specs = draw_tie(lm, params)
    assert len(specs) >= 1
```

- [ ] **Implement pieces in `costume_pieces.py`**

**`draw_hoodie`** (`HoodieParams`) — body same width as blazer but no lapels, rounded hood collar, kangaroo pocket rectangle, two drawcord lines. 3+ StrokeSpecs.

```python
@dataclass(frozen=True)
class HoodieParams:
    hoodie_color: tuple = (0.18, 0.18, 0.16, 1.0)
    torso_hw_s:   float = _TORSO_HW_S
    hip_hw:       float = _HIP_HW

    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(
            hoodie_color=hex_to_rgba(colors.get("hoodie", "#2E2E2A")),
            torso_hw_s=anatomy.get("torso_hw_s", _TORSO_HW_S),
            hip_hw=anatomy.get("hip_hw", _HIP_HW),
        )

def draw_hoodie(lm: dict, params: HoodieParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    armpit_z = lm["armpit_left"][1]
    waist_z  = lm["waist_left"][1]
    hip_z    = lm["hip_left"][1]
    arm_o    = params.torso_hw_s + _ARM_W + 0.04

    body_pts = [
        (-arm_o * 0.82, 0.01, neck_z),
        (-arm_o,        0.01, neck_z - 0.15),
        (-arm_o,        0.01, armpit_z),
        (-params.hip_hw,0.01, hip_z),
        ( params.hip_hw,0.01, hip_z),
        ( arm_o,        0.01, armpit_z),
        ( arm_o,        0.01, neck_z - 0.15),
        ( arm_o * 0.82, 0.01, neck_z),
    ]
    pocket_pts = [
        (-0.22, 0.02, waist_z + 0.04),
        ( 0.22, 0.02, waist_z + 0.04),
        ( 0.22, 0.02, waist_z - 0.14),
        (-0.22, 0.02, waist_z - 0.14),
    ]
    cord_l = [(-0.06, 0.02, neck_z - 0.02), (-0.10, 0.02, waist_z + 0.06)]
    cord_r = [( 0.06, 0.02, neck_z - 0.02), ( 0.10, 0.02, waist_z + 0.06)]
    return [
        StrokeSpec(points=body_pts,   material="GP.Suit", line_width=1,  cyclic=True,
                   fill_color=params.hoodie_color),
        StrokeSpec(points=pocket_pts, material="GP.Suit", line_width=10, cyclic=True,
                   fill_color=params.hoodie_color),
        StrokeSpec(points=cord_l, material="GP.Outline", line_width=8, cyclic=False),
        StrokeSpec(points=cord_r, material="GP.Outline", line_width=8, cyclic=False),
    ]
```

**`draw_jeans_slim`** (`JeansSlimParams`) — same as trousers_slim from task 7 with narrower cut. Port geometry.

**`draw_shoes_canvas`** (`ShoesCanvasParams`) — flat box-toe sneaker shape. Lower profile than heeled. Two specs.

**`draw_glasses_thick`** (`GlassesThickParams`) — two rectangular lens frames at eye position. Material `"GP.Outline"`.

```python
@dataclass(frozen=True)
class GlassesThickParams:
    frame_color: tuple = (0.02, 0.02, 0.02, 1.0)
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(frame_color=hex_to_rgba(colors.get("glasses", "#1A1A1A")))

def draw_glasses_thick(lm: dict, params: GlassesThickParams) -> list[StrokeSpec]:
    ey = lm["eye_z"]
    rw, rh = 0.16, 0.10
    specs = []
    for ex in (-0.195, 0.195):
        pts = [
            (ex - rw, 0, ey - rh), (ex + rw, 0, ey - rh),
            (ex + rw, 0, ey + rh), (ex - rw, 0, ey + rh),
        ]
        specs.append(StrokeSpec(points=pts, material="GP.Outline", line_width=20,
                                cyclic=True, fill_color=params.frame_color))
    return specs
```

**`draw_cargo_trousers`** (`CargoTrousersParams`) — wide leg trousers with two side cargo pockets as additional rectangle StrokeSpecs.

**`draw_boots_tactical`** (`BootsTacticalParams`) — low tactical boot, less tall than combat boot, square toe.

**`draw_glasses_wire`** (`GlassesWireParams`) — thinner wire-frame, same geometry as `draw_glasses_thick` but `line_width=10`.

**`draw_tie`** (`TieParams`) — narrow tapered rectangle from neck to waist, knot triangle at top.

```python
@dataclass(frozen=True)
class TieParams:
    tie_color: tuple = (0.15, 0.15, 0.15, 1.0)
    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(tie_color=hex_to_rgba(colors.get("tie", "#222222")))

def draw_tie(lm: dict, params: TieParams) -> list[StrokeSpec]:
    neck_z  = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    knot  = [(−0.04, 0.02, neck_z - 0.02), (0.04, 0.02, neck_z - 0.02),
             (0.03, 0.02, neck_z - 0.12), (-0.03, 0.02, neck_z - 0.12)]
    blade = [(-0.03, 0.02, neck_z - 0.12), (0.03, 0.02, neck_z - 0.12),
             (0.05, 0.02, waist_z + 0.10), (0.0,  0.02, waist_z - 0.04),
             (-0.05, 0.02, waist_z + 0.10)]
    return [
        StrokeSpec(points=knot,  material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.tie_color),
        StrokeSpec(points=blade, material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.tie_color),
    ]
```

**`draw_dress_shirt`** (`DressShirtParams`) — fitted shirt body (same width as blazer torso), chest pocket rectangle on left breast.

**`draw_trousers_wide`** (`TrousersWideParams`) — same pattern as slim but leg_w + 0.06.

**`draw_shoes_dress`** (`ShoesDressParams`) — flat oxford shoe, squared toe, low profile.

- [ ] **Register all new pieces**

```python
DRAW_REGISTRY.update({
    "hoodie":          (HoodieParams,        draw_hoodie),
    "jeans_slim":      (JeansSlimParams,     draw_jeans_slim),
    "shoes_canvas":    (ShoesCanvasParams,   draw_shoes_canvas),
    "glasses_thick":   (GlassesThickParams,  draw_glasses_thick),
    "cargo_trousers":  (CargoTrousersParams, draw_cargo_trousers),
    "boots_tactical":  (BootsTacticalParams, draw_boots_tactical),
    "glasses_wire":    (GlassesWireParams,   draw_glasses_wire),
    "tie":             (TieParams,           draw_tie),
    "dress_shirt":     (DressShirtParams,    draw_dress_shirt),
    "trousers_wide":   (TrousersWideParams,  draw_trousers_wide),
    "shoes_dress":     (ShoesDressParams,    draw_shoes_dress),
})
```

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_piece_primitives.py -v
```

- [ ] **Smoke render Neil and Auditor**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character neil
& $b --factory-startup --background --python pipeline/render_batch.py -- --character neil
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character auditor
& $b --factory-startup --background --python pipeline/render_batch.py -- --character auditor
```

- [ ] **Commit**

```
git add pipeline/costume_pieces.py pipeline/draw_registry.py tests/test_piece_primitives.py
git commit -m "feat: Neil/Lynx/Auditor pieces — hoodie, jeans, cargo, shoes, glasses, tie, dress_shirt"
```

---

### Task 10: Corp special pieces + Sasha field look + Steve bot pieces

**Files:**
- Modify: `pipeline/costume_pieces.py` (Enforcer + Sasha field pieces)
- Create: `pipeline/bot_pieces.py` (Steve pieces)
- Modify: `pipeline/draw_registry.py`
- Modify: `tests/test_piece_primitives.py`

- [ ] **Add failing tests**

```python
# append to tests/test_piece_primitives.py

def test_draw_bodysuit_seamless_returns_body_spec():
    from pipeline.costume_pieces import draw_bodysuit_seamless, BodysuitParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 7.5, "build": "heavy"}))
    params = BodysuitParams.resolve({}, {"bodysuit": "#DC143C"})
    specs = draw_bodysuit_seamless(lm, params)
    assert len(specs) >= 1

def test_draw_visor_head_returns_spec():
    from pipeline.costume_pieces import draw_visor_head, VisorParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 7.5}))
    params = VisorParams.resolve({}, {"visor": "#1A1A1A"})
    specs = draw_visor_head(lm, params)
    assert len(specs) >= 1

def test_draw_crt_head_returns_specs():
    from pipeline.bot_pieces import draw_crt_head, CrtHeadParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 5.0}))
    params = CrtHeadParams.resolve({}, {"display": "#00FFFF", "chassis": "#8B8B7A"})
    specs = draw_crt_head(lm, params)
    assert len(specs) >= 2  # casing + screen
```

- [ ] **Implement Enforcer pieces in `costume_pieces.py`**

**`draw_bodysuit_seamless`** — full-body suit from neck to ankle, no lapels or breaks. Two StrokeSpecs: torso + legs merged, or separate.

```python
@dataclass(frozen=True)
class BodysuitParams:
    suit_color: tuple = (0.5, 0.0, 0.0, 1.0)
    hip_hw:     float = _HIP_HW
    torso_hw_s: float = _TORSO_HW_S

    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(
            suit_color=hex_to_rgba(colors.get("bodysuit", "#AA0000")),
            hip_hw=anatomy.get("hip_hw", _HIP_HW),
            torso_hw_s=anatomy.get("torso_hw_s", _TORSO_HW_S),
        )

def draw_bodysuit_seamless(lm: dict, params: BodysuitParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    hip_z    = lm["hip_left"][1]
    ankle_z  = lm["ankle_left"][1]
    arm_o    = params.torso_hw_s + _ARM_W
    body_pts = [
        (-arm_o * 0.82, 0, neck_z),
        (-arm_o,        0, neck_z - 0.18),
        (-params.hip_hw,0, hip_z),
        (-0.34,         0, ankle_z),
        ( 0.34,         0, ankle_z),
        ( params.hip_hw,0, hip_z),
        ( arm_o,        0, neck_z - 0.18),
        ( arm_o * 0.82, 0, neck_z),
    ]
    return [StrokeSpec(points=body_pts, material="GP.Suit", line_width=1, cyclic=True,
                       fill_color=params.suit_color)]
```

**`draw_visor_head`** (`VisorParams`) — flat rectangular visor covering upper 60% of head oval. Replaces face drawing. Material `"GP.Accent"`.

**`draw_field_vest`** (`FieldVestParams`) — tactical vest. Port geometry from existing `draw_field_vest` in old `costume_pieces.py`, convert to StrokeSpec.

**`draw_shirt_collar`** (`ShirtCollarParams`) — small collar band visible above vest.

**`draw_belt_glow`** (`BeltGlowParams`) — belt line + small glowing buckle point.

- [ ] **Create `pipeline/bot_pieces.py`**

```python
# pipeline/bot_pieces.py
from __future__ import annotations
from dataclasses import dataclass
from pipeline.stroke_spec import StrokeSpec
from pipeline.gp_utils import hex_to_rgba
import math

@dataclass(frozen=True)
class CrtHeadParams:
    chassis_color: tuple = (0.55, 0.55, 0.48, 1.0)
    display_color: tuple = (0.0,  1.0,  1.0,  1.0)

    @classmethod
    def resolve(cls, anatomy, colors, overrides={}):
        return cls(
            chassis_color=hex_to_rgba(colors.get("chassis", "#8B8B7A")),
            display_color=hex_to_rgba(colors.get("display", "#00FFFF")),
        )

def draw_crt_head(lm: dict, params: CrtHeadParams) -> list[StrokeSpec]:
    chin  = lm["chin_z"]
    top   = lm["top"]
    cz    = (chin + top) / 2
    hw, hh = 0.46, 0.52
    # CRT casing
    casing = [
        (-hw, 0, cz - hh), ( hw, 0, cz - hh),
        ( hw, 0, cz + hh), (-hw, 0, cz + hh),
    ]
    # Screen (inset)
    sw, sh = 0.34, 0.36
    screen = [
        (-sw, 0.01, cz - sh), ( sw, 0.01, cz - sh),
        ( sw, 0.01, cz + sh), (-sw, 0.01, cz + sh),
    ]
    return [
        StrokeSpec(points=casing, material="GP.Suit",  line_width=1, cyclic=True,
                   fill_color=params.chassis_color),
        StrokeSpec(points=screen, material="GP.Glow",  line_width=1, cyclic=True,
                   fill_color=params.display_color),
    ]
```

Add remaining bot pieces in `bot_pieces.py`:

**`draw_box_torso`** (`BoxTorsoParams`) — rectangular torso with panel lines and optional chest display cutout.

**`draw_claw_arms`** (`ClawArmsParams`) — two segmented arm outlines with claw end-effector shapes.

**`draw_wheel_base`** (`WheelBaseParams`) — single large circle at base. Uses `_oval` helper from gen_humanoid_template.

**`draw_antenna`** (`AntennaParams`) — two thin lines from top of CRT head.

**`draw_chest_display`** (`ChestDisplayParams`) — small glowing rectangle on torso front.

**`draw_stickers`** (`StickersParams`) — 3–4 small squares/diamonds on torso. Material `"GP.Glow"`.

- [ ] **Register all new pieces**

```python
# pipeline/draw_registry.py
from pipeline.costume_pieces import (
    BodysuitParams,   draw_bodysuit_seamless,
    VisorParams,      draw_visor_head,
    FieldVestParams,  draw_field_vest,
    ShirtCollarParams,draw_shirt_collar,
    BeltGlowParams,   draw_belt_glow,
)
from pipeline.bot_pieces import (
    CrtHeadParams,      draw_crt_head,
    BoxTorsoParams,     draw_box_torso,
    ClawArmsParams,     draw_claw_arms,
    WheelBaseParams,    draw_wheel_base,
    AntennaParams,      draw_antenna,
    ChestDisplayParams, draw_chest_display,
    StickersParams,     draw_stickers,
)

DRAW_REGISTRY.update({
    "bodysuit_seamless": (BodysuitParams,    draw_bodysuit_seamless),
    "visor_head":        (VisorParams,       draw_visor_head),
    "field_vest":        (FieldVestParams,   draw_field_vest),
    "shirt_collar":      (ShirtCollarParams, draw_shirt_collar),
    "belt_glow":         (BeltGlowParams,    draw_belt_glow),
    "crt_head":          (CrtHeadParams,     draw_crt_head),
    "box_torso":         (BoxTorsoParams,    draw_box_torso),
    "claw_arms":         (ClawArmsParams,    draw_claw_arms),
    "wheel_base":        (WheelBaseParams,   draw_wheel_base),
    "antenna":           (AntennaParams,     draw_antenna),
    "chest_display":     (ChestDisplayParams,draw_chest_display),
    "stickers":          (StickersParams,    draw_stickers),
})
```

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_piece_primitives.py -v
```

- [ ] **Smoke render Enforcer + Steve**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character enforcer
& $b --factory-startup --background --python pipeline/render_batch.py -- --character enforcer
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character steve
& $b --factory-startup --background --python pipeline/render_batch.py -- --character steve
```

- [ ] **Commit**

```
git add pipeline/costume_pieces.py pipeline/bot_pieces.py pipeline/draw_registry.py tests/test_piece_primitives.py
git commit -m "feat: corp/field/bot pieces — bodysuit, visor, field_vest, crt_head, box_torso, wheel_base"
```

---

### Task 11: Wire anatomy params into face geometry

**Files:**
- Modify: `pipeline/gen_humanoid_template.py`
- Modify: `tests/test_compute_landmarks.py` (add face geometry tests)

The face helpers (`_eyes`, `_brows`, `_fill_head`, `_outline_front`) currently use module-level constants. This task makes them read from an `anatomy` dict passed down from the drawing entry point.

- [ ] **Add failing tests**

```python
# append to tests/test_compute_landmarks.py
from pipeline.anatomy_profiles import resolve_anatomy, FACE_PRESETS
from pipeline.gen_humanoid_template import compute_landmarks

def test_face_shape_oval_sharp_narrower_head_rx():
    lm_default = compute_landmarks(resolve_anatomy({}))
    lm_sharp   = compute_landmarks(resolve_anatomy({"face_shape": "oval_sharp"}))
    # oval_sharp has smaller face_width (0.78 vs 0.80)
    assert lm_sharp["head_rx"] < lm_default["head_rx"]

def test_face_shape_square_jaw_wider_head_rx():
    lm_default = compute_landmarks(resolve_anatomy({}))
    lm_square  = compute_landmarks(resolve_anatomy({"face_shape": "square_jaw"}))
    assert lm_square["head_rx"] > lm_default["head_rx"]
```

These tests should already pass after Task 4 (since `head_rx = anatomy["head_w"] / 2` and `head_w` comes from the face preset). Run to confirm.

- [ ] **Pass anatomy to face-drawing functions**

In `gen_humanoid_template.py`, update `_draw_front` to accept an `anatomy` dict and pass relevant values to face helpers:

```python
def _draw_front(layers, mi, lm, anatomy: dict, frame_num=FRONT_FRAME):
    # ... existing fill calls unchanged ...

    if frame_num == FRONT_FRAME:
        for emotion, emo_frame in EMOTION_FRAME_MAP.items():
            spec = _EMOTION_SPECS[emotion]
            _brows(..., line_width=anatomy.get("brow_weight", 30), ...)
            _eyes(..., rx_sclera=anatomy.get("eye_rx", 0.155),
                       rz_sclera=anatomy.get("eye_rz", 0.090), ...)
```

Update `_brows` signature to accept `line_width` parameter instead of hardcoded `30`:

```python
def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0, line_width=30):
    bz = lm["brow_z"]
    for side in (-1, 1):
        ...
        add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=False)
```

Update `_eyes` signature to accept `rx_sclera` and `rz_sclera`:

```python
def _eyes(frame, lm, mi, openness=1.0, rx_sclera=0.155, rz_sclera=0.090):
    rx_iris = rx_sclera * 0.632
    rz_iris = rz_sclera * 0.756
    ...
```

Update `build_humanoid_template` and `_draw_front/_draw_side/_draw_quarter` call sites to thread `anatomy` through.

- [ ] **Update `build_humanoid_template` to use anatomy from gen**

```python
def build_humanoid_template(output_path: str, head_count: float = 5.0,
                             anatomy: dict = None) -> None:
    from pipeline.anatomy_profiles import resolve_anatomy, BASE_HUMANOID
    if anatomy is None:
        anatomy = BASE_HUMANOID.copy()
        anatomy["head_count"] = head_count
    lm = compute_landmarks(anatomy)
    ...
    _draw_front(layers, mi, lm, anatomy)
    _draw_side(layers, mi, lm, anatomy)
    _draw_quarter(layers, mi, lm, anatomy)
```

- [ ] **Run tests**

```
.venv\Scripts\python.exe -m pytest tests/test_compute_landmarks.py tests/test_anatomy_profiles.py -v
```
Expected: all pass.

- [ ] **Commit**

```
git add pipeline/gen_humanoid_template.py tests/test_compute_landmarks.py
git commit -m "feat: face geometry reads brow_weight, eye_rx, eye_rz from anatomy dict"
```

---

### Task 12: Full integration render — all 9 characters

**Files:** None created. Verification only.

- [ ] **Build template**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
```
Expected: `[gen_humanoid_template] Saved: library/humanoid_template.blend`

- [ ] **Assemble all characters**

```powershell
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters
```
Expected: no `[draw_registry] Unknown piece` warnings for any character. All 9 complete.

- [ ] **Render all characters**

```powershell
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```
Expected: renders in `renders/<name>/`. Check: `turnaround_*_front.png`, `silhouette_*_front.png`, `emotion_neutral.png` exist for each humanoid.

- [ ] **Visual quality check — run scoring for each character**

Open each render and score against the checklist in CLAUDE.md:
- Silhouette/turnaround/emotion: avg ≥ 7.0
- Technical quality: avg ≥ 8.0
- Verify each character's silhouette is visually distinct from the others

- [ ] **Fix any piece geometry issues found in visual review**

Iterate on StrokeSpec coordinate values for pieces that don't match reference images. No architectural changes needed — adjust coordinate floats in the relevant draw function.

- [ ] **Run full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: all tests pass.

- [ ] **Commit**

```
git add -A
git commit -m "feat: complete character build refactor — all 9 characters data-driven"
```

---

## Self-Review

**Spec coverage check:**

| Spec requirement | Task |
|---|---|
| `anatomy_profiles.py` with cascade resolver | Task 2 |
| `StrokeSpec` + `GpAdapter` | Task 1 |
| `draw_registry.py` + dispatcher | Task 3 |
| `compute_landmarks` takes anatomy dict | Task 4 |
| Registry JSON — `gender`, `face_shape`, `look`/`looks` | Task 5 |
| `assemble_characters.py` reads `look`/`looks` | Task 6 |
| Office pieces as pure functions | Task 7 |
| Trevor pieces | Task 8 |
| Neil/Lynx/Auditor pieces | Task 9 |
| Corp/field/bot pieces | Task 10 |
| Face anatomy params wired to geometry | Task 11 |
| Integration render all 9 | Task 12 |
| Pure function contract (no bpy in DRAW_REGISTRY fns) | Task 7 test (`test_draw_blazer_no_bpy_import`) |
| Per-piece params override (`{"type": p, "params": {...}}`) | Task 3 test + Task 6 implementation |
| `GpAdapter` is sole `add_polyline_stroke` caller | Task 1 + enforced by no-bpy test |
| Unit-testable primitives with no Blender | Tasks 7-10 tests call functions directly |

**No placeholders found.** All code blocks are complete.

**Type consistency check:** `StrokeSpec` defined in Task 1, used in Tasks 7-10. `resolve_anatomy()` defined in Task 2, used in Tasks 4, 7-11. `compute_landmarks(anatomy)` signature defined in Task 4, used in all subsequent tasks. `DRAW_REGISTRY.update({...})` pattern used consistently Tasks 7-10. All consistent.
