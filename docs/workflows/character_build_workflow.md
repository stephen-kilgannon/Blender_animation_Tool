# Character Build Workflow

Complete guide for the iterative quality loop used when building or modifying characters.

## When to Use This Workflow

Trigger this process when working on anything that affects visual output:
- Character assembly
- Modeling, rigging, shading
- Camera setup
- Rendering, animation
- Blender operators

## Step 0: Understand the Target Design

**Before building anything**, understand what you're building toward:

1. **Check for costume variants**:
   ```
   List directory: characters/<name>/
   Look for: office_*, field_*, or other variant prefixes
   ```
   Some characters have multiple costume variants (e.g., Sasha: office vs field). Determine which variant you're building.

2. **View the reference files**:
   ```
   Check characters/<name>/character_spec.md (Reference Images section) for exact filenames.

   Typical files:
     front.jpeg, side.jpeg, back.jpeg  — turnaround views
     silhouette.jpeg                   — silhouette pass
     expressions.jpeg                  — expression grid (see spec for cell map)
     <variant>_equipment.jpeg          — equipment detail (if it exists)
   ```
   These are the target designs. Study the visual language, proportions, equipment, and color blocking.

3. **Watch the animation reference** (if available):
   ```
   Note: characters/<name>/*.mp4 (animation quality target)
   ```
   This shows the character in motion - movement rhythm, posture, and personality through animation.

4. **Read the character spec**:
   ```
   Read: characters/<name>/character_spec.md
   ```
   This describes the character's role, personality through design, signature elements, build targets, and variant differences.

5. **Note key design elements**:
   - Height in heads (e.g., Sasha: 6.8 heads)
   - Build type (lean/athletic/stocky)
   - Costume variant (office/field/etc.)
   - Signature equipment and wardrobe
   - Color palette (crew cyan vs corp magenta)
   - Personality through posture and expression

**The goal**: Generate output that matches the reference images' visual identity and character spec description.

## Build + Render Pipeline

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")

# 1. Build character
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters characters --character <name>

# 2. Render evidence set
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character <name>
```

This produces 12 evidence images:
- 3 turnarounds (front/side/quarter)
- 3 silhouettes (front/side/quarter)
- 6 emotions (neutral/angry/stressed/happy/focused/defeated)

## Visual Analysis (use view_image)

**Step 1: Compare against reference mockup**

View the reference mockup alongside your renders:
- Does the silhouette match the reference's shape language?
- Do proportions match the target head count?
- Are signature equipment and wardrobe elements present?
- Does color blocking match the reference palette?
- Does personality come through (confident vs nervous vs cool)?

**Step 2: Score each render type**

**Silhouettes** (avg ≥ 7.0):
- Readability, shape language, distinctiveness — score 0-10 each
- **Reference check**: Does silhouette match mockup's distinctive shape?
- **Fix**: adjust `anatomy.widths` / `anatomy.girths.<joint>` or `anatomy.head_count` in `registry/characters/<name>.json`

**Turnarounds** (avg ≥ 7.0):
- Proportions, line weight, color blocking, composition — score 0-10 each
- **Reference check**: Do proportions and equipment match mockup?
- **Fix**: `anatomy.widths`, `anatomy.segments` overrides, or the relevant `registry/wardrobe/<piece>.json`

**Emotions** (avg ≥ 7.0):
- Expression clarity, pose support, emotional range — score 0-10 each
- **Reference check**: Does personality match character spec description?
- **Fix**: `emotions.<name>` transform magnitudes, or `face.brows` / `face.eyes` for the resting face

**Technical** (avg ≥ 8.0):
- Stroke quality, artifacts, intersections, materials — score 0-10 each
- **Fix**: raise `segments` / `subdivisions` in `anatomy.primitive_defaults`; a pipeline bug is a failing test in `tests/test_draw_invariants.py`

## Color Validation

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/asset/infrastructure/validate_blend_colors.py -- registry/characters characters validation_blend --character <character>
```

**Pass threshold:** ≥ 95% accuracy

## Parameter Adjustment Strategy

Based on visual findings, update `registry/characters/<name>.json`:

| Issue | Parameter | Adjustment |
|-------|-----------|------------|
| Silhouette too boxy, low readability | `head_count` | Increase by 0.25-0.5 |
| Silhouette generic | `build` | Try different variant (lean/athletic/stocky) |
| Proportions feel wrong | `head_count` | Adjust ±0.25 increments |
| Proportions unbalanced | `build` | Switch variant |
| Expressions unclear | `accessories` | Remove face-covering items |
| Color palette drifts | `colors` hex values | Adjust to match target |
| Technical artifacts | N/A | Report pipeline bug |

## Iteration Pattern

1. Build → Render
2. Use `view_image` on all 12 evidence images
3. Score each category against checklist
4. If any category fails threshold:
   - Identify specific issue
   - Apply parameter adjustment from table above
   - Update registry
   - Go to step 1
5. When all categories pass:
   - Open `.blend` in Blender GUI for final verification
   - Report success with visual analysis summary

## Example Session Output

**Iteration 1:**
```
Silhouette (front): Readability 5/10, Shape Language 6/10, Distinctiveness 5/10 → avg 5.3 FAIL
Issue: Silhouette too boxy, head appears small relative to body
Fix: Increase head_count from 5.0 to 5.5
```

**Iteration 2:**
```
Silhouette (front): Readability 8/10, Shape Language 8/10, Distinctiveness 7/10 → avg 7.7 PASS
Turnarounds: avg 8.2 PASS
Emotions: avg 7.8 PASS
Technical: avg 8.5 PASS
Colors: 95% accuracy PASS

SUCCESS after 2 iterations
```

## Final Verification

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/<character>/<character>.blend
```

Open the `.blend` file and confirm:
- Character loads without errors
- Visual quality matches render analysis
- No unexpected issues in 3D view

## Automated Iteration Tool (Alternative)

For semi-automated workflow with GUI review gates:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
.venv\Scripts\python.exe pipeline/iterate_quality.py --character <name> --max-iterations 3 --pause-for-edits
```

This tool:
1. Automates build + render + color validation
2. Computes automated metrics (pipeline success, render coverage, color accuracy)
3. Opens Blender GUI for visual QA
4. Writes iteration reports to `validation_blend/<character>_iteration_<n>.json`
5. Pauses between iterations for manual registry edits

Use `pipeline/analyze_iteration.py` to parse iteration reports for prioritized feedback.

See `pipeline/quality_contract.json` for automated metric thresholds and weights.
