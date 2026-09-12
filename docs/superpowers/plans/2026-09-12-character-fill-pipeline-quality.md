# Character Fill Pipeline Quality — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the procedural character pipeline so all 9 characters render with correct colors, proper frame composition, no geometry artifacts, and with registry data split into one JSON file per character.

**Architecture:** Six targeted fixes applied in dependency order — color override inspection → `apply_fill_ids` removal → camera framing → arm wing → teal artifact → registry split + loader. All fixes are generic; `registry/characters/<name>.json` drives all character differences. Full visual quality loop runs after all code fixes.

**Tech Stack:** Blender 5.1, GP v3 bpy API, Python 3.11, fake-bpy-module (test mocks), pytest, Blender MCP server (viewport inspection)

**Spec:** `docs/superpowers/specs/2026-09-11-character-fill-pipeline-quality-design.md`

## Global Constraints

- Python 3.11 / Blender 5.1 GP v3 only — no GP v2 APIs (`stroke.fill_color` is a no-op)
- Always use `.venv\Scripts\python.exe` for tests — system Python lacks fake-bpy-module
- No character-specific logic in Python — all differences driven by registry JSON only
- `view_settings.view_transform` must remain `"Standard"` — AgX crushes flat GP fills to near-black
- CHANGELOG.md must be updated with a one-line entry after every commit
- Git commit attribution: end every message with the two Co-Authored-By / Claude-Session lines

---

## Pre-flight: What code review found

Before implementing, note that two spec root causes are **already fixed** in the current codebase:

- **`hex_to_rgba` gamma** — `_srgb_to_linear` is already present in `pipeline/gp/infrastructure/gp_utils.py:5–8`. No change needed.
- **Fill-variant propagation** — `apply_color_overrides` already updates both `mat_name` and `_FILL_VARIANTS.get(mat_name)` via the `targets` set at `assemble_characters.py:101–104`. No change needed.

Remaining issues: `apply_fill_ids` side-effects, camera framing, arm wing geometry, teal FX artifact, registry split.

---

## File Map

| File | Change |
|---|---|
| `pipeline/character/infrastructure/gen_humanoid_template.py` | Delete `apply_fill_ids` function; fix `_fill_arm` offsets |
| `pipeline/character/infrastructure/assemble_characters.py` | Remove `apply_fill_ids` import + call; fix `_add_sprite_cameras` to use actual `head_count`; move `apply_signature_fx` call after `lm` is computed; guard FX draw against missing landmark |
| `pipeline/character/infrastructure/character_library.py` | Add directory-glob branch to `load_registry` |
| `pipeline/render/infrastructure/render_batch.py` | Update `--registry` default to `registry/characters` (directory) |
| `registry/characters/sasha.json` … `auditor.json` | Create — 9 new per-character JSON files |
| `registry/characters.json` | Delete after loader update verified |
| `tests/test_gen_humanoid_template.py` | Add arm wing + apply_fill_ids removal tests |
| `tests/test_assemble_characters.py` | Add `compute_ortho_scale` + FX origin tests |
| `tests/test_character_library.py` | Add directory-load tests |

---

### Task 1: MCP Color + Scale Diagnostic

Inspect a live Sasha build in Blender to confirm which material fill colors are actually set at render time and why the character renders small in frame. Findings lock in the exact implementation for Tasks 2 and 3.

**Files:**
- Inspect: `characters/sasha/sasha.blend` (must already exist from last build)

**Interfaces:**
- Produces: confirmed material fill colors (correct vs. generic), actual GP object Z-extents, camera ortho_scale, whether `stroke.fill_id` is set on strokes

- [ ] **Step 1: Open Sasha's blend file via MCP**

```python
import bpy
bpy.ops.wm.open_mainfile(
    filepath="C:/Users/Stephen/Documents/DevSecOps_2/characters/sasha/sasha.blend"
)
```

- [ ] **Step 2: Inspect every material's fill color**

```python
import bpy
gp_obj = bpy.data.objects.get("HUM.GP")
for ms in gp_obj.material_slots:
    mat = ms.material
    if mat:
        gp = mat.grease_pencil
        r, g, b, a = gp.fill_color
        print(f"{mat.name:25s} show_fill={gp.show_fill} fill=({r:.3f},{g:.3f},{b:.3f})")
```

Key expected values (linear):
- `GP.Skin` — should be `(0.484, 0.320, 0.160)` (Sasha `#B89870`), not `(0.619, 0.388, 0.192)` (generic `#C49D6C`)
- `GP.Suit.Fill` — should be `(0.026, 0.038, 0.066)` (Sasha `#2A3447`), not `(0.010, 0.019, 0.059)` (template `#1A3466`)
- `GP.Shirt` — should be `(0.467, 0.622, 0.784)` (Sasha `#B8D0E4`)

- [ ] **Step 3: Check whether `stroke.fill_id` is set on a fill stroke**

```python
import bpy
gp_obj = bpy.data.objects.get("HUM.GP")
layer = gp_obj.data.layers.get("torso")
if layer and layer.frames:
    s = layer.frames[0].drawing.strokes[0]
    print(f"fill_id={getattr(s, 'fill_id', 'ATTR_MISSING')}")
    print(f"fill_color={getattr(s, 'fill_color', 'ATTR_MISSING')}")
```

- [ ] **Step 4: Measure GP object Z-extents and camera ortho_scale**

```python
import bpy
gp_obj = bpy.data.objects.get("HUM.GP")
cam = bpy.data.objects.get("sasha_front_cam")
bb = gp_obj.bound_box
zs = [v[2] for v in bb]
print(f"GP Z range: {min(zs):.3f} to {max(zs):.3f}  height={max(zs)-min(zs):.3f}")
print(f"Camera ortho_scale={cam.data.ortho_scale:.3f}  cam.location.z={cam.location.z:.3f}")
```

- [ ] **Step 5: Take a viewport screenshot to see current visual state**

Use `mcp__blender__render_viewport_to_path` or `mcp__blender__get_screenshot_of_window_as_image` to capture the current 3D view.

- [ ] **Step 6: Document findings before continuing**

Record:
- Which material fill colors match vs. diverge from expected character values
- Whether `stroke.fill_id` is set (affects Task 2 approach)
- Actual character world height vs. camera ortho_scale (affects Task 3 formula)

---

### Task 2: Remove `apply_fill_ids`

`apply_fill_ids` in `gen_humanoid_template.py` copies `mat.grease_pencil.fill_color` to `stroke.fill_color`. In GP v3, `stroke.fill_color` has no effect on rendering. The call in `assemble_characters.py:274–275` is therefore a no-op at best. If Task 1 confirms `stroke.fill_id` IS needed to enable fills (the attribute exists and is non-zero on rendered strokes), preserve only the `fill_id = 1` assignment in a minimal inline loop; otherwise delete everything.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` — delete `apply_fill_ids` (lines 96–116)
- Modify: `pipeline/character/infrastructure/assemble_characters.py` — remove import + call (lines 274–275)
- Test: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Consumes: Task 1 finding — whether `fill_id=1` is required for fills to render
- Produces: no broken `stroke.fill_color` writes in the assembly path

- [ ] **Step 1: Write failing test asserting `apply_fill_ids` is gone**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_apply_fill_ids_removed():
    import pipeline.character.infrastructure.gen_humanoid_template as m
    assert not hasattr(m, "apply_fill_ids"), (
        "apply_fill_ids must be removed — stroke.fill_color is a no-op in GP v3"
    )
```

- [ ] **Step 2: Run to verify it fails**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_apply_fill_ids_removed -v
```

Expected: FAIL.

- [ ] **Step 3a (if Task 1 shows fill_id is NOT needed): Delete `apply_fill_ids` entirely**

In `pipeline/character/infrastructure/gen_humanoid_template.py`, delete the complete function (lines 96–116):

```python
# DELETE this entire block:
def apply_fill_ids(gp_data) -> None:
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                idx = stroke.material_index
                if idx >= len(gp_data.materials):
                    continue
                mat = gp_data.materials[idx]
                gp_mat = getattr(mat, "grease_pencil", None) if mat else None
                if gp_mat is None or not gp_mat.show_fill:
                    continue
                fc = gp_mat.fill_color
                if fc[3] <= 0:
                    continue
                stroke.fill_id = 1
                stroke.fill_color = (fc[0], fc[1], fc[2], fc[3])
                stroke.fill_opacity = 1.0
```

In `pipeline/character/infrastructure/assemble_characters.py`, delete lines 274–275:

```python
# DELETE these two lines:
        from pipeline.character.infrastructure.gen_humanoid_template import apply_fill_ids as _apply_fill_ids
        _apply_fill_ids(gp_obj.data)
```

- [ ] **Step 3b (if Task 1 shows fill_id IS needed for fills): Keep only the fill_id assignment**

Delete `apply_fill_ids` from `gen_humanoid_template.py` as above, but replace the two deleted lines in `assemble_characters.py` with this minimal inline loop:

```python
        for _layer in gp_obj.data.layers:
            for _frm in _layer.frames:
                for _s in _frm.drawing.strokes:
                    _idx = _s.material_index
                    if _idx < len(gp_obj.data.materials):
                        _mat = gp_obj.data.materials[_idx]
                        if _mat and getattr(_mat.grease_pencil, "show_fill", False):
                            _s.fill_id = 1
```

- [ ] **Step 4: Run the new test to verify it passes**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_apply_fill_ids_removed -v
```

Expected: PASS.

- [ ] **Step 5: Run full suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all tests still pass.

- [ ] **Step 6: Commit**

```
git add pipeline/character/infrastructure/gen_humanoid_template.py pipeline/character/infrastructure/assemble_characters.py tests/test_gen_humanoid_template.py
git commit -m "fix: remove apply_fill_ids — stroke.fill_color is a no-op in GP v3

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0163HdDBGAKFY67dZs6yThB6"
```

---

### Task 3: Fix Camera Framing

`_add_sprite_cameras` is called with a hardcoded `5.0` head count for all humanoid characters (line 304 in `assemble_characters.py`). The comment there explains that `apply_scale_to_gp_object` is a no-op, so geometry is always at 5.0-unit scale — but Task 1 inspection may reveal the actual world height differs. The fix: extract a `compute_ortho_scale` helper, pass the character's actual `head_count` to `_add_sprite_cameras`, and compute both `center_z` and `ortho_scale` from it.

**Files:**
- Modify: `pipeline/character/infrastructure/assemble_characters.py` — add `compute_ortho_scale`, fix `_add_sprite_cameras`, change call at line 304
- Test: `tests/test_assemble_characters.py`

**Interfaces:**
- Consumes: `gen["head_count"]` (already in `gen` dict by line 179 via `gen.setdefault("head_count", ...)`)
- Produces: `compute_ortho_scale(head_count: float) -> float`; camera centered and scaled per character

- [ ] **Step 1: Write failing tests for `compute_ortho_scale`**

Add to `tests/test_assemble_characters.py`:

```python
def test_compute_ortho_scale_five_heads():
    from pipeline.character.infrastructure.assemble_characters import compute_ortho_scale
    # 5.0 heads fills 85 % of frame → ortho_scale = 5.0 / 0.85
    assert abs(compute_ortho_scale(5.0) - 5.0 / 0.85) < 0.01

def test_compute_ortho_scale_sasha():
    from pipeline.character.infrastructure.assemble_characters import compute_ortho_scale
    # Sasha head_count = 6.8
    assert abs(compute_ortho_scale(6.8) - 6.8 / 0.85) < 0.01

def test_compute_ortho_scale_increases_with_head_count():
    from pipeline.character.infrastructure.assemble_characters import compute_ortho_scale
    assert compute_ortho_scale(7.0) > compute_ortho_scale(5.0)
```

- [ ] **Step 2: Run to verify they fail**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_compute_ortho_scale_five_heads tests/test_assemble_characters.py::test_compute_ortho_scale_sasha tests/test_assemble_characters.py::test_compute_ortho_scale_increases_with_head_count -v
```

Expected: FAIL (function not defined).

- [ ] **Step 3: Add `compute_ortho_scale` and fix `_add_sprite_cameras`**

In `pipeline/character/infrastructure/assemble_characters.py`, add these constants and function just above the `_add_sprite_cameras` definition (line 321):

```python
_HEAD_H = 1.0      # one head = 1 Blender unit in template geometry
_FRAME_FILL = 0.85  # character should occupy this fraction of render height


def compute_ortho_scale(head_count: float) -> float:
    return (head_count * _HEAD_H) / _FRAME_FILL
```

Update `_add_sprite_cameras` to derive both `center_z` and `ortho_scale` from `head_count`:

```python
def _add_sprite_cameras(scene, char_name: str, head_count: float = 5.0) -> None:
    center_z = (head_count * _HEAD_H) / 2.0
    ortho_scale = compute_ortho_scale(head_count)
    positions_rots = {
        "front":   ((0.0,    -6.0,  center_z), (1.5708, 0.0, 0.0)),
        "side":    ((6.0,     0.0,  center_z), (1.5708, 0.0, 1.5708)),
        "quarter": ((4.243, -4.243, center_z), (1.5708, 0.0, 0.7854)),
    }
    for angle_name, (loc, rot) in positions_rots.items():
        bpy.ops.object.camera_add(rotation=rot, location=loc)
        cam = bpy.context.active_object
        cam.name = f"{char_name}_{angle_name}_cam"
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho_scale
```

Change the call at line 304 (currently `_add_sprite_cameras(scene, name, 5.0)`) to pass actual head_count:

```python
    _add_sprite_cameras(scene, name, gen.get("head_count", 5.0))
```

Remove the comment block above it (it refers to the no-op scale logic which is now correctly handled).

- [ ] **Step 4: Run tests to verify they pass**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_compute_ortho_scale_five_heads tests/test_assemble_characters.py::test_compute_ortho_scale_sasha tests/test_assemble_characters.py::test_compute_ortho_scale_increases_with_head_count -v
```

Expected: PASS.

- [ ] **Step 5: Run full suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

- [ ] **Step 6: Quick Sasha rebuild + render + visual check**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Open `renders/sasha/turnaround_office_front.png` — Sasha should now fill ~85% of frame height.

- [ ] **Step 7: Commit**

```
git add pipeline/character/infrastructure/assemble_characters.py tests/test_assemble_characters.py
git commit -m "fix: compute camera ortho_scale and center_z from character head_count

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0163HdDBGAKFY67dZs6yThB6"
```

---

### Task 4: Fix Arm Wing Geometry

`_fill_arm` in `gen_humanoid_template.py` starts its first two Catmull-Rom control points at `az + 0.06` — 0.06 Blender units above the armpit. This pushes the arm fill into the shoulder cap area, creating visible "wing" protrusions on both sides. Removing the `+ 0.06` offset makes the arm fill start flush at the armpit; the blazer body fill (`_fill_torso`) already covers the shoulder cap so no gap appears.

**Files:**
- Modify: `pipeline/character/infrastructure/gen_humanoid_template.py` — `_fill_arm` control points (lines 318–320)
- Test: `tests/test_gen_humanoid_template.py`

**Interfaces:**
- Consumes: `lm["armpit_left"]` / `lm["armpit_right"]` — `(x, z)` tuples from `compute_landmarks`
- Produces: arm fill polygon whose topmost point is ≤ armpit z-coordinate

- [ ] **Step 1: Write failing test**

Add to `tests/test_gen_humanoid_template.py`:

```python
def test_fill_arm_does_not_overshoot_armpit():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_arm, compute_landmarks
    from unittest.mock import patch
    lm = compute_landmarks({"head_count": 5.0})
    _, armpit_z = lm["armpit_right"]
    captured = []
    def capture(frame, pts, **kw):
        captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _fill_arm(MagicMock(), lm, mat_idx=0, side=1)
    top_z = max(p[2] for p in captured)
    assert top_z <= armpit_z + 0.001, (
        f"_fill_arm top z={top_z:.4f} overshoots armpit z={armpit_z:.4f} — wing artifact"
    )
```

Add `from unittest.mock import MagicMock` to the top of the test file if not already imported.

- [ ] **Step 2: Run to verify it fails**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_arm_does_not_overshoot_armpit -v
```

Expected: FAIL.

- [ ] **Step 3: Remove the `+ 0.06` offsets**

In `pipeline/character/infrastructure/gen_humanoid_template.py`, find `_fill_arm` and change the `ctrl` list:

```python
# BEFORE:
    ctrl = [
        (ai, 0, az + 0.06),
        (ao, 0, az + 0.06),
        ...
    ]

# AFTER:
    ctrl = [
        (ai, 0, az),
        (ao, 0, az),
        (eo, 0, ez),
        (wo, 0, wz + 0.05),
        (wi, 0, wz + 0.05),
        (ei, 0, ez),
    ]
```

- [ ] **Step 4: Run to verify it passes**

```
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py::test_fill_arm_does_not_overshoot_armpit -v
```

Expected: PASS.

- [ ] **Step 5: Run full suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

- [ ] **Step 6: Rebuild template + Sasha, verify via MCP viewport**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
```

Open in Blender MCP and capture screenshot. Confirm: no wing protrusions above shoulder cap on either side.

- [ ] **Step 7: Commit**

```
git add pipeline/character/infrastructure/gen_humanoid_template.py tests/test_gen_humanoid_template.py
git commit -m "fix: remove az+0.06 offset from _fill_arm — eliminates shoulder wing artifact

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0163HdDBGAKFY67dZs6yThB6"
```

---

### Task 5: Fix Teal FX Origin Artifact

`apply_signature_fx` draws all FX rects at `(−size, −size, size, size)` — world origin, z=0 (floor). For the `lapel_glow` FX (`size=0.04`), this renders as a small cyan square at the floor of the frame. The fix: if the FX entry specifies an `attach` point but no landmark translation is available, skip the rect draw. Additionally, move the `apply_signature_fx` call to after `lm = compute_landmarks(...)` (currently line 236, before lm is set at line 247) so landmark data is available for future proper attachment.

**Files:**
- Modify: `pipeline/character/infrastructure/assemble_characters.py` — `apply_signature_fx` function; move its call site; add `lm` parameter
- Test: `tests/test_assemble_characters.py`

**Interfaces:**
- Consumes: `lm: dict` (optional) — if provided, FX with known attach points can be positioned; if not provided, FX with an `attach` field are skipped
- Produces: `apply_signature_fx(gp_data, fx_list, lm=None)` — no stray rects at floor origin

- [ ] **Step 1: Write failing test**

Add to `tests/test_assemble_characters.py`:

```python
def test_signature_fx_skips_attached_fx_when_no_lm():
    from pipeline.character.infrastructure.assemble_characters import apply_signature_fx
    from unittest.mock import MagicMock, patch
    gp_data = MagicMock()
    gp_data.materials = []
    drawn = []
    def capture_rect(frame, x0, z0, x1, z1, **kw):
        drawn.append((x0, z0, x1, z1))
    with patch("pipeline.character.infrastructure.assemble_characters.add_rect_stroke", side_effect=capture_rect), \
         patch("pipeline.character.infrastructure.assemble_characters.new_gp_layer", return_value=MagicMock()), \
         patch("pipeline.character.infrastructure.assemble_characters.new_gp_frame", return_value=MagicMock()), \
         patch("pipeline.character.infrastructure.assemble_characters.make_gp_material", return_value=MagicMock()), \
         patch("builtins.open", MagicMock(return_value=MagicMock(
             __enter__=lambda s, *a: s,
             __exit__=lambda s, *a: None,
             read=lambda: '{}'))), \
         patch("json.load", return_value={"lapel_glow": {"show_fill": True}}):
        apply_signature_fx(
            gp_data,
            [{"type": "lapel_glow", "color": "#00FFFF", "attach": "chest_left"}],
            lm=None,
        )
    assert drawn == [], (
        f"Expected no rects drawn when lm=None and FX has attach point, got: {drawn}"
    )
```

- [ ] **Step 2: Run to verify it fails**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_signature_fx_skips_attached_fx_when_no_lm -v
```

Expected: FAIL (rect IS drawn at floor origin currently).

- [ ] **Step 3: Add `lm` parameter and attach guard to `apply_signature_fx`**

In `pipeline/character/infrastructure/assemble_characters.py`, change the function signature:

```python
def apply_signature_fx(gp_data, fx_list: list, lm: dict = None) -> None:
```

Inside the loop, after `attach = fx.get("attach", "")` (add this line) and before `add_rect_stroke`, add the guard:

```python
        attach = fx.get("attach", "")
        if attach and lm is None:
            continue
```

- [ ] **Step 4: Move `apply_signature_fx` call to after `lm` is computed**

In `assemble_characters.py`, the current call at line 236 is:

```python
        apply_signature_fx(gp_obj.data, gen.get("signature_fx", []))
```

Delete it from line 236. After line 247 (`lm = compute_landmarks({**anatomy, "head_count": 5.0})`), add:

```python
        apply_signature_fx(gp_obj.data, gen.get("signature_fx", []), lm=lm)
```

- [ ] **Step 5: Run to verify it passes**

```
.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py::test_signature_fx_skips_attached_fx_when_no_lm -v
```

Expected: PASS.

- [ ] **Step 6: Run full suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

- [ ] **Step 7: Rebuild Sasha, render, verify no teal square**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

Open `renders/sasha/turnaround_office_front.png` — confirm no cyan square at the bottom of the frame.

- [ ] **Step 8: Commit**

```
git add pipeline/character/infrastructure/assemble_characters.py tests/test_assemble_characters.py
git commit -m "fix: skip FX rects with attach points when no landmark context — removes teal floor artifact

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0163HdDBGAKFY67dZs6yThB6"
```

---

### Task 6: Split Registry Into Per-Character JSON Files

Extract each of the 9 characters from `registry/characters.json` into its own `registry/characters/<name>.json` file. Each file holds the character object directly (no wrapper key; the filename is the key).

**Files:**
- Create: `registry/characters/` (directory) + 9 files
- Do NOT delete `registry/characters.json` yet — Task 7 updates the loader and deletes it

**Interfaces:**
- Produces: `registry/characters/sasha.json`, `trevor.json`, `neil.json`, `lynx.json`, `steve.json`, `enforcer.json`, `cryptolocker.json`, `syndicate.json`, `auditor.json`

- [ ] **Step 1: Run the split script**

```powershell
.venv\Scripts\python.exe -c "
import json, pathlib
src = pathlib.Path('registry/characters.json')
out = pathlib.Path('registry/characters')
out.mkdir(exist_ok=True)
for name, cfg in json.loads(src.read_text()).items():
    (out / f'{name}.json').write_text(json.dumps(cfg, indent=2))
    print(f'  Written: registry/characters/{name}.json')
"
```

- [ ] **Step 2: Verify 9 valid JSON files were created**

```powershell
.venv\Scripts\python.exe -c "
import json, pathlib
files = sorted(pathlib.Path('registry/characters').glob('*.json'))
for f in files:
    d = json.loads(f.read_text())
    assert 'archetype' in d, f'{f.name}: missing archetype'
    print(f'  OK: {f.name}  archetype={d[\"archetype\"]}')
print(f'Total: {len(files)}/9 files')
assert len(files) == 9
"
```

Expected: 9 files printed, assertion passes.

- [ ] **Step 3: Commit**

```
git add registry/characters/
git commit -m "feat: split registry/characters.json into per-character files under registry/characters/

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0163HdDBGAKFY67dZs6yThB6"
```

---

### Task 7: Update Registry Loader + Delete Monolith

Update `load_registry` in `character_library.py` to accept either a directory or a legacy single-file path. Update CLI defaults to point at `registry/characters`. Then delete `registry/characters.json`.

**Files:**
- Modify: `pipeline/character/infrastructure/character_library.py` — `load_registry` (lines 34–36)
- Modify: `pipeline/character/infrastructure/assemble_characters.py` — `__main__` default registry path (line 367)
- Modify: `pipeline/render/infrastructure/render_batch.py` — `--registry` default (line 142)
- Delete: `registry/characters.json`
- Test: `tests/test_character_library.py`

**Interfaces:**
- `load_registry(path: str) -> dict` — path may be a directory (`registry/characters`) or a `.json` file (legacy fallback kept until confirmed no callers remain)
- Return type identical in both cases: `{name: cfg_dict, ...}`

- [ ] **Step 1: Write failing tests for directory-load**

Add to `tests/test_character_library.py`:

```python
import json, pathlib

def test_load_registry_from_directory(tmp_path):
    from pipeline.character.infrastructure.character_library import load_registry
    d = tmp_path / "chars"
    d.mkdir()
    (d / "alpha.json").write_text(json.dumps({"archetype": "humanoid"}))
    (d / "beta.json").write_text(json.dumps({"archetype": "bot"}))
    result = load_registry(str(d))
    assert result == {
        "alpha": {"archetype": "humanoid"},
        "beta":  {"archetype": "bot"},
    }

def test_load_registry_directory_sorted_by_name(tmp_path):
    from pipeline.character.infrastructure.character_library import load_registry
    d = tmp_path / "chars"
    d.mkdir()
    (d / "zebra.json").write_text(json.dumps({"archetype": "humanoid"}))
    (d / "alpha.json").write_text(json.dumps({"archetype": "bot"}))
    result = load_registry(str(d))
    assert list(result.keys()) == ["alpha", "zebra"]

def test_load_registry_file_path_still_works(tmp_path):
    from pipeline.character.infrastructure.character_library import load_registry
    f = tmp_path / "characters.json"
    f.write_text(json.dumps({"sasha": {"archetype": "humanoid"}}))
    result = load_registry(str(f))
    assert result == {"sasha": {"archetype": "humanoid"}}
```

- [ ] **Step 2: Run to verify they fail**

```
.venv\Scripts\python.exe -m pytest tests/test_character_library.py::test_load_registry_from_directory tests/test_character_library.py::test_load_registry_directory_sorted_by_name -v
```

Expected: FAIL.

- [ ] **Step 3: Update `load_registry` in `character_library.py`**

Replace lines 34–36:

```python
def load_registry(registry_path: str) -> dict:
    import pathlib
    p = pathlib.Path(registry_path)
    if p.is_dir():
        return {
            f.stem: json.loads(f.read_text())
            for f in sorted(p.glob("*.json"))
        }
    with open(registry_path, "r") as f:
        return json.load(f)
```

- [ ] **Step 4: Update CLI default paths**

In `pipeline/character/infrastructure/assemble_characters.py` line 367:

```python
# BEFORE:
reg_path = positional[0] if len(positional) > 0 else os.path.join(registry_dir, "characters.json")
# AFTER:
reg_path = positional[0] if len(positional) > 0 else os.path.join(registry_dir, "characters")
```

In `pipeline/render/infrastructure/render_batch.py` line 142:

```python
# BEFORE:
    parser.add_argument("--registry", default="registry/characters.json")
# AFTER:
    parser.add_argument("--registry", default="registry/characters")
```

- [ ] **Step 5: Run tests to verify they pass**

```
.venv\Scripts\python.exe -m pytest tests/test_character_library.py -v
```

Expected: all three new tests PASS.

- [ ] **Step 6: Run full suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all tests pass.

- [ ] **Step 7: Full pipeline smoke test with new directory registry**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character sasha
```

Expected: no errors, `characters/sasha/sasha.blend` written.

- [ ] **Step 8: Delete the monolith and commit**

```
git rm registry/characters.json
git add pipeline/character/infrastructure/character_library.py pipeline/character/infrastructure/assemble_characters.py pipeline/render/infrastructure/render_batch.py tests/test_character_library.py
git commit -m "feat: registry loader supports per-character directory; delete monolith characters.json

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0163HdDBGAKFY67dZs6yThB6"
```

---

### Task 8: Full Rebuild and Visual Quality Loop

Rebuild all 9 characters with every fix applied, score each render against the CLAUDE.md visual checklist, and tune per-character registry params until all thresholds pass.

**Files:**
- Tune: `registry/characters/<name>.json` — `head_count`, `build`, `skin.tone`, `hair.color`, `looks.colors`
- Read: `renders/<name>/*.png` via MCP / view_image for scoring
- Compare: `characters/<name>/*.jpeg` — reference images

**Pass thresholds:**
- Silhouette / turnaround / emotion: average ≥ 7.0
- Technical (stroke quality, no artifacts): average ≥ 8.0

- [ ] **Step 1: Full pipeline rebuild**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```

- [ ] **Step 2: Score Sasha (crew lead — most complete reference)**

Open `renders/sasha/turnaround_office_front.png` and `characters/sasha/front.jpeg` side-by-side.

Score (0–10 each):
1. Silhouette readability — does the overall shape read as "commanding professional in navy suit"?
2. Turnaround proportions — does body width/height ratio match reference?
3. Color blocking — suit dark navy, shirt pale blue, skin warm olive, hair dark brown?
4. Emotion Neutral (`renders/sasha/emotion_neutral.png` vs `characters/sasha/expressions.jpeg` R1C1) — professional tension, arched brows, parted lips?
5. Technical — clean strokes, no wings, no teal square, fills solid?

- [ ] **Step 3: Score remaining humanoid characters**

Repeat Step 2 for: trevor, neil, lynx, enforcer, syndicate, auditor.

Reference images: `characters/<name>/front.jpeg`, `side.jpeg`, `back.jpeg`.

- [ ] **Step 4: Score bot characters (steve, cryptolocker)**

Compare `renders/steve/turnaround_default_front.png` vs `characters/steve/` and `renders/cryptolocker/turnaround_default_front.png` vs `characters/cryptolocker/reference_mockup.jpeg`.

- [ ] **Step 5: For each character below threshold — tune and fast-rebuild**

Adjustment table:
| Issue | Registry param to tune |
|---|---|
| Silhouette too narrow | `anatomy.head_count` +0.25 |
| Silhouette too wide | `anatomy.head_count` -0.25 |
| Proportions off (stocky/lanky) | `anatomy.build`: try `lean` / `athletic` / `stocky` |
| Skin color wrong | `skin.tone` — adjust hex |
| Hair color wrong | `hair.color` — adjust hex |
| Suit color wrong | `looks.<name>.colors.blazer` / `jacket` |
| Emotion unreadable | Remove face-covering `accessories` entry |

Fast single-character rebuild:
```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- registry/characters library characters --character <name>
& $b --factory-startup --background --python pipeline/render_batch.py -- --character <name>
```

- [ ] **Step 6: Iterate until all 9 characters pass thresholds**

Repeat Step 5 per failing character until every character scores ≥ 7.0 silhouette/turnaround/emotion and ≥ 8.0 technical.

- [ ] **Step 7: Run final full test suite**

```
.venv\Scripts\python.exe -m pytest tests/ -v
```

Expected: all tests pass.

- [ ] **Step 8: Commit tuned params and update CHANGELOG**

```
git add registry/characters/
git commit -m "fix: tune per-character head_count and colors to pass visual quality thresholds

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0163HdDBGAKFY67dZs6yThB6"
```

Update `CHANGELOG.md`: add a `## 2026-09-12 (character quality pass)` header with one entry per commit in this feature work.
