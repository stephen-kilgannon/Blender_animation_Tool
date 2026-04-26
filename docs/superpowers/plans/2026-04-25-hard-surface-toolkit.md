# Hard-Surface Modeling Toolkit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build three sci-fi pipeline utilities — boolean batch-apply, procedural greebling, and UV automation — as testable Python modules with Blender operator wrappers registered into the extension lifecycle.

**Architecture:** Pure logic lives in three focused `pipeline/` modules (`boolean_tools`, `greebling`, `uv_tools`). Operator wrappers that call those functions live in `pipeline/modeling_operators.py`. Tests run outside Blender using the existing `conftest.py` bpy mock; complex internal helpers are patched with `unittest.mock.patch` where bpy data access can't be faked through attribute assignment alone.

**Tech Stack:** Python 3.14, Blender 5.0 bpy API, `random.Random` (seeded greebling), `math`, `unittest.mock.patch`, `pytest`

**Important:** `bpy.types.Operator` resolves to `_MockOperator` from `tests/conftest.py` in tests — subclassing it works fine.

---

## File Map

| Path | Action | Responsibility |
|------|--------|---------------|
| `pipeline/boolean_tools.py` | Create | `apply_booleans(obj)`, `create_proxy(obj, ratio)` |
| `tests/test_boolean_tools.py` | Create | 5 tests for boolean_tools |
| `pipeline/greebling.py` | Create | `greebify(target_obj, detail_collection, ...)` |
| `tests/test_greebling.py` | Create | 5 tests for greebling |
| `pipeline/uv_tools.py` | Create | `smart_unwrap_selected()`, `estimate_texel_density()`, `find_overdense_objects()` |
| `tests/test_uv_tools.py` | Create | 5 tests for uv_tools |
| `pipeline/modeling_operators.py` | Create | `ApplyBooleansOperator`, `GreebifyOperator`, `SmartUnwrapOperator` |
| `tests/test_modeling_operators.py` | Create | 6 tests for operators |
| `__init__.py` | Modify | Add 3 new operators to `_classes` |

**Final test count after all tasks:** 53 (32 existing + 5 + 5 + 5 + 6)

---

## Task 1: `pipeline/boolean_tools.py` — Boolean Batch-Apply & Proxy

**Files:**
- Create: `pipeline/boolean_tools.py`
- Create: `tests/test_boolean_tools.py`

- [ ] **Step 1: Create `tests/test_boolean_tools.py`**

```python
import sys
from unittest.mock import MagicMock, call


def _make_modifier(name, mod_type):
    m = MagicMock()
    m.name = name
    m.type = mod_type
    return m


def test_apply_booleans_applies_only_boolean_modifiers():
    from pipeline.boolean_tools import apply_booleans
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    bool_mod = _make_modifier("Boolean", "BOOLEAN")
    solid_mod = _make_modifier("Solidify", "SOLIDIFY")
    obj.modifiers = [bool_mod, solid_mod]

    count = apply_booleans(obj)

    bpy.ops.object.modifier_apply.assert_called_once_with(modifier="Boolean")
    assert count == 1


def test_apply_booleans_returns_zero_when_no_booleans():
    from pipeline.boolean_tools import apply_booleans
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    obj.modifiers = [_make_modifier("Solidify", "SOLIDIFY")]

    count = apply_booleans(obj)

    bpy.ops.object.modifier_apply.assert_not_called()
    assert count == 0


def test_apply_booleans_sets_object_active():
    from pipeline.boolean_tools import apply_booleans
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    obj.modifiers = []

    apply_booleans(obj)

    assert bpy.context.view_layer.objects.active is obj


def test_create_proxy_names_proxy_with_suffix():
    from pipeline.boolean_tools import create_proxy
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    obj.name = "Starship_Hull"

    create_proxy(obj)

    name_arg = bpy.data.objects.new.call_args[0][0]
    assert name_arg == "Starship_Hull_proxy"


def test_create_proxy_adds_decimate_modifier_with_ratio():
    from pipeline.boolean_tools import create_proxy
    bpy = sys.modules["bpy"]
    obj = MagicMock()
    obj.name = "Hull"
    proxy = bpy.data.objects.new.return_value

    create_proxy(obj, ratio=0.25)

    proxy.modifiers.new.assert_called_once_with(name="Decimate", type="DECIMATE")
    assert proxy.modifiers.new.return_value.ratio == 0.25
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_boolean_tools.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.boolean_tools'`

- [ ] **Step 3: Create `pipeline/boolean_tools.py`**

```python
import bpy


def apply_booleans(obj):
    """Apply all BOOLEAN modifiers on obj in order. Returns count applied."""
    bpy.context.view_layer.objects.active = obj
    count = 0
    for mod in list(obj.modifiers):
        if mod.type == "BOOLEAN":
            bpy.ops.object.modifier_apply(modifier=mod.name)
            count += 1
    return count


def create_proxy(obj, ratio=0.1):
    """Create a decimated low-res proxy of obj. Returns the proxy object."""
    proxy = bpy.data.objects.new(f"{obj.name}_proxy", obj.data.copy())
    bpy.context.scene.collection.objects.link(proxy)
    mod = proxy.modifiers.new(name="Decimate", type="DECIMATE")
    mod.ratio = ratio
    return proxy
```

- [ ] **Step 4: Run `tests/test_boolean_tools.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_boolean_tools.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 37/37 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 37 PASSED (32 existing + 5 new).

- [ ] **Step 6: Commit**

```bash
git add pipeline/boolean_tools.py tests/test_boolean_tools.py
git commit -m "feat: add pipeline/boolean_tools.py with apply_booleans and create_proxy"
```

---

## Task 2: `pipeline/greebling.py` — Procedural Greebling

Greebling places instances from a detail collection on each face of a target mesh. The random seed is the target object's name, so the same object always produces identical output.

**Files:**
- Create: `pipeline/greebling.py`
- Create: `tests/test_greebling.py`

- [ ] **Step 1: Create `tests/test_greebling.py`**

```python
import sys
import math
from unittest.mock import MagicMock


def _make_target(name, poly_centers):
    """Return a mock target object with the given face centers."""
    target = MagicMock()
    target.name = name
    polys = []
    for center in poly_centers:
        p = MagicMock()
        p.center = center
        polys.append(p)
    mesh = MagicMock()
    mesh.polygons = polys
    target.evaluated_get.return_value.to_mesh.return_value = mesh
    return target


def _make_detail_coll(obj_names):
    """Return a mock collection with one MagicMock object per name."""
    coll = MagicMock()
    objs = []
    for n in obj_names:
        o = MagicMock()
        o.name = n
        o.data = MagicMock()
        objs.append(o)
    coll.objects = objs
    return coll


def test_greebify_returns_empty_when_collection_has_no_objects():
    from pipeline.greebling import greebify
    target = _make_target("hull", [(0.0, 0.0, 0.0)])
    coll = MagicMock()
    coll.objects = []
    assert greebify(target, coll) == []


def test_greebify_creates_one_instance_per_face():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]
    created = []
    bpy.data.objects.new.side_effect = lambda n, d: (lambda m: created.append(m) or m)(MagicMock())

    target = _make_target("hull", [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (2.0, 0.0, 0.0)])
    coll = _make_detail_coll(["gear"])

    result = greebify(target, coll)

    bpy.data.objects.new.side_effect = None
    assert len(result) == 3


def test_greebify_scale_within_bounds():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]
    instances = []
    bpy.data.objects.new.side_effect = lambda n, d: (lambda m: instances.append(m) or m)(MagicMock())

    target = _make_target("hull", [(float(i), 0.0, 0.0) for i in range(10)])
    coll = _make_detail_coll(["rivet"])

    greebify(target, coll, min_scale=0.5, max_scale=1.5)

    bpy.data.objects.new.side_effect = None
    for inst in instances:
        s = inst.scale[0]
        assert 0.5 <= s <= 1.5, f"scale {s} out of [0.5, 1.5]"


def test_greebify_xy_rotation_clamped():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]
    instances = []
    bpy.data.objects.new.side_effect = lambda n, d: (lambda m: instances.append(m) or m)(MagicMock())

    target = _make_target("hull", [(float(i), 0.0, 0.0) for i in range(20)])
    coll = _make_detail_coll(["panel"])
    clamp_deg = 30.0
    clamp_rad = math.radians(clamp_deg)

    greebify(target, coll, rot_clamp_deg=clamp_deg)

    bpy.data.objects.new.side_effect = None
    for inst in instances:
        rx, ry, rz = inst.rotation_euler
        assert -clamp_rad <= rx <= clamp_rad, f"rx={rx} outside ±{clamp_rad}"
        assert -clamp_rad <= ry <= clamp_rad, f"ry={ry} outside ±{clamp_rad}"


def test_greebify_is_reproducible_with_same_object_name():
    from pipeline.greebling import greebify
    bpy = sys.modules["bpy"]

    poly_centers = [(0.0, 0.0, 0.0)]
    coll = _make_detail_coll(["bolt"])

    scales = []
    for _ in range(2):
        inst = MagicMock()
        bpy.data.objects.new.side_effect = lambda n, d, _inst=inst: _inst
        target = _make_target("hull_same_name", poly_centers)
        greebify(target, coll)
        scales.append(inst.scale)

    bpy.data.objects.new.side_effect = None
    assert scales[0] == scales[1], "Same object name must produce same scale"
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_greebling.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.greebling'`

- [ ] **Step 3: Create `pipeline/greebling.py`**

```python
import math
import random
import bpy


def greebify(target_obj, detail_collection, min_scale=0.8, max_scale=1.2, rot_clamp_deg=30.0):
    """
    Place instances from detail_collection on each face of target_obj.

    Seed: target_obj.name — same object always produces identical placement.
    Rotation X/Y clamped to ±rot_clamp_deg; Z is free (0–360°).
    Returns list of created instance objects.
    """
    detail_objects = list(detail_collection.objects)
    if not detail_objects:
        return []

    rng = random.Random(target_obj.name)
    clamp = math.radians(rot_clamp_deg)
    scene = bpy.context.scene

    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = target_obj.evaluated_get(depsgraph)
    mesh = obj_eval.to_mesh()

    instances = []
    try:
        for poly in mesh.polygons:
            src = detail_objects[rng.randrange(len(detail_objects))]
            instance = bpy.data.objects.new(f"{src.name}_grb", src.data)
            scene.collection.objects.link(instance)
            instance.location = poly.center
            s = rng.uniform(min_scale, max_scale)
            instance.scale = (s, s, s)
            rx = rng.uniform(-clamp, clamp)
            ry = rng.uniform(-clamp, clamp)
            rz = rng.uniform(0.0, 2.0 * math.pi)
            instance.rotation_euler = (rx, ry, rz)
            instances.append(instance)
    finally:
        obj_eval.to_mesh_clear()

    return instances
```

- [ ] **Step 4: Run `tests/test_greebling.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_greebling.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 42/42 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 42 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/greebling.py tests/test_greebling.py
git commit -m "feat: add pipeline/greebling.py with seeded procedural face instancing"
```

---

## Task 3: `pipeline/uv_tools.py` — UV Automation & Texel Density

**Files:**
- Create: `pipeline/uv_tools.py`
- Create: `tests/test_uv_tools.py`

- [ ] **Step 1: Create `tests/test_uv_tools.py`**

```python
import sys
from unittest.mock import MagicMock, patch


def test_estimate_texel_density_basic_calculation():
    from pipeline.uv_tools import estimate_texel_density
    # 50% UV coverage, 100 world units², 1024px texture
    result = estimate_texel_density(0.5, 100.0, texture_size=1024)
    assert abs(result - (0.5 * 1024 * 1024 / 100.0)) < 0.001


def test_estimate_texel_density_returns_zero_for_zero_world_area():
    from pipeline.uv_tools import estimate_texel_density
    assert estimate_texel_density(0.5, 0.0, texture_size=1024) == 0.0


def test_smart_unwrap_selected_returns_count_of_processed_objects():
    from pipeline.uv_tools import smart_unwrap_selected
    obj1, obj2 = MagicMock(), MagicMock()
    count = smart_unwrap_selected([obj1, obj2])
    assert count == 2


def test_smart_unwrap_selected_calls_smart_project_for_each_object():
    from pipeline.uv_tools import smart_unwrap_selected
    bpy = sys.modules["bpy"]
    bpy.ops.uv.smart_project.reset_mock()
    obj = MagicMock()
    smart_unwrap_selected([obj])
    bpy.ops.uv.smart_project.assert_called()


def test_find_overdense_returns_only_objects_above_threshold():
    from pipeline import uv_tools
    obj_high = MagicMock()
    obj_low = MagicMock()

    # Patch internal helpers so we control the density inputs precisely
    with patch.object(uv_tools, "_uv_coverage", side_effect=[1.0, 0.001]):
        with patch.object(uv_tools, "_world_area", side_effect=[1.0, 1000.0]):
            # obj_high: 1.0 * 100² / 1.0 = 10000 (above 5000)
            # obj_low:  0.001 * 100² / 1000.0 = 0.01 (below 5000)
            result = uv_tools.find_overdense_objects(
                [obj_high, obj_low], texture_size=100, max_density=5000.0
            )

    assert len(result) == 1
    assert result[0][0] is obj_high
    assert result[0][1] > 5000.0
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_uv_tools.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.uv_tools'`

- [ ] **Step 3: Create `pipeline/uv_tools.py`**

```python
import bpy


def smart_unwrap_selected(objects):
    """Apply smart UV project to each object. Returns count of processed objects."""
    count = 0
    for obj in objects:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.editmode_toggle()
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project()
        bpy.ops.object.editmode_toggle()
        count += 1
    return count


def estimate_texel_density(uv_area_fraction, world_surface_area, texture_size=1024):
    """
    Calculate texel density in texels per unit².

    uv_area_fraction: fraction [0.0–1.0] of UV space occupied by the mesh
    world_surface_area: total polygon surface area in scene units
    texture_size: texture resolution in pixels (square assumed)
    """
    if world_surface_area <= 0.0:
        return 0.0
    return (uv_area_fraction * texture_size * texture_size) / world_surface_area


def _uv_coverage(obj):
    """Fraction [0.0–1.0] of UV space used by obj's active UV map."""
    uv_layer = obj.data.uv_layers.active
    if uv_layer is None:
        return 0.0
    loops = list(uv_layer.data)
    if not loops:
        return 0.0
    total = sum(abs(loop.uv[0]) * abs(loop.uv[1]) for loop in loops)
    return min(total / len(loops), 1.0)


def _world_area(obj):
    """Total polygon surface area of obj in scene units."""
    return sum(p.area for p in obj.data.polygons)


def find_overdense_objects(objects, texture_size=1024, max_density=10.0):
    """Return list of (obj, density) pairs where density exceeds max_density."""
    results = []
    for obj in objects:
        uv_frac = _uv_coverage(obj)
        world = _world_area(obj)
        density = estimate_texel_density(uv_frac, world, texture_size)
        if density > max_density:
            results.append((obj, density))
    return results
```

- [ ] **Step 4: Run `tests/test_uv_tools.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_uv_tools.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 47/47 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 47 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/uv_tools.py tests/test_uv_tools.py
git commit -m "feat: add pipeline/uv_tools.py with smart unwrap and texel density check"
```

---

## Task 4: `pipeline/modeling_operators.py` — Blender Operator Wrappers

**Files:**
- Create: `pipeline/modeling_operators.py`
- Create: `tests/test_modeling_operators.py`

- [ ] **Step 1: Create `tests/test_modeling_operators.py`**

```python
from unittest.mock import MagicMock, patch


def test_apply_booleans_operator_has_correct_bl_idname():
    from pipeline.modeling_operators import ApplyBooleansOperator
    assert ApplyBooleansOperator.bl_idname == "pipeline.apply_booleans"


def test_apply_booleans_operator_skips_non_mesh_objects():
    from pipeline.modeling_operators import ApplyBooleansOperator
    op = ApplyBooleansOperator()
    context = MagicMock()
    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    light_obj = MagicMock()
    light_obj.type = "LIGHT"
    context.selected_objects = [mesh_obj, light_obj]

    with patch("pipeline.modeling_operators.apply_booleans", return_value=1) as mock_ab:
        result = op.execute(context)

    mock_ab.assert_called_once_with(mesh_obj)
    assert result == {"FINISHED"}


def test_greebify_operator_has_correct_bl_idname():
    from pipeline.modeling_operators import GreebifyOperator
    assert GreebifyOperator.bl_idname == "pipeline.greebify"


def test_greebify_operator_cancels_when_active_object_is_not_mesh():
    from pipeline.modeling_operators import GreebifyOperator
    op = GreebifyOperator()
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_smart_unwrap_operator_has_correct_bl_idname():
    from pipeline.modeling_operators import SmartUnwrapOperator
    assert SmartUnwrapOperator.bl_idname == "pipeline.smart_unwrap"


def test_smart_unwrap_operator_execute_returns_finished():
    from pipeline.modeling_operators import SmartUnwrapOperator
    op = SmartUnwrapOperator()
    context = MagicMock()
    context.selected_objects = []

    with patch("pipeline.modeling_operators.smart_unwrap_selected", return_value=0):
        with patch("pipeline.modeling_operators.find_overdense_objects", return_value=[]):
            result = op.execute(context)

    assert result == {"FINISHED"}
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_modeling_operators.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.modeling_operators'`

- [ ] **Step 3: Create `pipeline/modeling_operators.py`**

```python
import bpy
from pipeline.boolean_tools import apply_booleans, create_proxy
from pipeline.greebling import greebify
from pipeline.uv_tools import smart_unwrap_selected, find_overdense_objects


class ApplyBooleansOperator(bpy.types.Operator):
    bl_idname = "pipeline.apply_booleans"
    bl_label = "Apply All Booleans"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        count = sum(
            apply_booleans(obj)
            for obj in context.selected_objects
            if obj.type == "MESH"
        )
        self.report({"INFO"}, f"Applied {count} boolean modifiers")
        return {"FINISHED"}


class GreebifyOperator(bpy.types.Operator):
    bl_idname = "pipeline.greebify"
    bl_label = "Greebify Selected"
    bl_options = {"REGISTER", "UNDO"}

    min_scale: bpy.props.FloatProperty(name="Min Scale", default=0.8, min=0.01)
    max_scale: bpy.props.FloatProperty(name="Max Scale", default=1.2, min=0.01)
    rot_clamp_deg: bpy.props.FloatProperty(name="Rotation Clamp (deg)", default=30.0)

    def execute(self, context):
        target = context.active_object
        if target is None or target.type != "MESH":
            self.report({"ERROR"}, "Active object must be a mesh")
            return {"CANCELLED"}
        coll = bpy.data.collections.get("GreebleDetails")
        if coll is None:
            self.report({"ERROR"}, "Collection 'GreebleDetails' not found in scene")
            return {"CANCELLED"}
        instances = greebify(target, coll, self.min_scale, self.max_scale, self.rot_clamp_deg)
        self.report({"INFO"}, f"Created {len(instances)} greeble instances")
        return {"FINISHED"}


class SmartUnwrapOperator(bpy.types.Operator):
    bl_idname = "pipeline.smart_unwrap"
    bl_label = "Smart Unwrap Selected"
    bl_options = {"REGISTER", "UNDO"}

    texture_size: bpy.props.IntProperty(name="Texture Size", default=1024, min=64)
    max_density: bpy.props.FloatProperty(name="Max Texel Density", default=10.0, min=0.1)

    def execute(self, context):
        mesh_objects = [o for o in context.selected_objects if o.type == "MESH"]
        count = smart_unwrap_selected(mesh_objects)
        overdense = find_overdense_objects(mesh_objects, self.texture_size, self.max_density)
        if overdense:
            names = ", ".join(o.name for o, _ in overdense)
            self.report({"WARNING"}, f"High texel density on: {names}")
        self.report({"INFO"}, f"Unwrapped {count} objects")
        return {"FINISHED"}
```

- [ ] **Step 4: Run `tests/test_modeling_operators.py` — confirm 6/6 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_modeling_operators.py -v
```

Expected: 6 PASSED.

- [ ] **Step 5: Run full suite — confirm 53/53 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 53 PASSED.

- [ ] **Step 6: Commit**

```bash
git add pipeline/modeling_operators.py tests/test_modeling_operators.py
git commit -m "feat: add pipeline/modeling_operators.py with boolean, greeble, and UV operators"
```

---

## Task 5: Wire `__init__.py` — Add Three New Operators

**Files:**
- Modify: `__init__.py`

- [ ] **Step 1: Read current `__init__.py`**

It currently contains:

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

- [ ] **Step 3: Run full suite — all 53 must PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 53 PASSED. If registration tests fail, the most likely cause is a cached `pipeline.modeling_operators` in `sys.modules` with an old import; restarting pytest (not just re-running) resolves it.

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
git commit -m "feat: register boolean, greeble, and UV operators in extension lifecycle"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| Boolean batch-apply on selected objects | Task 1 (`apply_booleans`) |
| Low-res proxy generation for layout dept | Task 1 (`create_proxy`) |
| Procedural greebling with controlled randomisation | Task 2 (`greebify`) |
| Reproducible output per-object via name seed | Task 2 (seeded `random.Random`) |
| Scale within min/max range | Task 2 (verified by test) |
| Rotation clamped per-axis (X/Y ±N°, Z free) | Task 2 (verified by test) |
| Batch UV unwrap with smart UV project | Task 3 (`smart_unwrap_selected`) |
| Texel density calculation | Task 3 (`estimate_texel_density`) |
| Report objects exceeding density threshold | Task 3 (`find_overdense_objects`) |
| Blender operator wrappers for all three tools | Task 4 (`modeling_operators.py`) |
| Registered in extension lifecycle | Task 5 |

No gaps found.

**Placeholder scan:** No TBDs, no steps without code, no "add error handling".

**Type consistency:**
- `apply_booleans(obj)` → `int` — defined Task 1, used in Task 4 operator ✓
- `create_proxy(obj, ratio=0.1)` — defined Task 1, not called in later tasks ✓
- `greebify(target_obj, detail_collection, min_scale, max_scale, rot_clamp_deg)` → `list` — defined Task 2, used in Task 4 ✓
- `smart_unwrap_selected(objects)` → `int` — defined Task 3, used Task 4 ✓
- `find_overdense_objects(objects, texture_size, max_density)` → `list[tuple]` — defined Task 3, used Task 4 ✓
- `_uv_coverage`, `_world_area` — private helpers in `uv_tools`, patched in Task 3 test — consistent ✓
- All operator `bl_idname` values: `"pipeline.apply_booleans"`, `"pipeline.greebify"`, `"pipeline.smart_unwrap"` — set in Task 4, verified in Task 4 tests ✓
