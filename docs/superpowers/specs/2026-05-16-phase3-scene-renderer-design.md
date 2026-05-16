# Phase 3: Scene Renderer — Design Spec

**Date:** 2026-05-16
**Phase:** 3 (Scene files, animation loops)
**Status:** Approved, ready for implementation plan

## Overview

A new standalone script `pipeline/render_scenes.py` that opens assembled scene `.blend` files and renders their full frame range as PNG image sequences. This is the missing production output step — without it, `scenes/` contains files that can't be turned into frames.

---

## Architecture

```
scenes/<shot_name>.blend  →  render_scenes.py  →  output/<shot_name>/frame_####.png
```

Fits the existing pipeline pattern: one script per concern, callable standalone and wired into `build_all.py`.

---

## Script: `pipeline/render_scenes.py`

### CLI

```
blender --factory-startup --background --python pipeline/render_scenes.py -- [--shot NAME | --all] [--scenes-dir scenes] [--output-dir output]
```

### Behaviour

For each shot processed:

1. Opens `<scenes_dir>/<shot_name>.blend`
2. Applies EEVEE render settings (identical to `render_batch.py`): white world at 3.0 strength, Standard view transform, PNG
3. Sets `scene.render.filepath` to `<output_dir>/<shot_name>/frame_####.png`
4. Creates the output directory if it doesn't exist
5. Calls `bpy.ops.render.render(animation=True)` — Blender writes each frame automatically

Resolution: 512×512 (consistent with all other pipeline renders).

### `build_all.py` addition

New final step, added after "Assemble scenes":

```python
("Render scenes",
 [*_B, "--python", "pipeline/render_scenes.py",
  "--", "--all"]),
```

---

## Pure Python Functions (no bpy, fully testable)

| Function | Signature | Returns |
|---|---|---|
| `list_scene_files` | `(scenes_dir: str) -> list[str]` | Sorted list of `.blend` paths in `scenes_dir` |
| `shot_name_from_path` | `(path: str) -> str` | Stem of the path, e.g. `"office_scene_01"` |
| `frame_output_path` | `(output_dir: str, shot_name: str) -> str` | `"output/office_scene_01/frame_####.png"` |

## bpy-Dependent Function

`render_scene(shot_name, blend_path, output_dir)` — opens file, configures render, fires `render.render(animation=True)`. Mocked in tests.

---

## Testing

5 new tests in `tests/test_render_scenes.py`:

| # | Test |
|---|---|
| 1 | `list_scene_files` returns only `.blend` files, sorted |
| 2 | `list_scene_files` returns empty list when directory is empty |
| 3 | `shot_name_from_path` strips directory and extension correctly |
| 4 | `frame_output_path` produces correct path with `####` token |
| 5 | `render_scene` calls `bpy.ops.render.render(animation=True)` with filepath set |

**Total new tests: 5. Running suite total: 305 + 5 = 310.**

---

## Success Criteria

| Criterion | Pass |
|---|---|
| `render_scenes.py --all` runs without error when `scenes/` is empty | exits 0, prints nothing to process |
| `render_scenes.py --shot office_scene_01` produces `output/office_scene_01/frame_0001.png` … `frame_0120.png` | 120 PNG files present |
| All 5 new tests pass | `pytest tests/test_render_scenes.py` green |
| `build_all.py` includes "Render scenes" as final step | step present in `STEPS` list |

---

## Explicitly Out of Scope

- Video output (MP4/MKV)
- Resolution options (always 512×512)
- Per-shot camera override
- Multi-resolution or multi-pass rendering
