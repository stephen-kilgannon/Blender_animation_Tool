# Config-Driven Diverse Scenes Design

## Goal

Replace hardcoded scene definitions with a four-layer config system: named stage layouts, render profiles, motion clips (existing), and shot templates with combinatorial variation. `scene_builder.py` resolves all references at build time and bakes everything into `.blend` files. `render_scenes.py` becomes profile-agnostic.

## Architecture

Four focused JSON registries, one responsibility each. A new pure-Python `shot_expander.py` handles cartesian-product expansion of variation axes. `scene_builder.py` consumes all four registries and bakes camera, resolution, lighting, and character placement into each `.blend`. `render_scenes.py` no longer sets any render or world settings — those are already in the `.blend`.

## Config Layer Structure

### `layouts_registry.json`

Named stage layouts. Each layout has a list of named slots with 3D positions.

```json
{
  "office_row": {
    "slots": [
      {"id": "left",   "location": [-2.5, 0.0, 0.0]},
      {"id": "center", "location": [0.0,  0.0, 0.0]},
      {"id": "right",  "location": [2.5,  0.0, 0.0]}
    ]
  },
  "confrontation": {
    "slots": [
      {"id": "crew_l", "location": [-3.0, 0.0, 0.0]},
      {"id": "crew_r", "location": [-1.0, 0.0, 0.0]},
      {"id": "corp_l", "location": [1.0,  0.0, 0.0]},
      {"id": "corp_r", "location": [3.0,  0.0, 0.0]}
    ]
  },
  "solo_spotlight": {
    "slots": [
      {"id": "subject", "location": [0.0, 0.0, 0.0]}
    ]
  }
}
```

### `render_profiles.json`

Named render profiles. Each profile bundles camera setup, resolution, and world lighting.

```json
{
  "storyboard": {
    "resolution": [512, 512],
    "camera": {
      "type": "ORTHO",
      "ortho_scale": 8.0,
      "location": [0.0, -10.0, 3.5],
      "rotation_euler": [1.5707963, 0.0, 0.0]
    },
    "world": {
      "background_color": [1.0, 1.0, 1.0, 1.0],
      "strength": 3.0
    }
  },
  "final": {
    "resolution": [1920, 1080],
    "camera": {
      "type": "ORTHO",
      "ortho_scale": 12.0,
      "location": [0.0, -10.0, 3.5],
      "rotation_euler": [1.5707963, 0.0, 0.0]
    },
    "world": {
      "background_color": [0.9, 0.9, 0.95, 1.0],
      "strength": 2.5
    }
  },
  "dramatic": {
    "resolution": [1920, 1080],
    "camera": {
      "type": "ORTHO",
      "ortho_scale": 8.0,
      "location": [0.0, -10.0, 3.5],
      "rotation_euler": [1.5707963, 0.0, 0.0]
    },
    "world": {
      "background_color": [0.05, 0.05, 0.1, 1.0],
      "strength": 1.5
    }
  }
}
```

### `animations_registry.json`

Unchanged. Existing presets and clips work as-is.

### `shots_registry.json`

Shot templates reference layout, render_profile, and clips by name. Two forms coexist:

**Explicit shot** — all fields specified directly:
```json
{
  "office_scene_01": {
    "duration_frames": 120,
    "fps": 24,
    "layout": "office_row",
    "render_profile": "storyboard",
    "cast": [
      {"slot": "left",   "character": "neil",   "clip": "neil_idle"},
      {"slot": "center", "character": "sasha",  "clip": "sasha_idle"},
      {"slot": "right",  "character": "trevor", "clip": "trevor_idle"}
    ]
  }
}
```

**Template with `vary` block** — cartesian product of all axes generates N concrete shots:
```json
{
  "crew_solo": {
    "duration_frames": 72,
    "fps": 24,
    "layout": "solo_spotlight",
    "vary": {
      "render_profile": ["storyboard", "dramatic"],
      "cast": [
        [{"slot": "subject", "character": "sasha",  "clip": "sasha_idle"}],
        [{"slot": "subject", "character": "trevor", "clip": "trevor_idle"}],
        [{"slot": "subject", "character": "neil",   "clip": "neil_idle"}]
      ]
    }
  }
}
```

`crew_solo` expands to 6 concrete shots with generated names using the pattern `{template_name}__rp-{render_profile}__cast-{cast_index}`:
`crew_solo__rp-storyboard__cast-0`, `crew_solo__rp-storyboard__cast-1`, `crew_solo__rp-storyboard__cast-2`,
`crew_solo__rp-dramatic__cast-0`, `crew_solo__rp-dramatic__cast-1`, `crew_solo__rp-dramatic__cast-2`

## Data Flow

```
layouts_registry.json  ─┐
render_profiles.json   ─┤
shots_registry.json    ─┼──► shot_expander.py ──► concrete shot list
animations_registry    ─┘         │
                                  ▼
                           scene_builder.py
                           (bakes layout, camera,
                            resolution, lighting into .blend)
                                  │
                                  ▼
                           scenes/<shot_name>.blend
                                  │
                                  ▼
                           render_scenes.py
                           (opens .blend, renders — no config needed)
                                  │
                                  ▼
                           output/<shot_name>/frame_####.png
```

## Components

### `pipeline/shot_expander.py` (NEW)

Pure Python, no bpy dependency. Single public function:

```python
def expand_shots(shots, layouts, render_profiles, clips) -> list[dict]
```

- Validates all referenced names exist (layout, render_profile, clip)
- For explicit shots: resolves slot positions from layout, returns one concrete shot dict
- For `vary` templates: computes cartesian product of all axes, returns one concrete shot dict per combination
- Raises `KeyError` with descriptive message for any unknown reference
- Concrete shot dict schema:
  ```python
  {
    "name": str,                  # e.g. "crew_solo__rp-storyboard__cast-0"
    "duration_frames": int,
    "fps": int,
    "render_profile": dict,       # fully inlined from render_profiles
    "characters": [               # resolved from cast + layout slots + clips
      {
        "name": str,              # character name
        "clip": str,              # clip name
        "action_name": str,       # same as clip name
        "character": str,         # character field from clip config
        "duration_frames": int,   # from clip config
        "location": [x, y, z],   # from layout slot
        "start_frame": int        # default 1
      }
    ]
  }
  ```

### `pipeline/scene_builder.py` (MODIFY)

- `build_scene` accepts a concrete shot dict (from `expand_shots`) instead of a resolved_shot + separate args
- Camera setup reads from `shot["render_profile"]["camera"]` instead of hardcoded values
- Scene resolution written to `scene.render.resolution_x/y` from `shot["render_profile"]["resolution"]`
- World lighting set from `shot["render_profile"]["world"]`
- `main()` loads all four registries, calls `expand_shots`, iterates concrete shots
- `resolve_shot_config` removed (replaced by `expand_shots`)

### `pipeline/render_scenes.py` (MODIFY)

- Remove hardcoded render settings: engine, resolution, world, view_transform, look
- Remove world creation block
- Keep only: `bpy.ops.wm.open_mainfile`, set `filepath`, call `bpy.ops.render.render(animation=True)`
- Camera, resolution, and world are already baked into the `.blend` by scene_builder

### `pipeline/build_all.py` (MODIFY)

- Pass `layouts_registry.json` and `render_profiles.json` paths as args to scene_builder step

## New Data Files

| File | Status | Content |
|---|---|---|
| `layouts_registry.json` | NEW | 3 initial layouts: office_row, confrontation, solo_spotlight |
| `render_profiles.json` | NEW | 3 initial profiles: storyboard, final, dramatic |
| `shots_registry.json` | MODIFY | Keep office_scene_01, add crew_solo vary template |
| `animations_registry.json` | UNCHANGED | — |

## Testing

- `shot_expander.py` is fully testable without bpy — all logic is pure Python
- Tests cover: explicit shot resolution, vary expansion (cartesian product count), unknown layout/profile/clip raises KeyError, slot position lookup, inlined render_profile in output
- `scene_builder.py` tests: mock bpy, verify camera ortho_scale comes from render_profile, verify resolution set on scene
- `render_scenes.py` tests: verify it no longer calls `bpy.data.worlds.new` or sets resolution

## Success Criteria

- `shot_expander.expand_shots` with a 2-profile × 3-cast vary block produces exactly 6 concrete shots
- `scene_builder` with `layouts_registry.json` and `render_profiles.json` produces `.blend` files with camera and world from the named profile
- Existing `office_scene_01` explicit shot continues to work without changes to its config
- Adding a new layout requires only a new entry in `layouts_registry.json`
- Adding a new render profile requires only a new entry in `render_profiles.json`
- Full suite green, no regressions
