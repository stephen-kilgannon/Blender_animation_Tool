# Sci-Fi Pipeline Toolkit

A [Blender](https://www.blender.org/) 5.0 extension providing production automation tools for sci-fi animation pipelines. Covers the full production arc: hard-surface modeling, mechanical rigging, data-driven animation, asset management, Kitsu integration, shot assembly, procedural shading, and headless rendering.

## Requirements

- Blender 5.0 or later
- Python 3.11 or later (bundled with Blender 5.0)

## Installation

1. Download the latest `.zip` release from the repository.
2. In Blender: **Edit → Preferences → Extensions → Install from Disk…**
3. Select the `.zip` file and click **Install Extension**.
4. Enable **Sci-Fi Pipeline Toolkit** in the Extensions list.

The Gazu SDK (required for Kitsu integration) is bundled in the package — no separate installation needed.

## Feature Overview

| Operator | Category | Purpose |
|---|---|---|
| `pipeline.apply_booleans` | Modeling | Apply all boolean modifiers on selected mesh objects |
| `pipeline.greebify` | Modeling | Scatter greeble instances from a `GreebleDetails` collection onto the active mesh |
| `pipeline.smart_unwrap` | Modeling | UV-unwrap selected meshes and warn on high texel density |
| `pipeline.build_bone_chain` | Rigging | Build a 3-bone robot arm chain on the active armature |
| `pipeline.add_ik_constraint` | Rigging | Add an IK constraint to a named bone targeting `IK_Target` |
| `pipeline.add_driver` | Rigging | Link a property on the active object to a source object via an expression driver |
| `pipeline.insert_keyframes` | Animation | Insert keyframes on the active object (safe or bulk mode) |
| `pipeline.build_camera_rig` | Animation | Attach selected camera to a curve with Follow Path + Damped Track |
| `pipeline.dolly_zoom` | Animation | Keyframe a dolly zoom effect on the active camera |
| `pipeline.mark_asset` | Assets | Mark the active object as a Blender Asset with catalog/description/author |
| `pipeline.clear_asset` | Assets | Remove asset status from the active object |
| `pipeline.build_shot_collections` | Shots | Create `.anim`, `.fx`, and `.lighting` collections in the current scene |
| `pipeline.create_pbr_shader` | Shading | Generate a procedural PBR material and assign it to the active object |
| `pipeline.set_render_settings` | Rendering | Configure engine, resolution, frame range, and output path on the current scene |
| `pipeline.create_character` | Characters | Duplicate the correct rig template and link it from the shared library based on `characters_registry.json` |
| `pipeline.apply_faction_palette` | Characters | Apply crew or corp faction palette colors to all selected mesh objects |
| `pipeline.build_emotion_map` | Characters | Add the 6 standard emotion shape keys to the active mesh (Neutral, Angry, Stressed, Happy, Focused, Defeated) |
| `pipeline.setup_sprite_cameras` | Characters | Create front, side, and quarter-turn turnaround cameras at 512 × 512 / 12-frame sprite sheet settings |
| `pipeline.link_library_vfx` | Characters | Link the faction VFX node group from the shared library into the current file |

## Character Generation

All 9 characters are generated procedurally by the Phase 2 pipeline. Run the full build once to produce the `.blend` files:

```bat
set BLENDER_BIN=C:\Program Files\Blender Foundation\Blender 5.0\blender.exe
python pipeline/build_all.py
```

This runs every step in order: humanoid template → bot template → shared libraries → assemble all characters → render turnarounds → validate colors.

### Viewing a character in Blender

Open any assembled character directly:

```bat
"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" characters\sasha\sasha.blend
```

Once Blender opens:

1. Press **A** — select all objects
2. Press **Numpad .** — frame everything in the viewport
3. Press **Numpad 1** — front orthographic view
4. Press **Z** → **Material Preview** — shows fill colors (suit, skin, hair, accents)

Available characters: `sasha`, `trevor`, `neil`, `lynx`, `steve`, `enforcer`, `cryptolocker`, `syndicate`, `auditor`

## Documentation

- **[Artist Guide](docs/artist/README.md)** — Workflow-oriented operator reference for animators, modelers, lighters, and character artists
- **[Developer Guide](docs/developer/README.md)** — Architecture, manifest schema, testing, and extension development reference

## Development

See [docs/developer/README.md](docs/developer/README.md) to get started.
