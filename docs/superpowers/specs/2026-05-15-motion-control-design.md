# Motion Control System — Design Spec

**Date:** 2026-05-15
**Phase:** 3 (Scene files, animation loops)
**Status:** Approved, ready for implementation plan

## Overview

Config-driven character motion for the 2D animated show pipeline. Characters are animated via named Actions (Blender F-curve blocks) generated from preset parameters, stored in a reusable library, and assembled into scene files. Clips are reusable building blocks; shots assemble clips + character placements into full scene `.blend` files.

---

## Architecture & Data Flow

```
characters_registry.json  →  assemble_characters.py  →  characters/<name>/<name>.blend
                                                                      ↓ linked into
animations_registry.json  →  gen_animation_clips.py  →  library/animations_library.blend
                                                                      ↓ linked into
shots_registry.json       →  scene_builder.py         →  scenes/<shot_name>.blend
```

Nothing in the existing character pipeline changes. All new files are additive.

---

## Config Schema

### `animations_registry.json`

Two levels: **presets** (reusable sinusoidal motion shapes) and **clips** (preset applied to a specific character with tuned parameters).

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
    "sasha_idle": {
      "character": "sasha",
      "preset": "breathing",
      "amplitude_scale": 1.0,
      "duration_frames": 48
    },
    "trevor_idle": {
      "character": "trevor",
      "preset": "breathing",
      "amplitude_scale": 1.3,
      "duration_frames": 48
    }
  }
}
```

**Field reference:**
- `preset` — name of a preset defined in the same file
- `amplitude_scale` — multiplier applied to all track amplitudes; drives per-character personality (louder, heavier, subtler)
- `duration_frames` — length of one loop cycle; NLA repeats it automatically in scene files

### `shots_registry.json`

Defines scene files: character placements, which clip each plays, timing.

```json
{
  "office_scene_01": {
    "duration_frames": 120,
    "fps": 24,
    "characters": [
      { "name": "sasha",  "clip": "sasha_idle",  "location": [0.0, 0.0, 0.0], "start_frame": 1 },
      { "name": "trevor", "clip": "trevor_idle", "location": [2.5, 0.0, 0.0], "start_frame": 1 }
    ]
  }
}
```

**Field reference:**
- `duration_frames` — total length of the scene
- `fps` — frames per second (used by sinusoidal generator)
- `location` — [x, y, z] world position of the character GP object in the scene
- `start_frame` — NLA strip start frame; allows staggering character motion onset

---

## Pipeline Scripts

### `pipeline/gen_animation_clips.py`

Reads `animations_registry.json`. For each clip entry, generates sinusoidal keyframes for every track in the referenced preset (scaled by `amplitude_scale`), creates a Blender Action named after the clip, and saves all Actions to `library/animations_library.blend`.

**Key pure-Python function (no bpy, fully testable):**

```python
def build_keyframes(amplitude, frequency, duration_frames, fps=24, phase=0.0):
    # Returns [(frame, value), ...] for one full loop
    # value(frame) = amplitude * sin(2π * frequency * frame / fps + phase)
```

Interpolation: `BEZIER` on all keyframe points for organic feel.

**Build command:**
```powershell
& $b --factory-startup --background --python pipeline/gen_animation_clips.py -- animations_registry.json library/animations_library.blend
```

---

### `pipeline/scene_builder.py`

Reads `shots_registry.json` and `animations_registry.json`. Creates one `.blend` per shot in `scenes/`. For each character entry in the shot:

1. Links the character GP object from `characters/<name>/<name>.blend`
2. Links the Action from `library/animations_library.blend`
3. Assigns the Action via NLA strip at `start_frame` with repeat enabled

**Key pure-Python functions (no bpy, fully testable):**

```python
def get_character_path(name, characters_dir)       # → "characters/sasha/sasha.blend"
def get_clip_action_name(clip_name)                # → clip_name (Action name = clip name)
def resolve_shot_config(shot_cfg, clips_cfg)       # → validated, expanded shot dict with defaults applied
```

**Build command:**
```powershell
& $b --factory-startup --background --python pipeline/scene_builder.py -- shots_registry.json animations_registry.json library scenes
```

---

### `pipeline/build_all.py` additions

Two new steps added after character assembly:
1. `gen_animation_clips.py` — builds animations library
2. `scene_builder.py` — builds all scene files

---

## New Config Files

| File | Location | Purpose |
|------|----------|---------|
| `animations_registry.json` | repo root | Presets + clips config |
| `shots_registry.json` | repo root | Shot assembly config |

---

## Testing

Pattern: pure Python functions tested directly; bpy-dependent code mocked with `unittest.mock`.

### `tests/test_gen_animation_clips.py` — 5 tests

- `build_keyframes` returns correct frame count for given `duration_frames`
- `build_keyframes` value at frame 0 is 0 (sin starts at 0 with `phase=0`)
- `build_keyframes` peak value equals `amplitude`
- `build_keyframes` with doubled `amplitude` doubles all output values (amplitude_scale is applied by caller before this call)
- Clip referencing unknown preset raises `ValueError`

### `tests/test_scene_builder.py` — 5 tests

- `get_character_path` returns correct path for known character
- `resolve_shot_config` expands clip reference into full character + action names
- `resolve_shot_config` raises `KeyError` for unknown clip name
- `resolve_shot_config` sets `start_frame` to 1 when not specified in config
- `get_clip_action_name` returns the clip name unchanged

**Total new tests: 10. Full suite: 295 + 10 = 305.**

---

## Scope: What This Phase Covers

- Idle loop presets (`breathing`, `weight_shift`) generated from sinusoidal math
- One clip per character, one preset per clip
- Scene files with multiple characters at specified positions
- NLA-based looping playback

## Explicitly Out of Scope (future phases)

- Walk cycles / locomotion paths
- Per-limb control (requires armature redesign)
- Multi-preset blending per clip
- Kitsu integration / shot tracking
- Audio sync
