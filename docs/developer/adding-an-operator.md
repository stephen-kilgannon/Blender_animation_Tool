# Adding an Operator — End-to-End Walkthrough

This guide walks through adding a new operator to the extension using the existing conventions. The example adds a `pipeline.tag_hard_surface` operator that sets a custom property on selected mesh objects.

---

## Step 1: Write the logic module

Create `pipeline/tagging.py`:

```python
def tag_hard_surface(obj, tag: str) -> None:
    obj["pipeline_tag"] = tag
```

No `bpy` import needed here — the function receives the object as an argument. Keep logic modules free of Blender operator boilerplate.

---

## Step 2: Write the operator

Create `pipeline/tagging_operators.py`:

```python
import bpy
from pipeline.tagging import tag_hard_surface


class TagHardSurfaceOperator(bpy.types.Operator):
    bl_idname = "pipeline.tag_hard_surface"
    bl_label = "Tag Hard Surface"
    bl_options = {"REGISTER", "UNDO"}

    tag: bpy.props.StringProperty(name="Tag", default="hard_surface")

    def execute(self, context):
        mesh_objects = [o for o in context.selected_objects if o.type == "MESH"]
        if not mesh_objects:
            self.report({"ERROR"}, "No mesh objects selected")
            return {"CANCELLED"}
        for obj in mesh_objects:
            tag_hard_surface(obj, self.tag)
        self.report({"INFO"}, f"Tagged {len(mesh_objects)} objects as '{self.tag}'")
        return {"FINISHED"}
```

---

## Step 3: Register in \_\_init\_\_.py

Edit `pipeline/__init__.py`:

```python
# Add import at the top with the other operator imports:
from pipeline.tagging_operators import TagHardSurfaceOperator

# Add to _classes tuple:
_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    # ... existing operators ...
    SetRenderSettingsOperator,
    TagHardSurfaceOperator,   # ← add here
)
```

---

## Step 4: Write tests

Create `tests/test_tagging.py`:

```python
from pipeline.tagging import tag_hard_surface
from unittest.mock import MagicMock

def test_tag_hard_surface_sets_property():
    obj = MagicMock()
    obj.__setitem__ = MagicMock()
    tag_hard_surface(obj, "hull_panel")
    obj.__setitem__.assert_called_once_with("pipeline_tag", "hull_panel")
```

Create `tests/test_tagging_operators.py`:

```python
import sys
from unittest.mock import MagicMock, patch

bpy_mock = sys.modules["bpy"]

from pipeline.tagging_operators import TagHardSurfaceOperator

def test_tag_operator_tags_mesh_objects():
    op = TagHardSurfaceOperator()
    op.tag = "engine_nacelle"

    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    context = MagicMock()
    context.selected_objects = [mesh_obj]

    with patch("pipeline.tagging_operators.tag_hard_surface") as mock_tag:
        result = op.execute(context)

    mock_tag.assert_called_once_with(mesh_obj, "engine_nacelle")
    assert result == {"FINISHED"}

def test_tag_operator_cancels_with_no_mesh():
    op = TagHardSurfaceOperator()
    op.tag = "test"
    non_mesh = MagicMock()
    non_mesh.type = "EMPTY"
    context = MagicMock()
    context.selected_objects = [non_mesh]

    result = op.execute(context)
    assert result == {"CANCELLED"}
```

---

## Step 5: Run tests

```bash
pytest tests/test_tagging.py tests/test_tagging_operators.py -v
```

Expected: all tests pass.

---

## Step 6: Commit

```bash
git add pipeline/tagging.py pipeline/tagging_operators.py pipeline/__init__.py \
        tests/test_tagging.py tests/test_tagging_operators.py
git commit -m "feat: add pipeline.tag_hard_surface operator"
```
