# Procedural Shading & Headless Rendering Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a procedural PBR shader generator that wires Noise and Voronoi texture nodes into a Principled BSDF, a render settings configurator, a headless CLI command builder, and two Blender operator wrappers — all registered into the extension lifecycle.

**Architecture:** Node tree logic lives in `pipeline/shading.py` (imports bpy). Render settings and CLI command building live in `pipeline/render_utils.py` (no imports — operates on passed objects or returns pure data). Operator wrappers live in `pipeline/render_operators.py`. Tests patch `pipeline.shading.bpy` locally for clean isolation; `render_utils.py` tests use only local MagicMock objects.

**Tech Stack:** Python 3.14, Blender 5.0 bpy Node API (`bpy.data.materials.new`, `mat.node_tree.nodes.new`, `mat.node_tree.links.new`, `ShaderNodeBsdfPrincipled`, `ShaderNodeTexNoise`, `ShaderNodeTexVoronoi`, `ShaderNodeOutputMaterial`), `unittest.mock`, `pytest`

---

## File Map

| Path | Action | Responsibility |
|------|--------|----------------|
| `pipeline/shading.py` | Create | `create_pbr_shader()` — node tree builder |
| `tests/test_shading.py` | Create | 5 tests for shading.py |
| `pipeline/render_utils.py` | Create | `set_render_settings()`, `build_render_command()` — no imports |
| `tests/test_render_utils.py` | Create | 5 tests for render_utils.py |
| `pipeline/render_operators.py` | Create | `CreatePBRShaderOperator`, `SetRenderSettingsOperator` |
| `tests/test_render_operators.py` | Create | 4 tests for operators |
| `__init__.py` | Modify | Add 2 new operators to `_classes` (total 15) |

**Final test count after all tasks:** 125 (111 existing + 5 + 5 + 4)

---

## Task 1: `pipeline/shading.py` — Procedural PBR Shader Builder

**Files:**
- Create: `pipeline/shading.py`
- Create: `tests/test_shading.py`

`shading.py` imports `bpy`. All tests patch `"pipeline.shading.bpy"` to get a clean mock with known call counts — the global bpy mock from conftest would accumulate call state across tests.

- [ ] **Step 1: Create `tests/test_shading.py`**

```python
from unittest.mock import MagicMock, patch


def test_create_pbr_shader_creates_new_material():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        mock_bpy.data.materials.new.assert_called_once()


def test_create_pbr_shader_enables_nodes():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert mat.use_nodes is True


def test_create_pbr_shader_creates_four_nodes():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert mat.node_tree.nodes.new.call_count == 4


def test_create_pbr_shader_assigns_material_to_obj():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        obj.data.materials.append.assert_called_once_with(mat)


def test_create_pbr_shader_returns_material():
    from pipeline.shading import create_pbr_shader
    obj = MagicMock()
    obj.name = "Starship"
    with patch("pipeline.shading.bpy") as mock_bpy:
        mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mat
        result = create_pbr_shader(obj, roughness_seed=42, color_seed=7)
        assert result is mat
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_shading.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.shading'`

- [ ] **Step 3: Create `pipeline/shading.py`**

```python
import bpy


def create_pbr_shader(obj, roughness_seed, color_seed):
    """
    Build a procedural PBR material and assign it to obj.

    Creates a Noise Texture (roughness variation) and Voronoi Texture (color variation),
    both wired into a Principled BSDF. Seeds are offset by obj.name's character sum so
    identical seed values produce unique results across different objects in the scene.
    Returns the new material.
    """
    name_offset = sum(ord(c) for c in obj.name)

    mat = bpy.data.materials.new(name=f"{obj.name}_pbr")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    links = mat.node_tree.links

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    noise = nodes.new("ShaderNodeTexNoise")
    voronoi = nodes.new("ShaderNodeTexVoronoi")
    output = nodes.new("ShaderNodeOutputMaterial")

    noise.inputs["Scale"].default_value = (name_offset + roughness_seed) % 20 + 1
    voronoi.inputs["Scale"].default_value = (name_offset + color_seed) % 20 + 1

    links.new(noise.outputs["Fac"], bsdf.inputs["Roughness"])
    links.new(voronoi.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    obj.data.materials.append(mat)
    return mat
```

- [ ] **Step 4: Run `tests/test_shading.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_shading.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 116/116 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 116 PASSED (111 + 5).

- [ ] **Step 6: Commit**

```bash
git add pipeline/shading.py tests/test_shading.py
git commit -m "feat: add pipeline/shading.py with procedural PBR shader builder"
```

---

## Task 2: `pipeline/render_utils.py` — Render Settings & CLI Command Builder

**Files:**
- Create: `pipeline/render_utils.py`
- Create: `tests/test_render_utils.py`

`render_utils.py` has **no imports** — `set_render_settings` only sets attributes on a passed `scene` object, and `build_render_command` returns a plain list. Tests use only local `MagicMock()` objects; no patching of the global bpy mock is needed.

- [ ] **Step 1: Create `tests/test_render_utils.py`**

```python
from unittest.mock import MagicMock


def test_set_render_settings_sets_engine():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert scene.render.engine == "CYCLES"


def test_set_render_settings_sets_resolution_and_frame_range():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert scene.render.resolution_x == 1920
    assert scene.render.resolution_y == 1080
    assert scene.frame_start == 1
    assert scene.frame_end == 50


def test_set_render_settings_sets_output_path_and_format():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/frame_", file_format="OPEN_EXR")
    assert scene.render.filepath == "/output/frame_"
    assert scene.render.image_settings.file_format == "OPEN_EXR"


def test_set_render_settings_returns_scene():
    from pipeline.render_utils import set_render_settings
    scene = MagicMock()
    result = set_render_settings(scene, "CYCLES", 1920, 1080, 1, 50, "/output/")
    assert result is scene


def test_build_render_command_returns_correct_arg_list():
    from pipeline.render_utils import build_render_command
    cmd = build_render_command(
        "/usr/bin/blender",
        "scene.blend",
        1,
        50,
        "/output/frame_",
    )
    assert cmd[0] == "/usr/bin/blender"
    assert "--background" in cmd
    assert "scene.blend" in cmd
    assert "--render-output" in cmd
    assert "/output/frame_" in cmd
    assert "--render-anim" in cmd
    assert "--frame-start" in cmd
    assert "1" in cmd
    assert "--frame-end" in cmd
    assert "50" in cmd
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_render_utils.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.render_utils'`

- [ ] **Step 3: Create `pipeline/render_utils.py`**

```python
def set_render_settings(scene, engine, resolution_x, resolution_y,
                        frame_start, frame_end, output_path, file_format="PNG"):
    """
    Configure scene render settings for headless or interactive rendering.

    engine: "CYCLES" for path tracing (cinematic output),
            "BLENDER_EEVEE_NEXT" for rasterization (fast previs).
    Returns scene.
    """
    scene.render.engine = engine
    scene.render.resolution_x = resolution_x
    scene.render.resolution_y = resolution_y
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.render.filepath = output_path
    scene.render.image_settings.file_format = file_format
    return scene


def build_render_command(blender_exe, blend_file, frame_start, frame_end, output_path):
    """
    Build a headless Blender render command as a list for subprocess.run.

    Returns the argument list — caller is responsible for executing it.
    Always renders the full frame_start..frame_end range as an animation sequence.
    """
    return [
        blender_exe,
        "--background",
        blend_file,
        "--render-output", output_path,
        "--render-format", "PNG",
        "--frame-start", str(frame_start),
        "--frame-end", str(frame_end),
        "--render-anim",
    ]
```

- [ ] **Step 4: Run `tests/test_render_utils.py` — confirm 5/5 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_render_utils.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Run full suite — confirm 121/121 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 121 PASSED (116 + 5).

- [ ] **Step 6: Commit**

```bash
git add pipeline/render_utils.py tests/test_render_utils.py
git commit -m "feat: add pipeline/render_utils.py with render settings and CLI command builder"
```

---

## Task 3: `pipeline/render_operators.py` — Blender Operator Wrappers

**Files:**
- Create: `pipeline/render_operators.py`
- Create: `tests/test_render_operators.py`

- [ ] **Step 1: Create `tests/test_render_operators.py`**

```python
from unittest.mock import MagicMock, patch


def test_create_pbr_shader_operator_has_correct_bl_idname():
    from pipeline.render_operators import CreatePBRShaderOperator
    assert CreatePBRShaderOperator.bl_idname == "pipeline.create_pbr_shader"


def test_create_pbr_shader_operator_cancels_if_no_active_object():
    from pipeline.render_operators import CreatePBRShaderOperator
    op = CreatePBRShaderOperator()
    op.roughness_seed = 0
    op.color_seed = 0
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_set_render_settings_operator_has_correct_bl_idname():
    from pipeline.render_operators import SetRenderSettingsOperator
    assert SetRenderSettingsOperator.bl_idname == "pipeline.set_render_settings"


def test_set_render_settings_operator_execute_returns_finished():
    from pipeline.render_operators import SetRenderSettingsOperator
    op = SetRenderSettingsOperator()
    op.engine = "CYCLES"
    op.resolution_x = 1920
    op.resolution_y = 1080
    op.frame_start = 1
    op.frame_end = 50
    op.output_path = "//render/"
    op.file_format = "PNG"
    context = MagicMock()
    with patch("pipeline.render_operators.set_render_settings"):
        result = op.execute(context)
    assert result == {"FINISHED"}
```

- [ ] **Step 2: Run tests — confirm FAIL**

```bash
.venv/Scripts/pytest.exe tests/test_render_operators.py -v
```

Expected: `ModuleNotFoundError: No module named 'pipeline.render_operators'`

- [ ] **Step 3: Create `pipeline/render_operators.py`**

```python
import bpy
from pipeline.shading import create_pbr_shader
from pipeline.render_utils import set_render_settings


class CreatePBRShaderOperator(bpy.types.Operator):
    bl_idname = "pipeline.create_pbr_shader"
    bl_label = "Create PBR Shader"
    bl_options = {"REGISTER", "UNDO"}

    roughness_seed: bpy.props.IntProperty(name="Roughness Seed", default=0)
    color_seed: bpy.props.IntProperty(name="Color Seed", default=0)

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        create_pbr_shader(obj, roughness_seed=self.roughness_seed, color_seed=self.color_seed)
        self.report({"INFO"}, f"Created PBR shader for {obj.name}")
        return {"FINISHED"}


class SetRenderSettingsOperator(bpy.types.Operator):
    bl_idname = "pipeline.set_render_settings"
    bl_label = "Set Render Settings"
    bl_options = {"REGISTER", "UNDO"}

    engine: bpy.props.StringProperty(name="Engine", default="CYCLES")
    resolution_x: bpy.props.IntProperty(name="Width", default=1920)
    resolution_y: bpy.props.IntProperty(name="Height", default=1080)
    frame_start: bpy.props.IntProperty(name="Frame Start", default=1)
    frame_end: bpy.props.IntProperty(name="Frame End", default=250)
    output_path: bpy.props.StringProperty(name="Output Path", default="//render/")
    file_format: bpy.props.StringProperty(name="File Format", default="PNG")

    def execute(self, context):
        set_render_settings(
            context.scene,
            engine=self.engine,
            resolution_x=self.resolution_x,
            resolution_y=self.resolution_y,
            frame_start=self.frame_start,
            frame_end=self.frame_end,
            output_path=self.output_path,
            file_format=self.file_format,
        )
        self.report(
            {"INFO"},
            f"Render settings: {self.engine} {self.resolution_x}x{self.resolution_y} "
            f"frames {self.frame_start}-{self.frame_end}",
        )
        return {"FINISHED"}
```

- [ ] **Step 4: Run `tests/test_render_operators.py` — confirm 4/4 PASS**

```bash
.venv/Scripts/pytest.exe tests/test_render_operators.py -v
```

Expected: 4 PASSED.

- [ ] **Step 5: Run full suite — confirm 125/125 PASS**

```bash
.venv/Scripts/pytest.exe tests/ -v
```

Expected: 125 PASSED (121 + 4).

- [ ] **Step 6: Commit**

```bash
git add pipeline/render_operators.py tests/test_render_operators.py
git commit -m "feat: add pipeline/render_operators.py with PBR shader and render settings operators"
```

---

## Task 4: Wire `__init__.py` — Add Two New Operators

**Files:**
- Modify: `__init__.py`

- [ ] **Step 1: Read current `__init__.py`**

It currently contains 13 operators and ends with:

```python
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
from pipeline.render_operators import (
    CreatePBRShaderOperator,
    SetRenderSettingsOperator,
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
    BuildShotCollectionsOperator,
    CreatePBRShaderOperator,
    SetRenderSettingsOperator,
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

- [ ] **Step 3: Run full suite — confirm 125/125 PASS**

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
git commit -m "feat: register PBR shader and render settings operators in extension lifecycle"
```

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| `create_pbr_shader(obj, roughness_seed, color_seed)` → material | Task 1 |
| Principled BSDF + Noise Texture (roughness) + Voronoi Texture (color) + Material Output | Task 1 (4 nodes) |
| Seeds offset by `obj.name` character sum for per-object uniqueness | Task 1 (`name_offset = sum(ord(c) for c in obj.name)`) |
| Material assigned to `obj` | Task 1 (`obj.data.materials.append(mat)`) |
| `set_render_settings(scene, engine, resolution_x, resolution_y, frame_start, frame_end, output_path, file_format="PNG")` → scene | Task 2 |
| Sets `scene.render.engine`, `resolution_x/y`, `frame_start/end`, `filepath`, `image_settings.file_format` | Task 2 |
| `build_render_command(blender_exe, blend_file, frame_start, frame_end, output_path)` → list[str] | Task 2 |
| Command includes `--background`, `--render-output`, `--render-format`, `--frame-start`, `--frame-end`, `--render-anim` | Task 2 |
| `CreatePBRShaderOperator` — `bl_idname = "pipeline.create_pbr_shader"`, cancels if no active object | Task 3 |
| `SetRenderSettingsOperator` — `bl_idname = "pipeline.set_render_settings"`, all properties wired | Task 3 |
| Both operators registered in extension lifecycle | Task 4 |

No gaps found.

**Placeholder scan:** No TBDs, no "add validation", all steps have complete code.

**Type consistency:**
- `create_pbr_shader(obj, roughness_seed, color_seed)` → material — defined Task 1, imported and called in Task 3 operator ✓
- `set_render_settings(scene, engine, resolution_x, resolution_y, frame_start, frame_end, output_path, file_format)` → scene — defined Task 2, imported and called in Task 3 operator with all keyword args ✓
- `build_render_command(blender_exe, blend_file, frame_start, frame_end, output_path)` → list[str] — defined Task 2, standalone utility not used in operators ✓
- `CreatePBRShaderOperator.bl_idname = "pipeline.create_pbr_shader"` — set Task 3, verified Task 3 test, registered Task 4 ✓
- `SetRenderSettingsOperator.bl_idname = "pipeline.set_render_settings"` — set Task 3, verified Task 3 test, registered Task 4 ✓
- `nodes.new` called 4 times: `"ShaderNodeBsdfPrincipled"`, `"ShaderNodeTexNoise"`, `"ShaderNodeTexVoronoi"`, `"ShaderNodeOutputMaterial"` — test verifies `call_count == 4` ✓
- `op.roughness_seed`, `op.color_seed` set in Task 3 test match `self.roughness_seed`, `self.color_seed` used in Task 3 operator ✓
- `op.engine`, `op.resolution_x`, `op.resolution_y`, `op.frame_start`, `op.frame_end`, `op.output_path`, `op.file_format` set in Task 3 test match property names in Task 3 operator ✓
