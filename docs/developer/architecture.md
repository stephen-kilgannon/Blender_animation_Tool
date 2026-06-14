# Architecture

## Repository Layout

```
scifi_pipeline/
├── blender_manifest.toml        # Extension metadata, wheels, permissions
├── registry/                    # Single source of truth — all visual properties in JSON
│   ├── characters.json          # 9 characters: anatomy, face, hair, accessories, looks
│   ├── base_anatomy.json        # Base humanoid proportions + build/gender/face presets
│   ├── materials.json           # GP material slot definitions (fill/stroke colors)
│   ├── hair_styles.json         # Geometry params per hair style
│   ├── fx_types.json            # FX type geometry definitions
│   ├── pose_library.json        # Named stance definitions
│   ├── accessory_types.json     # Geometry params per accessory type
│   ├── shots.json               # Shot templates with slot-based cast + vary blocks
│   ├── layouts.json             # Named stage layouts with character slot positions
│   ├── render_profiles.json     # Camera, resolution, world, engine profiles
│   └── animations.json          # Animation clip definitions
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

Headless scripts that generate and assemble Grease Pencil characters from `registry/characters.json`. All geometry is drawn procedurally — no hand-authored meshes.

```
pipeline/registry_loader.py       # Registry class: resolve_anatomy, resolve_pose
pipeline/anatomy_profiles.py      # BASE_HUMANOID — head-count proportions
pipeline/gen_params.py            # Anatomical landmark computation
pipeline/gp_utils.py              # make_gp_material, add_polyline_stroke, add_rect_stroke,
                                  # propagate_fill_colors, hex_to_rgba
pipeline/stroke_spec.py           # StrokeSpec dataclass + GpAdapter
pipeline/stroke_variants.py       # Hair and accessory attachment
pipeline/costume_pieces.py        # Costume piece drawers (blazer, trousers, shoes, …)
pipeline/draw_registry.py         # draw_look() — dispatches costume piece drawers
pipeline/bot_pieces.py            # Bot-specific piece drawers
pipeline/character_schema.py      # Schema validation for registry character entries

pipeline/gen_humanoid_template.py # Builds library/humanoid_template.blend
pipeline/gen_bot_template.py      # Builds library/bot_template.blend
pipeline/gen_heavy_mech_template.py
pipeline/gen_library.py           # Shared GP library (shared materials/FX)
pipeline/gen_hair_library.py      # Hair style geometry library
pipeline/gen_props_library.py     # Props geometry library
pipeline/gen_costume_library.py   # Costume piece geometry library

pipeline/assemble_characters.py   # Main assembler: template → per-character .blend
pipeline/render_batch.py          # Headless renderer: turnarounds + silhouettes + emotions
pipeline/build_all.py             # Full pipeline runner (all steps in order)
```

### Phase 3 — Scene Assembly + Rendering (headless)

Assembles characters into scene layouts and renders final output.

```
pipeline/shot_expander.py         # Expands shot templates into concrete shot dicts (pure Python)
pipeline/scene_builder.py         # Places characters in layout slots, sets cameras
pipeline/gen_animation_clips.py   # Generates animation_library.blend from animations.json
pipeline/render_scenes.py         # Renders assembled scenes to output/
pipeline/inspect_scenes.py        # Sanity-checks assembled scene .blend files
pipeline/validate_animation.py    # Validates animation clip presence in scenes
```

### Quality + Validation Tools

```
pipeline/validate_blend_colors.py # Checks GP material colors against registry targets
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

Blender 5.1 uses GP v3 (`bpy.data.grease_pencils`, object type `GREASEPENCIL`). Fills are not controlled by `MaterialGPencilStyle.show_fill` (deprecated, no-op). Instead:

- `stroke.fill_id = 1` — marks stroke as filled (0 = no fill)
- `stroke.fill_color = (r, g, b, a)` — per-stroke fill RGBA in linear space

`gp_utils.propagate_fill_colors(gp_data)` reads `mat.grease_pencil.fill_color` (used as metadata store) and propagates values into per-stroke properties before saving. Called at end of `assemble_characters.py` before `save_as_mainfile`.

## Blender Import Paths

Inside Blender 5.1 (MCP or operator context):
```python
import bl_ext.user_default.scifi_pipeline.pipeline.character_library
```

Outside Blender (tests, headless scripts with `sys.path.insert`):
```python
from pipeline.gp_utils import hex_to_rgba
```
