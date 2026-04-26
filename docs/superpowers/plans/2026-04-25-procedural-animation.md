# Procedural Animation & F-Curve Generation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build three sci-fi pipeline utilities — safe and bulk F-curve keyframe injection, an algorithmic camera rig builder with Follow Path and Damped Track constraints, and a dolly zoom focal-length helper — as testable Python modules with Blender operator wrappers registered into the extension lifecycle.

**Architecture:** Pure logic lives in two focused `pipeline/` modules: `fcurves.py` (keyframe insertion, safe and bulk) and `camera_rig.py` (Follow Path constraint, Damped Track constraint, dolly zoom keyframing). Operator wrappers live in `pipeline/animation_operators.py`. Neither `camera_rig.py` nor `drivers.py` requires `import bpy` — they only call methods on objects passed as parameters. Tests use the existing `conftest.py` bpy mock.

**Tech Stack:** Python 3.14, Blender 5.0 bpy API (`bpy.context.scene.frame_set`, `bpy.data.actions`, `obj.keyframe_insert`, `fcurve.keyframe_points.insert`, `fcurve.update`), `unittest.mock`, `pytest`

**Important:** `camera_rig.py` has no `import bpy` — all operations are method calls on passed-in objects, same pattern as `pipeline/drivers.py`. `fcurves.py` imports `bpy` for `bpy.context.scene.frame_set` and `bpy.data.actions.new`.

---

## File Map

| Path | Action | Responsibility |
|------|--------|----------------|
| `pipeline/fcurves.py` | Create | `insert_keyframes_safe()`, `insert_keyframes_bulk()`, `_set_interpolation()` |
| `tests/test_fcurves.py` | Create | 5 tests for fcurves.py |
| `pipeline/camera_rig.py` | Create | `build_camera_rig()`, `add_damped_track()`, `add_dolly_zoom()` |
| `tests/test_camera_rig.py` | Create | 5 tests for camera_rig.py |
| `pipeline/animation_operators.py` | Create | `InsertKeyframesOperator`, `BuildCameraRigOperator`, `DollyZoomOperator` |
| `tests/test_animation_operators.py` | Create | 6 tests for operators |
| `__init__.py` | Modify | Add 3 new operators to `_classes` |

**Final test count after all tasks:** 87 (71 existing + 5 + 5 + 6)

---

## Task 1: `pipeline/fcurves.py` — Safe & Bulk F-Curve Injection

**Files:**
- Create: `pipeline/fcurves.py`
- Create: `tests/test_fcurves.py`

- [ ] **Step 1: Create `tests/test_fcurves.py`**

```python
from unittest.mock import MagicMock


def test_insert_keyframes_safe_returns_count():
    from pipeline.fcurves import insert_keyframes_safe
    obj = MagicMock()
    assert insert_keyframes_safe(obj, "location[0]", [1, 10, 20]) == 3


def test_insert_keyframes_safe_calls_keyframe_insert_for_each_frame():
    from pipeline.fcurves import insert_keyframes_safe
    obj = MagicMock()
    insert_keyframes_safe(obj, "location[0]", [1, 10, 20])
    assert obj.keyframe_insert.call_count == 3


def test_insert_keyframes_bulk_returns_count():
    from pipeline.fcurves import insert_keyframes_bulk
    obj = MagicMock()
    assert insert_keyframes_bulk(obj, "location[0]", [(1, 0.0), (10, 1.0)]) == 2


def test_insert_keyframes_bulk_calls_fcurve_update():
    from pipeline.fcurves import insert_keyframes_bulk
    obj = MagicMock()
    fcurve = MagicMock()
    obj.animation_data.action.fcurves.find.return_value = fcurve
    insert_keyframes_bulk(obj, "location[0]", [(1, 0.0), (10, 1.0)])
    fcurve.update.assert_called_once()


def test_insert_keyframes_bulk_sets_interpolation_on_keyframe_points():
    from pipeline.fcurves import insert_keyframes_bulk
    obj = MagicMock()
    kp = MagicMock()
    obj.animation_data.action.fcurves.find.return_value.keyframe_points.insert.return_value = kp
    insert_keyframes_bulk(obj, "location[0]", [(5, 1.0)], interpolation="BEZIER")
    assert kp.interpolation == "BEZIER"
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_fcurves.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.fcurves'`

- [ ] **Step 3: Create `pipeline/fcurves.py`**

```python
import bpy


def insert_keyframes_safe(obj, data_path, frames, interpolation="LINEAR"):
    """
    Insert keyframes by setting scene frame and calling keyframe_insert.

    Evaluates constraints and drivers on each frame — safe but slow for large datasets.
    frames: list of frame numbers (int). The object's current property value at each
    frame is recorded; set the object's values before calling if needed.
    Returns count of keyframes inserted.
    """
    count = 0
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        obj.keyframe_insert(data_path=data_path, frame=frame)
        count += 1
    _set_interpolation(obj, data_path, interpolation)
    return count


def insert_keyframes_bulk(obj, data_path, keyframes, interpolation="LINEAR"):
    """
    Insert keyframes directly into F-Curve arrays. Fast for large datasets.

    IMPORTANT: fcurve.update() is called automatically to invalidate the render cache.
    Skipping fcurve.update() causes the renderer to output static geometry despite
    the presence of keyframe data in the F-Curve arrays.

    keyframes: list of (frame, value) pairs.
    Returns count of keyframes inserted.
    """
    if obj.animation_data is None:
        obj.animation_data_create()
    if obj.animation_data.action is None:
        obj.animation_data.action = bpy.data.actions.new(name=f"{obj.name}Action")
    action = obj.animation_data.action
    fcurve = action.fcurves.find(data_path)
    if fcurve is None:
        fcurve = action.fcurves.new(data_path)
    for frame, value in keyframes:
        kp = fcurve.keyframe_points.insert(frame, value)
        kp.interpolation = interpolation
    fcurve.update()
    return len(keyframes)


def _set_interpolation(obj, data_path, interpolation):
    """Set interpolation mode on all keyframes for data_path in obj's active action."""
    if obj.animation_data and obj.animation_data.action:
        fcurve = obj.animation_data.action.fcurves.find(data_path)
        if fcurve:
            for kp in fcurve.keyframe_points:
                kp.interpolation = interpolation
```

- [ ] **Step 4: Run `tests/test_fcurves.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_fcurves.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 76/76 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 76 PASSED (71 existing + 5 new).

- [ ] **Step 6: Commit**

```bash
git add pipeline/fcurves.py tests/test_fcurves.py
git commit -m "feat: add pipeline/fcurves.py with safe and bulk keyframe insertion"
```

---

## Task 2: `pipeline/camera_rig.py` — Follow Path, Damped Track, Dolly Zoom

**Files:**
- Create: `pipeline/camera_rig.py`
- Create: `tests/test_camera_rig.py`

Note: `camera_rig.py` has **no `import bpy`** — all operations call methods on objects passed as parameters, identical to the pattern in `pipeline/drivers.py`.

- [ ] **Step 1: Create `tests/test_camera_rig.py`**

```python
from unittest.mock import MagicMock


def test_build_camera_rig_adds_follow_path_constraint():
    from pipeline.camera_rig import build_camera_rig
    camera = MagicMock()
    curve = MagicMock()
    build_camera_rig(camera, curve)
    camera.constraints.new.assert_called_once_with("FOLLOW_PATH")


def test_build_camera_rig_sets_target_offset_and_influence():
    from pipeline.camera_rig import build_camera_rig
    camera = MagicMock()
    curve = MagicMock()
    constraint = MagicMock()
    camera.constraints.new.return_value = constraint
    build_camera_rig(camera, curve, offset=0.5, follow_influence=0.8)
    assert constraint.target is curve
    assert constraint.offset == 0.5
    assert constraint.influence == 0.8


def test_add_damped_track_adds_constraint_with_correct_type_and_target():
    from pipeline.camera_rig import add_damped_track
    camera = MagicMock()
    target = MagicMock()
    constraint = MagicMock()
    camera.constraints.new.return_value = constraint
    add_damped_track(camera, target, influence=0.7)
    camera.constraints.new.assert_called_once_with("DAMPED_TRACK")
    assert constraint.target is target
    assert constraint.influence == 0.7


def test_add_dolly_zoom_keyframes_lens_at_both_frames():
    from pipeline.camera_rig import add_dolly_zoom
    camera = MagicMock()
    add_dolly_zoom(camera, start_frame=1, end_frame=50, start_focal=50.0, end_focal=24.0)
    assert camera.data.keyframe_insert.call_count == 2


def test_add_dolly_zoom_returns_two():
    from pipeline.camera_rig import add_dolly_zoom
    camera = MagicMock()
    result = add_dolly_zoom(camera, 1, 50, 50.0, 24.0)
    assert result == 2
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_camera_rig.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.camera_rig'`

- [ ] **Step 3: Create `pipeline/camera_rig.py`**

```python
def build_camera_rig(camera, curve, offset=0.0, follow_influence=1.0):
    """
    Attach camera to curve via Follow Path constraint.

    The camera's forward axis tracks the curve tangent automatically.
    Returns the Follow Path constraint.
    """
    constraint = camera.constraints.new("FOLLOW_PATH")
    constraint.target = curve
    constraint.offset = offset
    constraint.influence = follow_influence
    return constraint


def add_damped_track(camera, target, influence=1.0):
    """
    Add a Damped Track constraint so the camera lens stays locked on target.

    Introduces organic tracking delay that mimics physical camera weight.
    Returns the Damped Track constraint.
    """
    constraint = camera.constraints.new("DAMPED_TRACK")
    constraint.target = target
    constraint.influence = influence
    return constraint


def add_dolly_zoom(camera, start_frame, end_frame, start_focal, end_focal):
    """
    Keyframe the camera's focal length to produce a dolly zoom effect.

    As the camera moves closer along its path, focal length decreases
    inversely to maintain subject size — the classic parallax-inducing effect.
    Returns the count of keyframes inserted (always 2).
    """
    camera.data.lens = start_focal
    camera.data.keyframe_insert(data_path="lens", frame=start_frame)
    camera.data.lens = end_focal
    camera.data.keyframe_insert(data_path="lens", frame=end_frame)
    return 2
```

- [ ] **Step 4: Run `tests/test_camera_rig.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_camera_rig.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 81/81 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 81 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/camera_rig.py tests/test_camera_rig.py
git commit -m "feat: add pipeline/camera_rig.py with Follow Path, Damped Track, and dolly zoom"
```

---

## Task 3: `pipeline/animation_operators.py` — Blender Operator Wrappers

**Files:**
- Create: `pipeline/animation_operators.py`
- Create: `tests/test_animation_operators.py`

- [ ] **Step 1: Create `tests/test_animation_operators.py`**

```python
from unittest.mock import MagicMock, patch


def test_insert_keyframes_operator_has_correct_bl_idname():
    from pipeline.animation_operators import InsertKeyframesOperator
    assert InsertKeyframesOperator.bl_idname == "pipeline.insert_keyframes"


def test_insert_keyframes_operator_cancels_if_no_active_object():
    from pipeline.animation_operators import InsertKeyframesOperator
    op = InsertKeyframesOperator()
    op.data_path = "location[0]"
    op.use_bulk = False
    op.interpolation = "LINEAR"
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_build_camera_rig_operator_has_correct_bl_idname():
    from pipeline.animation_operators import BuildCameraRigOperator
    assert BuildCameraRigOperator.bl_idname == "pipeline.build_camera_rig"


def test_build_camera_rig_operator_cancels_if_no_camera_or_curve_selected():
    from pipeline.animation_operators import BuildCameraRigOperator
    op = BuildCameraRigOperator()
    op.offset = 0.0
    context = MagicMock()
    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    context.selected_objects = [mesh_obj]
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_dolly_zoom_operator_has_correct_bl_idname():
    from pipeline.animation_operators import DollyZoomOperator
    assert DollyZoomOperator.bl_idname == "pipeline.dolly_zoom"


def test_dolly_zoom_operator_execute_returns_finished():
    from pipeline.animation_operators import DollyZoomOperator
    op = DollyZoomOperator()
    op.start_frame = 1
    op.end_frame = 50
    op.start_focal = 50.0
    op.end_focal = 24.0
    context = MagicMock()
    camera = MagicMock()
    camera.type = "CAMERA"
    context.active_object = camera

    with patch("pipeline.animation_operators.add_dolly_zoom", return_value=2):
        result = op.execute(context)

    assert result == {"FINISHED"}
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_animation_operators.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.animation_operators'`

- [ ] **Step 3: Create `pipeline/animation_operators.py`**

```python
import bpy
from pipeline.fcurves import insert_keyframes_safe, insert_keyframes_bulk
from pipeline.camera_rig import build_camera_rig, add_dolly_zoom


class InsertKeyframesOperator(bpy.types.Operator):
    bl_idname = "pipeline.insert_keyframes"
    bl_label = "Insert Keyframes"
    bl_options = {"REGISTER", "UNDO"}

    data_path: bpy.props.StringProperty(name="Data Path", default="location")
    use_bulk: bpy.props.BoolProperty(name="Use Bulk Mode", default=False)
    interpolation: bpy.props.StringProperty(name="Interpolation", default="LINEAR")

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        frame = context.scene.frame_current
        if self.use_bulk:
            insert_keyframes_bulk(obj, self.data_path, [(frame, 0.0)], self.interpolation)
        else:
            insert_keyframes_safe(obj, self.data_path, [frame], self.interpolation)
        self.report({"INFO"}, f"Inserted keyframe at frame {frame} on {obj.name}")
        return {"FINISHED"}


class BuildCameraRigOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_camera_rig"
    bl_label = "Build Camera Rig"
    bl_options = {"REGISTER", "UNDO"}

    offset: bpy.props.FloatProperty(name="Path Offset", default=0.0)

    def execute(self, context):
        cameras = [o for o in context.selected_objects if o.type == "CAMERA"]
        curves = [o for o in context.selected_objects if o.type == "CURVE"]
        if not cameras or not curves:
            self.report({"ERROR"}, "Select exactly one camera and one curve object")
            return {"CANCELLED"}
        build_camera_rig(cameras[0], curves[0], offset=self.offset)
        self.report({"INFO"}, f"Camera rig: {cameras[0].name} → {curves[0].name}")
        return {"FINISHED"}


class DollyZoomOperator(bpy.types.Operator):
    bl_idname = "pipeline.dolly_zoom"
    bl_label = "Dolly Zoom"
    bl_options = {"REGISTER", "UNDO"}

    start_frame: bpy.props.IntProperty(name="Start Frame", default=1, min=0)
    end_frame: bpy.props.IntProperty(name="End Frame", default=50, min=1)
    start_focal: bpy.props.FloatProperty(name="Start Focal Length (mm)", default=50.0, min=1.0)
    end_focal: bpy.props.FloatProperty(name="End Focal Length (mm)", default=24.0, min=1.0)

    def execute(self, context):
        camera = context.active_object
        if camera is None or camera.type != "CAMERA":
            self.report({"ERROR"}, "Active object must be a camera")
            return {"CANCELLED"}
        add_dolly_zoom(camera, self.start_frame, self.end_frame, self.start_focal, self.end_focal)
        self.report(
            {"INFO"},
            f"Dolly zoom: {self.start_focal}mm → {self.end_focal}mm "
            f"over frames {self.start_frame}–{self.end_frame}",
        )
        return {"FINISHED"}
```

- [ ] **Step 4: Run `tests/test_animation_operators.py` — confirm 6/6 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_animation_operators.py -v
```

Expected: 6 PASSED.

- [ ] **Step 5: Run full suite — confirm 87/87 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 87 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/animation_operators.py tests/test_animation_operators.py
git commit -m "feat: add pipeline/animation_operators.py with keyframe, camera rig, and dolly zoom operators"
```

---

## Task 4: Wire `__init__.py` — Add Three New Operators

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

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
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

- [ ] **Step 3: Run full suite — confirm 87/87 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 87 PASSED. Run with `--cache-clear` if stale imports cause failures.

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
git commit -m "feat: register keyframe, camera rig, and dolly zoom operators in extension lifecycle"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| Safe mode F-curve injection (frame_set + keyframe_insert) | Task 1 (`insert_keyframes_safe`) |
| Bulk mode F-curve injection (fcurve.keyframe_points.insert) | Task 1 (`insert_keyframes_bulk`) |
| fcurve.update() called in bulk mode (render cache invalidation) | Task 1 (line in `insert_keyframes_bulk`, verified by test) |
| LINEAR and BEZIER interpolation modes supported | Task 1 (`interpolation` param on both functions) |
| Follow Path constraint on camera targeting curve | Task 2 (`build_camera_rig`) |
| Damped Track constraint targeting optional look-at object | Task 2 (`add_damped_track`) |
| Offset and influence parameters exposed | Task 2 (params on both constraint functions) |
| Dolly zoom: keyframe focal_length over duration | Task 2 (`add_dolly_zoom`) |
| Blender operator wrappers for all three tools | Task 3 (`animation_operators.py`) |
| Registered in extension lifecycle | Task 4 |

No gaps found.

**Placeholder scan:** No TBDs, no "add error handling", no steps without code.

**Type consistency:**
- `insert_keyframes_safe(obj, data_path, frames, interpolation)` → `int` — defined Task 1, called in Task 3 operator with `[frame]` ✓
- `insert_keyframes_bulk(obj, data_path, keyframes, interpolation)` → `int` — defined Task 1, called in Task 3 operator with `[(frame, 0.0)]` ✓
- `build_camera_rig(camera, curve, offset, follow_influence)` → constraint — defined Task 2, called in Task 3 operator ✓
- `add_damped_track(camera, target, influence)` → constraint — defined Task 2, not called in operators (standalone utility) ✓
- `add_dolly_zoom(camera, start_frame, end_frame, start_focal, end_focal)` → `int` — defined Task 2, patched in Task 3 test ✓
- `camera_rig.py` has no `import bpy` — consistent with `drivers.py` pattern ✓
- All operator `bl_idname` values: `"pipeline.insert_keyframes"`, `"pipeline.build_camera_rig"`, `"pipeline.dolly_zoom"` — set in Task 3, verified in Task 3 tests ✓
