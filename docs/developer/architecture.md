# Architecture

## Repository Layout

```
scifi_pipeline/
├── blender_manifest.toml        # Extension metadata, wheels, permissions
├── registry/                    # Domain-Driven Design registry — all data in JSON
│   ├── characters/              # One .json per character (9 files, each self-contained)
│   │   ├── sasha.json
│   │   ├── trevor.json
│   │   ├── neil.json
│   │   ├── lynx.json
│   │   ├── steve.json
│   │   ├── enforcer.json
│   │   ├── cryptolocker.json
│   │   ├── syndicate.json
│   │   └── auditor.json
│   ├── scenes/                  # Scene-domain registries
│   │   ├── shots.json           # Shot templates with slot-based cast + vary blocks
│   │   ├── layouts.json         # Named stage layouts with character slot positions
│   │   └── animations.json      # Animation clip definitions
│   ├── render/                  # Render-domain registries
│   │   └── render_profiles.json # Camera, resolution, world, engine profiles
│   └── materials.json           # Pipeline-level GP material slot config
├── characters/                  # Per-character reference material + generated .blend
│   └── {name}/
│       ├── character_spec.md    # Design target: proportions, wardrobe, expressions
│       ├── front.jpeg           # Reference turnaround (front/side/back/silhouette)
│       └── {name}.blend         # Generated character file (gitignored)
├── library/                     # Generated template .blend files (gitignored)
├── scenes/                      # Assembled scene .blend files (gitignored)
├── renders/                     # Rendered PNG frame sequences (gitignored)
├── pipeline/                    # All Python — generators, assemblers, renderers
└── tests/                       # pytest suite — pure Python, no Blender required
```

## DDD Registry Structure

Each character JSON under `registry/characters/` is the **single source of truth** for that character. Nothing is shared via external lookup tables — all geometry params, hair config, anatomy, and FX are inline in the character file.

Character JSON top-level keys:

| Key | Description |
|-----|-------------|
| `archetype` | `"humanoid"` or `"bot"` |
| `faction` | `"crew"` or `"corp"` |
| `anatomy` | Head count, build variant, face dimensions |
| `skin` | Skin tone hex |
| `hair` | Mode + all geometry params inline |
| `colors` | GP material slot overrides (hex) |
| `accessories` | List of accessory configs |
| `fx` | Signature FX list with attach-point + size |
| `looks` / `costumes` | Per-look color overrides and pieces |

Hair modes:
- `"none"` — no hair layer
- `"procedural"` — GP strokes drawn from inline params (`cap_top_z`, `strand_count`, etc.)
- `"library"` — appends a named asset from `library/hair_library.blend`

FX attach points (defined in `pipeline/character/domain/body/geometry.py`):
`chest_left`, `chest_right`, `chest`, `torso_front`, `face_centre`, `forearm_left`, `forearm_right`, `body_centre`

## Pipeline Layers

The pipeline runs in three phases with independent entry points:

### Phase 1 — Blender Extension Operators (bpy)

Interactive operators registered into Blender's UI via `pipeline/__init__.py`. Used for one-off tasks during development.

```
pipeline/__init__.py          # register() / unregister() all operator classes
pipeline/operators.py         # PipelineModalOperator base class
pipeline/context.py           # bpy.data / bpy.context helpers
pipeline/handlers.py          # bpy.app.handlers event listeners
pipeline/boolean_tools.py     # apply_booleans, create_proxy
pipeline/greebling.py         # greebify algorithm
pipeline/uv_tools.py          # smart_unwrap_selected
pipeline/modeling_operators.py
pipeline/rigging.py           # build_bone_chain, add_ik_constraint
pipeline/drivers.py           # add_driver
pipeline/rigging_operators.py
pipeline/fcurves.py           # insert_keyframes_safe
pipeline/camera_rig.py        # build_camera_rig, add_dolly_zoom
pipeline/animation_operators.py
pipeline/asset_library.py     # mark_asset, clear_asset
pipeline/asset_operators.py
pipeline/kitsu.py             # Gazu SDK integration
pipeline/shot_utils.py        # shot filename helpers
pipeline/shot_builder.py      # build_shot_collections, link_asset
pipeline/shot_operators.py
pipeline/shading.py           # create_pbr_shader
pipeline/render_utils.py      # set_render_settings, build_render_command
pipeline/render_operators.py
pipeline/character_library.py # Registry I/O, palette constants, camera helpers
pipeline/character_operators.py
```

### Phase 2 — Procedural GP Character Generation (headless)

Headless scripts that generate and assemble Grease Pencil characters from `registry/characters/`. All geometry is drawn procedurally — no hand-authored meshes.

Domain-layer modules under `pipeline/character/`:

```
pipeline/character/
  domain/
    body/
      geometry.py           # compute_landmarks() — all body proportions + attach points
    character_schema.py     # Schema validation for character registry entries
  application/
    anatomy_profiles.py     # resolve_anatomy() — build variant → anatomy dict
  infrastructure/
    registry_loader.py      # Registry class: loads registry/characters/*.json
    character_library.py    # load_registry(), palette constants
    gen_humanoid_template.py # Builds library/humanoid_template.blend
    assemble_characters.py  # Main assembler: template → per-character .blend
```

GP utility modules under `pipeline/gp/`:

```
pipeline/gp/
  infrastructure/
    gp_utils.py             # make_gp_material, add_polyline_stroke, add_rect_stroke,
                            # propagate_fill_colors, hex_to_rgba
    stroke_variants.py      # Hair and accessory attachment
  application/
    draw_registry.py        # draw_look() — dispatches costume piece drawers
    costume_pieces.py       # Costume piece drawers (blazer, trousers, shoes, …)
    bot_pieces.py           # Bot-specific piece drawers
```

Top-level pipeline entry points:

```
pipeline/character/infrastructure/gen_humanoid_template.py  # builds library/humanoid_template.blend
pipeline/gen_bot_template.py       # CLI wrapper → builds library/bot_template.blend
pipeline/gen_library.py            # Shared GP library
pipeline/gen_hair_library.py       # Hair style geometry library
pipeline/gen_props_library.py      # Props geometry library
pipeline/character/infrastructure/assemble_characters.py    # per-character .blend files
pipeline/render/infrastructure/render_batch.py           # Headless renderer: turnarounds + silhouettes + emotions
pipeline/build_all.py              # Full pipeline runner (all steps in order)
```

### Phase 3 — Scene Assembly + Rendering (headless)

Assembles characters into scene layouts and renders final output.

```
pipeline/scene/application/shot_expander.py         # Expands shot templates into concrete shot dicts (pure Python)
pipeline/scene_builder.py         # Places characters in layout slots, sets cameras
pipeline/gen_animation_clips.py   # Generates animation_library.blend from animations.json
pipeline/render/infrastructure/render_scenes.py         # Renders assembled scenes to output/
pipeline/inspect_scenes.py        # Sanity-checks assembled scene .blend files
pipeline/validate_animation.py    # Validates animation clip presence in scenes
```

### Quality + Validation Tools

```
pipeline/asset/infrastructure/validate_blend_colors.py # Checks GP material colors against registry targets
pipeline/validate_colors.py       # Color accuracy helpers
pipeline/iterate_quality.py       # Semi-automated build → render → score loop
pipeline/analyze_iteration.py     # Parses iterate_quality JSON reports
```

## Registration Lifecycle (Phase 1 operators)

`pipeline/__init__.py` defines a `_classes` tuple of every `bpy.types.Operator` subclass. Blender calls `register()` on install/enable and `unregister()` on disable.

```python
_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    # … all concrete operators …
)

def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()

def unregister():
    handlers.unregister()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
```

## GP Fill Rendering (GP v3)

Blender 5.1 uses GP v3 (`bpy.data.grease_pencils`, object type `GREASEPENCIL`). Fill colors are set on the material:

- `mat.grease_pencil.fill_color = (r, g, b, a)` — sets the material's fill color (linear space)
- `stroke.fill_id = 1` — marks a stroke as filled (0 = no fill)
- `stroke.fill_color` — no-op in GP v3; use the material approach above

Color space: always `Standard` view transform — AgX crushes flat GP fills to near-black.

## Blender Import Paths

Inside Blender 5.1 (MCP or operator context):
```python
import bl_ext.user_default.scifi_pipeline.pipeline.character_library
```

Outside Blender (tests, headless scripts with `sys.path.insert`):
```python
from pipeline.character.domain.body.geometry import compute_landmarks
from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
```
