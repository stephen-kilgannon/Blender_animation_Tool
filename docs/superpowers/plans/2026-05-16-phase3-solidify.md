# Phase 3 Solidify Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify that Phase 3 idle animation plays end-to-end in Blender, fix any wiring issues found, harden with targeted tests and build-time validation gates, then mark Phase 3 complete.

**Architecture:** Two Blender validation scripts (`inspect_scenes.py`, `validate_animation.py`) built TDD — pure Python helpers tested directly, bpy-dependent paths mocked. Scripts run against existing `scenes/` output to surface any issues. Hardening adds a channelbag mock test to `test_gen_animation_clips.py` and a slot-assignment warning to `scene_builder.py`. Both validation scripts wired into `build_all.py` as mandatory gates that run after scene assembly.

**Tech Stack:** Python 3.11, Blender 5.0 bpy (`bpy.ops.wm.open_mainfile`, `scene.frame_set`, `obj.location`, `obj.scale`, `obj.animation_data.nla_tracks`, `action.layers`), `glob`, `os`, `sys`, `unittest.mock`, `pytest`

---

## File Map

| Path | Action | Responsibility |
|------|--------|----------------|
| `pipeline/inspect_scenes.py` | Create | Open each scene `.blend` in Blender, report NLA track data per object, exit non-zero if no animated objects found |
| `pipeline/validate_animation.py` | Create | Open a scene `.blend` in Blender, step to frames 0 and 24, assert at least one object's position/scale changes |
| `tests/test_inspect_scenes.py` | Create | Pure Python tests: `scenes_in_dir`, `check_has_animation`, `format_report`, `_count_fcurves` |
| `tests/test_validate_animation.py` | Create | Pure Python tests: `positions_differ`, `compare_frames` |
| `tests/test_gen_animation_clips.py` | Modify | Append channelbag mock test verifying `fcurves.new()` called with correct `data_path` and `index` |
| `pipeline/scene_builder.py` | Modify | Add visible `print` warning when `action.slots` is empty instead of silently skipping |
| `pipeline/build_all.py` | Modify | Insert "Inspect scenes" and "Validate animation" steps after "Assemble scenes", before "Render all" |
| `vision.md` | Modify | Update Phase 3 row to ✅ Complete, remove "remaining" block |
| `CHANGELOG.md` | Modify | Add Phase 3 close entry with commit hash |

---

## Task 1: Create `pipeline/inspect_scenes.py` with Tests

**Files:**
- Create: `tests/test_inspect_scenes.py`
- Create: `pipeline/inspect_scenes.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_inspect_scenes.py`:

```python
import os
import tempfile
from pipeline.inspect_scenes import scenes_in_dir, check_has_animation, format_report, _count_fcurves


def test_scenes_in_dir_finds_blend_files():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "shot_a.blend"), "w").close()
        open(os.path.join(d, "shot_b.blend"), "w").close()
        open(os.path.join(d, "shot_a.blend1"), "w").close()
        result = scenes_in_dir(d)
        names = [os.path.basename(p) for p in result]
        assert "shot_a.blend" in names
        assert "shot_b.blend" in names
        assert "shot_a.blend1" not in names


def test_scenes_in_dir_returns_sorted():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "z_shot.blend"), "w").close()
        open(os.path.join(d, "a_shot.blend"), "w").close()
        result = scenes_in_dir(d)
        names = [os.path.basename(p) for p in result]
        assert names == sorted(names)


def test_check_has_animation_true_when_any_animated():
    objects_data = [
        {"name": "sasha.GP", "has_animation_data": True, "nla_tracks": []},
        {"name": "Camera", "has_animation_data": False, "nla_tracks": []},
    ]
    assert check_has_animation(objects_data) is True


def test_check_has_animation_false_when_none_animated():
    objects_data = [
        {"name": "Camera", "has_animation_data": False, "nla_tracks": []},
    ]
    assert check_has_animation(objects_data) is False


def test_format_report_includes_scene_name():
    objects_data = [{"name": "sasha.GP", "has_animation_data": False, "nla_tracks": []}]
    report = format_report("office_scene_01.blend", objects_data)
    assert "office_scene_01.blend" in report


def test_format_report_shows_action_info_when_animated():
    objects_data = [{
        "name": "sasha.GP",
        "has_animation_data": True,
        "nla_tracks": [{"name": "sasha_idle", "strips": [
            {"action_name": "sasha_idle", "repeat": 2.5, "blend_type": "ADD", "fcurve_count": 3}
        ]}],
    }]
    report = format_report("office_scene_01.blend", objects_data)
    assert "sasha_idle" in report
    assert "fcurves=3" in report


def test_count_fcurves_returns_zero_for_none():
    assert _count_fcurves(None) == 0
```

- [ ] **Step 2: Run tests — confirm FAIL**

```
.venv\Scripts\python.exe -m pytest tests/test_inspect_scenes.py -v
```
Expected: `ModuleNotFoundError: No module named 'pipeline.inspect_scenes'`

- [ ] **Step 3: Create `pipeline/inspect_scenes.py`**

```python
import glob
import os
import sys
import bpy


def scenes_in_dir(scenes_dir):
    return sorted(
        p for p in glob.glob(os.path.join(scenes_dir, "*.blend"))
        if not p.endswith(".blend1")
    )


def _count_fcurves(action):
    if action is None:
        return 0
    try:
        return sum(
            len(cb.fcurves)
            for layer in action.layers
            for strip in layer.strips
            for cb in strip.channelbags
        )
    except AttributeError:
        return len(action.fcurves)


def check_has_animation(objects_data):
    return any(o["has_animation_data"] for o in objects_data)


def format_report(scene_name, objects_data):
    lines = [f"\n=== {scene_name} ==="]
    for obj in objects_data:
        if not obj["has_animation_data"]:
            continue
        lines.append(f"  {obj['name']}:")
        for track in obj["nla_tracks"]:
            for strip in track["strips"]:
                lines.append(
                    f"    action={strip['action_name']} repeat={strip['repeat']:.2f} "
                    f"blend={strip['blend_type']} fcurves={strip['fcurve_count']}"
                )
    if not any(o["has_animation_data"] for o in objects_data):
        lines.append("  [no animated objects]")
    return "\n".join(lines)


def inspect_scene(blend_path):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    result = []
    for obj in bpy.data.objects:
        entry = {"name": obj.name, "has_animation_data": False, "nla_tracks": []}
        if obj.animation_data and obj.animation_data.nla_tracks:
            entry["has_animation_data"] = True
            for track in obj.animation_data.nla_tracks:
                track_info = {"name": track.name, "strips": []}
                for strip in track.strips:
                    action = strip.action
                    track_info["strips"].append({
                        "action_name": action.name if action else None,
                        "repeat": strip.repeat,
                        "blend_type": strip.blend_type,
                        "fcurve_count": _count_fcurves(action),
                    })
                entry["nla_tracks"].append(track_info)
        result.append(entry)
    return result


def main(scenes_dir):
    blends = scenes_in_dir(scenes_dir)
    if not blends:
        print(f"[inspect_scenes] No .blend files found in {scenes_dir}")
        sys.exit(1)
    failed = []
    for blend_path in blends:
        scene_name = os.path.basename(blend_path)
        objects_data = inspect_scene(blend_path)
        print(format_report(scene_name, objects_data))
        if not check_has_animation(objects_data):
            print(f"[inspect_scenes] FAIL: {scene_name} has no animated objects")
            failed.append(scene_name)
    if failed:
        print(f"\n[inspect_scenes] {len(failed)} scene(s) failed: {failed}")
        sys.exit(1)
    print(f"\n[inspect_scenes] All {len(blends)} scene(s) have animation data.")


if __name__ == "__main__":
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(_resolve(args[0] if args else "scenes"))
```

- [ ] **Step 4: Run tests — confirm PASS**

```
.venv\Scripts\python.exe -m pytest tests/test_inspect_scenes.py -v
```
Expected: 7 PASSED.

- [ ] **Step 5: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: 445 + 7 = 452 PASSED.

- [ ] **Step 6: Commit**

```
git add pipeline/inspect_scenes.py tests/test_inspect_scenes.py
git commit -m "feat: add inspect_scenes — Blender NLA data reporter with tests"
```

---

## Task 2: Create `pipeline/validate_animation.py` with Tests

**Files:**
- Create: `tests/test_validate_animation.py`
- Create: `pipeline/validate_animation.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_validate_animation.py`:

```python
from pipeline.validate_animation import positions_differ, compare_frames


def test_positions_differ_returns_true_when_location_changes():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
    pos_b = ((0.0, 0.0, 0.05), (1.0, 1.0, 1.0))
    assert positions_differ(pos_a, pos_b) is True


def test_positions_differ_returns_false_when_identical():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
    pos_b = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
    assert positions_differ(pos_a, pos_b) is False


def test_positions_differ_returns_false_below_threshold():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
    pos_b = ((0.0, 0.0, 1e-5), (1.0, 1.0, 1.0))
    assert positions_differ(pos_a, pos_b) is False


def test_positions_differ_detects_scale_change():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
    pos_b = ((0.0, 0.0, 0.0), (1.008, 1.0, 1.0))
    assert positions_differ(pos_a, pos_b) is True


def test_compare_frames_returns_true_when_object_moves():
    frame0 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))}
    frame24 = {"sasha.GP": ((0.0, 0.0, 0.04), (1.0, 1.0, 1.0))}
    assert compare_frames(frame0, frame24) is True


def test_compare_frames_returns_false_when_all_static():
    frame0 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))}
    frame24 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))}
    assert compare_frames(frame0, frame24) is False


def test_compare_frames_ignores_objects_not_in_both():
    frame0 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))}
    frame24 = {"trevor.GP": ((0.0, 0.0, 0.04), (1.0, 1.0, 1.0))}
    assert compare_frames(frame0, frame24) is False
```

- [ ] **Step 2: Run tests — confirm FAIL**

```
.venv\Scripts\python.exe -m pytest tests/test_validate_animation.py -v
```
Expected: `ModuleNotFoundError: No module named 'pipeline.validate_animation'`

- [ ] **Step 3: Create `pipeline/validate_animation.py`**

```python
import os
import sys
import bpy


def sample_positions(scene, frame):
    scene.frame_set(frame)
    result = {}
    for obj in scene.objects:
        if obj.animation_data and obj.animation_data.nla_tracks:
            result[obj.name] = (tuple(obj.location), tuple(obj.scale))
    return result


def positions_differ(pos_a, pos_b, threshold=1e-4):
    loc_a, scale_a = pos_a
    loc_b, scale_b = pos_b
    return (
        any(abs(a - b) > threshold for a, b in zip(loc_a, loc_b))
        or any(abs(a - b) > threshold for a, b in zip(scale_a, scale_b))
    )


def compare_frames(frame0_data, frame24_data, threshold=1e-4):
    for name in frame0_data:
        if name in frame24_data:
            if positions_differ(frame0_data[name], frame24_data[name], threshold):
                return True
    return False


def main(blend_path):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    frame0 = sample_positions(scene, 0)
    frame24 = sample_positions(scene, 24)
    label = os.path.basename(blend_path)
    if not frame0:
        print(f"[validate_animation] FAIL: no animated objects in {label}")
        sys.exit(1)
    if compare_frames(frame0, frame24):
        print(f"[validate_animation] PASS: animation confirmed playing in {label}")
    else:
        print(f"[validate_animation] FAIL: all objects static between frame 0 and 24 in {label}")
        sys.exit(1)


if __name__ == "__main__":
    _REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _resolve(path):
        return path if os.path.isabs(path) else os.path.join(_REPO_ROOT, path)

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(_resolve(args[0] if args else "scenes/office_scene_01.blend"))
```

- [ ] **Step 4: Run tests — confirm PASS**

```
.venv\Scripts\python.exe -m pytest tests/test_validate_animation.py -v
```
Expected: 7 PASSED.

- [ ] **Step 5: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: 452 + 7 = 459 PASSED.

- [ ] **Step 6: Commit**

```
git add pipeline/validate_animation.py tests/test_validate_animation.py
git commit -m "feat: add validate_animation — Blender frame-diff animation checker with tests"
```

---

## Task 3: Run Verification Against Existing Scenes

**Files:** None — read-only verification step.

- [ ] **Step 1: Run inspect_scenes**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/inspect_scenes.py -- scenes
```

Read the output for each scene. You expect to see lines like:

```
=== office_scene_01.blend ===
  sasha.GP:
    action=sasha_idle repeat=2.50 blend=ADD fcurves=3
  trevor.GP:
    action=trevor_idle repeat=2.50 blend=ADD fcurves=3
  neil.GP:
    action=neil_idle repeat=2.50 blend=ADD fcurves=3
```

**If any scene shows `[no animated objects]`:** NLA strips are missing from assembled scenes. Go to Task 4a.

**If all scenes show actions with `fcurve_count > 0`:** Proceed to Step 2.

**If all scenes show actions but `fcurve_count=0`:** The channelbag F-curves exist but `_count_fcurves` isn't finding them — see Task 4b.

- [ ] **Step 2: Run validate_animation**

```powershell
& $b --factory-startup --background --python pipeline/validate_animation.py -- scenes/office_scene_01.blend
```

**If output is `PASS`:** Animation confirmed playing. Skip Task 4, proceed directly to Task 5.

**If output is `FAIL: no animated objects`:** Go to Task 4a.

**If output is `FAIL: all objects static`:** NLA data is present but not evaluating. Go to Task 4c.

---

## Task 4: Fix Animation Wiring (Conditional — Run Only If Task 3 Failed)

**Skip this entire task if Task 3 passed both steps.**

### 4a: NLA strips missing from scenes — re-run gen_animation_clips + scene_builder

The animations library may have been generated before scene_builder was last updated, so scenes were assembled without the library present. Regenerate both:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_animation_clips.py -- animations_registry.json library/animations_library.blend
& $b --factory-startup --background --python pipeline/scene_builder.py -- shots_registry.json layouts_registry.json render_profiles.json animations_registry.json characters library/animations_library.blend scenes
```

Then re-run Task 3 Step 1. If NLA strips now appear, proceed to Task 3 Step 2.

### 4b: fcurve_count=0 — action.layers not traversed on linked action

`_count_fcurves` fell back to `action.fcurves` which is empty in Blender 5.0. The issue is that linked library actions in Blender 5.0 may expose `fcurves` as an empty collection while the real curves are only accessible via `layers`. Add a debug print inside `_count_fcurves` to confirm, then adjust `inspect_scenes.py` if needed.

In `pipeline/inspect_scenes.py`, temporarily add a debug line to `_count_fcurves`:

```python
def _count_fcurves(action):
    if action is None:
        return 0
    try:
        count = sum(
            len(cb.fcurves)
            for layer in action.layers
            for strip in layer.strips
            for cb in strip.channelbags
        )
        print(f"[debug] {action.name} layers={len(action.layers)} fcurves={count}")
        return count
    except AttributeError as e:
        print(f"[debug] {action.name} AttributeError: {e}")
        return len(action.fcurves)
```

Re-run inspect_scenes and read the debug output to see which branch is taken and what count is returned. Remove the debug prints after diagnosing.

### 4c: Objects static despite NLA strips — slot target mismatch

The NLA strip's action slot isn't matched to the GP object so Blender ignores it during evaluation. In `pipeline/scene_builder.py`, find the slot assignment block and add `target_id`:

```python
                if action.slots:
                    strip.action_slot = action.slots[0]
                    action.slots[0].target_id = obj
                else:
                    print(f"[scene_builder] WARNING: no slots on action {action.name!r}")
```

Regenerate scenes and re-run validation:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/scene_builder.py -- shots_registry.json layouts_registry.json render_profiles.json animations_registry.json characters library/animations_library.blend scenes
& $b --factory-startup --background --python pipeline/validate_animation.py -- scenes/office_scene_01.blend
```

Expected: `[validate_animation] PASS: animation confirmed playing in office_scene_01.blend`

- [ ] **Step 1: Identify failure mode from Task 3 output (4a, 4b, or 4c)**
- [ ] **Step 2: Apply the fix above**
- [ ] **Step 3: Re-run Task 3 Step 1 and Step 2 — confirm both pass**
- [ ] **Step 4: Commit**

```
git add pipeline/inspect_scenes.py pipeline/scene_builder.py pipeline/gen_animation_clips.py
git commit -m "fix: correct animation wiring — [describe what you fixed]"
```

---

## Task 5: Add Channelbag Mock Test to `tests/test_gen_animation_clips.py`

**Files:**
- Modify: `tests/test_gen_animation_clips.py`

- [ ] **Step 1: Append the new test**

Open `tests/test_gen_animation_clips.py` and append at the end of the file:

```python
def test_create_action_for_clip_creates_fcurve_with_correct_data_path():
    from pipeline.gen_animation_clips import create_action_for_clip
    mock_bpy = MagicMock()
    keyframes_by_prop = {"location.z": [(0, 0.0), (12, 0.04), (24, 0.0)]}
    with patch("pipeline.gen_animation_clips.bpy", mock_bpy):
        create_action_for_clip("sasha_idle", keyframes_by_prop)
    channelbag = (
        mock_bpy.data.actions.new.return_value
        .layers.new.return_value
        .strips.new.return_value
        .channelbags.new.return_value
    )
    channelbag.fcurves.new.assert_called_once_with(data_path="location", index=2)
```

- [ ] **Step 2: Run the new test — confirm PASS**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_animation_clips.py::test_create_action_for_clip_creates_fcurve_with_correct_data_path -v
```
Expected: PASSED.

- [ ] **Step 3: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: previous count + 1 PASSED.

- [ ] **Step 4: Commit**

```
git add tests/test_gen_animation_clips.py
git commit -m "test: add channelbag fcurves.new mock test for gen_animation_clips"
```

---

## Task 6: Add Slot Warning to `pipeline/scene_builder.py`

**Files:**
- Modify: `pipeline/scene_builder.py`

*(Skip if you already added the `else` clause with `target_id` in Task 4c — just add the warning print to what you wrote there.)*

- [ ] **Step 1: Find and update the slot assignment block**

In `pipeline/scene_builder.py`, find:

```python
                if action.slots:
                    strip.action_slot = action.slots[0]
```

Replace with:

```python
                if action.slots:
                    strip.action_slot = action.slots[0]
                else:
                    print(f"[scene_builder] WARNING: no slots on action {action.name!r}")
```

- [ ] **Step 2: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: same count, all PASSED.

- [ ] **Step 3: Commit**

```
git add pipeline/scene_builder.py
git commit -m "fix: warn visibly when action has no slots in scene_builder"
```

---

## Task 7: Wire Validation Gates into `build_all.py`

**Files:**
- Modify: `pipeline/build_all.py`

- [ ] **Step 1: Add two new steps after "Assemble scenes"**

In `pipeline/build_all.py`, find the `"Assemble scenes"` entry in `STEPS`. Insert the two new entries immediately after it:

```python
    ("Assemble scenes",
     [*_B, "--python", "pipeline/scene_builder.py",
      "--", "shots_registry.json", "layouts_registry.json", "render_profiles.json",
      "animations_registry.json", "characters", "library/animations_library.blend", "scenes"]),
    ("Inspect scenes",
     [*_B, "--python", "pipeline/inspect_scenes.py",
      "--", "scenes"]),
    ("Validate animation",
     [*_B, "--python", "pipeline/validate_animation.py",
      "--", "scenes/office_scene_01.blend"]),
    ("Render all",
     [*_B, "--python", "pipeline/render_batch.py",
      "--", "--all"]),
```

- [ ] **Step 2: Run full suite — confirm all pass**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```
Expected: same count, all PASSED.

- [ ] **Step 3: Commit**

```
git add pipeline/build_all.py
git commit -m "feat: add inspect_scenes and validate_animation gates to build_all.py pipeline"
```

---

## Task 8: Mark Phase 3 Complete

**Files:**
- Modify: `vision.md`
- Modify: `CHANGELOG.md`

- [ ] **Step 1: Update `vision.md` Phase 3 table row**

Find:

```
| Phase 3 | ⏳ In progress | Scene assembly done; animation loops remaining (see below) |
```

Replace with:

```
| Phase 3 | ✅ Complete | Config-driven scenes, idle animation loops, Blender-validated playback |
```

- [ ] **Step 2: Replace Phase 3 remaining block in `vision.md`**

Find:

```
**Phase 3 — remaining:**
- `gen_animation_clips.py` — sinusoidal idle loops (breathing, weight shift) generated from `animations_registry.json` and baked into `library/animations_library.blend`; characters currently static in scenes
```

Replace with:

```
**Phase 3 — complete:**
- `gen_animation_clips.py` — sinusoidal idle loops (breathing, weight shift) baked into `library/animations_library.blend`
- `inspect_scenes.py` + `validate_animation.py` — Blender validation gates confirm animation plays in assembled scenes; wired into `build_all.py`
```

- [ ] **Step 3: Add CHANGELOG entry**

At the top of `CHANGELOG.md` (after the `# Changelog` and intro line), add:

```markdown
## 2026-05-16 (Phase 3: Solidify)

**<hash>** - Phase 3 complete: inspect_scenes and validate_animation Blender gates confirm idle animation plays end-to-end; channelbag mock test and slot-assignment warning harden the pipeline.
```

Replace `<hash>` with the actual short hash after committing in Step 4.

- [ ] **Step 4: Commit**

```
git add vision.md CHANGELOG.md
git commit -m "docs: mark Phase 3 complete — animation verified via Blender validation gates"
```

Then update the CHANGELOG entry with the real hash from `git log --oneline -1`.

---

## Self-Review

**Spec coverage:**

| Spec requirement | Task |
|-----------------|------|
| `inspect_scenes.py` — open each scene, report NLA data, exit non-zero if no animated objects | Task 1 |
| `validate_animation.py` — step frames, assert position changes, exit non-zero if static | Task 2 |
| Run verification against existing scenes | Task 3 |
| Fix animation wiring issues if found | Task 4 |
| Channelbag mock test for `gen_animation_clips.py` | Task 5 |
| Slot-assignment warning in `scene_builder.py` | Task 6 |
| Wire both validation scripts into `build_all.py` | Task 7 |
| Update `vision.md` Phase 3 ✅, update `CHANGELOG.md` | Task 8 |

No gaps.

**Placeholder scan:** Task 4 commit message contains `[describe what you fixed]` — this is intentionally conditional on what failure is found. All other steps have exact code and commands.

**Type consistency:**
- `scenes_in_dir(scenes_dir: str) → list[str]` — defined Task 1, used in `main()` Task 1 ✓
- `check_has_animation(objects_data: list[dict]) → bool` — defined Task 1, called in `main()` Task 1 ✓
- `format_report(scene_name: str, objects_data: list[dict]) → str` — defined Task 1, called in `main()` Task 1 ✓
- `_count_fcurves(action) → int` — defined Task 1, used in `inspect_scene()` Task 1 ✓
- `inspect_scene(blend_path: str) → list[dict]` — defined Task 1, called in `main()` Task 1 ✓
- `positions_differ(pos_a, pos_b, threshold) → bool` — defined Task 2, called in `compare_frames()` Task 2 ✓
- `compare_frames(frame0_data, frame24_data, threshold) → bool` — defined Task 2, called in `main()` Task 2 ✓
- `sample_positions(scene, frame) → dict[str, tuple]` — defined Task 2, called in `main()` Task 2 ✓
- channelbag chain in Task 5 mock test matches `create_action_for_clip` in `gen_animation_clips.py` (slots → layers → strips → channelbags) ✓
