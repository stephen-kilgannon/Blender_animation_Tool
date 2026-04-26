# Kitsu Integration & Shot Builder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Kitsu/Gazu server wrapper for production tracking, pure-Python shot filename and path formatters, a scene collection builder that creates the standard `.anim`/`.fx`/`.lighting` hierarchy, an asset linker, and a Blender operator wrapper — all registered into the extension lifecycle.

**Architecture:** Kitsu logic lives in `pipeline/kitsu.py` (wraps gazu SDK, no bpy). Shot filename/path formatting lives in `pipeline/shot_utils.py` (no imports at all). Scene assembly lives in `pipeline/shot_builder.py` (imports bpy). Operator wrapper lives in `pipeline/shot_operators.py`. The gazu SDK is a third-party dependency; it must be added to `sys.modules` in `tests/conftest.py` as a MagicMock before any test can import `pipeline/kitsu.py`.

**Tech Stack:** Python 3.14, gazu Python SDK (mocked in tests), Blender 5.0 bpy (`bpy.data.collections.new`, `scene.collection.children.link`, `bpy.ops.wm.link`), `unittest.mock`, `pytest`

---

## File Map

| Path | Action | Responsibility |
|------|--------|----------------|
| `tests/conftest.py` | Modify | Add `gazu` MagicMock to `sys.modules` so `import gazu` works in tests |
| `pipeline/kitsu.py` | Create | `connect()`, `get_shots()`, `update_task_status()` — thin gazu wrappers |
| `tests/test_kitsu.py` | Create | 4 tests for kitsu.py |
| `pipeline/shot_utils.py` | Create | `build_shot_filename()`, `build_shot_path()` — pure string formatters |
| `tests/test_shot_utils.py` | Create | 4 tests for shot_utils.py |
| `pipeline/shot_builder.py` | Create | `build_shot_collections()`, `link_asset()` — bpy scene assembly |
| `tests/test_shot_builder.py` | Create | 4 tests for shot_builder.py |
| `pipeline/shot_operators.py` | Create | `BuildShotCollectionsOperator` |
| `tests/test_shot_operators.py` | Create | 2 tests for operators |
| `__init__.py` | Modify | Add `BuildShotCollectionsOperator` to `_classes` |

**Final test count after all tasks:** 111 (97 existing + 4 + 4 + 4 + 2)

---

## Task 1: Gazu mock + `pipeline/kitsu.py` — Kitsu Server Wrapper

**Files:**
- Modify: `tests/conftest.py`
- Create: `pipeline/kitsu.py`
- Create: `tests/test_kitsu.py`

`pipeline/kitsu.py` does `import gazu` at the top level. Without a gazu entry in `sys.modules`, every test that imports any module from `pipeline` that transitively imports `kitsu` would fail with `ModuleNotFoundError`. Adding the mock to conftest fixes this globally.

- [ ] **Step 1: Modify `tests/conftest.py` — add gazu mock**

Add two lines at the end of the existing `sys.modules` registration block (after line 37 `sys.modules["bpy.app.handlers"] = bpy_mock.app.handlers`):

```python
gazu_mock = MagicMock()
sys.modules["gazu"] = gazu_mock
```

Full file after modification:

```python
import sys
import pytest
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# Build the bpy mock *before* any test file imports pipeline modules.
# conftest.py is loaded by pytest before any test collection begins.
# ---------------------------------------------------------------------------

bpy_mock = MagicMock()

# bpy.types.Operator must be a real class so pipeline/operators.py can subclass it.
class _MockOperator:
    bl_idname = ""
    bl_label = ""
    bl_options: set = set()

    def report(self, level, message):
        pass

bpy_mock.types.Operator = _MockOperator

# bpy.app.handlers.persistent must be a pass-through decorator, not a MagicMock,
# so decorated handler functions remain callable Python functions.
bpy_mock.app.handlers.persistent = lambda f: f

# Handler lists must be real Python lists so append/remove work in tests.
bpy_mock.app.handlers.load_post = []
bpy_mock.app.handlers.save_pre = []
bpy_mock.app.handlers.render_complete = []

sys.modules["bpy"] = bpy_mock
sys.modules["bpy.props"] = MagicMock()
sys.modules["bpy.types"] = bpy_mock.types
sys.modules["bpy.utils"] = bpy_mock.utils
sys.modules["bpy.app"] = bpy_mock.app
sys.modules["bpy.app.handlers"] = bpy_mock.app.handlers

gazu_mock = MagicMock()
sys.modules["gazu"] = gazu_mock


@pytest.fixture(autouse=True)
def _reset_handler_lists():
    """Clear Blender handler lists before and after every test."""
    bpy_mock.app.handlers.load_post.clear()
    bpy_mock.app.handlers.save_pre.clear()
    bpy_mock.app.handlers.render_complete.clear()
    yield
    bpy_mock.app.handlers.load_post.clear()
    bpy_mock.app.handlers.save_pre.clear()
    bpy_mock.app.handlers.render_complete.clear()
```

- [ ] **Step 2: Run full suite — confirm all 97 still pass**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 97 PASSED. (Conftest change alone should not break anything.)

- [ ] **Step 3: Create `tests/test_kitsu.py`**

```python
from unittest.mock import patch


def test_connect_sets_host():
    from pipeline.kitsu import connect
    with patch("pipeline.kitsu.gazu") as mock_gazu:
        connect("http://kitsu.studio", "td@studio.com", "secret")
        mock_gazu.client.set_host.assert_called_once_with("http://kitsu.studio")


def test_connect_returns_login_result():
    from pipeline.kitsu import connect
    with patch("pipeline.kitsu.gazu") as mock_gazu:
        mock_gazu.log_in.return_value = {"login": True}
        result = connect("http://kitsu.studio", "td@studio.com", "secret")
        assert result == {"login": True}


def test_get_shots_returns_all_shots_for_project():
    from pipeline.kitsu import get_shots
    with patch("pipeline.kitsu.gazu") as mock_gazu:
        mock_gazu.shot.all_shots_for_project.return_value = [{"name": "sh010"}]
        result = get_shots("project-uuid")
        mock_gazu.shot.all_shots_for_project.assert_called_once_with("project-uuid")
        assert result == [{"name": "sh010"}]


def test_update_task_status_passes_status_id_to_update_task():
    from pipeline.kitsu import update_task_status
    with patch("pipeline.kitsu.gazu") as mock_gazu:
        mock_gazu.task.get_task_status_by_name.return_value = {"id": "status-uuid"}
        update_task_status("task-uuid", "Done")
        mock_gazu.task.update_task.assert_called_once_with(
            "task-uuid", {"task_status_id": "status-uuid"}
        )
```

- [ ] **Step 4: Run `tests/test_kitsu.py` — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_kitsu.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.kitsu'`

- [ ] **Step 5: Create `pipeline/kitsu.py`**

```python
import gazu


def connect(host, email, password):
    """
    Authenticate with a Kitsu server. Returns the logged-in user dict.

    Must be called before any other kitsu function in a session.
    """
    gazu.client.set_host(host)
    return gazu.log_in(email, password)


def get_shots(project_id):
    """Return all shots for project_id as a list of shot dicts."""
    return gazu.shot.all_shots_for_project(project_id)


def update_task_status(task_id, status_name):
    """
    Set task task_id to the named status.

    Looks up the status UUID by name first — Kitsu requires the UUID in the
    update payload, not the human-readable name.
    Returns the updated task dict.
    """
    status = gazu.task.get_task_status_by_name(status_name)
    return gazu.task.update_task(task_id, {"task_status_id": status["id"]})
```

- [ ] **Step 6: Run `tests/test_kitsu.py` — confirm 4/4 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_kitsu.py -v
```

Expected: 4 PASSED.

- [ ] **Step 7: Run full suite — confirm 101/101 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 101 PASSED (97 + 4).

- [ ] **Step 8: Commit**

```bash
git add tests/conftest.py pipeline/kitsu.py tests/test_kitsu.py
git commit -m "feat: add pipeline/kitsu.py with connect, get_shots, update_task_status"
```

---

## Task 2: `pipeline/shot_utils.py` — Shot Filename & Path Formatters

**Files:**
- Create: `pipeline/shot_utils.py`
- Create: `tests/test_shot_utils.py`

No imports required — pure string formatting.

- [ ] **Step 1: Create `tests/test_shot_utils.py`**

```python
def test_build_shot_filename_formats_correctly():
    from pipeline.shot_utils import build_shot_filename
    result = build_shot_filename("PRJ", "LYT", "ep01_sh010", "anim", 1)
    assert result == "PRJ-LYT-ep01_sh010-anim-v001.blend"


def test_build_shot_filename_zero_pads_version_to_three_digits():
    from pipeline.shot_utils import build_shot_filename
    assert "v007" in build_shot_filename("PRJ", "LYT", "ep01_sh010", "anim", 7)


def test_build_shot_filename_uses_provided_extension():
    from pipeline.shot_utils import build_shot_filename
    result = build_shot_filename("PRJ", "FX", "ep01_sh010", "sim", 3, ext="abc")
    assert result == "PRJ-FX-ep01_sh010-sim-v003.abc"


def test_build_shot_path_formats_correctly():
    from pipeline.shot_utils import build_shot_path
    result = build_shot_path("ep01", "sh010")
    assert result == "svn/pro/shots/ep01/sh010/sh010.blend"
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_shot_utils.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.shot_utils'`

- [ ] **Step 3: Create `pipeline/shot_utils.py`**

```python
def build_shot_filename(show_prefix, shot_type, name, task, version, ext="blend"):
    """
    Format a shot filename per studio naming convention.

    Example: build_shot_filename("PRJ", "LYT", "ep01_sh010", "anim", 1)
             → "PRJ-LYT-ep01_sh010-anim-v001.blend"
    """
    return f"{show_prefix}-{shot_type}-{name}-{task}-v{version:03d}.{ext}"


def build_shot_path(sequence, shot):
    """
    Return the standard SVN repository path for a shot blend-file.

    Example: build_shot_path("ep01", "sh010")
             → "svn/pro/shots/ep01/sh010/sh010.blend"
    """
    return f"svn/pro/shots/{sequence}/{shot}/{shot}.blend"
```

- [ ] **Step 4: Run `tests/test_shot_utils.py` — confirm 4/4 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_shot_utils.py -v
```

Expected: 4 PASSED.

- [ ] **Step 5: Run full suite — confirm 105/105 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 105 PASSED (101 + 4).

- [ ] **Step 6: Commit**

```bash
git add pipeline/shot_utils.py tests/test_shot_utils.py
git commit -m "feat: add pipeline/shot_utils.py with shot filename and path formatters"
```

---

## Task 3: `pipeline/shot_builder.py` — Scene Assembly Utilities

**Files:**
- Create: `pipeline/shot_builder.py`
- Create: `tests/test_shot_builder.py`

`shot_builder.py` imports `bpy`. Tests check behavior on local `scene` mocks (so call counts start at zero) and use `patch("pipeline.shot_builder.bpy")` when verifying calls on the global bpy mock.

- [ ] **Step 1: Create `tests/test_shot_builder.py`**

```python
from unittest.mock import MagicMock, patch


def test_build_shot_collections_links_three_collections_into_scene():
    from pipeline.shot_builder import build_shot_collections
    scene = MagicMock()
    build_shot_collections(scene)
    assert scene.collection.children.link.call_count == 3


def test_build_shot_collections_returns_scene():
    from pipeline.shot_builder import build_shot_collections
    scene = MagicMock()
    result = build_shot_collections(scene)
    assert result is scene


def test_link_asset_calls_wm_link_with_correct_args():
    from pipeline.shot_builder import link_asset
    with patch("pipeline.shot_builder.bpy") as mock_bpy:
        link_asset("starship.blend", "Object", "Ship_Hull")
        mock_bpy.ops.wm.link.assert_called_once_with(
            filepath="starship.blend",
            directory="starship.blend/Object/",
            filename="Ship_Hull",
        )


def test_link_asset_returns_name():
    from pipeline.shot_builder import link_asset
    with patch("pipeline.shot_builder.bpy"):
        result = link_asset("starship.blend", "Object", "Ship_Hull")
    assert result == "Ship_Hull"
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_shot_builder.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.shot_builder'`

- [ ] **Step 3: Create `pipeline/shot_builder.py`**

```python
import bpy

_SHOT_COLLECTIONS = (".anim", ".fx", ".lighting")


def build_shot_collections(scene):
    """
    Create the standard department collections in scene.

    .anim — animation output; .fx — simulation (links .anim); .lighting — final comp (links both).
    Collections are created unconditionally; calling this twice produces duplicates with
    Blender's automatic '.001' suffix — callers are responsible for not calling it twice.
    Returns scene.
    """
    for name in _SHOT_COLLECTIONS:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return scene


def link_asset(filepath, data_type, name):
    """
    Link a named data-block from a blend-file into the current scene.

    data_type: Blender data type directory string, e.g. "Object" or "Material".
    Returns name.
    """
    bpy.ops.wm.link(
        filepath=filepath,
        directory=f"{filepath}/{data_type}/",
        filename=name,
    )
    return name
```

- [ ] **Step 4: Run `tests/test_shot_builder.py` — confirm 4/4 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_shot_builder.py -v
```

Expected: 4 PASSED.

- [ ] **Step 5: Run full suite — confirm 109/109 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 109 PASSED (105 + 4).

- [ ] **Step 6: Commit**

```bash
git add pipeline/shot_builder.py tests/test_shot_builder.py
git commit -m "feat: add pipeline/shot_builder.py with collection builder and asset linker"
```

---

## Task 4: `pipeline/shot_operators.py` — Blender Operator Wrapper

**Files:**
- Create: `pipeline/shot_operators.py`
- Create: `tests/test_shot_operators.py`

- [ ] **Step 1: Create `tests/test_shot_operators.py`**

```python
from unittest.mock import MagicMock, patch


def test_build_shot_collections_operator_has_correct_bl_idname():
    from pipeline.shot_operators import BuildShotCollectionsOperator
    assert BuildShotCollectionsOperator.bl_idname == "pipeline.build_shot_collections"


def test_build_shot_collections_operator_execute_returns_finished():
    from pipeline.shot_operators import BuildShotCollectionsOperator
    op = BuildShotCollectionsOperator()
    context = MagicMock()
    with patch("pipeline.shot_operators.build_shot_collections"):
        result = op.execute(context)
    assert result == {"FINISHED"}
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_shot_operators.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.shot_operators'`

- [ ] **Step 3: Create `pipeline/shot_operators.py`**

```python
import bpy
from pipeline.shot_builder import build_shot_collections


class BuildShotCollectionsOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_shot_collections"
    bl_label = "Build Shot Collections"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        build_shot_collections(context.scene)
        self.report({"INFO"}, "Created .anim, .fx, .lighting collections")
        return {"FINISHED"}
```

- [ ] **Step 4: Run `tests/test_shot_operators.py` — confirm 2/2 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_shot_operators.py -v
```

Expected: 2 PASSED.

- [ ] **Step 5: Run full suite — confirm 111/111 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 111 PASSED (109 + 2).

- [ ] **Step 6: Commit**

```bash
git add pipeline/shot_operators.py tests/test_shot_operators.py
git commit -m "feat: add pipeline/shot_operators.py with BuildShotCollectionsOperator"
```

---

## Task 5: Wire `__init__.py` — Add BuildShotCollectionsOperator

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
from pipeline.shot_operators import BuildShotCollectionsOperator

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
    BuildShotCollectionsOperator,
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

- [ ] **Step 3: Run full suite — confirm 111/111 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Add `--cache-clear` if stale imports cause failures.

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
git commit -m "feat: register BuildShotCollectionsOperator in extension lifecycle"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| `connect(host, email, password)` — sets host, logs in via gazu | Task 1 (`kitsu.py`) |
| `get_shots(project_id)` — returns shot list | Task 1 (`kitsu.py`) |
| `update_task_status(task_id, status_name)` — looks up status UUID, updates task | Task 1 (`kitsu.py`) |
| gazu importable in tests (sys.modules mock) | Task 1 (conftest.py) |
| `build_shot_filename(...)` — `{prefix}-{type}-{name}-{task}-v{version:03d}.{ext}` | Task 2 (`shot_utils.py`) |
| `build_shot_path(sequence, shot)` — `svn/pro/shots/{sequence}/{shot}/{shot}.blend` | Task 2 (`shot_utils.py`) |
| `build_shot_collections(scene)` — creates `.anim`, `.fx`, `.lighting`, returns scene | Task 3 (`shot_builder.py`) |
| `link_asset(filepath, data_type, name)` — calls `bpy.ops.wm.link`, returns name | Task 3 (`shot_builder.py`) |
| `BuildShotCollectionsOperator` — `bl_idname = "pipeline.build_shot_collections"` | Task 4 (`shot_operators.py`) |
| Registered in extension lifecycle | Task 5 |

No gaps found.

**Placeholder scan:** No TBDs, no "add error handling", all steps have complete code.

**Type consistency:**
- `connect(host, email, password)` → dict — defined Task 1, not called in operators (server-side utility) ✓
- `get_shots(project_id)` → list — defined Task 1 ✓
- `update_task_status(task_id, status_name)` → dict — defined Task 1; test mock sets `get_task_status_by_name.return_value = {"id": "status-uuid"}`, so `status["id"]` = `"status-uuid"` ✓
- `build_shot_filename(show_prefix, shot_type, name, task, version, ext)` → str — defined Task 2 ✓
- `build_shot_path(sequence, shot)` → str — defined Task 2 ✓
- `build_shot_collections(scene)` → scene — defined Task 3, called in Task 4 operator as `build_shot_collections(context.scene)` ✓
- `link_asset(filepath, data_type, name)` → str — defined Task 3, not called in operators (standalone utility) ✓
- `BuildShotCollectionsOperator.bl_idname = "pipeline.build_shot_collections"` — set Task 4, verified Task 4 test, registered Task 5 ✓
- `_SHOT_COLLECTIONS = (".anim", ".fx", ".lighting")` — module constant in shot_builder.py, used only in `build_shot_collections`, test verifies `link.call_count == 3` which matches `len(_SHOT_COLLECTIONS)` ✓
