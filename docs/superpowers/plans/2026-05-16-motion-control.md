# Motion Control System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a config-driven character motion system that generates Blender Actions from sinusoidal presets, stores them in an animations library, and assembles scene `.blend` files with multiple characters playing idle loops via the NLA editor.

**Architecture:** Two new standalone pipeline scripts (`gen_animation_clips.py`, `scene_builder.py`) follow the existing pattern of `gen_humanoid_template.py` and `assemble_characters.py`. Pure Python math functions are tested directly; bpy-dependent functions are tested with `unittest.mock`. Two new config files (`animations_registry.json`, `shots_registry.json`) extend the existing registry pattern. Character `.blend` files are unchanged.

**Tech Stack:** Python 3.11, Blender 5.0 bpy (`bpy.data.actions`, `bpy.data.libraries.load`, `obj.animation_data.nla_tracks`, `nla_track.strips.new`), `math.sin`, `json`, `unittest.mock`, `pytest`

---

## File Map

| Path | Action | Responsibility |
|------|--------|----------------|
| `animations_registry.json` | Create | Presets + clips config (all 9 characters) |
| `shots_registry.json` | Create | Shot assembly config |
| `pipeline/gen_animation_clips.py` | Create | `build_keyframes`, `_parse_prop`, `build_clip_keyframes`, `create_action_for_clip`, `generate_animations_library`, `main` |
| `tests/test_gen_animation_clips.py` | Create | 9 tests for gen_animation_clips.py |
| `pipeline/scene_builder.py` | Create | `get_character_path`, `get_clip_action_name`, `resolve_shot_config`, `build_scene`, `main` |
| `tests/test_scene_builder.py` | Create | 7 tests for scene_builder.py |
| `pipeline/build_all.py` | Modify | Add animation clips + scene assembly steps |

**Final test count:** 295 + 9 + 7 = 311

---

## Task 1: Seed Config Files

**Files:**
- Create: `animations_registry.json`
- Create: `shots_registry.json`

- [ ] **Step 1: Create `animations_registry.json` at repo root**

```json
{
  "presets": {
    "breathing": {
      "tracks": [
        { "prop": "location.z", "amplitude": 0.04, "frequency": 0.8 },
        { "prop": "scale.x",    "amplitude": 0.008, "frequency": 0.8 },
        { "prop": "scale.y",    "amplitude": 0.008, "frequency": 0.8 }
      ]
    },
    "weight_shift": {
      "tracks": [
        { "prop": "location.x", "amplitude": 0.06, "frequency": 0.25 }
      ]
    }
  },
  "clips": {
    "sasha_idle":        { "character": "sasha",        "preset": "breathing",    "amplitude_scale": 1.0, "duration_frames": 48 },
    "trevor_idle":       { "character": "trevor",       "preset": "breathing",    "amplitude_scale": 1.3, "duration_frames": 48 },
    "neil_idle":         { "character": "neil",         "preset": "breathing",    "amplitude_scale": 0.9, "duration_frames": 48 },
    "lynx_idle":         { "character": "lynx",         "preset": "breathing",    "amplitude_scale": 0.8, "duration_frames": 48 },
    "steve_idle":        { "character": "steve",        "preset": "breathing",    "amplitude_scale": 1.1, "duration_frames": 48 },
    "enforcer_idle":     { "character": "enforcer",     "preset": "weight_shift", "amplitude_scale": 1.5, "duration_frames": 48 },
    "cryptolocker_idle": { "character": "cryptolocker", "preset": "weight_shift", "amplitude_scale": 1.2, "duration_frames": 48 },
    "syndicate_idle":    { "character": "syndicate",    "preset": "breathing",    "amplitude_scale": 0.7, "duration_frames": 48 },
    "auditor_idle":      { "character": "auditor",      "preset": "breathing",    "amplitude_scale": 0.6, "duration_frames": 48 }
  }
}
```

- [ ] **Step 2: Create `shots_registry.json` at repo root**

```json
{
  "office_scene_01": {
    "duration_frames": 120,
    "fps": 24,
    "characters": [
      { "name": "sasha",  "clip": "sasha_idle",  "location": [ 0.0, 0.0, 0.0], "start_frame": 1 },
      { "name": "trevor", "clip": "trevor_idle", "location": [ 2.5, 0.0, 0.0], "start_frame": 1 },
      { "name": "neil",   "clip": "neil_idle",   "location": [-2.5, 0.0, 0.0], "start_frame": 1 }
    ]
  }
}
```

- [ ] **Step 3: Commit**

```bash
git add animations_registry.json shots_registry.json
git commit -m "feat: add animations_registry.json and shots_registry.json seed configs"
```

---

## Task 2: Pure Python Core of `gen_animation_clips.py`

**Files:**
- Create: `tests/test_gen_animation_clips.py`
- Create: `pipeline/gen_animation_clips.py` (pure Python functions + bpy imports)

- [ ] **Step 1: Create `tests/test_gen_animation_clips.py`**

```python
import pytest
from pipeline.gen_animation_clips import build_keyframes, build_clip_keyframes, _parse_prop


def test_build_keyframes_returns_correct_frame_count():
    kfs = build_keyframes(amplitude=0.04, frequency=0.8, duration_frames=48)
    assert len(kfs) == 48


def test_build_keyframes_frame_zero_value_is_zero():
    kfs = build_keyframes(amplitude=0.04, frequency=0.8, duration_frames=48)
    frame, value = kfs[0]
    assert frame == 0
    assert value == pytest.approx(0.0, abs=1e-9)


def test_build_keyframes_peak_value_equals_amplitude():
    # freq=0.5, fps=24: exact peak lands at frame 12 → sin(2π*0.5*12/24) = sin(π/2) = 1.0
    kfs = build_keyframes(amplitude=0.04, frequency=0.5, duration_frames=48, fps=24)
    values = [v for _, v in kfs]
    assert max(values) == pytest.approx(0.04)


def test_build_keyframes_doubled_amplitude_doubles_all_values():
    kfs_1x = build_keyframes(amplitude=0.04, frequency=0.5, duration_frames=48)
    kfs_2x = build_keyframes(amplitude=0.08, frequency=0.5, duration_frames=48)
    for (_, v1), (_, v2) in zip(kfs_1x, kfs_2x):
        assert v2 == pytest.approx(2.0 * v1)


def test_build_clip_keyframes_unknown_preset_raises_value_error():
    clip_cfg = {
        "character": "sasha",
        "preset": "nonexistent",
        "amplitude_scale": 1.0,
        "duration_frames": 48,
    }
    presets = {
        "breathing": {"tracks": [{"prop": "location.z", "amplitude": 0.04, "frequency": 0.8}]}
    }
    with pytest.raises(ValueError, match="nonexistent"):
        build_clip_keyframes(clip_cfg, presets)


def test_build_clip_keyframes_applies_amplitude_scale():
    clip_cfg = {
        "character": "trevor",
        "preset": "breathing",
        "amplitude_scale": 2.0,
        "duration_frames": 48,
    }
    presets = {
        "breathing": {"tracks": [{"prop": "location.z", "amplitude": 0.04, "frequency": 0.5}]}
    }
    result = build_clip_keyframes(clip_cfg, presets)
    values = [v for _, v in result["location.z"]]
    assert max(values) == pytest.approx(0.08)  # 0.04 * amplitude_scale 2.0


def test_parse_prop_location_z():
    data_path, index = _parse_prop("location.z")
    assert data_path == "location"
    assert index == 2


def test_parse_prop_scale_x():
    data_path, index = _parse_prop("scale.x")
    assert data_path == "scale"
    assert index == 0


def test_parse_prop_no_dot_returns_zero_index():
    data_path, index = _parse_prop("location")
    assert data_path == "location"
    assert index == 0
```

- [ ] **Step 2: Run tests — confirm FAIL**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_animation_clips.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.gen_animation_clips'`

- [ ] **Step 3: Create `pipeline/gen_animation_clips.py`**

```python
import json
import math
import os
import sys
import bpy

_PROP_INDEX = {"x": 0, "y": 1, "z": 2}


def _parse_prop(prop):
    parts = prop.rsplit(".", 1)
    if len(parts) == 2 and parts[1] in _PROP_INDEX:
        return parts[0], _PROP_INDEX[parts[1]]
    return prop, 0


def build_keyframes(amplitude, frequency, duration_frames, fps=24, phase=0.0):
    result = []
    for frame in range(duration_frames):
        value = amplitude * math.sin(2 * math.pi * frequency * frame / fps + phase)
        result.append((frame, value))
    return result


def build_clip_keyframes(clip_cfg, presets):
    preset_name = clip_cfg["preset"]
    if preset_name not in presets:
        raise ValueError(f"Unknown preset: {preset_name!r}")
    preset = presets[preset_name]
    amplitude_scale = clip_cfg.get("amplitude_scale", 1.0)
    duration_frames = clip_cfg["duration_frames"]
    result = {}
    for track in preset["tracks"]:
        kfs = build_keyframes(
            track["amplitude"] * amplitude_scale,
            track["frequency"],
            duration_frames,
        )
        result[track["prop"]] = kfs
    return result


def create_action_for_clip(clip_name, keyframes_by_prop):
    action = bpy.data.actions.new(name=clip_name)
    for prop, kfs in keyframes_by_prop.items():
        data_path, array_index = _parse_prop(prop)
        fcurve = action.fcurves.new(data_path=data_path, index=array_index)
        for frame, value in kfs:
            kp = fcurve.keyframe_points.insert(frame, value)
            kp.interpolation = "BEZIER"
        fcurve.update()
    return action


def generate_animations_library(registry, output_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for clip_name, clip_cfg in registry["clips"].items():
        kfs_by_prop = build_clip_keyframes(clip_cfg, registry["presets"])
        create_action_for_clip(clip_name, kfs_by_prop)
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=output_path)


def main(registry_path, output_path):
    with open(registry_path) as f:
        registry = json.load(f)
    generate_animations_library(registry, output_path)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reg = args[0] if len(args) > 0 else "animations_registry.json"
    out = args[1] if len(args) > 1 else "library/animations_library.blend"
    main(reg, out)
```

- [ ] **Step 4: Run pure-Python tests — confirm 9/9 PASS**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_animation_clips.py -v
```

Expected: 9 PASSED.

- [ ] **Step 5: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: 295 + 9 = 304 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/gen_animation_clips.py tests/test_gen_animation_clips.py
git commit -m "feat: add gen_animation_clips with sinusoidal keyframe generation and tests"
```

---

## Task 3: bpy Mock Tests for `gen_animation_clips.py`

**Files:**
- Modify: `tests/test_gen_animation_clips.py` (append 2 bpy mock tests)

- [ ] **Step 1: Append to `tests/test_gen_animation_clips.py`**

```python
from unittest.mock import MagicMock, patch


def test_create_action_for_clip_calls_actions_new_with_clip_name():
    from pipeline.gen_animation_clips import create_action_for_clip
    mock_bpy = MagicMock()
    keyframes_by_prop = {"location.z": [(0, 0.0), (12, 0.04), (24, 0.0)]}
    with patch("pipeline.gen_animation_clips.bpy", mock_bpy):
        create_action_for_clip("sasha_idle", keyframes_by_prop)
    mock_bpy.data.actions.new.assert_called_once_with(name="sasha_idle")


def test_generate_animations_library_saves_to_output_path():
    from pipeline.gen_animation_clips import generate_animations_library
    registry = {
        "presets": {
            "breathing": {"tracks": [{"prop": "location.z", "amplitude": 0.04, "frequency": 0.8}]}
        },
        "clips": {
            "sasha_idle": {
                "character": "sasha",
                "preset": "breathing",
                "amplitude_scale": 1.0,
                "duration_frames": 48,
            }
        },
    }
    mock_bpy = MagicMock()
    with patch("pipeline.gen_animation_clips.bpy", mock_bpy), \
         patch("pipeline.gen_animation_clips.os.makedirs"):
        generate_animations_library(registry, "library/animations_library.blend")
    mock_bpy.ops.wm.save_as_mainfile.assert_called_once_with(
        filepath="library/animations_library.blend"
    )
```

- [ ] **Step 2: Run 2 new tests — confirm PASS**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_animation_clips.py -v
```

Expected: 11 PASSED (9 existing + 2 new).

- [ ] **Step 3: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: 304 + 2 = 306 PASSED.

- [ ] **Step 4: Commit**

```bash
git add tests/test_gen_animation_clips.py
git commit -m "test: add bpy mock tests for gen_animation_clips create_action and generate_library"
```

---

## Task 4: Pure Python Core of `scene_builder.py`

**Files:**
- Create: `tests/test_scene_builder.py`
- Create: `pipeline/scene_builder.py` (pure Python functions only)

- [ ] **Step 1: Create `tests/test_scene_builder.py`**

```python
import pytest
from pipeline.scene_builder import get_character_path, get_clip_action_name, resolve_shot_config


_CLIPS = {
    "sasha_idle":  {"character": "sasha",  "preset": "breathing", "amplitude_scale": 1.0, "duration_frames": 48},
    "trevor_idle": {"character": "trevor", "preset": "breathing", "amplitude_scale": 1.3, "duration_frames": 48},
}


def test_get_character_path_returns_correct_path():
    assert get_character_path("sasha", "characters") == "characters/sasha/sasha.blend"


def test_get_clip_action_name_returns_clip_name():
    assert get_clip_action_name("sasha_idle") == "sasha_idle"


def test_resolve_shot_config_expands_clip_to_character_and_action():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "sasha_idle", "location": [0, 0, 0], "start_frame": 1}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    char = result["characters"][0]
    assert char["character"] == "sasha"
    assert char["action_name"] == "sasha_idle"
    assert char["duration_frames"] == 48


def test_resolve_shot_config_unknown_clip_raises_key_error():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "unknown_clip", "location": [0, 0, 0]}],
    }
    with pytest.raises(KeyError, match="unknown_clip"):
        resolve_shot_config(shot_cfg, _CLIPS)


def test_resolve_shot_config_defaults_start_frame_to_one():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "sasha_idle", "location": [0, 0, 0]}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    assert result["characters"][0]["start_frame"] == 1


def test_resolve_shot_config_preserves_explicit_start_frame():
    shot_cfg = {
        "duration_frames": 120,
        "fps": 24,
        "characters": [{"name": "trevor", "clip": "trevor_idle", "location": [2.5, 0, 0], "start_frame": 12}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    assert result["characters"][0]["start_frame"] == 12


def test_resolve_shot_config_passes_through_duration_and_fps():
    shot_cfg = {
        "duration_frames": 96,
        "fps": 24,
        "characters": [{"name": "sasha", "clip": "sasha_idle", "location": [0, 0, 0]}],
    }
    result = resolve_shot_config(shot_cfg, _CLIPS)
    assert result["duration_frames"] == 96
    assert result["fps"] == 24
```

- [ ] **Step 2: Run tests — confirm FAIL**

```
.venv\Scripts\python.exe -m pytest tests/test_scene_builder.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.scene_builder'`

- [ ] **Step 3: Create `pipeline/scene_builder.py`**

```python
import json
import os
import sys
import bpy


def get_character_path(name, characters_dir):
    return f"{characters_dir}/{name}/{name}.blend"


def get_clip_action_name(clip_name):
    return clip_name


def resolve_shot_config(shot_cfg, clips_cfg):
    result = {
        "duration_frames": shot_cfg["duration_frames"],
        "fps": shot_cfg.get("fps", 24),
        "characters": [],
    }
    for char_entry in shot_cfg["characters"]:
        clip_name = char_entry["clip"]
        if clip_name not in clips_cfg:
            raise KeyError(f"Unknown clip: {clip_name!r}")
        clip = clips_cfg[clip_name]
        result["characters"].append({
            "name": char_entry["name"],
            "clip": clip_name,
            "action_name": get_clip_action_name(clip_name),
            "character": clip["character"],
            "duration_frames": clip["duration_frames"],
            "location": char_entry["location"],
            "start_frame": char_entry.get("start_frame", 1),
        })
    return result


def build_scene(shot_name, resolved_shot, characters_dir, animations_library_path, output_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = resolved_shot["duration_frames"]

    for char_entry in resolved_shot["characters"]:
        char_path = get_character_path(char_entry["name"], characters_dir)

        before = set(bpy.data.objects.keys())
        with bpy.data.libraries.load(char_path, link=True) as (data_from, data_to):
            data_to.objects = [o for o in data_from.objects if o.endswith(".GP")]
        after = set(bpy.data.objects.keys())

        new_obj_names = after - before
        for obj_name in new_obj_names:
            obj = bpy.data.objects[obj_name]
            bpy.context.collection.objects.link(obj)
            obj.location = char_entry["location"]

            with bpy.data.libraries.load(animations_library_path, link=True) as (data_from, data_to):
                data_to.actions = [char_entry["action_name"]]
            action = bpy.data.actions.get(char_entry["action_name"])
            if action is not None:
                obj.animation_data_create()
                track = obj.animation_data.nla_tracks.new()
                track.name = char_entry["action_name"]
                strip = track.strips.new(
                    char_entry["action_name"],
                    char_entry["start_frame"],
                    action,
                )
                strip.repeat = resolved_shot["duration_frames"] / char_entry["duration_frames"]

    os.makedirs(output_dir, exist_ok=True)
    output_path = f"{output_dir}/{shot_name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=output_path)


def main(shots_registry_path, animations_registry_path, characters_dir, animations_library_path, output_dir):
    with open(shots_registry_path) as f:
        shots = json.load(f)
    with open(animations_registry_path) as f:
        animations = json.load(f)
    clips = animations["clips"]
    for shot_name, shot_cfg in shots.items():
        resolved = resolve_shot_config(shot_cfg, clips)
        build_scene(shot_name, resolved, characters_dir, animations_library_path, output_dir)
        print(f"[scene_builder] {shot_name} → {output_dir}/{shot_name}.blend")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    shots_reg  = args[0] if len(args) > 0 else "shots_registry.json"
    anim_reg   = args[1] if len(args) > 1 else "animations_registry.json"
    chars_dir  = args[2] if len(args) > 2 else "characters"
    anim_lib   = args[3] if len(args) > 3 else "library/animations_library.blend"
    out_dir    = args[4] if len(args) > 4 else "scenes"
    main(shots_reg, anim_reg, chars_dir, anim_lib, out_dir)
```

- [ ] **Step 4: Run 7 pure-Python tests — confirm PASS**

```
.venv\Scripts\python.exe -m pytest tests/test_scene_builder.py -v
```

Expected: 7 PASSED.

- [ ] **Step 5: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: 306 + 7 = 313 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/scene_builder.py tests/test_scene_builder.py
git commit -m "feat: add scene_builder with resolve_shot_config and build_scene, plus tests"
```

---

## Task 5: bpy Mock Tests for `scene_builder.py`

**Files:**
- Modify: `tests/test_scene_builder.py` (append 2 bpy mock tests)

- [ ] **Step 1: Append to `tests/test_scene_builder.py`**

```python
from unittest.mock import MagicMock, patch


def test_build_scene_sets_frame_end_to_duration():
    from pipeline.scene_builder import build_scene
    resolved = {
        "duration_frames": 120,
        "characters": [],
    }
    mock_bpy = MagicMock()
    with patch("pipeline.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene_builder.os.makedirs"):
        build_scene("test_shot", resolved, "characters", "library/animations_library.blend", "scenes")
    assert mock_bpy.context.scene.frame_end == 120


def test_build_scene_saves_to_correct_output_path():
    from pipeline.scene_builder import build_scene
    resolved = {
        "duration_frames": 120,
        "characters": [],
    }
    mock_bpy = MagicMock()
    with patch("pipeline.scene_builder.bpy", mock_bpy), \
         patch("pipeline.scene_builder.os.makedirs"):
        build_scene("office_scene_01", resolved, "characters", "library/animations_library.blend", "scenes")
    mock_bpy.ops.wm.save_as_mainfile.assert_called_once_with(filepath="scenes/office_scene_01.blend")
```

- [ ] **Step 2: Run 2 new tests — confirm PASS**

```
.venv\Scripts\python.exe -m pytest tests/test_scene_builder.py -v
```

Expected: 9 PASSED (7 existing + 2 new).

- [ ] **Step 3: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: 313 + 2 = 315 PASSED.

- [ ] **Step 4: Commit**

```bash
git add tests/test_scene_builder.py
git commit -m "test: add bpy mock tests for scene_builder frame_end and output path"
```

---

## Task 6: Wire `build_all.py`

**Files:**
- Modify: `pipeline/build_all.py`

- [ ] **Step 1: Add two new steps to `STEPS` in `pipeline/build_all.py`**

The current `STEPS` list ends with `"Validate colors"`. Insert the two new steps after `"Assemble characters"` and before `"Render all"`:

```python
STEPS = [
    ("Humanoid template",
     [*_B, "--python", "pipeline/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend"]),
    ("Bot template",
     [*_B, "--python", "pipeline/gen_bot_template.py",
      "--", "library/bot_template.blend"]),
    ("Heavy mech template",
     [*_B, "--python", "pipeline/gen_heavy_mech_template.py",
      "--", "library/heavy_mech_template.blend"]),
    ("Shared library",
     [*_B, "--python", "pipeline/gen_library.py",
      "--", "library/devsecops_library.blend"]),
    ("Hair library",
     [*_B, "--python", "pipeline/gen_hair_library.py",
      "--", "library/hair_library.blend"]),
    ("Props library",
     [*_B, "--python", "pipeline/gen_props_library.py",
      "--", "library/props_library.blend"]),
    ("Costume library",
     [*_B, "--python", "pipeline/gen_costume_library.py",
      "--", "library/costume_library.blend"]),
    ("Assemble characters",
     [*_B, "--python", "pipeline/assemble_characters.py",
      "--", "characters/characters_registry.json", "library", "characters"]),
    ("Animation clips",
     [*_B, "--python", "pipeline/gen_animation_clips.py",
      "--", "animations_registry.json", "library/animations_library.blend"]),
    ("Assemble scenes",
     [*_B, "--python", "pipeline/scene_builder.py",
      "--", "shots_registry.json", "animations_registry.json", "characters",
      "library/animations_library.blend", "scenes"]),
    ("Render all",
     [*_B, "--python", "pipeline/render_batch.py",
      "--", "--all"]),
    ("Validate colors",
     [*_B, "--python", "pipeline/validate_blend_colors.py",
      "--", "characters/characters_registry.json", "characters", "validation_blend"]),
]
```

- [ ] **Step 2: Run full suite — confirm still passes (build_all.py has no testable units)**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: 315 PASSED (no change — build_all.py has no test-accessible units).

- [ ] **Step 3: Commit**

```bash
git add pipeline/build_all.py
git commit -m "feat: add animation clips and scene assembly steps to build_all.py pipeline"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| `animations_registry.json` with presets + clips | Task 1 |
| `shots_registry.json` with character placements | Task 1 |
| `build_keyframes` sinusoidal generator | Task 2 |
| `_parse_prop` converts "location.z" → ("location", 2) | Task 2 |
| `build_clip_keyframes` applies amplitude_scale, raises on unknown preset | Task 2 |
| `create_action_for_clip` creates Blender Action with F-curves | Task 3 |
| `generate_animations_library` saves all Actions to library blend | Task 3 |
| `get_character_path` returns correct path | Task 4 |
| `get_clip_action_name` returns clip name as action name | Task 4 |
| `resolve_shot_config` expands clips, defaults start_frame=1, raises on unknown clip | Task 4 |
| `build_scene` sets frame_end, links characters, wires NLA, saves blend | Task 5 |
| `build_all.py` runs animation clips + scene assembly steps | Task 6 |

No gaps.

**Placeholder scan:** No TBDs. All steps have exact code. All commands have expected output.

**Type consistency:**
- `build_keyframes(...) → list[tuple[int, float]]` — defined Task 2, consumed in `build_clip_keyframes` Task 2, consumed in `create_action_for_clip` Task 3 ✓
- `build_clip_keyframes(...) → dict[str, list[tuple[int, float]]]` — defined Task 2, consumed in `generate_animations_library` Task 3 ✓
- `_parse_prop(prop: str) → tuple[str, int]` — defined Task 2, consumed in `create_action_for_clip` Task 3 ✓
- `resolve_shot_config(...) → dict` — defined Task 4, consumed in `build_scene` Task 5 and `main` Task 4 ✓
- `resolved_shot["characters"][n]["duration_frames"]` — set in `resolve_shot_config` Task 4, read in `build_scene` for `strip.repeat` Task 4 ✓
- `resolved_shot["duration_frames"]` — set in `resolve_shot_config` Task 4, read in `build_scene` Task 4 for `frame_end` and `strip.repeat` ✓
