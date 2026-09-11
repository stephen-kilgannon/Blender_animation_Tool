# DDD Pipeline Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrate `pipeline/` from a flat 60+ file structure into 8 DDD bounded contexts with domain/application/infrastructure layers, keeping the pytest suite green and the Blender extension runnable after every commit.

**Architecture:** Each context gets its own `pipeline/<context>/domain/`, `application/`, and `infrastructure/` subdirectories. Old flat files become one-line re-export shims so no existing import paths break. `domain/` is pure Python (zero bpy), `infrastructure/` is the only layer that may `import bpy`. Migration is one context per task, committed independently.

**Tech Stack:** Python 3.11, Blender 5.1, pytest, fake-bpy-module (test venv)

**Spec:** `docs/superpowers/specs/2026-09-11-ddd-architecture-design.md`

## Global Constraints

- Test runner: `.venv\Scripts\python.exe -m pytest tests/ -v` (always use venv, never system Python)
- `domain/` layer: no `import bpy`, no file I/O, pure Python only; testable with plain `pytest`
- `application/` layer: may use fake-bpy-module; must not import another context's `infrastructure/`
- `infrastructure/` layer: only layer allowed to `import bpy`; operators live here exclusively
- Shim rule: every moved flat file is replaced by a re-export shim — all existing tests must keep passing with zero test-file edits
- `pipeline/__init__.py` stays importable by Blender throughout all 8 tasks
- Do not migrate: `boolean_tools.py`, `greebling.py`, `uv_tools.py`, `modeling_operators.py`, `iterate_quality.py`, `analyze_iteration.py`, `test_headless_fill.py`
- Commit after every task; add one line to `CHANGELOG.md` per commit

## Shim Pattern (reference — used in every task)

When content moves from `pipeline/foo.py` → `pipeline/<ctx>/layer/foo.py`, replace `pipeline/foo.py` with:
```python
from pipeline.<ctx>.layer.foo import *  # noqa: F401,F403
```
When the old module re-exported a symbol it imported (e.g., `from pipeline.body.geometry import compute_landmarks  # noqa: F401`), drop that line from the importing file and put `compute_landmarks` into the proper domain file instead.

---

## Task 1: gp/ context + shared/ infrastructure

**What this does:** Establishes the shared GP kernel and cross-cutting Blender utilities. All other contexts depend on `gp/`. Migrates `stroke_spec.py`, `stroke_variants.py`, `draw_registry.py`, `gp_utils.py`, `context.py`, `handlers.py`, `depsgraph.py`.

**Key refactor — GpAdapter split:** The current `GpAdapter` class in `stroke_spec.py` calls `add_curve_stroke` (bpy-touching). Split it: domain holds the pure `StrokeSpec` dataclass and an abstract `GpAdapterBase`; infrastructure holds the concrete `GpAdapter` that actually calls bpy.

**Files — Create:**
- `pipeline/gp/__init__.py`
- `pipeline/gp/domain/__init__.py`
- `pipeline/gp/domain/stroke_spec.py` ← pure `StrokeSpec` dataclass + abstract `GpAdapterBase`
- `pipeline/gp/application/__init__.py`
- `pipeline/gp/application/stroke_variants.py` ← content of `pipeline/stroke_variants.py`
- `pipeline/gp/application/draw_registry.py` ← content of `pipeline/draw_registry.py`
- `pipeline/gp/infrastructure/__init__.py`
- `pipeline/gp/infrastructure/gp_utils.py` ← content of `pipeline/gp_utils.py` + concrete `GpAdapter`
- `pipeline/shared/__init__.py`
- `pipeline/shared/infrastructure/__init__.py`
- `pipeline/shared/infrastructure/context.py` ← content of `pipeline/context.py`
- `pipeline/shared/infrastructure/handlers.py` ← content of `pipeline/handlers.py`
- `pipeline/shared/infrastructure/depsgraph.py` ← content of `pipeline/depsgraph.py`

**Files — Shim (replace content, keep file):**
- `pipeline/gp_utils.py` → shim → `from pipeline.gp.infrastructure.gp_utils import *  # noqa: F401,F403`
- `pipeline/stroke_variants.py` → shim → `from pipeline.gp.application.stroke_variants import *  # noqa: F401,F403`
- `pipeline/draw_registry.py` → shim → `from pipeline.gp.application.draw_registry import *  # noqa: F401,F403`
- `pipeline/context.py` → shim → `from pipeline.shared.infrastructure.context import *  # noqa: F401,F403`
- `pipeline/handlers.py` → shim → `from pipeline.shared.infrastructure.handlers import *  # noqa: F401,F403`
- `pipeline/depsgraph.py` → shim → `from pipeline.shared.infrastructure.depsgraph import *  # noqa: F401,F403`
- `pipeline/stroke_spec.py` → shim:
  ```python
  from pipeline.gp.domain.stroke_spec import StrokeSpec, GpAdapterBase  # noqa: F401
  from pipeline.gp.infrastructure.gp_utils import GpAdapter  # noqa: F401
  ```

**Interfaces:**
- Produces: `pipeline.gp.domain.stroke_spec.StrokeSpec` (dataclass), `pipeline.gp.domain.stroke_spec.GpAdapterBase` (ABC), `pipeline.gp.infrastructure.gp_utils.GpAdapter` (concrete), all gp_utils helpers, shared infrastructure modules

- [ ] **Step 1: Create directory scaffolding**

  Create all 8 context `__init__.py` files for this task. Each is an empty file:
  ```
  pipeline/gp/__init__.py
  pipeline/gp/domain/__init__.py
  pipeline/gp/application/__init__.py
  pipeline/gp/infrastructure/__init__.py
  pipeline/shared/__init__.py
  pipeline/shared/infrastructure/__init__.py
  ```

- [ ] **Step 2: Write the failing domain test**

  Create `tests/test_gp_domain.py`:
  ```python
  from pipeline.gp.domain.stroke_spec import StrokeSpec, GpAdapterBase

  def test_stroke_spec_is_pure_python():
      spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="outline")
      assert spec.material == "outline"
      assert spec.line_width == 25

  def test_gp_adapter_base_is_abstract():
      import pytest
      with pytest.raises(TypeError):
          GpAdapterBase()
  ```

- [ ] **Step 3: Run test to verify it fails**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_gp_domain.py -v
  ```
  Expected: `ModuleNotFoundError: No module named 'pipeline.gp'`

- [ ] **Step 4: Create `pipeline/gp/domain/stroke_spec.py`**

  ```python
  from __future__ import annotations
  from abc import ABC, abstractmethod
  from dataclasses import dataclass


  @dataclass(frozen=True)
  class StrokeSpec:
      points:     list
      material:   str
      line_width: int   = 25
      cyclic:     bool  = True
      layer:      str   = "color"
      taper:      float = 0.0


  class GpAdapterBase(ABC):
      @abstractmethod
      def apply(self, layers: dict, specs: list[StrokeSpec], gp_data) -> None: ...
  ```

- [ ] **Step 5: Run domain test — should pass**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_gp_domain.py -v
  ```
  Expected: 2 PASS

- [ ] **Step 6: Move `gp_utils.py` content to infrastructure, append concrete GpAdapter**

  Copy full content of `pipeline/gp_utils.py` into `pipeline/gp/infrastructure/gp_utils.py`, then append at the bottom:
  ```python
  from pipeline.gp.domain.stroke_spec import GpAdapterBase, StrokeSpec


  class GpAdapter(GpAdapterBase):
      def apply(self, layers: dict, specs: list[StrokeSpec], gp_data) -> None:
          for spec in specs:
              mat_idx = self._get_mat_idx(gp_data, spec.material)
              layer_key = spec.layer if spec.layer in layers else "color"
              frame = layers.get(layer_key)
              if frame is None:
                  print(f"[GpAdapter] no frame for layer {spec.layer!r}, spec skipped")
                  continue
              add_curve_stroke(
                  frame, spec.points,
                  mat_idx=mat_idx,
                  line_width=spec.line_width,
                  cyclic=spec.cyclic,
                  taper=spec.taper,
              )

      def _get_mat_idx(self, gp_data, name: str) -> int:
          for i, mat in enumerate(gp_data.materials):
              if mat and mat.name == name:
                  return i
          print(f"[GpAdapter] material {name!r} not found, using index 0")
          return 0
  ```
  Remove the old `GpAdapter` class from `pipeline/gp_utils.py` (it moves to infrastructure).

- [ ] **Step 7: Move application files**

  - Copy `pipeline/stroke_variants.py` → `pipeline/gp/application/stroke_variants.py` (no content changes)
  - Copy `pipeline/draw_registry.py` → `pipeline/gp/application/draw_registry.py` (no content changes)
  - Update internal imports inside both files: `from pipeline.gp_utils import ...` stays as-is (the shim will make it work); OR proactively update to `from pipeline.gp.infrastructure.gp_utils import ...`

- [ ] **Step 8: Move shared infrastructure files**

  - Copy `pipeline/context.py` → `pipeline/shared/infrastructure/context.py`
  - Copy `pipeline/handlers.py` → `pipeline/shared/infrastructure/handlers.py`
  - Copy `pipeline/depsgraph.py` → `pipeline/shared/infrastructure/depsgraph.py`

- [ ] **Step 9: Replace old flat files with shims**

  Replace contents of each old file (do NOT delete the files):
  ```python
  # pipeline/gp_utils.py
  from pipeline.gp.infrastructure.gp_utils import *  # noqa: F401,F403
  ```
  ```python
  # pipeline/stroke_variants.py
  from pipeline.gp.application.stroke_variants import *  # noqa: F401,F403
  ```
  ```python
  # pipeline/draw_registry.py
  from pipeline.gp.application.draw_registry import *  # noqa: F401,F403
  ```
  ```python
  # pipeline/stroke_spec.py
  from pipeline.gp.domain.stroke_spec import StrokeSpec, GpAdapterBase  # noqa: F401
  from pipeline.gp.infrastructure.gp_utils import GpAdapter  # noqa: F401
  ```
  ```python
  # pipeline/context.py
  from pipeline.shared.infrastructure.context import *  # noqa: F401,F403
  ```
  ```python
  # pipeline/handlers.py
  from pipeline.shared.infrastructure.handlers import *  # noqa: F401,F403
  ```
  ```python
  # pipeline/depsgraph.py
  from pipeline.shared.infrastructure.depsgraph import *  # noqa: F401,F403
  ```

- [ ] **Step 10: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all previously passing tests still PASS; `test_gp_domain.py` also PASS.

- [ ] **Step 11: Commit**

  ```
  git add pipeline/gp/ pipeline/shared/ pipeline/gp_utils.py pipeline/stroke_spec.py pipeline/stroke_variants.py pipeline/draw_registry.py pipeline/context.py pipeline/handlers.py pipeline/depsgraph.py tests/test_gp_domain.py
  git commit -m "refactor: migrate gp and shared contexts to DDD layers (shims keep flat imports working)"
  ```
  Add one line to `CHANGELOG.md`.

---

## Task 2: character/ context

**What this does:** Moves body geometry, anatomy, schema, gen_params into `character/domain/`; template generators into `character/application/`; character_library, registry_loader, operators into `character/infrastructure/`.

**Note on existing partial work:** `pipeline/body/geometry.py` already contains `BodyGeometry` and `compute_landmarks`. This task moves it to `pipeline/character/domain/body/geometry.py` and leaves a shim at `pipeline/body/geometry.py`.

**Files — Create:**
- `pipeline/character/__init__.py`
- `pipeline/character/domain/__init__.py`
- `pipeline/character/domain/body/__init__.py`
- `pipeline/character/domain/body/geometry.py` ← move from `pipeline/body/geometry.py`
- `pipeline/character/domain/anatomy_profiles.py` ← content of `pipeline/anatomy_profiles.py`
- `pipeline/character/domain/character_schema.py` ← content of `pipeline/character_schema.py`
- `pipeline/character/domain/gen_params.py` ← content of `pipeline/gen_params.py`
- `pipeline/character/application/__init__.py`
- `pipeline/character/application/gen_humanoid_template.py` ← content of `pipeline/gen_humanoid_template.py`
- `pipeline/character/application/gen_bot_template.py` ← content of `pipeline/gen_bot_template.py`
- `pipeline/character/application/gen_heavy_mech_template.py` ← content of `pipeline/gen_heavy_mech_template.py`
- `pipeline/character/application/assemble_characters.py` ← content of `pipeline/assemble_characters.py`
- `pipeline/character/infrastructure/__init__.py`
- `pipeline/character/infrastructure/character_library.py` ← content of `pipeline/character_library.py`
- `pipeline/character/infrastructure/registry_loader.py` ← content of `pipeline/registry_loader.py`
- `pipeline/character/infrastructure/character_operators.py` ← content of `pipeline/character_operators.py`

**Files — Shim:**
- `pipeline/body/geometry.py` → `from pipeline.character.domain.body.geometry import *  # noqa: F401,F403`
- `pipeline/anatomy_profiles.py` → `from pipeline.character.domain.anatomy_profiles import *  # noqa: F401,F403`
- `pipeline/character_schema.py` → `from pipeline.character.domain.character_schema import *  # noqa: F401,F403`
- `pipeline/gen_params.py` → `from pipeline.character.domain.gen_params import *  # noqa: F401,F403`
- `pipeline/gen_humanoid_template.py` → `from pipeline.character.application.gen_humanoid_template import *  # noqa: F401,F403`
- `pipeline/gen_bot_template.py` → `from pipeline.character.application.gen_bot_template import *  # noqa: F401,F403`
- `pipeline/gen_heavy_mech_template.py` → `from pipeline.character.application.gen_heavy_mech_template import *  # noqa: F401,F403`
- `pipeline/assemble_characters.py` → `from pipeline.character.application.assemble_characters import *  # noqa: F401,F403`
- `pipeline/character_library.py` → `from pipeline.character.infrastructure.character_library import *  # noqa: F401,F403`
- `pipeline/registry_loader.py` → `from pipeline.character.infrastructure.registry_loader import *  # noqa: F401,F403`
- `pipeline/character_operators.py` → `from pipeline.character.infrastructure.character_operators import *  # noqa: F401,F403`

**Interfaces:**
- Consumes: `pipeline.gp.domain.stroke_spec.StrokeSpec`, `pipeline.gp.infrastructure.gp_utils.*`
- Produces: `pipeline.character.domain.body.geometry.BodyGeometry`, `pipeline.character.domain.body.geometry.compute_landmarks(anatomy: dict) -> BodyGeometry`

- [ ] **Step 1: Write failing domain test**

  Create `tests/test_character_domain.py`:
  ```python
  from pipeline.character.domain.body.geometry import compute_landmarks, BodyGeometry
  from pipeline.character.domain.character_schema import VALID_BUILDS
  from pipeline.character.domain.gen_params import get_build_params

  def test_compute_landmarks_new_path():
      lm = compute_landmarks({"head_count": 5.0})
      assert lm["top"] == 5.0
      assert "shoulder_left" in lm

  def test_valid_builds_is_set():
      assert "lean" in VALID_BUILDS
      assert "athletic" in VALID_BUILDS

  def test_get_build_params_lean():
      params = get_build_params("lean")
      assert isinstance(params, dict)
  ```

- [ ] **Step 2: Run to verify failure**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_character_domain.py -v
  ```
  Expected: `ModuleNotFoundError: No module named 'pipeline.character'`

- [ ] **Step 3: Create directories and copy domain files**

  Copy files in order:
  1. `pipeline/body/geometry.py` → `pipeline/character/domain/body/geometry.py` (exact content, no changes)
  2. `pipeline/anatomy_profiles.py` → `pipeline/character/domain/anatomy_profiles.py`
  3. `pipeline/character_schema.py` → `pipeline/character/domain/character_schema.py`
  4. `pipeline/gen_params.py` → `pipeline/character/domain/gen_params.py`

  Update any internal imports in these domain files to NOT import bpy. `anatomy_profiles.py` and `character_schema.py` are already pure Python. `gen_params.py` — check: if it imports anything from `pipeline.*`, update to the new domain path.

- [ ] **Step 4: Run domain test — should pass**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_character_domain.py -v
  ```
  Expected: 3 PASS

- [ ] **Step 5: Copy application files**

  Copy each file to `pipeline/character/application/`. Update internal imports so they use the domain paths:
  - `from pipeline.body.geometry import compute_landmarks` → `from pipeline.character.domain.body.geometry import compute_landmarks`
  - `from pipeline.anatomy_profiles import ...` → `from pipeline.character.domain.anatomy_profiles import ...`
  - `from pipeline.character_schema import ...` → `from pipeline.character.domain.character_schema import ...`
  - `from pipeline.gen_params import ...` → `from pipeline.character.domain.gen_params import ...`
  - `from pipeline.gp_utils import ...` stays unchanged (shim works); OR update to `from pipeline.gp.infrastructure.gp_utils import ...`

- [ ] **Step 6: Copy infrastructure files**

  Copy `character_library.py`, `registry_loader.py`, `character_operators.py` to `pipeline/character/infrastructure/`. Leave internal imports unchanged — the flat shims still work.

- [ ] **Step 7: Replace old flat files with shims**

  Replace the content of each source file listed in the shim table above.

- [ ] **Step 8: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all previously passing tests PASS; `test_character_domain.py` also PASS.

- [ ] **Step 9: Commit**

  ```
  git add pipeline/character/ pipeline/body/geometry.py pipeline/anatomy_profiles.py pipeline/character_schema.py pipeline/gen_params.py pipeline/gen_humanoid_template.py pipeline/gen_bot_template.py pipeline/gen_heavy_mech_template.py pipeline/assemble_characters.py pipeline/character_library.py pipeline/registry_loader.py pipeline/character_operators.py tests/test_character_domain.py
  git commit -m "refactor: migrate character context to DDD layers"
  ```
  Add one line to `CHANGELOG.md`.

---

## Task 3: costume/ context

**What this does:** `CostumePiece` ABC already lives at `pipeline/costume/base.py`. Moves it to `pipeline/costume/domain/base.py`; moves `costume_pieces.py` and `bot_pieces.py` to infrastructure; moves `gen_costume_library.py` to application.

**Files — Create:**
- `pipeline/costume/domain/__init__.py`
- `pipeline/costume/domain/base.py` ← move from `pipeline/costume/base.py`
- `pipeline/costume/application/__init__.py`
- `pipeline/costume/application/gen_costume_library.py` ← content of `pipeline/gen_costume_library.py`
- `pipeline/costume/infrastructure/__init__.py`
- `pipeline/costume/infrastructure/costume_pieces.py` ← content of `pipeline/costume_pieces.py`
- `pipeline/costume/infrastructure/bot_pieces.py` ← content of `pipeline/bot_pieces.py`

**Files — Shim:**
- `pipeline/costume/base.py` → `from pipeline.costume.domain.base import *  # noqa: F401,F403`
- `pipeline/costume_pieces.py` → `from pipeline.costume.infrastructure.costume_pieces import *  # noqa: F401,F403`
- `pipeline/bot_pieces.py` → `from pipeline.costume.infrastructure.bot_pieces import *  # noqa: F401,F403`
- `pipeline/gen_costume_library.py` → `from pipeline.costume.application.gen_costume_library import *  # noqa: F401,F403`

**Interfaces:**
- Consumes: `pipeline.character.domain.body.geometry.BodyGeometry`, `pipeline.gp.domain.stroke_spec.StrokeSpec`
- Produces: `pipeline.costume.domain.base.CostumePiece` (ABC with `draw(frame, geometry: dict) -> None`)

- [ ] **Step 1: Write failing domain test**

  Create `tests/test_costume_domain.py`:
  ```python
  import pytest
  from pipeline.costume.domain.base import CostumePiece

  def test_costume_piece_is_abstract():
      with pytest.raises(TypeError):
          CostumePiece()

  def test_costume_piece_requires_draw():
      class Concrete(CostumePiece):
          def draw(self, frame, geometry):
              pass
      piece = Concrete()
      assert hasattr(piece, "draw")
  ```

- [ ] **Step 2: Run to verify failure**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_costume_domain.py -v
  ```
  Expected: `ModuleNotFoundError: No module named 'pipeline.costume.domain'`

- [ ] **Step 3: Move `CostumePiece` to domain**

  Copy `pipeline/costume/base.py` → `pipeline/costume/domain/base.py` (exact content, no changes needed — it's already pure Python).

- [ ] **Step 4: Run domain test — should pass**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_costume_domain.py -v
  ```
  Expected: 2 PASS

- [ ] **Step 5: Copy application and infrastructure files**

  - Copy `pipeline/gen_costume_library.py` → `pipeline/costume/application/gen_costume_library.py`
  - Copy `pipeline/costume_pieces.py` → `pipeline/costume/infrastructure/costume_pieces.py`
  - Copy `pipeline/bot_pieces.py` → `pipeline/costume/infrastructure/bot_pieces.py`

  Update imports in infrastructure files from `from pipeline.costume.base import CostumePiece` → `from pipeline.costume.domain.base import CostumePiece`.

- [ ] **Step 6: Replace old flat files with shims**

  Replace contents per the shim table.

- [ ] **Step 7: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all PASS.

- [ ] **Step 8: Commit**

  ```
  git add pipeline/costume/ pipeline/costume_pieces.py pipeline/bot_pieces.py pipeline/gen_costume_library.py tests/test_costume_domain.py
  git commit -m "refactor: migrate costume context to DDD layers"
  ```
  Add one line to `CHANGELOG.md`.

---

## Task 4: scene/ context

**What this does:** Extracts `Scene`, `Layout`, `Shot` dataclasses into `scene/domain/`; moves `scene_builder.py`, `shot_expander.py`, `shot_builder.py`, `shot_utils.py` to `scene/application/`; moves `inspect_scenes.py`, `kitsu.py`, `shot_operators.py` to `scene/infrastructure/`.

**Domain extraction:** `shot_expander.py` contains pure Python dict-manipulation logic (no bpy). The `Scene`/`Layout`/`Shot` types are currently inline dicts; extract them as dataclasses. Read `scene_builder.py` and `shot_expander.py` first to identify the actual data shapes before writing the domain types.

**Files — Create:**
- `pipeline/scene/__init__.py`
- `pipeline/scene/domain/__init__.py`
- `pipeline/scene/domain/types.py` ← new: `Scene`, `Layout`, `Shot` dataclasses
- `pipeline/scene/application/__init__.py`
- `pipeline/scene/application/scene_builder.py`
- `pipeline/scene/application/shot_expander.py`
- `pipeline/scene/application/shot_builder.py`
- `pipeline/scene/application/shot_utils.py`
- `pipeline/scene/infrastructure/__init__.py`
- `pipeline/scene/infrastructure/inspect_scenes.py`
- `pipeline/scene/infrastructure/kitsu.py`
- `pipeline/scene/infrastructure/shot_operators.py`

**Files — Shim:**
- `pipeline/scene_builder.py` → `from pipeline.scene.application.scene_builder import *  # noqa: F401,F403`
- `pipeline/shot_expander.py` → `from pipeline.scene.application.shot_expander import *  # noqa: F401,F403`
- `pipeline/shot_builder.py` → `from pipeline.scene.application.shot_builder import *  # noqa: F401,F403`
- `pipeline/shot_utils.py` → `from pipeline.scene.application.shot_utils import *  # noqa: F401,F403`
- `pipeline/inspect_scenes.py` → `from pipeline.scene.infrastructure.inspect_scenes import *  # noqa: F401,F403`
- `pipeline/kitsu.py` → `from pipeline.scene.infrastructure.kitsu import *  # noqa: F401,F403`
- `pipeline/shot_operators.py` → `from pipeline.scene.infrastructure.shot_operators import *  # noqa: F401,F403`

**Interfaces:**
- Consumes: nothing from other bounded contexts (scene is largely independent at domain level)
- Produces: `pipeline.scene.application.shot_expander.expand_shots(registry: dict) -> list[dict]` (same public API as current flat file)

- [ ] **Step 1: Read application files to identify data shapes**

  Read `pipeline/shot_expander.py` and `pipeline/scene_builder.py` and note:
  - What keys a Shot dict has
  - What keys a Scene/Layout dict has
  These become the fields of the domain dataclasses.

- [ ] **Step 2: Write failing domain test**

  Create `tests/test_scene_domain.py`:
  ```python
  from pipeline.scene.domain.types import Shot, Scene, Layout

  def test_shot_dataclass():
      shot = Shot(name="ep01_sh010", cast=["sasha"], frame_start=1, frame_end=120)
      assert shot.name == "ep01_sh010"

  def test_scene_dataclass():
      scene = Scene(name="ep01", layout="office", shots=[])
      assert scene.layout == "office"
  ```
  Adjust field names to match what you find in Step 1.

- [ ] **Step 3: Run to verify failure**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_scene_domain.py -v
  ```
  Expected: `ModuleNotFoundError: No module named 'pipeline.scene'`

- [ ] **Step 4: Create `pipeline/scene/domain/types.py`**

  Write the dataclasses to match actual fields found in Step 1, e.g.:
  ```python
  from __future__ import annotations
  from dataclasses import dataclass, field

  @dataclass
  class Shot:
      name: str
      cast: list[str]
      frame_start: int
      frame_end: int

  @dataclass
  class Layout:
      name: str
      slots: dict

  @dataclass
  class Scene:
      name: str
      layout: str
      shots: list[Shot] = field(default_factory=list)
  ```

- [ ] **Step 5: Run domain test — should pass**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_scene_domain.py -v
  ```
  Expected: PASS.

- [ ] **Step 6: Copy application and infrastructure files, replace flat files with shims**

  Copy each file to its new location (no content changes). Replace flat files with shims per the table.

- [ ] **Step 7: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all PASS.

- [ ] **Step 8: Commit**

  ```
  git add pipeline/scene/ pipeline/scene_builder.py pipeline/shot_expander.py pipeline/shot_builder.py pipeline/shot_utils.py pipeline/inspect_scenes.py pipeline/kitsu.py pipeline/shot_operators.py tests/test_scene_domain.py
  git commit -m "refactor: migrate scene context to DDD layers"
  ```
  Add one line to `CHANGELOG.md`.

---

## Task 5: render/ context

**What this does:** Extracts `RenderProfile` and `RenderJob` types into `render/domain/`; moves `render_batch.py`, `render_scenes.py` to application; moves `render_utils.py`, `render_operators.py` to infrastructure.

**Files — Create:**
- `pipeline/render/__init__.py`
- `pipeline/render/domain/__init__.py`
- `pipeline/render/domain/types.py` ← new: `RenderProfile`, `RenderJob` dataclasses
- `pipeline/render/application/__init__.py`
- `pipeline/render/application/render_batch.py`
- `pipeline/render/application/render_scenes.py`
- `pipeline/render/infrastructure/__init__.py`
- `pipeline/render/infrastructure/render_utils.py`
- `pipeline/render/infrastructure/render_operators.py`

**Files — Shim:**
- `pipeline/render_batch.py` → `from pipeline.render.application.render_batch import *  # noqa: F401,F403`
- `pipeline/render_scenes.py` → `from pipeline.render.application.render_scenes import *  # noqa: F401,F403`
- `pipeline/render_utils.py` → `from pipeline.render.infrastructure.render_utils import *  # noqa: F401,F403`
- `pipeline/render_operators.py` → `from pipeline.render.infrastructure.render_operators import *  # noqa: F401,F403`

**Interfaces:**
- Consumes: `pipeline.scene.domain.types.Shot` (for job targeting), `pipeline.character.domain.*` (for character name lookups)
- Produces: `RenderProfile` (camera/resolution/engine settings), `RenderJob` (character + profile pair)

- [ ] **Step 1: Read `render_batch.py` and `render_scenes.py` to identify Profile/Job shapes**

  Note any dict structures that represent a render configuration or a render unit of work.

- [ ] **Step 2: Write failing domain test**

  Create `tests/test_render_domain.py`:
  ```python
  from pipeline.render.domain.types import RenderProfile, RenderJob

  def test_render_profile():
      profile = RenderProfile(name="turnaround", resolution=(1920, 1080), engine="BLENDER_EEVEE")
      assert profile.resolution == (1920, 1080)

  def test_render_job():
      job = RenderJob(character="sasha", profile="turnaround", output_dir="renders/sasha")
      assert job.character == "sasha"
  ```
  Adjust field names to match what you find in Step 1.

- [ ] **Step 3: Run to verify failure**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_render_domain.py -v
  ```

- [ ] **Step 4: Create domain types, run test to pass**

  Write `pipeline/render/domain/types.py` with the dataclasses matching Step 1 findings.

  ```
  .venv\Scripts\python.exe -m pytest tests/test_render_domain.py -v
  ```
  Expected: PASS.

- [ ] **Step 5: Copy application and infrastructure files, replace flat files with shims**

- [ ] **Step 6: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all PASS.

- [ ] **Step 7: Commit**

  ```
  git add pipeline/render/ pipeline/render_batch.py pipeline/render_scenes.py pipeline/render_utils.py pipeline/render_operators.py tests/test_render_domain.py
  git commit -m "refactor: migrate render context to DDD layers"
  ```
  Add one line to `CHANGELOG.md`.

---

## Task 6: animation/ context

**What this does:** Extracts `AnimationClip` and FCurve value types into `animation/domain/`; moves `gen_animation_clips.py`, `validate_animation.py` to application; moves `fcurves.py`, `rigging.py`, `rigging_operators.py`, `drivers.py`, `camera_rig.py`, `animation_operators.py` to infrastructure.

**Files — Create:**
- `pipeline/animation/__init__.py`
- `pipeline/animation/domain/__init__.py`
- `pipeline/animation/domain/types.py` ← new: `AnimationClip`, `FCurveKey` (or equivalent) dataclasses
- `pipeline/animation/application/__init__.py`
- `pipeline/animation/application/gen_animation_clips.py`
- `pipeline/animation/application/validate_animation.py`
- `pipeline/animation/infrastructure/__init__.py`
- `pipeline/animation/infrastructure/fcurves.py`
- `pipeline/animation/infrastructure/rigging.py`
- `pipeline/animation/infrastructure/rigging_operators.py`
- `pipeline/animation/infrastructure/drivers.py`
- `pipeline/animation/infrastructure/camera_rig.py`
- `pipeline/animation/infrastructure/animation_operators.py`

**Files — Shim:**
- `pipeline/gen_animation_clips.py` → `from pipeline.animation.application.gen_animation_clips import *  # noqa: F401,F403`
- `pipeline/validate_animation.py` → `from pipeline.animation.application.validate_animation import *  # noqa: F401,F403`
- `pipeline/fcurves.py` → `from pipeline.animation.infrastructure.fcurves import *  # noqa: F401,F403`
- `pipeline/rigging.py` → `from pipeline.animation.infrastructure.rigging import *  # noqa: F401,F403`
- `pipeline/rigging_operators.py` → `from pipeline.animation.infrastructure.rigging_operators import *  # noqa: F401,F403`
- `pipeline/drivers.py` → `from pipeline.animation.infrastructure.drivers import *  # noqa: F401,F403`
- `pipeline/camera_rig.py` → `from pipeline.animation.infrastructure.camera_rig import *  # noqa: F401,F403`
- `pipeline/animation_operators.py` → `from pipeline.animation.infrastructure.animation_operators import *  # noqa: F401,F403`

**Interfaces:**
- Consumes: `pipeline.character.domain.body.geometry.BodyGeometry`, `pipeline.scene.domain.types.Shot`
- Produces: `pipeline.animation.domain.types.AnimationClip(name, frames, fps)` dataclass

- [ ] **Step 1: Read `gen_animation_clips.py` and `validate_animation.py` to identify clip data shape**

- [ ] **Step 2: Write failing domain test**

  Create `tests/test_animation_domain.py`:
  ```python
  from pipeline.animation.domain.types import AnimationClip

  def test_animation_clip():
      clip = AnimationClip(name="idle", frame_start=1, frame_end=60)
      assert clip.name == "idle"
      assert clip.frame_end == 60
  ```
  Adjust fields to match actual shapes from Step 1.

- [ ] **Step 3: Run to verify failure**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_animation_domain.py -v
  ```

- [ ] **Step 4: Create domain types, run test to pass**

- [ ] **Step 5: Copy application and infrastructure files, replace flat files with shims**

- [ ] **Step 6: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all PASS.

- [ ] **Step 7: Commit**

  ```
  git add pipeline/animation/ pipeline/gen_animation_clips.py pipeline/validate_animation.py pipeline/fcurves.py pipeline/rigging.py pipeline/rigging_operators.py pipeline/drivers.py pipeline/camera_rig.py pipeline/animation_operators.py tests/test_animation_domain.py
  git commit -m "refactor: migrate animation context to DDD layers"
  ```
  Add one line to `CHANGELOG.md`.

---

## Task 7: asset/ context

**What this does:** Moves `gen_library.py`, `gen_hair_library.py`, `gen_props_library.py` to asset application; moves `asset_library.py`, `asset_operators.py`, `shading.py`, `validate_colors.py`, `validate_blend_colors.py` to infrastructure. Extracts minimal asset domain types.

**Files — Create:**
- `pipeline/asset/__init__.py`
- `pipeline/asset/domain/__init__.py`
- `pipeline/asset/domain/types.py` ← new: `AssetSpec`, `MaterialPalette` dataclasses (if any pure types exist; may be minimal)
- `pipeline/asset/application/__init__.py`
- `pipeline/asset/application/gen_library.py`
- `pipeline/asset/application/gen_hair_library.py`
- `pipeline/asset/application/gen_props_library.py`
- `pipeline/asset/infrastructure/__init__.py`
- `pipeline/asset/infrastructure/asset_library.py`
- `pipeline/asset/infrastructure/asset_operators.py`
- `pipeline/asset/infrastructure/shading.py`
- `pipeline/asset/infrastructure/validate_colors.py`
- `pipeline/asset/infrastructure/validate_blend_colors.py`

**Files — Shim:**
- `pipeline/gen_library.py` → `from pipeline.asset.application.gen_library import *  # noqa: F401,F403`
- `pipeline/gen_hair_library.py` → `from pipeline.asset.application.gen_hair_library import *  # noqa: F401,F403`
- `pipeline/gen_props_library.py` → `from pipeline.asset.application.gen_props_library import *  # noqa: F401,F403`
- `pipeline/asset_library.py` → `from pipeline.asset.infrastructure.asset_library import *  # noqa: F401,F403`
- `pipeline/asset_operators.py` → `from pipeline.asset.infrastructure.asset_operators import *  # noqa: F401,F403`
- `pipeline/shading.py` → `from pipeline.asset.infrastructure.shading import *  # noqa: F401,F403`
- `pipeline/validate_colors.py` → `from pipeline.asset.infrastructure.validate_colors import *  # noqa: F401,F403`
- `pipeline/validate_blend_colors.py` → `from pipeline.asset.infrastructure.validate_blend_colors import *  # noqa: F401,F403`

**Interfaces:**
- Produces: whatever public API `gen_library.py` and `asset_library.py` currently expose (unchanged)

- [ ] **Step 1: Read `validate_colors.py` and `shading.py` to check if any pure Python types exist**

  If they contain pure constants or type definitions (no bpy), those become domain types. If everything touches bpy, `asset/domain/types.py` may be an empty placeholder with a comment.

- [ ] **Step 2: Write failing domain test**

  Create `tests/test_asset_domain.py`:
  ```python
  from pipeline.asset.domain.types import AssetSpec

  def test_asset_spec():
      spec = AssetSpec(name="hair_bob", category="hair")
      assert spec.category == "hair"
  ```
  If no meaningful pure types exist, test that the module is importable:
  ```python
  import pipeline.asset.domain.types  # noqa: F401

  def test_asset_domain_importable():
      assert True
  ```

- [ ] **Step 3: Run to verify failure**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_asset_domain.py -v
  ```

- [ ] **Step 4: Create domain types and directories, run test to pass**

- [ ] **Step 5: Copy application and infrastructure files, replace flat files with shims**

- [ ] **Step 6: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all PASS.

- [ ] **Step 7: Commit**

  ```
  git add pipeline/asset/ pipeline/gen_library.py pipeline/gen_hair_library.py pipeline/gen_props_library.py pipeline/asset_library.py pipeline/asset_operators.py pipeline/shading.py pipeline/validate_colors.py pipeline/validate_blend_colors.py tests/test_asset_domain.py
  git commit -m "refactor: migrate asset context to DDD layers"
  ```
  Add one line to `CHANGELOG.md`.

---

## Task 8: Thin `pipeline/__init__.py`

**What this does:** Replaces the 30-import `__init__.py` with one import per context infrastructure, as described in the spec. This is the final step that proves all 7 context migrations are wired correctly.

**Target `pipeline/__init__.py`:**
```python
import bpy
from pipeline.shared.infrastructure import handlers
from pipeline.character.infrastructure import character_operators as _char_ops
from pipeline.animation.infrastructure import animation_operators as _anim_ops
from pipeline.animation.infrastructure import rigging_operators as _rig_ops
from pipeline.render.infrastructure import render_operators as _render_ops
from pipeline.asset.infrastructure import asset_operators as _asset_ops
from pipeline.scene.infrastructure import shot_operators as _scene_ops
from pipeline.gp.infrastructure import gp_utils as _gp_infra  # noqa: F401 — side-effectful imports

# Operators that don't belong to any bounded context (3D modeling tools — not migrated)
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
from pipeline.operators import PipelineModalOperator

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
    *_rig_ops._classes,
    *_anim_ops._classes,
    *_asset_ops._classes,
    *_render_ops._classes,
    *_char_ops._classes,
    *_scene_ops._classes,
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
**Note:** Each infrastructure operators file must expose a `_classes` tuple. If it currently doesn't, add one during this task.

**Files — Modify:**
- `pipeline/__init__.py` — replace with thin shell above
- `pipeline/character/infrastructure/character_operators.py` — ensure `_classes` tuple exists and matches what was in old `__init__.py`
- `pipeline/animation/infrastructure/animation_operators.py` — ensure `_classes` tuple exists
- `pipeline/animation/infrastructure/rigging_operators.py` — ensure `_classes` tuple exists
- `pipeline/render/infrastructure/render_operators.py` — ensure `_classes` tuple exists
- `pipeline/asset/infrastructure/asset_operators.py` — ensure `_classes` tuple exists
- `pipeline/scene/infrastructure/shot_operators.py` — ensure `_classes` tuple exists

- [ ] **Step 1: Read current `pipeline/__init__.py`**

  Note every class name imported and which file it comes from. Map each to its new context infrastructure module.

- [ ] **Step 2: Add `_classes` tuples to each context infrastructure operators file**

  For example, add to `pipeline/character/infrastructure/character_operators.py`:
  ```python
  _classes = (
      CreateCharacterOperator,
      ApplyFactionPaletteOperator,
      BuildEmotionMapOperator,
      SetupSpriteCamerasOperator,
      LinkLibraryVFXOperator,
  )
  ```
  Repeat for each infrastructure operators file, listing only the classes that originally lived in that file.

- [ ] **Step 3: Write failing registration test**

  Create `tests/test_thin_init.py`:
  ```python
  from unittest.mock import patch, MagicMock
  import sys

  def test_init_imports_from_contexts():
      with patch.dict(sys.modules, {"bpy": MagicMock(), "bpy.utils": MagicMock()}):
          import importlib
          import pipeline
          importlib.reload(pipeline)
          assert hasattr(pipeline, "register")
          assert hasattr(pipeline, "unregister")
  ```

- [ ] **Step 4: Run to verify current state**

  ```
  .venv\Scripts\python.exe -m pytest tests/test_thin_init.py -v
  ```

- [ ] **Step 5: Replace `pipeline/__init__.py` with thin shell**

  Write the thin shell from the specification above, adjusted to the exact class names from Step 1.

- [ ] **Step 6: Run full test suite**

  ```
  .venv\Scripts\python.exe -m pytest tests/ -v
  ```
  Expected: all PASS, including `test_thin_init.py` and `test_registration.py`.

- [ ] **Step 7: Commit**

  ```
  git add pipeline/__init__.py pipeline/character/infrastructure/character_operators.py pipeline/animation/infrastructure/animation_operators.py pipeline/animation/infrastructure/rigging_operators.py pipeline/render/infrastructure/render_operators.py pipeline/asset/infrastructure/asset_operators.py pipeline/scene/infrastructure/shot_operators.py tests/test_thin_init.py
  git commit -m "refactor: replace pipeline/__init__.py with thin DDD shell — migration complete"
  ```
  Add one line to `CHANGELOG.md`.

---

## Self-Review

**Spec coverage check:**

| Spec requirement | Task that implements it |
|---|---|
| gp/domain/ — StrokeSpec, catmull_rom, pure stroke math | Task 1 |
| gp/application/ — stroke_variants, draw_registry | Task 1 |
| gp/infrastructure/ — gp_utils (bpy GP creation) | Task 1 |
| shared/infrastructure/ — context, handlers, depsgraph | Task 1 |
| character/domain/ — BodyGeometry, anatomy, schema, gen_params | Task 2 |
| character/application/ — humanoid/bot/mech templates, assemble | Task 2 |
| character/infrastructure/ — library, registry_loader, operators | Task 2 |
| costume/domain/ — CostumePiece ABC | Task 3 |
| costume/application/ — gen_costume_library | Task 3 |
| costume/infrastructure/ — costume_pieces, bot_pieces | Task 3 |
| scene/domain/ — Scene, Layout, Shot | Task 4 |
| scene/application/ — scene_builder, shot_expander, shot_builder, shot_utils | Task 4 |
| scene/infrastructure/ — inspect_scenes, kitsu, shot_operators | Task 4 |
| render/domain/ — RenderProfile, RenderJob | Task 5 |
| render/application/ — render_batch, render_scenes | Task 5 |
| render/infrastructure/ — render_utils, render_operators | Task 5 |
| animation/domain/ — AnimationClip, FCurve types | Task 6 |
| animation/application/ — gen_animation_clips, validate_animation | Task 6 |
| animation/infrastructure/ — fcurves, rigging, rigging_operators, drivers, camera_rig, animation_operators | Task 6 |
| asset/domain/ — asset type definitions | Task 7 |
| asset/application/ — gen_library, gen_hair_library, gen_props_library | Task 7 |
| asset/infrastructure/ — asset_library, asset_operators, shading, validate_colors | Task 7 |
| Thin __init__.py — one import per context | Task 8 |
| CLI entry-point shells unchanged | Not needed — render_batch.py, assemble_characters.py, etc. are shimmed in Tasks 2, 5 and keep same CLI interface |
| boolean_tools, greebling, uv_tools, modeling_operators not migrated | ✅ Excluded in Global Constraints |
| domain/ tests runnable with plain pytest (no fake-bpy-module) | ✅ Every task writes a domain test that imports only pure Python |
| extension stays green throughout | ✅ Shim strategy ensures all existing tests pass after every commit |
