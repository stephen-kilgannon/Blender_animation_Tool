# Python API Automation Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the foundational `pipeline/` package — context helpers, persistent event handlers, dependency-graph mesh extraction, and a base modal operator — wired into the extension's `register()`/`unregister()` lifecycle.

**Architecture:** All pipeline logic lives under `pipeline/` (one file per concern). Tests run purely outside Blender using a carefully-configured `bpy` mock defined once in `tests/conftest.py`. The safety-critical property (depsgraph temp mesh always freed) is enforced by a `try/finally` wrapper and verified by a test that injects a raising callback.

**Tech Stack:** Python 3.14, Blender 5.0 `bpy` API, `unittest.mock`, `pytest`, `fake-bpy-module-latest` (stubs only — runtime mock provided by conftest.py)

**Important Blender 5.0 note:** Inside Blender's Python environment, this extension imports as `bl_ext.user_default.scifi_pipeline`. Pure-Python tests (outside Blender) mock `bpy` and import `pipeline/` directly.

---

## File Map

| Path | Action | Responsibility |
|------|--------|---------------|
| `tests/conftest.py` | Create | Module-level `bpy` mock: real `Operator` base class, pass-through `persistent` decorator, real handler lists, autouse fixture resetting lists |
| `tests/test_registration.py` | Modify | Remove its own `sys.modules` setup — conftest now owns it |
| `pipeline/__init__.py` | Create | Empty package marker |
| `pipeline/context.py` | Create | `get_active_object()`, `iter_objects()`, `iter_materials()`, `get_scene()` |
| `tests/test_context_utils.py` | Create | 6 tests for context.py |
| `pipeline/handlers.py` | Create | `on_load_post`, `on_save_pre`, `on_render_complete` + `register()`/`unregister()` |
| `tests/test_handlers.py` | Create | 5 tests for handlers.py |
| `pipeline/depsgraph.py` | Create | `get_evaluated_object()`, `with_evaluated_mesh()` (try/finally memory safety) |
| `tests/test_depsgraph.py` | Create | 5 tests including safety test for exception path |
| `pipeline/operators.py` | Create | `PipelineModalOperator` base class |
| `tests/test_operators.py` | Create | 6 tests for operator class structure and event handling |
| `__init__.py` | Modify | Wire `register_class`, `handlers.register()` and their inverses |

**Final test count after all tasks:** 32 (6 manifest + 4 registration + 6 context + 5 handlers + 5 depsgraph + 6 operators)

---

## Task 1: Mock Infrastructure — conftest.py + update test_registration.py

The existing `tests/test_registration.py._load_addon()` sets `sys.modules["bpy"] = MagicMock()` directly. This overwrites `bpy.types.Operator` with a plain MagicMock that cannot be subclassed, which will break once `pipeline/operators.py` defines `class PipelineModalOperator(bpy.types.Operator)`. This task installs a shared, correctly-configured mock in `conftest.py` and removes the per-function mock setup from `test_registration.py`.

**Files:**
- Create: `tests/conftest.py`
- Modify: `tests/test_registration.py`

- [ ] **Step 1: Create `tests/conftest.py`**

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

- [ ] **Step 2: Update `tests/test_registration.py` — remove its own sys.modules setup**

Replace the entire file with:

```python
import sys
import pathlib
import importlib.util


def _load_addon():
    """Load __init__.py via importlib. Relies on conftest.py for bpy mock."""
    init_path = pathlib.Path(__file__).parent.parent / "__init__.py"
    spec = importlib.util.spec_from_file_location("scifi_pipeline_init", init_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_register_is_callable():
    mod = _load_addon()
    assert callable(mod.register), "__init__.py must define a register() function"


def test_unregister_is_callable():
    mod = _load_addon()
    assert callable(mod.unregister), "__init__.py must define an unregister() function"


def test_register_does_not_raise():
    mod = _load_addon()
    mod.register()


def test_unregister_does_not_raise():
    mod = _load_addon()
    mod.register()
    mod.unregister()
```

- [ ] **Step 3: Run the full test suite — must still be 10/10**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 10 tests, all PASS. No failures or errors.

If any tests fail, the most likely cause is that `conftest.py` is replacing `sys.modules["bpy"]` in a way that conflicts with the old `_load_addon()` code. Verify `test_registration.py` no longer contains any `sys.modules["bpy"] =` lines.

- [ ] **Step 4: Commit**

```bash
git add tests/conftest.py tests/test_registration.py
git commit -m "test: add shared bpy mock infrastructure in conftest.py"
```

---

## Task 2: `pipeline/context.py` — Data & Context Helpers

**Files:**
- Create: `pipeline/__init__.py`
- Create: `pipeline/context.py`
- Create: `tests/test_context_utils.py`

- [ ] **Step 1: Create the package marker**

Create `pipeline/__init__.py` as an empty file (zero bytes).

- [ ] **Step 2: Write the failing tests — create `tests/test_context_utils.py`**

```python
import sys
from unittest.mock import MagicMock


def test_get_active_object_returns_context_value():
    from pipeline.context import get_active_object
    mock_obj = object()
    sys.modules["bpy"].context.active_object = mock_obj
    assert get_active_object() is mock_obj


def test_get_active_object_returns_none_when_not_set():
    from pipeline.context import get_active_object
    sys.modules["bpy"].context.active_object = None
    assert get_active_object() is None


def test_iter_objects_yields_scene_objects():
    from pipeline.context import iter_objects
    obj1, obj2 = object(), object()
    sys.modules["bpy"].context.scene.objects = [obj1, obj2]
    assert list(iter_objects()) == [obj1, obj2]


def test_iter_objects_accepts_explicit_scene():
    from pipeline.context import iter_objects
    mock_scene = MagicMock()
    obj1 = object()
    mock_scene.objects = [obj1]
    assert list(iter_objects(scene=mock_scene)) == [obj1]


def test_iter_materials_yields_data_materials():
    from pipeline.context import iter_materials
    mat1, mat2 = object(), object()
    sys.modules["bpy"].data.materials = [mat1, mat2]
    assert list(iter_materials()) == [mat1, mat2]


def test_get_scene_returns_context_scene():
    from pipeline.context import get_scene
    bpy = sys.modules["bpy"]
    assert get_scene() is bpy.context.scene
```

- [ ] **Step 3: Run tests — confirm they FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_context_utils.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.context'`

- [ ] **Step 4: Create `pipeline/context.py`**

```python
import bpy


def get_active_object():
    return bpy.context.active_object


def iter_objects(scene=None):
    scene = scene or bpy.context.scene
    yield from scene.objects


def iter_materials():
    yield from bpy.data.materials


def get_scene():
    return bpy.context.scene
```

- [ ] **Step 5: Run tests — confirm all 6 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_context_utils.py -v
```

Expected: 6 PASSED.

- [ ] **Step 6: Run full suite — confirm 16/16**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 16 PASSED (10 existing + 6 new).

- [ ] **Step 7: Commit**

```bash
git add pipeline/__init__.py pipeline/context.py tests/test_context_utils.py
git commit -m "feat: add pipeline/context.py with bpy data/context helpers"
```

---

## Task 3: `pipeline/handlers.py` — Persistent Event Handlers

**Files:**
- Create: `pipeline/handlers.py`
- Create: `tests/test_handlers.py`

- [ ] **Step 1: Write the failing tests — create `tests/test_handlers.py`**

```python
import sys


def test_register_adds_handlers_to_lists():
    from pipeline import handlers
    handlers.register()
    bpy = sys.modules["bpy"]
    assert handlers.on_load_post in bpy.app.handlers.load_post
    assert handlers.on_save_pre in bpy.app.handlers.save_pre
    assert handlers.on_render_complete in bpy.app.handlers.render_complete


def test_register_is_idempotent():
    from pipeline import handlers
    handlers.register()
    handlers.register()
    bpy = sys.modules["bpy"]
    assert bpy.app.handlers.load_post.count(handlers.on_load_post) == 1
    assert bpy.app.handlers.save_pre.count(handlers.on_save_pre) == 1
    assert bpy.app.handlers.render_complete.count(handlers.on_render_complete) == 1


def test_unregister_removes_handlers():
    from pipeline import handlers
    handlers.register()
    handlers.unregister()
    bpy = sys.modules["bpy"]
    assert handlers.on_load_post not in bpy.app.handlers.load_post
    assert handlers.on_save_pre not in bpy.app.handlers.save_pre
    assert handlers.on_render_complete not in bpy.app.handlers.render_complete


def test_unregister_safe_when_not_registered():
    from pipeline import handlers
    handlers.unregister()  # Must not raise


def test_handler_functions_are_callable():
    from pipeline import handlers
    assert callable(handlers.on_load_post)
    assert callable(handlers.on_save_pre)
    assert callable(handlers.on_render_complete)
```

- [ ] **Step 2: Run tests — confirm they FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_handlers.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.handlers'`

- [ ] **Step 3: Create `pipeline/handlers.py`**

```python
import bpy


@bpy.app.handlers.persistent
def on_load_post(filepath):
    pass


@bpy.app.handlers.persistent
def on_save_pre(filepath):
    pass


@bpy.app.handlers.persistent
def on_render_complete(scene):
    pass


def register():
    if on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load_post)
    if on_save_pre not in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.append(on_save_pre)
    if on_render_complete not in bpy.app.handlers.render_complete:
        bpy.app.handlers.render_complete.append(on_render_complete)


def unregister():
    for func, lst in (
        (on_load_post, bpy.app.handlers.load_post),
        (on_save_pre, bpy.app.handlers.save_pre),
        (on_render_complete, bpy.app.handlers.render_complete),
    ):
        if func in lst:
            lst.remove(func)
```

- [ ] **Step 4: Run tests — confirm all 5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_handlers.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 21/21**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 21 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/handlers.py tests/test_handlers.py
git commit -m "feat: add pipeline/handlers.py with persistent bpy event handlers"
```

---

## Task 4: `pipeline/depsgraph.py` — Dependency Graph Utilities

The safety-critical requirement: `obj_eval.to_mesh_clear()` **must** be called even if the callback raises an exception. This is verified explicitly by `test_with_evaluated_mesh_calls_to_mesh_clear_on_exception`.

**Files:**
- Create: `pipeline/depsgraph.py`
- Create: `tests/test_depsgraph.py`

- [ ] **Step 1: Write the failing tests — create `tests/test_depsgraph.py`**

```python
import sys
import pytest
from unittest.mock import MagicMock


def test_get_evaluated_object_calls_evaluated_get_with_depsgraph():
    from pipeline.depsgraph import get_evaluated_object
    obj = MagicMock()
    depsgraph = MagicMock()
    result = get_evaluated_object(obj, depsgraph=depsgraph)
    obj.evaluated_get.assert_called_once_with(depsgraph)
    assert result is obj.evaluated_get.return_value


def test_get_evaluated_object_fetches_depsgraph_from_context_when_none():
    from pipeline.depsgraph import get_evaluated_object
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    get_evaluated_object(obj)
    bpy.context.evaluated_depsgraph_get.assert_called()


def test_with_evaluated_mesh_returns_callback_result():
    from pipeline.depsgraph import with_evaluated_mesh
    obj = MagicMock()
    sentinel = object()
    result = with_evaluated_mesh(obj, lambda obj_eval, mesh: sentinel)
    assert result is sentinel


def test_with_evaluated_mesh_calls_to_mesh_clear_on_success():
    from pipeline.depsgraph import with_evaluated_mesh
    obj = MagicMock()
    obj_eval = obj.evaluated_get.return_value
    with_evaluated_mesh(obj, lambda o, m: None)
    obj_eval.to_mesh_clear.assert_called_once()


def test_with_evaluated_mesh_calls_to_mesh_clear_on_exception():
    """Safety: temporary mesh must be freed even when the callback raises."""
    from pipeline.depsgraph import with_evaluated_mesh
    obj = MagicMock()
    obj_eval = obj.evaluated_get.return_value

    def bad_callback(o, m):
        raise RuntimeError("simulated callback failure")

    with pytest.raises(RuntimeError, match="simulated callback failure"):
        with_evaluated_mesh(obj, bad_callback)

    obj_eval.to_mesh_clear.assert_called_once()
```

- [ ] **Step 2: Run tests — confirm they FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_depsgraph.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.depsgraph'`

- [ ] **Step 3: Create `pipeline/depsgraph.py`**

```python
import bpy


def get_evaluated_object(obj, depsgraph=None):
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    return obj.evaluated_get(depsgraph)


def with_evaluated_mesh(obj, callback):
    """
    Evaluate obj's modifiers into a temporary mesh, pass it to callback,
    then unconditionally free the mesh — even if callback raises.
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = obj.evaluated_get(depsgraph)
    mesh = obj_eval.to_mesh()
    try:
        return callback(obj_eval, mesh)
    finally:
        obj_eval.to_mesh_clear()
```

- [ ] **Step 4: Run tests — confirm all 5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_depsgraph.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 26/26**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 26 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/depsgraph.py tests/test_depsgraph.py
git commit -m "feat: add pipeline/depsgraph.py with safe evaluated mesh extraction"
```

---

## Task 5: `pipeline/operators.py` — Base Modal Operator

**Files:**
- Create: `pipeline/operators.py`
- Create: `tests/test_operators.py`

- [ ] **Step 1: Write the failing tests — create `tests/test_operators.py`**

```python
from unittest.mock import MagicMock


def test_operator_has_non_empty_bl_idname():
    from pipeline.operators import PipelineModalOperator
    assert isinstance(PipelineModalOperator.bl_idname, str)
    assert len(PipelineModalOperator.bl_idname) > 0


def test_operator_has_non_empty_bl_label():
    from pipeline.operators import PipelineModalOperator
    assert isinstance(PipelineModalOperator.bl_label, str)
    assert len(PipelineModalOperator.bl_label) > 0


def test_operator_has_bl_options_set():
    from pipeline.operators import PipelineModalOperator
    assert isinstance(PipelineModalOperator.bl_options, (set, frozenset))


def test_invoke_registers_modal_handler_and_returns_running_modal():
    from pipeline.operators import PipelineModalOperator
    op = PipelineModalOperator()
    context = MagicMock()
    event = MagicMock()
    result = op.invoke(context, event)
    context.window_manager.modal_handler_add.assert_called_once_with(op)
    assert result == {"RUNNING_MODAL"}


def test_modal_returns_pass_through_for_non_escape_event():
    from pipeline.operators import PipelineModalOperator
    op = PipelineModalOperator()
    context = MagicMock()
    event = MagicMock()
    event.type = "MOUSEMOVE"
    result = op.modal(context, event)
    assert result == {"PASS_THROUGH"}


def test_modal_returns_cancelled_on_escape():
    from pipeline.operators import PipelineModalOperator
    op = PipelineModalOperator()
    context = MagicMock()
    event = MagicMock()
    event.type = "ESC"
    result = op.modal(context, event)
    assert result == {"CANCELLED"}
```

- [ ] **Step 2: Run tests — confirm they FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_operators.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.operators'`

- [ ] **Step 3: Create `pipeline/operators.py`**

```python
import bpy


class PipelineModalOperator(bpy.types.Operator):
    bl_idname = "pipeline.modal_base"
    bl_label = "Pipeline Modal Base"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type == "ESC":
            return self.cancel(context)
        return {"PASS_THROUGH"}

    def cancel(self, context):
        return {"CANCELLED"}
```

- [ ] **Step 4: Run tests — confirm all 6 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_operators.py -v
```

Expected: 6 PASSED.

- [ ] **Step 5: Run full suite — confirm 32/32**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 32 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/operators.py tests/test_operators.py
git commit -m "feat: add pipeline/operators.py with PipelineModalOperator base class"
```

---

## Task 6: Wire `__init__.py` — Register All Classes and Handlers

**Files:**
- Modify: `__init__.py`

- [ ] **Step 1: Read current `__init__.py`**

It currently contains:

```python
def register():
    pass


def unregister():
    pass
```

- [ ] **Step 2: Replace `__init__.py` entirely**

```python
import bpy
from pipeline import handlers
from pipeline.operators import PipelineModalOperator

_classes = (PipelineModalOperator,)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()


def unregister():
    handlers.unregister()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
```

- [ ] **Step 3: Run the full test suite — all 32 must PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 32 PASSED. If any registration tests fail, check that conftest.py is loaded before test_registration.py re-runs `_load_addon()` (it should be, since conftest runs at collection time).

- [ ] **Step 4: Run the headless Blender smoke test to confirm the extension still loads**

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
git commit -m "feat: wire register/unregister for all pipeline classes and handlers"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| `bpy.data` / `bpy.context` helper utilities | Task 2 |
| `bpy.app.handlers` persistent event system | Task 3 |
| `@persistent` decorator usage | Task 3 (conftest sets it as pass-through) |
| `load_post`, `save_pre`, `render_complete` handlers | Task 3 |
| `evaluated_depsgraph_get()` + `obj_eval.to_mesh()` / `to_mesh_clear()` | Task 4 |
| `try/finally` memory safety for temp mesh | Task 4 (`with_evaluated_mesh`) |
| Modal operator base class with `invoke`/`modal`/`cancel` | Task 5 |
| `register()`/`unregister()` wiring in `__init__.py` | Task 6 |
| `bpy` mock infrastructure for all future tests | Task 1 |

No gaps found.

**Placeholder scan:** No TBDs, no "add error handling", no steps without code.

**Type consistency:**
- `get_evaluated_object(obj, depsgraph=None)` defined in Task 4, not referenced in later tasks ✓
- `with_evaluated_mesh(obj, callback)` defined in Task 4, not referenced in later tasks ✓
- `PipelineModalOperator` defined in Task 5, imported in Task 6 `__init__.py` ✓
- `handlers.register()` / `handlers.unregister()` defined in Task 3, called in Task 6 ✓
- All consistent.
