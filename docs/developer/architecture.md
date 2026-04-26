# Architecture

## Repository Layout

```
scifi_pipeline/
├── blender_manifest.toml     # Extension metadata, wheels, permissions
├── characters/
│   ├── characters_registry.json  # Single source of truth: 9 characters × archetype/faction/palette
│   └── {name}/               # Per-character spec sheets and profiles
├── pipeline/
│   ├── __init__.py           # Register/unregister all operator classes
│   ├── context.py            # bpy.data / bpy.context helpers
│   ├── handlers.py           # bpy.app.handlers event listeners
│   ├── depsgraph.py          # Evaluated dependency graph utilities
│   ├── operators.py          # PipelineModalOperator base class
│   ├── boolean_tools.py      # apply_booleans, create_proxy
│   ├── greebling.py          # greebify algorithm
│   ├── uv_tools.py           # smart_unwrap_selected, find_overdense_objects
│   ├── modeling_operators.py # ApplyBooleansOperator, GreebifyOperator, SmartUnwrapOperator
│   ├── rigging.py            # build_bone_chain, add_ik_constraint
│   ├── drivers.py            # add_driver
│   ├── rigging_operators.py  # BuildBoneChainOperator, AddIKConstraintOperator, AddDriverOperator
│   ├── fcurves.py            # insert_keyframes_safe, insert_keyframes_bulk
│   ├── camera_rig.py         # build_camera_rig, add_dolly_zoom
│   ├── animation_operators.py# InsertKeyframesOperator, BuildCameraRigOperator, DollyZoomOperator
│   ├── asset_library.py      # mark_asset, clear_asset, discover_libraries
│   ├── asset_operators.py    # MarkAssetOperator, ClearAssetOperator
│   ├── kitsu.py              # connect, get_shots, update_task_status (Gazu SDK)
│   ├── shot_utils.py         # shot filename and path formatters
│   ├── shot_builder.py       # build_shot_collections, link_asset
│   ├── shot_operators.py     # BuildShotCollectionsOperator
│   ├── shading.py            # create_pbr_shader
│   ├── render_utils.py       # set_render_settings, build_render_command
│   ├── render_operators.py   # CreatePBRShaderOperator, SetRenderSettingsOperator
│   ├── character_library.py  # Registry I/O, palette constants, bpy scene helpers
│   └── character_operators.py# 5 character pipeline operators
└── tests/
    ├── conftest.py            # bpy + gazu mocks, autouse handler reset fixture
    └── test_*.py              # One test file per pipeline module
```

## Module Dependency Map

Each module imports only from its own layer. Logic modules have no inter-module dependencies; operators import from logic modules only.

```
bpy (Blender API)
 └── context.py, handlers.py, depsgraph.py, operators.py
      └── boolean_tools.py, greebling.py, uv_tools.py
           └── modeling_operators.py
      └── rigging.py, drivers.py
           └── rigging_operators.py
      └── fcurves.py, camera_rig.py
           └── animation_operators.py
      └── asset_library.py
           └── asset_operators.py
      └── kitsu.py (→ gazu SDK)
      └── shot_utils.py, shot_builder.py
           └── shot_operators.py
      └── shading.py, render_utils.py
           └── render_operators.py
      └── character_library.py  (→ characters_registry.json)
           └── character_operators.py
```

## Registration Lifecycle

`pipeline/__init__.py` defines a `_classes` tuple containing every `bpy.types.Operator` subclass in the extension. Blender calls `register()` on install/enable and `unregister()` on disable.

```python
# pipeline/__init__.py (simplified)

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    # ... 19 concrete operators ...
    LinkLibraryVFXOperator,
)

def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()   # attaches bpy.app.handlers listeners

def unregister():
    handlers.unregister() # detaches listeners before class removal
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
```

`handlers.register()` / `handlers.unregister()` append and remove the persistent event listeners defined in `pipeline/handlers.py`. Handlers are always detached before operator classes are unregistered to prevent dangling callbacks.
