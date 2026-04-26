# Asset Library Management Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build pipeline utilities for marking Blender objects as assets with catalog metadata, discovering registered asset library paths, and crawling blend-file asset catalogs without loading geometry — plus operator wrappers registered into the extension lifecycle.

**Architecture:** Pure logic in `pipeline/asset_library.py` (mark/clear asset metadata, library path discovery, blend-file asset crawling). Operator wrappers in `pipeline/asset_operators.py`. `asset_library.py` imports `bpy` for `bpy.data.libraries.load` and `bpy.context.preferences`. Tests use `patch.object` on the global bpy mock to avoid state bleed between tests.

**Tech Stack:** Python 3.14, Blender 5.0 bpy Asset API (`obj.asset_mark()`, `obj.asset_clear()`, `bpy.data.libraries.load(assets_only=True)`, `bpy.context.preferences.filepaths.asset_libraries`), `unittest.mock`, `pytest`

---

## File Map

| Path | Action | Responsibility |
|------|--------|----------------|
| `pipeline/asset_library.py` | Create | `mark_asset()`, `clear_asset()`, `get_library_paths()`, `list_assets_in_file()` |
| `tests/test_asset_library.py` | Create | 6 tests for asset_library.py |
| `pipeline/asset_operators.py` | Create | `MarkAssetOperator`, `ClearAssetOperator` |
| `tests/test_asset_operators.py` | Create | 4 tests for operators |
| `__init__.py` | Modify | Add 2 new operators to `_classes` |

**Final test count after all tasks:** 97 (87 existing + 6 + 4)

---

## Task 1: `pipeline/asset_library.py` — Asset Marking & Library Utilities

**Files:**
- Create: `pipeline/asset_library.py`
- Create: `tests/test_asset_library.py`

- [ ] **Step 1: Create `tests/test_asset_library.py`**

```python
import bpy
from unittest.mock import MagicMock, patch


def test_mark_asset_calls_asset_mark():
    from pipeline.asset_library import mark_asset
    obj = MagicMock()
    mark_asset(obj)
    obj.asset_mark.assert_called_once()


def test_mark_asset_sets_metadata():
    from pipeline.asset_library import mark_asset
    obj = MagicMock()
    mark_asset(obj, catalog="weapons/guns", description="Plasma rifle", author="TD1")
    assert obj.asset_data.catalog_id == "weapons/guns"
    assert obj.asset_data.description == "Plasma rifle"
    assert obj.asset_data.author == "TD1"


def test_mark_asset_adds_tags():
    from pipeline.asset_library import mark_asset
    obj = MagicMock()
    mark_asset(obj, tags=("sci-fi", "weapon"))
    assert obj.asset_data.tags.new.call_count == 2


def test_clear_asset_calls_asset_clear():
    from pipeline.asset_library import clear_asset
    obj = MagicMock()
    clear_asset(obj)
    obj.asset_clear.assert_called_once()


def test_get_library_paths_returns_name_and_path():
    from pipeline.asset_library import get_library_paths
    lib = MagicMock()
    lib.name = "SciFi Assets"
    lib.path = "/assets/scifi"
    with patch.object(bpy.context.preferences.filepaths, "asset_libraries", [lib]):
        result = get_library_paths()
    assert result == [{"name": "SciFi Assets", "path": "/assets/scifi"}]


def test_list_assets_in_file_returns_asset_tuples():
    from pipeline.asset_library import list_assets_in_file
    data_from = MagicMock()
    data_from.objects = ["Ship_Hull", "Engine_Pod"]
    data_from.materials = []
    data_from.node_groups = []
    data_from.actions = []
    ctx_mgr = MagicMock()
    ctx_mgr.__enter__ = MagicMock(return_value=(data_from, MagicMock()))
    ctx_mgr.__exit__ = MagicMock(return_value=False)
    with patch.object(bpy.data.libraries, "load", return_value=ctx_mgr):
        result = list_assets_in_file("starship.blend")
    assert result == [("objects", "Ship_Hull"), ("objects", "Engine_Pod")]
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_asset_library.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.asset_library'`

- [ ] **Step 3: Create `pipeline/asset_library.py`**

```python
import bpy

_CRAWL_DATA_TYPES = ("objects", "materials", "node_groups", "actions")


def mark_asset(obj, catalog="", description="", author="", tags=()):
    """
    Mark obj as a Blender asset and assign catalog metadata.

    obj must support asset_mark() — typically an Object, Material, or NodeTree.
    catalog: slash-separated path string matching the Asset Browser tree (e.g. "weapons/rifles").
    Returns the asset metadata object.
    """
    obj.asset_mark()
    obj.asset_data.catalog_id = catalog
    obj.asset_data.description = description
    obj.asset_data.author = author
    for tag in tags:
        obj.asset_data.tags.new(tag)
    return obj.asset_data


def clear_asset(obj):
    """Remove asset status from obj. After this call obj.asset_data is None."""
    obj.asset_clear()


def get_library_paths():
    """
    Return registered asset library dicts, each with 'name' and 'path' keys.

    Reads from Blender user preferences. Returns [] if no libraries are registered.
    """
    libs = bpy.context.preferences.filepaths.asset_libraries
    return [{"name": lib.name, "path": lib.path} for lib in libs]


def list_assets_in_file(filepath):
    """
    Crawl a blend-file for assets without loading full geometry.

    Uses assets_only=True so Blender reads only asset metadata headers, not mesh
    data — safe to call on large production files without memory overhead.
    Returns a list of (data_type, name) tuples across objects, materials,
    node_groups, and actions.
    """
    assets = []
    with bpy.data.libraries.load(filepath, assets_only=True) as (data_from, _):
        for data_type in _CRAWL_DATA_TYPES:
            for name in getattr(data_from, data_type, []):
                assets.append((data_type, name))
    return assets
```

- [ ] **Step 4: Run `tests/test_asset_library.py` — confirm 6/6 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_asset_library.py -v
```

Expected: 6 PASSED.

- [ ] **Step 5: Run full suite — confirm 93/93 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 93 PASSED (87 existing + 6 new).

- [ ] **Step 6: Commit**

```bash
git add pipeline/asset_library.py tests/test_asset_library.py
git commit -m "feat: add pipeline/asset_library.py with asset marking and library discovery"
```

---

## Task 2: `pipeline/asset_operators.py` — Operator Wrappers

**Files:**
- Create: `pipeline/asset_operators.py`
- Create: `tests/test_asset_operators.py`

- [ ] **Step 1: Create `tests/test_asset_operators.py`**

```python
from unittest.mock import MagicMock, patch


def test_mark_asset_operator_has_correct_bl_idname():
    from pipeline.asset_operators import MarkAssetOperator
    assert MarkAssetOperator.bl_idname == "pipeline.mark_asset"


def test_mark_asset_operator_cancels_if_no_active_object():
    from pipeline.asset_operators import MarkAssetOperator
    op = MarkAssetOperator()
    op.catalog = ""
    op.description = ""
    op.author = ""
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_clear_asset_operator_has_correct_bl_idname():
    from pipeline.asset_operators import ClearAssetOperator
    assert ClearAssetOperator.bl_idname == "pipeline.clear_asset"


def test_clear_asset_operator_cancels_if_no_active_object():
    from pipeline.asset_operators import ClearAssetOperator
    op = ClearAssetOperator()
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_asset_operators.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.asset_operators'`

- [ ] **Step 3: Create `pipeline/asset_operators.py`**

```python
import bpy
from pipeline.asset_library import mark_asset, clear_asset


class MarkAssetOperator(bpy.types.Operator):
    bl_idname = "pipeline.mark_asset"
    bl_label = "Mark Asset"
    bl_options = {"REGISTER", "UNDO"}

    catalog: bpy.props.StringProperty(name="Catalog", default="")
    description: bpy.props.StringProperty(name="Description", default="")
    author: bpy.props.StringProperty(name="Author", default="")

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        mark_asset(obj, catalog=self.catalog, description=self.description, author=self.author)
        self.report({"INFO"}, f"Marked {obj.name} as asset")
        return {"FINISHED"}


class ClearAssetOperator(bpy.types.Operator):
    bl_idname = "pipeline.clear_asset"
    bl_label = "Clear Asset"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        clear_asset(obj)
        self.report({"INFO"}, f"Cleared asset status from {obj.name}")
        return {"FINISHED"}
```

- [ ] **Step 4: Run `tests/test_asset_operators.py` — confirm 4/4 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_asset_operators.py -v
```

Expected: 4 PASSED.

- [ ] **Step 5: Run full suite — confirm 97/97 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 97 PASSED (93 + 4).

- [ ] **Step 6: Commit**

```bash
git add pipeline/asset_operators.py tests/test_asset_operators.py
git commit -m "feat: add pipeline/asset_operators.py with mark and clear asset operators"
```

---

## Task 3: Wire `__init__.py` — Add Two New Operators

**Files:**
- Modify: `__init__.py`

- [ ] **Step 1: Read current `__init__.py`**

It currently contains:

```python
import bpy
from pipeline import handlers
from pipeline.operators import PipelineModalOperator
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
from pipeline.rigging_operators import (
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
)
from pipeline.animation_operators import (
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
)

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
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

- [ ] **Step 2: Replace `__init__.py` entirely**

```python
import bpy
from pipeline import handlers
from pipeline.operators import PipelineModalOperator
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
from pipeline.rigging_operators import (
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
)
from pipeline.animation_operators import (
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
)
from pipeline.asset_operators import (
    MarkAssetOperator,
    ClearAssetOperator,
)

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
    MarkAssetOperator,
    ClearAssetOperator,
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

- [ ] **Step 3: Run full suite — confirm 97/97 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 97 PASSED. Add `--cache-clear` if stale imports cause failures.

- [ ] **Step 4: Run headless Blender smoke test**

```bash
"/c/Program Files/Blender Foundation/Blender 5.0/blender.exe" \
  --background \
  --python tests/blender_smoke_test.py 2>&1 | grep "\[SMOKE\]"
```

Expected:
```
[SMOKE] Blender version: 5.0.0
[SMOKE] PASS: scifi_pipeline is importable
[SMOKE] PASS: register() completed without error
[SMOKE] PASS: unregister() completed without error
[SMOKE] All checks passed.
```

- [ ] **Step 5: Commit**

```bash
git add __init__.py
git commit -m "feat: register mark and clear asset operators in extension lifecycle"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| Mark assets with catalog, description, author, searchable tags | Task 1 (`mark_asset`) |
| Clear/unmark asset status | Task 1 (`clear_asset`) |
| Discover registered asset library paths from preferences | Task 1 (`get_library_paths`) |
| Crawl blend-file for asset names without loading geometry (`assets_only=True`) | Task 1 (`list_assets_in_file`) |
| Operator wrappers for mark and clear | Task 2 (`asset_operators.py`) |
| Registered in extension lifecycle | Task 3 |

No gaps found.

**Placeholder scan:** No TBDs, no "add validation", no steps without code.

**Type consistency:**
- `mark_asset(obj, catalog, description, author, tags)` → asset_data — defined Task 1, called in Task 2 operator with `catalog=self.catalog, description=self.description, author=self.author` ✓
- `clear_asset(obj)` → None — defined Task 1, called in Task 2 operator ✓
- `get_library_paths()` → `list[dict]` — defined Task 1 ✓
- `list_assets_in_file(filepath)` → `list[tuple[str, str]]` — defined Task 1 ✓
- `MarkAssetOperator.bl_idname = "pipeline.mark_asset"` — set Task 2, verified Task 2 test ✓
- `ClearAssetOperator.bl_idname = "pipeline.clear_asset"` — set Task 2, verified Task 2 test ✓
- `_CRAWL_DATA_TYPES = ("objects", "materials", "node_groups", "actions")` — constant used only in `list_assets_in_file`, test only exercises "objects" path (others return `[]`) ✓
