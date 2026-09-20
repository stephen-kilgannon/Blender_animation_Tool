---
name: gp-character-build
description: Use when starting any character build, quality iteration, or visual fix for the DevSecOps animated series — this is the entry point that routes to all specialist skills. Always invoke this first for character work.
---

# GP Character Build

## Overview

The orchestrator. Always start here for character work. This skill tells you what to do at each step and which specialist skill to invoke when quality fails. You do not need to remember the other skills — this one routes you.

## Step 0 — Understand the Target

Before building anything:

1. Read `characters/<name>/character_spec.md`
   - Note: head_count, build type, costume variant, face preset, hair style, color palette
2. View all reference JPEGs: `characters/<name>/front.jpeg`, `side.jpeg`, `back.jpeg`, `silhouette.jpeg`
3. View `expressions.jpeg` if present
4. Watch any `.mp4` animation reference — note movement personality and posture rhythm

**The goal is to match the visual identity in those files.** Every iteration decision is made by comparing rendered output against them.

## Step 1 — Fast Rebuild

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character <name>
```

Run from repo root. Replace `<name>` with character name (e.g. `trevor`, `sasha`).

## Step 2 — Render Evidence Set

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character <name>
```

Produces 12 images in `renders/<name>/`:
- `turnaround_office_front.png`, `turnaround_office_side.png`, `turnaround_office_quarter.png`
- `silhouette_office_front.png`, `silhouette_office_side.png`, `silhouette_office_quarter.png`
- `emotion_neutral.png`, `emotion_angry.png`, `emotion_stressed.png`, `emotion_happy.png`, `emotion_focused.png`, `emotion_defeated.png`

## Step 3 — Score

Invoke **`gp-visual-score`** on all 12 images. Record score per category:
- Silhouette avg: ___
- Turnaround avg: ___
- Emotion avg: ___
- Technical avg: ___

Pass thresholds: silhouette/turnaround/emotion ≥ 7.0, technical ≥ 8.0.

## Step 4 — Route Failures

If any category fails, use the routing table below. Multiple failures → fix technical first (it blocks visual assessment), then proportions, then line quality.

| Failure | Route |
|---|---|
| Technical: fills missing/black | Invoke **`gp-material-setup`** — check show_fill flags and propagate_fill_colors removal |
| Technical: polygon edges visible | Invoke **`gp-stroke-geometry`** — point counts too low |
| Technical: lines uniform thickness | Invoke **`gp-line-quality`** — taper=0 on line layer |
| Technical: colors wrong | Invoke **`gp-material-setup`** — check use_nodes and material table |
| Silhouette: boxy/unreadable | Invoke **`gp-character-design`** — increase `head_count` +0.25–0.5 in registry |
| Silhouette: not distinctive | Invoke **`gp-character-design`** — switch `build` in registry |
| Turnaround: proportions wrong | Invoke **`gp-character-design`** — adjust `head_count` ±0.25 |
| Turnaround: equipment missing | Invoke **`character-registry`** — check `accessories` array |
| Emotions: expressions unclear | Remove face-covering accessories; check emotion frame numbers (61–66) |
| Need live inspection | Invoke **`blender-mcp-iteration`** — inspect GP layers and materials in running Blender |

## Step 5 — Update Registry and Loop

After applying a fix, update `registry/characters.json` if parameters changed, then return to Step 1.

Iteration pattern:
```
Step 1 (build) → Step 2 (render) → Step 3 (score) → Step 4 (route) → Step 5 (update) → repeat
```

Typical convergence: 2–4 iterations for a parameter-only fix; 4–8 for a geometry bug fix.

## Step 6 — Final Verification

When all categories pass thresholds:

1. Open the `.blend` file in Blender GUI:
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/<name>/<name>.blend
   ```
2. Confirm character loads without errors
3. Visual quality matches render analysis
4. No unexpected issues in 3D view

5. Commit:
   ```powershell
   git add registry/characters.json pipeline/
   git commit -m "fix: <name> character quality — <what changed>"
   ```

6. Update `CHANGELOG.md` with one-sentence summary (mandatory per project convention).

## Phase 3 Note

The current 5-layer architecture is correct for Phase 2 static renders. Cutout animation (Phase 3) requires one GP layer per animatable body part (head, body, armL, armR, earL, earR, eyeL, eyeR, pupilL, pupilR, eyelidL, eyelidR, mouth, nose), each parented to an armature bone. Do not apply this structure during Phase 2 character work — it is a separate architecture pass with its own spec.

## New Character Checklist

When building a character for the first time:
- [ ] Add JSON entry to `registry/characters.json` (invoke **`character-registry`** for schema)
- [ ] Confirm `face.preset` matches character's head shape (invoke **`gp-character-design`** for preset table)
- [ ] Confirm `hair` style key is one of: `bob`, `tousled`, `undercut`, `visor`, `none`, `styled`
- [ ] Confirm `accessories` array references valid draw-function names in `pipeline/costume_pieces.py`
- [ ] Run full build + render + score loop from Step 1
