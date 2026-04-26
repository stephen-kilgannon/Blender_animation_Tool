# Mechanical Rigging & Dynamic Constraints Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build three sci-fi pipeline utilities — kinematic bone-chain builder, IK constraint wiring, and expression driver builder — as testable Python modules with Blender operator wrappers registered into the extension lifecycle.

**Architecture:** Pure logic lives in two focused `pipeline/` modules: `rigging.py` (bone chains, IK, rotation limits) and `drivers.py` (expression drivers). Operator wrappers live in `pipeline/rigging_operators.py`. Tests run outside Blender using the existing `conftest.py` bpy mock; armature/bone interactions are mocked through MagicMock attribute assignment and `__getitem__` overrides.

**Tech Stack:** Python 3.14, Blender 5.0 bpy API (`bpy.ops`, `bpy.types`, `bpy.props`), `math`, `unittest.mock`, `pytest`

**Important:** `bpy.types.Operator` resolves to `_MockOperator` from `tests/conftest.py` in tests. Operator properties (`bpy.props.*`) are MagicMock calls outside Blender — tests that reach property-dependent code must set properties explicitly on the instance (e.g. `op.bone_name = "forearm"`).

---

## File Map

| Path | Action | Responsibility |
|------|--------|----------------|
| `pipeline/rigging.py` | Create | `build_bone_chain()`, `add_ik_constraint()`, `set_bone_rotation_limits()` |
| `tests/test_rigging.py` | Create | 5 tests for rigging.py |
| `pipeline/drivers.py` | Create | `add_driver()` |
| `tests/test_drivers.py` | Create | 5 tests for drivers.py |
| `pipeline/rigging_operators.py` | Create | `BuildBoneChainOperator`, `AddIKConstraintOperator`, `AddDriverOperator` |
| `tests/test_rigging_operators.py` | Create | 6 tests for operators |
| `__init__.py` | Modify | Add 3 new operators to `_classes` |

**Final test count after all tasks:** 69 (53 existing + 5 + 5 + 6)

---

## Task 1: `pipeline/rigging.py` — Bone Chain Builder, IK Constraints, Rotation Limits

**Files:**
- Create: `pipeline/rigging.py`
- Create: `tests/test_rigging.py`

- [ ] **Step 1: Create `tests/test_rigging.py`**

```python
import math
from unittest.mock import MagicMock


def test_build_bone_chain_returns_correct_count():
    from pipeline.rigging import build_bone_chain
    arm = MagicMock()
    specs = [
        {"name": "bone_a", "parent": None, "head": (0.0, 0.0, 0.0), "tail": (0.0, 0.0, 1.0)},
        {"name": "bone_b", "parent": "bone_a", "head": (0.0, 0.0, 1.0), "tail": (0.0, 0.0, 2.0)},
    ]
    assert build_bone_chain(arm, specs) == 2


def test_build_bone_chain_sets_head_and_tail():
    from pipeline.rigging import build_bone_chain
    arm = MagicMock()
    bone_mock = MagicMock()
    arm.data.edit_bones.new.return_value = bone_mock
    specs = [{"name": "root", "parent": None, "head": (1.0, 2.0, 3.0), "tail": (1.0, 2.0, 4.0)}]
    build_bone_chain(arm, specs)
    assert bone_mock.head == (1.0, 2.0, 3.0)
    assert bone_mock.tail == (1.0, 2.0, 4.0)


def test_build_bone_chain_parents_child_to_parent():
    from pipeline.rigging import build_bone_chain
    arm = MagicMock()
    parent_bone = MagicMock()
    child_bone = MagicMock()
    arm.data.edit_bones.new.side_effect = [parent_bone, child_bone]
    specs = [
        {"name": "root", "parent": None, "head": (0.0, 0.0, 0.0), "tail": (0.0, 0.0, 1.0)},
        {"name": "child", "parent": "root", "head": (0.0, 0.0, 1.0), "tail": (0.0, 0.0, 2.0)},
    ]
    build_bone_chain(arm, specs)
    assert child_bone.parent is parent_bone


def test_add_ik_constraint_configures_target_chain_count_and_iterations():
    from pipeline.rigging import add_ik_constraint
    arm = MagicMock()
    target = MagicMock()
    pose_bone = MagicMock()
    constraint = MagicMock()
    arm.pose.bones.__getitem__.return_value = pose_bone
    pose_bone.constraints.new.return_value = constraint

    add_ik_constraint(arm, "forearm", target, chain_count=3, iterations=200)

    pose_bone.constraints.new.assert_called_once_with("IK")
    assert constraint.chain_count == 3
    assert constraint.iterations == 200
    assert constraint.target is target


def test_set_bone_rotation_limits_applies_all_keys():
    from pipeline.rigging import set_bone_rotation_limits
    arm = MagicMock()
    bone = MagicMock()
    arm.pose.bones.__getitem__.return_value = bone
    limits = {
        "use_ik_limit_x": True,
        "ik_min_x": math.radians(-45.0),
        "ik_max_x": math.radians(45.0),
    }
    set_bone_rotation_limits(arm, "upper_arm", limits)
    assert bone.use_ik_limit_x is True
    assert abs(bone.ik_min_x - math.radians(-45.0)) < 1e-6
    assert abs(bone.ik_max_x - math.radians(45.0)) < 1e-6
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_rigging.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.rigging'`

- [ ] **Step 3: Create `pipeline/rigging.py`**

```python
import bpy


def build_bone_chain(armature, bone_specs):
    """
    Build a bone chain in armature from specs. Returns count of bones created.

    Each spec dict keys: name (str), parent (str or None), head (3-tuple),
    tail (3-tuple), lock_location, lock_rotation, lock_scale (3-tuple of bools, optional).
    """
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        edit_bones = armature.data.edit_bones
        created = {}
        for spec in bone_specs:
            bone = edit_bones.new(spec["name"])
            bone.head = spec["head"]
            bone.tail = spec["tail"]
            parent_name = spec.get("parent")
            if parent_name and parent_name in created:
                bone.parent = created[parent_name]
            created[spec["name"]] = bone
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")

    for spec in bone_specs:
        pose_bone = armature.pose.bones[spec["name"]]
        pose_bone.lock_location = spec.get("lock_location", (False, False, False))
        pose_bone.lock_rotation = spec.get("lock_rotation", (False, False, False))
        pose_bone.lock_scale = spec.get("lock_scale", (False, False, False))

    return len(bone_specs)


def add_ik_constraint(armature, bone_name, target, chain_count=2, iterations=500):
    """Add an IK constraint to bone_name on armature. Returns the constraint."""
    pose_bone = armature.pose.bones[bone_name]
    constraint = pose_bone.constraints.new("IK")
    constraint.target = target
    constraint.chain_count = chain_count
    constraint.iterations = iterations
    return constraint


def set_bone_rotation_limits(armature, bone_name, limits):
    """
    Apply IK rotation limits to a pose bone.

    limits: dict with keys from: use_ik_limit_x/y/z, ik_min_x/y/z, ik_max_x/y/z
    Values for min/max must be in radians.
    Returns the pose bone.
    """
    bone = armature.pose.bones[bone_name]
    for attr, value in limits.items():
        setattr(bone, attr, value)
    return bone
```

- [ ] **Step 4: Run `tests/test_rigging.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_rigging.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 58/58 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 58 PASSED (53 existing + 5 new).

- [ ] **Step 6: Commit**

```bash
git add pipeline/rigging.py tests/test_rigging.py
git commit -m "feat: add pipeline/rigging.py with bone chain builder, IK constraints, and rotation limits"
```

---

## Task 2: `pipeline/drivers.py` — Expression Driver Builder

**Files:**
- Create: `pipeline/drivers.py`
- Create: `tests/test_drivers.py`

- [ ] **Step 1: Create `tests/test_drivers.py`**

```python
from unittest.mock import MagicMock


def test_add_driver_calls_driver_add_with_target_path():
    from pipeline.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "location[0]", "var")
    target.driver_add.assert_called_once_with("location[0]")


def test_add_driver_sets_type_to_scripted():
    from pipeline.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "location[0]", "var")
    assert target.driver_add.return_value.driver.type == "SCRIPTED"


def test_add_driver_sets_expression():
    from pipeline.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    expr = "var * 3.14"
    add_driver(target, "location[0]", source, "location[0]", expr)
    assert target.driver_add.return_value.driver.expression == expr


def test_add_driver_creates_variable_with_single_prop_type():
    from pipeline.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "location[0]", "var")
    fcurve = target.driver_add.return_value
    var = fcurve.driver.variables.new.return_value
    assert var.type == "SINGLE_PROP"


def test_add_driver_links_source_id_and_data_path_to_variable_target():
    from pipeline.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "rotation_euler[2]", "var")
    fcurve = target.driver_add.return_value
    var_target = fcurve.driver.variables.new.return_value.targets[0]
    assert var_target.id is source
    assert var_target.data_path == "rotation_euler[2]"
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_drivers.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.drivers'`

- [ ] **Step 3: Create `pipeline/drivers.py`**

```python
def add_driver(target_obj, target_path, source_obj, source_path, expression="var"):
    """
    Add a SCRIPTED expression driver to target_obj[target_path] reading source_obj[source_path].

    The driver variable is named 'var'; expression may reference it directly (e.g. "var * 0.5").
    Returns the bpy.types.Driver object.
    """
    fcurve = target_obj.driver_add(target_path)
    driver = fcurve.driver
    driver.type = "SCRIPTED"
    driver.expression = expression

    var = driver.variables.new()
    var.name = "var"
    var.type = "SINGLE_PROP"
    vt = var.targets[0]
    vt.id = source_obj
    vt.data_path = source_path

    return driver
```

- [ ] **Step 4: Run `tests/test_drivers.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_drivers.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 63/63 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 63 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/drivers.py tests/test_drivers.py
git commit -m "feat: add pipeline/drivers.py with scripted expression driver builder"
```

---

## Task 3: `pipeline/rigging_operators.py` — Blender Operator Wrappers

**Files:**
- Create: `pipeline/rigging_operators.py`
- Create: `tests/test_rigging_operators.py`

- [ ] **Step 1: Create `tests/test_rigging_operators.py`**

```python
from unittest.mock import MagicMock, patch


def test_build_bone_chain_operator_has_correct_bl_idname():
    from pipeline.rigging_operators import BuildBoneChainOperator
    assert BuildBoneChainOperator.bl_idname == "pipeline.build_bone_chain"


def test_build_bone_chain_operator_cancels_if_active_object_is_not_armature():
    from pipeline.rigging_operators import BuildBoneChainOperator
    op = BuildBoneChainOperator()
    context = MagicMock()
    context.active_object.type = "MESH"
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_add_ik_constraint_operator_has_correct_bl_idname():
    from pipeline.rigging_operators import AddIKConstraintOperator
    assert AddIKConstraintOperator.bl_idname == "pipeline.add_ik_constraint"


def test_add_ik_constraint_operator_cancels_if_active_object_is_not_armature():
    from pipeline.rigging_operators import AddIKConstraintOperator
    op = AddIKConstraintOperator()
    op.bone_name = "forearm"
    op.chain_count = 2
    op.iterations = 500
    context = MagicMock()
    context.active_object.type = "MESH"
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_add_driver_operator_has_correct_bl_idname():
    from pipeline.rigging_operators import AddDriverOperator
    assert AddDriverOperator.bl_idname == "pipeline.add_driver"


def test_add_driver_operator_execute_returns_finished():
    from pipeline.rigging_operators import AddDriverOperator
    op = AddDriverOperator()
    op.target_path = "location[0]"
    op.source_path = "rotation_euler[2]"
    op.expression = "var"
    context = MagicMock()
    target_obj = MagicMock()
    source_obj = MagicMock()
    context.active_object = target_obj
    context.selected_objects = [target_obj, source_obj]

    with patch("pipeline.rigging_operators.add_driver", return_value=MagicMock()):
        result = op.execute(context)

    assert result == {"FINISHED"}
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_rigging_operators.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.rigging_operators'`

- [ ] **Step 3: Create `pipeline/rigging_operators.py`**

```python
import bpy
from pipeline.rigging import build_bone_chain, add_ik_constraint
from pipeline.drivers import add_driver

_ROBOT_ARM_SPECS = [
    {
        "name": "upper_arm",
        "parent": None,
        "head": (0.0, 0.0, 0.0),
        "tail": (0.0, 0.0, 1.0),
        "lock_location": (True, True, True),
        "lock_rotation": (False, False, False),
        "lock_scale": (True, True, True),
    },
    {
        "name": "forearm",
        "parent": "upper_arm",
        "head": (0.0, 0.0, 1.0),
        "tail": (0.0, 0.0, 2.0),
        "lock_location": (True, True, True),
        "lock_rotation": (False, True, True),
        "lock_scale": (True, True, True),
    },
    {
        "name": "hand",
        "parent": "forearm",
        "head": (0.0, 0.0, 2.0),
        "tail": (0.0, 0.0, 2.5),
        "lock_location": (True, True, True),
        "lock_rotation": (False, False, True),
        "lock_scale": (True, True, True),
    },
]


class BuildBoneChainOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_bone_chain"
    bl_label = "Build Robot Arm Chain"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        arm = context.active_object
        if arm is None or arm.type != "ARMATURE":
            self.report({"ERROR"}, "Active object must be an armature")
            return {"CANCELLED"}
        count = build_bone_chain(arm, _ROBOT_ARM_SPECS)
        self.report({"INFO"}, f"Built {count} bones in {arm.name}")
        return {"FINISHED"}


class AddIKConstraintOperator(bpy.types.Operator):
    bl_idname = "pipeline.add_ik_constraint"
    bl_label = "Add IK Constraint"
    bl_options = {"REGISTER", "UNDO"}

    bone_name: bpy.props.StringProperty(name="Bone Name", default="")
    chain_count: bpy.props.IntProperty(name="Chain Count", default=2, min=1)
    iterations: bpy.props.IntProperty(name="Iterations", default=500, min=1)

    def execute(self, context):
        arm = context.active_object
        if arm is None or arm.type != "ARMATURE":
            self.report({"ERROR"}, "Active object must be an armature")
            return {"CANCELLED"}
        target = bpy.data.objects.get("IK_Target")
        if target is None:
            self.report({"ERROR"}, "Object 'IK_Target' not found in scene")
            return {"CANCELLED"}
        add_ik_constraint(arm, self.bone_name, target, self.chain_count, self.iterations)
        self.report({"INFO"}, f"Added IK to {self.bone_name} (chain={self.chain_count})")
        return {"FINISHED"}


class AddDriverOperator(bpy.types.Operator):
    bl_idname = "pipeline.add_driver"
    bl_label = "Add Expression Driver"
    bl_options = {"REGISTER", "UNDO"}

    target_path: bpy.props.StringProperty(name="Target Path", default="")
    source_path: bpy.props.StringProperty(name="Source Path", default="")
    expression: bpy.props.StringProperty(name="Expression", default="var")

    def execute(self, context):
        target_obj = context.active_object
        source_objs = [o for o in context.selected_objects if o is not target_obj]
        if not source_objs:
            self.report({"ERROR"}, "Select exactly 2 objects: source and active target")
            return {"CANCELLED"}
        source_obj = source_objs[0]
        add_driver(target_obj, self.target_path, source_obj, self.source_path, self.expression)
        self.report({"INFO"}, f"Driver: {source_obj.name}.{self.source_path} → {self.expression}")
        return {"FINISHED"}
```

- [ ] **Step 4: Run `tests/test_rigging_operators.py` — confirm 6/6 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_rigging_operators.py -v
```

Expected: 6 PASSED.

- [ ] **Step 5: Run full suite — confirm 69/69 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 69 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/rigging_operators.py tests/test_rigging_operators.py
git commit -m "feat: add pipeline/rigging_operators.py with bone chain, IK, and driver operators"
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

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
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

- [ ] **Step 3: Run full suite — confirm 69/69 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 69 PASSED. If registration tests fail, run with `--cache-clear`.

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
git commit -m "feat: register bone chain, IK, and driver operators in extension lifecycle"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| Kinematic hierarchy — build bone chain from spec list | Task 1 (`build_bone_chain`) |
| Set bone origins (head/tail) | Task 1 (`bone.head`, `bone.tail`) |
| Parent bones in hierarchy | Task 1 (`bone.parent = created[parent_name]`) |
| Lock transform axes per bone | Task 1 (`pose_bone.lock_location/rotation/scale`) |
| Add IK constraint with chain_count and iterations | Task 1 (`add_ik_constraint`) |
| Per-bone IK rotation limits (min/max per axis) | Task 1 (`set_bone_rotation_limits`) |
| Driver builder linking source → target via expression | Task 2 (`add_driver`) |
| Driver type SCRIPTED with named variable | Task 2 (verified by tests) |
| Blender operator wrappers for all three tools | Task 3 (`rigging_operators.py`) |
| Registered in extension lifecycle | Task 4 |

No gaps found.

**Placeholder scan:** No TBDs, no "add error handling", no steps without code.

**Type consistency:**
- `build_bone_chain(armature, bone_specs)` → `int` — defined Task 1, used in Task 3 operator ✓
- `add_ik_constraint(armature, bone_name, target, chain_count, iterations)` → constraint — defined Task 1, used in Task 3 operator ✓
- `set_bone_rotation_limits(armature, bone_name, limits)` → pose bone — defined Task 1, not called in operators (standalone utility) ✓
- `add_driver(target_obj, target_path, source_obj, source_path, expression)` → driver — defined Task 2, used in Task 3 operator ✓
- `_ROBOT_ARM_SPECS` — defined in Task 3 (`rigging_operators.py`), used only there ✓
- All operator `bl_idname` values: `"pipeline.build_bone_chain"`, `"pipeline.add_ik_constraint"`, `"pipeline.add_driver"` — set in Task 3, verified in Task 3 tests ✓
- `drivers.py` has no `import bpy` — correct, it calls methods on passed-in objects only ✓
