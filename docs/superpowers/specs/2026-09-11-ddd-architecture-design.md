# DDD Architecture Design — Scifi Pipeline

**Date:** 2026-09-11
**Status:** Approved

## Problem

`pipeline/` is a flat directory of 60+ Python files with bloated responsibilities and shared concerns. Files reach across each other's domains, making changes expensive, bugs hard to locate, and tests dependent on fake-bpy-module even for pure logic.

## Goal

Reorganise `pipeline/` into Domain-Driven Design bounded contexts, each with three layers (domain / application / infrastructure), so that:

- Every context has one clear responsibility
- Pure domain logic is testable without Blender running
- Blender operators live in `infrastructure/` only
- The Blender extension continues to work unchanged

## Approach

Fine-grained bounded contexts (7 + shared), each with `domain/`, `application/`, `infrastructure/` layers. Migration is incremental — one context per session, the extension stays green throughout.

---

## Target Structure

```
pipeline/
  gp/                         # Shared GP kernel
    domain/                   # StrokeSpec, catmull_rom, pure stroke math
    application/              # stroke_variants.py, draw_registry.py
    infrastructure/           # gp_utils.py (bpy GP creation)
    __init__.py

  character/                  # Core domain: anatomy, geometry, assembly
    domain/                   # BodyGeometry, Anatomy, Character schema, gen_params
    application/              # gen_humanoid_template, gen_bot_template, assemble_characters
    infrastructure/           # character_library, registry_loader, character_operators
    __init__.py

  costume/                    # Costume pieces
    domain/                   # CostumePiece ABC, concrete piece classes
    application/              # gen_costume_library
    infrastructure/           # costume_pieces.py, bot_pieces.py (bpy drawing)
    __init__.py

  scene/                      # Scene assembly and shots
    domain/                   # Scene, Layout, Shot dataclasses
    application/              # scene_builder, shot_expander, shot_builder, shot_utils
    infrastructure/           # inspect_scenes, kitsu, scene operators
    __init__.py

  animation/                  # Animation clips and rigging
    domain/                   # AnimationClip, FCurve types
    application/              # gen_animation_clips, validate_animation
    infrastructure/           # fcurves, rigging, rigging_operators, drivers, camera_rig, animation_operators
    __init__.py

  render/                     # Rendering pipeline
    domain/                   # RenderProfile, RenderJob
    application/              # render_batch, render_scenes
    infrastructure/           # render_utils, render_operators
    __init__.py

  asset/                      # Asset library: hair, props, materials
    domain/                   # Asset types, material definitions
    application/              # gen_library, gen_hair_library, gen_props_library
    infrastructure/           # asset_library, asset_operators, shading, validate_colors
    __init__.py

  shared/                     # Cross-cutting Blender infrastructure
    infrastructure/           # context.py, handlers.py, depsgraph.py
    __init__.py

  # CLI entry-point shells (unchanged filenames, thin wrappers)
  gen_humanoid_template.py    # delegates to character/application/
  assemble_characters.py      # delegates to character/application/
  render_batch.py             # delegates to render/application/
  render_scenes.py            # delegates to render/application/
  build_all.py                # orchestrates all steps
  shot_expander.py            # delegates to scene/application/

  # Not migrated (3D modeling tools, not GP pipeline)
  boolean_tools.py
  greebling.py
  uv_tools.py
  modeling_operators.py

  __init__.py                 # Thin shell — one import per context infrastructure
```

---

## Layer Rules

Three rules, strictly followed:

1. **`domain/` imports nothing from `application/` or `infrastructure/`.**
   No `import bpy`. No file I/O. Pure Python only. Consequence: any `domain/` file is testable with plain `pytest` — no fake-bpy-module needed.

2. **`application/` imports from its own `domain/` and from other contexts' `domain/`.**
   It may import from `gp/` (shared kernel) at any layer. It must not import from another context's `infrastructure/`.

3. **`infrastructure/` is the only layer that imports `bpy`.**
   Operators, Blender data access, file I/O, and GP drawing calls all live here. It may import from its own `domain/` and `application/`, and from `gp/infrastructure/` for GP primitives.

**Dependency arrow:**
```
infrastructure/ → application/ → domain/
                        ↓
               gp/domain/ (importable by any layer of any context)
```

---

## Bounded Context Map

### gp/ — Shared GP Kernel

The shared kernel. All stroke drawing primitives live here. Every other context that draws GP strokes depends on `gp/domain/` or `gp/infrastructure/`.

| Layer | Files |
|-------|-------|
| domain/ | `stroke_spec.py` (StrokeSpec, GpAdapter interface), catmull_rom math, `add_polyline_stroke` (pure) |
| application/ | `stroke_variants.py`, `draw_registry.py` |
| infrastructure/ | `gp_utils.py` (bpy GP creation calls) |

### character/ — Core Domain

Body geometry, anatomy, template generation, and character assembly.

| Layer | Files |
|-------|-------|
| domain/ | `body/geometry.py` (BodyGeometry, compute_landmarks), `anatomy_profiles.py`, `character_schema.py`, `gen_params.py` |
| application/ | `gen_humanoid_template.py`, `gen_bot_template.py`, `gen_heavy_mech_template.py`, `assemble_characters.py` |
| infrastructure/ | `character_library.py`, `registry_loader.py`, `character_operators.py` |

### costume/ — Costume Pieces

Costume drawing. Depends on `character/domain/` for geometry and `gp/` for drawing primitives.

| Layer | Files |
|-------|-------|
| domain/ | `costume/base.py` (CostumePiece ABC), concrete StrokeSpec-based piece classes |
| application/ | `gen_costume_library.py` |
| infrastructure/ | `costume_pieces.py`, `bot_pieces.py` |

### scene/ — Scene Assembly

Scene building, shot expansion, Kitsu integration.

| Layer | Files |
|-------|-------|
| domain/ | Scene, Layout, Shot dataclasses |
| application/ | `scene_builder.py`, `shot_expander.py`, `shot_builder.py`, `shot_utils.py` |
| infrastructure/ | `inspect_scenes.py`, `kitsu.py`, scene operators |

### animation/ — Clips and Rigging

Animation clip generation, f-curves, rigging, camera rig.

| Layer | Files |
|-------|-------|
| domain/ | AnimationClip, FCurve value types |
| application/ | `gen_animation_clips.py`, `validate_animation.py` |
| infrastructure/ | `fcurves.py`, `rigging.py`, `rigging_operators.py`, `drivers.py`, `camera_rig.py`, `animation_operators.py` |

### render/ — Rendering Pipeline

Render batch and scene rendering.

| Layer | Files |
|-------|-------|
| domain/ | RenderProfile, RenderJob |
| application/ | `render_batch.py`, `render_scenes.py` |
| infrastructure/ | `render_utils.py`, `render_operators.py` |

### asset/ — Asset Library

Hair, props, materials, shading.

| Layer | Files |
|-------|-------|
| domain/ | Asset type definitions, material palette types |
| application/ | `gen_library.py`, `gen_hair_library.py`, `gen_props_library.py` |
| infrastructure/ | `asset_library.py`, `asset_operators.py`, `shading.py`, `validate_colors.py`, `validate_blend_colors.py` |

### shared/ — Cross-cutting Infrastructure

Blender session management. No domain layer — pure infrastructure.

| Layer | Files |
|-------|-------|
| infrastructure/ | `context.py`, `handlers.py`, `depsgraph.py` |

---

## `__init__.py` Migration Strategy

The Blender extension entry point currently has ~30 operator imports. After each context migration, its operators move to `<context>/infrastructure/operators.py` and `__init__.py` gains one line:

```python
from pipeline.<context>.infrastructure import operators as _<context>_ops
```

By migration 8, `__init__.py` is ~10 lines.

---

## Migration Order

| # | Context | Dependency reason |
|---|---------|------------------|
| 1 | **gp** | Shared kernel — migrate first so character and costume can depend on it |
| 2 | **character** | Core domain, `body/` already partially done |
| 3 | **costume** | Depends on character + gp |
| 4 | **scene** | Largely independent |
| 5 | **render** | Depends on scene + character |
| 6 | **animation** | Depends on character + scene |
| 7 | **asset** | Mostly independent |
| 8 | **modeling** | Leave flat or migrate last — not GP pipeline |

`shared/` infrastructure moves during migration 1 (gp), since context/handlers/depsgraph are cross-cutting.

---

## Testing Strategy

After each migration:

- `domain/` tests: plain `pytest`, no fake-bpy-module, no mocks
- `application/` tests: may use fake-bpy-module where needed
- `infrastructure/` tests: Blender headless or MCP-only; not in the pytest suite

---

## CLI Entry Points

These filenames and interfaces never change. Each becomes a thin shell:

```python
# pipeline/render_batch.py (after migration)
from pipeline.render.application.render_batch import main
if __name__ == "__main__":
    main()
```

`CLAUDE.md` build commands remain identical.

---

## What Does Not Move

- `boolean_tools.py`, `greebling.py`, `uv_tools.py`, `modeling_operators.py` — 3D modeling utilities, not the GP character pipeline. Leave flat unless a future session specifically targets them.
- `iterate_quality.py`, `analyze_iteration.py`, `test_headless_fill.py` — tooling scripts, not domain logic. Assess per-session.
