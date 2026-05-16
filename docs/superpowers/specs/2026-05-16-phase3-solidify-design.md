# Phase 3 Solidify — Design Spec

**Date:** 2026-05-16  
**Goal:** Verify that Phase 3 animation is actually playing end-to-end, fix any issues found, harden the pipeline with targeted tests and build-time validation gates, then mark Phase 3 complete.

---

## Context

Phase 3 code is written and the pipeline has been run: `library/animations_library.blend` exists (96KB), 7 scene `.blend` files are assembled in `scenes/`, and all output frames are rendered. However `vision.md` still flags characters as static, and no verification has been done to confirm NLA strips are actually driving object motion. The Blender 5.0 Action API (slots/layers/channelbags) differs from prior versions and the mock tests do not exercise the full call chain.

---

## Approach: Verify-then-Harden

Start with inspection and playback validation before writing any new tests. Fix bugs surfaced by verification. Then add targeted tests for the specific paths that were at risk. Wire validation gates into `build_all.py` so the pipeline is self-validating on every future run.

---

## Section 1: Verification

### 1a. NLA Inspection Script — `pipeline/inspect_scenes.py`

Blender script. Opens each `.blend` in a given scenes directory. For every object in the scene, reports:

- Object name
- Whether `animation_data` exists
- NLA tracks present (count and names)
- For each track: action name, strip repeat count, strip blend type
- Whether the action has F-curves (and count)

Output is human-readable text to stdout. Non-zero exit if any scene has characters with no NLA animation data.

```
& $b --factory-startup --background --python pipeline/inspect_scenes.py -- scenes
```

### 1b. Animation Playback Validation — `pipeline/validate_animation.py`

Blender script. Opens a single scene `.blend`. Steps through frames 0 and 24 using `bpy.context.scene.frame_set(n)`. For each frame, records `obj.location` and `obj.scale` for all objects that have NLA animation data. After stepping, asserts that at least one object's position or scale changed by more than a minimum threshold (1e-4 units). Exits non-zero if all objects are stationary.

This uses Blender's own animation evaluation graph — the same path used during rendering — so it is definitive proof that animation is playing.

```
& $b --factory-startup --background --python pipeline/validate_animation.py -- scenes/office_scene_01.blend
```

---

## Section 2: Hardening

Applied after verification findings. Two likeliest failure points:

### 2a. `gen_animation_clips.py` — Channelbag F-curve mock test

Current mock test only asserts `actions.new()` was called. Add a test that asserts `channelbag.fcurves.new()` is called with the correct `data_path` and `index` for each track in the preset. This ensures the full Blender 5.0 slot → layer → strip → channelbag chain is exercised in tests, and catches regressions if the API shape changes.

### 2b. `scene_builder.py` — Slot assignment guard

The line `strip.action_slot = action.slots[0]` silently skips if `action.slots` is empty. Replace the silent skip with a `print(f"[scene_builder] WARNING: no slots on action {action.name!r}")`. Missing slots are now visible in build output rather than silently producing a static character.

### 2c. Tests for `inspect_scenes.py` and `validate_animation.py`

Both scripts have pure Python helper functions (path resolution, threshold comparison, report formatting) that can be tested directly without bpy. Add tests for those. The bpy-dependent `frame_set` / `obj.location` paths are covered by mock.

---

## Section 3: Build Pipeline Integration

Add two new steps to `build_all.py` after "Assemble scenes" and before "Render scenes":

| Step | Script | Failure behaviour |
|------|--------|------------------|
| Inspect scenes | `pipeline/inspect_scenes.py` | Stops build if any scene has no NLA data |
| Validate animation | `pipeline/validate_animation.py` | Stops build if no object moves between frame 0 and frame 24 |

Both gates run on every `build_all.py` invocation going forward, making Phase 3 animation correctness a permanent build requirement.

---

## Section 4: Completion

Once `validate_animation.py` passes cleanly:

- Update `vision.md` Phase 3 status from ⏳ to ✅
- Add CHANGELOG entry: Phase 3 complete, animation confirmed playing via Blender validation
- Commit as Phase 3 close

---

## File Map

| Path | Action |
|------|--------|
| `pipeline/inspect_scenes.py` | Create |
| `pipeline/validate_animation.py` | Create |
| `tests/test_inspect_scenes.py` | Create |
| `tests/test_validate_animation.py` | Create |
| `pipeline/gen_animation_clips.py` | Modify (fix if needed, add slot warning) |
| `pipeline/scene_builder.py` | Modify (slot assignment warning) |
| `pipeline/build_all.py` | Modify (add two new steps) |
| `vision.md` | Modify (Phase 3 ✅) |
| `CHANGELOG.md` | Modify (Phase 3 close entry) |

---

## Success Criteria

- `inspect_scenes.py` exits 0 and reports NLA tracks on all character objects in all scenes
- `validate_animation.py` exits 0 confirming object positions differ between frame 0 and frame 24
- All existing 445 tests continue to pass plus new tests for the two new scripts
- `vision.md` Phase 3 marked ✅
