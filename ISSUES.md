# Pipeline Issues — April 27, 2026

> **Status as of 2026-05-16:** All critical issues below are resolved. Black renders were fixed in Phase 2 (world lighting baked via scene_builder). Color validation failures for Trevor/Lynx were resolved during Phase 2 character pipeline overhaul. This file is retained as historical reference.

---

## Critical: Black Renders (Blocking Visual QA)

**Severity:** Critical  
**Status:** Blocking workflow validation  
**Component:** Rendering pipeline

### Problem
All 108 render files (12 per character × 9 characters) are completely black. Characters exist in scene with correct geometry and colors, but render output is unusable.

### Root Cause
No scene lights added during character assembly or template generation.

### Evidence
1. Characters visible in Blender GUI viewport (Material Preview mode uses built-in HDRI)
2. Characters invisible in render output (EEVEE only uses actual scene lights)
3. No lighting code found in:
   - `pipeline/gen_humanoid_template.py`
   - `pipeline/gen_bot_template.py`
   - `pipeline/assemble_characters.py`
   - `pipeline/render_batch.py`

### Verification
```bash
# Character exists and displays correctly
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" characters\sasha\sasha.blend
# Press: A (select all) → Numpad . (frame) → Z → Material Preview
# Result: Character visible with cyan/navy colors ✓

# But renders are black
view renders/sasha/turnaround_front.png
# Result: Solid black ✗
```

### Impact
- **Visual QA workflow blocked:** Cannot score silhouettes, turnarounds, emotions
- **Quality iteration system blocked:** Cannot compare renders against reference mockups
- **Agent visual analysis blocked:** Nothing visible to analyze with view_image tool

### Proposed Solutions

**Option 1: Add lights in assemble_characters.py (RECOMMENDED)**
```python
def _add_scene_lights(scene):
    import math
    
    # Key light (main illumination)
    key_light_data = bpy.data.lights.new(name="KeyLight", type="SUN")
    key_light_data.energy = 3.0
    key_light = bpy.data.objects.new("KeyLight", key_light_data)
    scene.collection.objects.link(key_light)
    key_light.location = (5, -5, 8)
    key_light.rotation_euler = (math.radians(50), 0, math.radians(45))
    
    # Fill light (soften shadows)
    fill_light_data = bpy.data.lights.new(name="FillLight", type="AREA")
    fill_light_data.energy = 100
    fill_light_data.size = 5
    fill_light = bpy.data.objects.new("FillLight", fill_light_data)
    scene.collection.objects.link(fill_light)
    fill_light.location = (-4, -3, 4)
    fill_light.rotation_euler = (math.radians(60), 0, math.radians(-45))
    
    # Rim light (edge definition)
    rim_light_data = bpy.data.lights.new(name="RimLight", type="AREA")
    rim_light_data.energy = 50
    rim_light_data.size = 3
    rim_light = bpy.data.objects.new("RimLight", rim_light_data)
    scene.collection.objects.link(rim_light)
    rim_light.location = (0, 5, 6)
    rim_light.rotation_euler = (math.radians(45), 0, math.radians(180))
```

Add call in `assemble_character()` after `_add_sprite_cameras(scene, name)`:
```python
_add_scene_lights(scene)
```

**Pros:** Quick fix, doesn't require library regeneration  
**Cons:** Lights not in templates (artists opening templates won't see them)

**Option 2: Add lights in gen_humanoid_template.py and gen_bot_template.py**

Add lighting setup in `build_template()` before saving.

**Pros:** More maintainable, lights always present in base templates  
**Cons:** Requires full library rebuild (5+ minutes), invalidates existing characters

**Option 3: Add lights dynamically in render_batch.py**

Check for lights before rendering, add if missing.

**Pros:** Non-invasive fallback  
**Cons:** Lights won't appear in GUI for artist review, band-aid solution

### Recommended Action
1. Implement Option 1 immediately (quickest unblock)
2. Implement Option 2 for long-term solution (next library rebuild)
3. Add test to verify lights exist in assembled scenes

---

## Color Validation Failures

**Severity:** Medium  
**Status:** Needs investigation  
**Component:** Color validation system

### Problem
Two characters fail color validation during build_all.py:
- Trevor: FAIL
- Lynx: FAIL
- Other 7 characters: PASS

### Evidence
```
[build_all] Validate colors
[validate_blend] sasha: PASS
[validate_blend] trevor: FAIL
[validate_blend] neil: PASS
[validate_blend] lynx: FAIL
[validate_blend] steve: PASS
[validate_blend] enforcer: PASS
[validate_blend] cryptolocker: PASS
[validate_blend] syndicate: PASS
[validate_blend] auditor: PASS
[build_all] FAILED: Validate colors (exit 1)
```

### Next Steps
1. Run validation manually to see detailed error messages:
```bash
& $env:BLENDER_BIN --background --python pipeline/validate_blend_colors.py -- characters/trevor/trevor.blend --character trevor
& $env:BLENDER_BIN --background --python pipeline/validate_blend_colors.py -- characters/lynx/lynx.blend --character lynx
```

2. Check validation reports:
```bash
Get-Content validation_blend/trevor_report.json
Get-Content validation_blend/lynx_report.json
```

3. Compare Trevor and Lynx registry entries against passing characters for differences

### Possible Causes
- Missing color slots in registry
- Incorrect slot mapping for jacket/hoodie materials
- Color hex values not matching material assignments
- Material naming inconsistency

---

## Incomplete Workflow Test

**Severity:** Medium  
**Status:** Partially complete  
**Component:** Quality iteration workflow

### Problem
Could not complete end-to-end workflow test due to rendering issue.

### Completed Steps
✅ **Step 0: Reference Understanding**
- Agent viewed reference mockup (characters/sasha/reference_mockup.jpeg)
- Agent read character spec (characters/sasha/character_spec.md)
- Agent correctly identified target design: 5'8" (6.8 heads), athletic build, cyan holo-deck, confident stride

✅ **Build Pipeline**
- Ran `build_all.py` successfully
- All templates generated (library/*.blend)
- All 9 characters assembled (characters/*/*.blend)
- Sasha opens in Blender GUI with correct visuals

✅ **Render Execution**
- All 12 render files created per character
- No errors during render_batch.py execution
- Files have expected names and ~74KB size

❌ **Visual Analysis** (BLOCKED)
- Cannot score renders (all black)
- Cannot compare against reference mockup
- Cannot provide iteration feedback

⏸️ **Parameter Adjustment** (NOT TESTED)
- Scoring thresholds in quality_contract.json not validated
- Parameter adjustment table in workflow doc not tested
- Iteration loop not exercised

⏸️ **Final Verification** (NOT TESTED)
- Cannot confirm visual quality passes
- Cannot demonstrate complete build → render → analyze → iterate cycle

### Impact
- Workflow system architecture validated as correct
- Implementation blocked by lighting issue
- Quality gates cannot be tested until renders are visible

---

## Reference System Status

**Severity:** None (Complete)  
**Status:** ✅ Working as designed  
**Component:** Character reference documentation

### Summary
All 9 characters have complete reference documentation:

| Character | Reference Mockup | Character Spec | Status |
|-----------|-----------------|----------------|--------|
| Sasha | ✅ | ✅ | Complete |
| Trevor | ✅ | ✅ | Complete |
| Neil | ✅ | ✅ | Complete |
| Lynx | ✅ | ✅ | Complete |
| Steve | ✅ | ✅ | Complete |
| Enforcer | ✅ | ✅ | Complete |
| Cryptolocker | ✅ | ✅ | Complete |
| Syndicate | ✅ | ✅ | Complete |
| Auditor | ✅ | ✅ | Complete |

Each character directory contains:
1. `reference_mockup.jpeg` — Visual target design (user's mockup or model sheet)
2. `character_spec.md` — Detailed specification with:
   - Visual identity (height, build, role, team)
   - Key features (face, wardrobe, signature equipment)
   - Color blocking (exact hex values)
   - Movement & personality (walk cycles, poses, energy)
   - Story through design (why they look this way)
   - Build target (what agent should achieve)

Agent instructions in CLAUDE.md include:
- **Step 1:** "Read character reference first" (mandatory)
- Visual Analysis Checklist includes reference comparison at each category
- Workflow doc includes "Step 0: Understand Target Design"

This ensures agent knows what to build toward, not just procedural parameters.

---

## Action Items

### Immediate (Unblock Workflow)
1. ⚠️ **Add scene lights** using Option 1 approach
2. Rebuild one test character: `assemble_characters.py --character sasha`
3. Verify renders show visible character
4. Complete visual analysis scoring test

### Short Term (This Week)
1. Investigate Trevor and Lynx color validation failures
2. Fix color issues and re-validate
3. Complete full workflow test with one character (build → render → score → iterate)
4. Document scoring results and iteration example

### Medium Term (Next Sprint)
1. Add lights to templates (Option 2)
2. Rebuild all library files with lighting
3. Regenerate all 9 characters
4. Add automated test: verify lights exist in assembled scenes
5. Update README with lighting architecture

---

## Notes

**Test Environment:**
- Windows 11
- Blender 5.0.0 (hash a37564c4df7a built 2025-11-18)
- Python 3.14.2 (venv)
- 302 pytest tests passing (excluding blender_smoke_test.py)

**Workflow Philosophy:**
The quality feedback loop is designed for "zoom out to actually look at the quality and then iterate to achieve it. Not just procedural math." The architecture supports this—rendering issue is purely technical implementation detail, not architectural problem.
