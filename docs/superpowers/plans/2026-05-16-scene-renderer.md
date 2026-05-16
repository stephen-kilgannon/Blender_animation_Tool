# Scene Renderer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `pipeline/render_scenes.py` — a standalone Blender script that opens assembled scene `.blend` files and renders their full frame range as PNG image sequences to `output/<shot_name>/`.

**Architecture:** New script mirrors `render_batch.py` in structure: pure Python helpers for path logic (fully testable without bpy), one bpy-dependent `render_scene` function (mocked in tests), and a `main()` CLI with `--shot`/`--all` flags. Wired into `build_all.py` as the final "Render scenes" step.

**Tech Stack:** Python 3.11, Blender 5.0 bpy (headless), pytest + unittest.mock, fake-bpy-module (via conftest.py global mock)

---

## File Map

| Action | Path | Responsibility |
|---|---|---|
| Create | `pipeline/render_scenes.py` | Scene renderer script |
| Create | `tests/test_render_scenes.py` | 5 tests for pure Python + mocked bpy function |
| Modify | `pipeline/build_all.py` | Add "Render scenes" step |

---

### Task 1: Pure Python helpers and their tests

**Files:**
- Create: `tests/test_render_scenes.py`
- Create: `pipeline/render_scenes.py` (pure Python section only)

- [ ] **Step 1: Write the four failing tests**

Create `tests/test_render_scenes.py`:

```python
import os
import pytest
from unittest.mock import MagicMock, patch


def test_list_scene_files_returns_only_blend_sorted(tmp_path):
    (tmp_path / "b_shot.blend").touch()
    (tmp_path / "a_shot.blend").touch()
    (tmp_path / "readme.txt").touch()
    from pipeline.render_scenes import list_scene_files
    result = list_scene_files(str(tmp_path))
    assert result == [
        str(tmp_path / "a_shot.blend"),
        str(tmp_path / "b_shot.blend"),
    ]


def test_list_scene_files_empty_when_dir_empty(tmp_path):
    from pipeline.render_scenes import list_scene_files
    assert list_scene_files(str(tmp_path)) == []


def test_shot_name_from_path():
    from pipeline.render_scenes import shot_name_from_path
    assert shot_name_from_path("scenes/office_scene_01.blend") == "office_scene_01"


def test_frame_output_path():
    from pipeline.render_scenes import frame_output_path
    result = frame_output_path("output", "office_scene_01")
    assert result == os.path.join("output", "office_scene_01", "frame_####.png")
```

- [ ] **Step 2: Run to confirm all four fail**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_render_scenes.py -v
```

Expected: 4 errors — `ModuleNotFoundError: No module named 'pipeline.render_scenes'`

- [ ] **Step 3: Create `pipeline/render_scenes.py` with pure Python functions**

```python
import argparse
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy


def list_scene_files(scenes_dir: str) -> list[str]:
    if not os.path.isdir(scenes_dir):
        return []
    return sorted(
        os.path.join(scenes_dir, f)
        for f in os.listdir(scenes_dir)
        if f.endswith(".blend")
    )


def shot_name_from_path(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def frame_output_path(output_dir: str, shot_name: str) -> str:
    return os.path.join(output_dir, shot_name, "frame_####.png")


def render_scene(shot_name: str, blend_path: str, output_dir: str) -> None:
    pass  # implemented in Task 2


def main() -> None:
    pass  # implemented in Task 2


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run to confirm the four tests pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_render_scenes.py -v
```

Expected: 4 PASSED, 0 failed (the render_scene test doesn't exist yet)

- [ ] **Step 5: Commit**

```powershell
git add pipeline/render_scenes.py tests/test_render_scenes.py
git commit -m "feat: add render_scenes pure Python helpers with tests"
```

---

### Task 2: render_scene, main(), and CLI

**Files:**
- Modify: `pipeline/render_scenes.py` (fill in `render_scene` and `main`)
- Modify: `tests/test_render_scenes.py` (add test 5)

- [ ] **Step 1: Write the failing test for render_scene**

Append to `tests/test_render_scenes.py`:

```python
def test_render_scene_calls_animation_render(tmp_path):
    mock_bpy = MagicMock()
    mock_scene = MagicMock()
    mock_bpy.context.scene = mock_scene
    mock_node = MagicMock()
    mock_bpy.data.worlds.new.return_value.node_tree.nodes.get.return_value = mock_node

    with patch("pipeline.render_scenes.bpy", mock_bpy), \
         patch("pipeline.render_scenes.os.makedirs"):
        from pipeline.render_scenes import render_scene
        render_scene("office_scene_01", "scenes/office_scene_01.blend", str(tmp_path))

    mock_bpy.ops.render.render.assert_called_once_with(animation=True)
```

- [ ] **Step 2: Run to confirm it fails**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_render_scenes.py::test_render_scene_calls_animation_render -v
```

Expected: FAILED — `AssertionError: Expected call: render(animation=True) / Not called`

- [ ] **Step 3: Implement render_scene and main in render_scenes.py**

Replace the file entirely:

```python
import argparse
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy


def list_scene_files(scenes_dir: str) -> list[str]:
    if not os.path.isdir(scenes_dir):
        return []
    return sorted(
        os.path.join(scenes_dir, f)
        for f in os.listdir(scenes_dir)
        if f.endswith(".blend")
    )


def shot_name_from_path(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def frame_output_path(output_dir: str, shot_name: str) -> str:
    return os.path.join(output_dir, shot_name, "frame_####.png")


def render_scene(shot_name: str, blend_path: str, output_dir: str) -> None:
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("RenderWorld")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg_node.inputs[1].default_value = 3.0
    scene.world = world

    out_dir = os.path.join(output_dir, shot_name)
    os.makedirs(out_dir, exist_ok=True)
    scene.render.filepath = frame_output_path(output_dir, shot_name)
    bpy.ops.render.render(animation=True)
    print(f"[render_scenes] {shot_name} → {out_dir}/")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--shot", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--scenes-dir", default="scenes")
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args(argv)

    if args.all:
        paths = list_scene_files(args.scenes_dir)
    elif args.shot:
        paths = [os.path.join(args.scenes_dir, f"{args.shot}.blend")]
    else:
        print("Specify --shot NAME or --all")
        sys.exit(1)

    for path in paths:
        if not os.path.exists(path):
            print(f"[render_scenes] SKIP {path}: not found")
            continue
        shot_name = shot_name_from_path(path)
        render_scene(shot_name, path, args.output_dir)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run the full test file to confirm all 5 pass**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_render_scenes.py -v
```

Expected: 5 PASSED

- [ ] **Step 5: Run the full suite to confirm no regressions**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all previously passing tests still pass, 5 new tests green

- [ ] **Step 6: Commit**

```powershell
git add pipeline/render_scenes.py tests/test_render_scenes.py
git commit -m "feat: implement render_scene and CLI in render_scenes.py"
```

---

### Task 3: Wire into build_all.py

**Files:**
- Modify: `pipeline/build_all.py`

- [ ] **Step 1: Add "Render scenes" as the final step in build_all.py**

In `pipeline/build_all.py`, the `STEPS` list currently ends with:

```python
    ("Validate colors",
     [*_B, "--python", "pipeline/validate_blend_colors.py",
      "--", "characters/characters_registry.json", "characters", "validation_blend"]),
```

Insert the new step before "Validate colors" (after "Render all"):

```python
    ("Render all",
     [*_B, "--python", "pipeline/render_batch.py",
      "--", "--all"]),
    ("Render scenes",
     [*_B, "--python", "pipeline/render_scenes.py",
      "--", "--all"]),
    ("Validate colors",
     [*_B, "--python", "pipeline/validate_blend_colors.py",
      "--", "characters/characters_registry.json", "characters", "validation_blend"]),
```

- [ ] **Step 2: Verify build_all.py is syntactically correct**

```powershell
.venv\Scripts\python.exe -c "import pipeline.build_all"
```

Expected: no output (clean import)

- [ ] **Step 3: Commit**

```powershell
git add pipeline/build_all.py
git commit -m "feat: add Render scenes step to build_all.py pipeline"
```

---

## Success Criteria Checklist

- [ ] `pytest tests/test_render_scenes.py` → 5 PASSED
- [ ] `pytest tests/` → full suite green, no regressions
- [ ] `pipeline/build_all.py` `STEPS` list contains `"Render scenes"` entry
- [ ] `render_scenes.py --all` with empty `scenes/` → exits 0, prints nothing (no crashes)
