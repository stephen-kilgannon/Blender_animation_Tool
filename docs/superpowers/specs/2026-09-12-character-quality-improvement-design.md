# Character Quality Improvement — Design Spec
**Date:** 2026-09-12  
**Status:** Approved  
**Scope:** All 9 characters — bring procedural GP renders to ≥7.0 silhouette/turnaround/emotion, ≥8.0 technical, ≥95% color accuracy

---

## Problem Statement

Current procedural Grease Pencil renders score approximately 3/10 against reference images. The reference images (cel-shaded, bold outlines, detailed faces, structured costume) represent the target at ~8–9/10. Four confirmed bugs block reliable visual scoring, and several drawing code quality ceilings prevent reaching the target even with optimal parameters.

---

## Architecture — Two Parallel Tracks

```
Stream 1 (Bug-Fix)            Stream 2 (Drawing Upgrades)
─────────────────             ───────────────────────────
Fix Neil costume missing   →  Face: eye/skin fill clarity
Fix emotion frame step     →  Line weights: bold cel-shading
Fix fill darkness          →  Hair: volume + highlight quality
Confirm proportions/cam    →  Costume: lapel, collar, buttons
                               Eye params: wired from registry

              ↓ converge ↓
    Per-character MCP visual loop (all 9)
    Build → render → score → tune → repeat
    Until: silhouette/turnaround/emotion ≥7.0, technical ≥8.0
```

**Critical path:** Stream 1 bugs must land before visual scoring is trusted. Stream 2 operates on different code paths and runs simultaneously.

**Scope boundary:** No architectural restructuring, no new character types, no new pipeline stages. All changes are within existing functions or registry JSON parameters.

---

## Stream 1 — Bug-Fix Track

### Bug 1: Neil costume missing (P0)
**Symptom:** Neil renders as a white/grey body with no hoodie, jeans, or shoes.  
**Root cause:** Either `neil.json` `looks` block has malformed/missing piece names, or the costume dispatch silently skips unrecognised pieces without erroring.  
**Fix:**
- Inspect `neil.json` `looks` block; verify all piece names (`hoodie`, `jeans_slim`, `shoes_canvas`, `glasses_thick`) exactly match keys in `DRAW_REGISTRY`
- Add explicit `KeyError` raise in the costume dispatch path in `assemble_characters.py` so future missing pieces surface immediately
- **Files:** `registry/characters/neil.json`, `pipeline/character/infrastructure/assemble_characters.py`

### Bug 2: Emotion renders all identical (P0)
**Symptom:** All 6 emotion render files are visually identical — same frame rendered 6 times.  
**Root cause:** `render_batch.py` likely uses a hardcoded frame number rather than indexing `EMOTION_FRAME_MAP` (Neutral=1, Angry=2, Stressed=3, Happy=4, Focused=5, Defeated=6).  
**Fix:**
- Verify `render_batch.py` imports and uses `EMOTION_FRAME_MAP`
- Ensure `scene.frame_set(n)` is called with the correct frame before each emotion render
- Add assertion that consecutive emotion renders produce files of different sizes
- **Files:** `pipeline/render_batch.py`

### Bug 3: Fill colors rendering too dark (P1)
**Symptom:** Materials that should be warm olive skin or navy suit render near-black.  
**Root cause:** `show_fill=True` may not be set on fill materials, or `fill_color` attribute is being set on the wrong property. Shadow overlay layer at opacity=0.4 may be double-shadowing already-dark fills.  
**Fix:**
- Audit all `make_gp_material()` calls for fill materials — verify `show_fill=True` is passed and `fill_color` is set (not just `color` which is stroke-only)
- Verify shadow layer opacity (0.4) is not stacking on top of characters that already have shadow-tinted fill colors
- Add a flat color-swatch render test that outputs a patch of each key material so fill accuracy is verifiable without a full character build
- **Files:** `pipeline/gp/infrastructure/gp_utils.py`, `pipeline/character/infrastructure/gen_humanoid_template.py`

### Bug 4: Characters appear ~5 heads despite registry setting 6.8 (P1)
**Symptom:** Sasha (`head_count: 6.8`) renders visually at approximately 5 heads — figure appears stubby.  
**Root cause:** Render camera framing in `render_batch.py` uses a fixed crop calibrated for a shorter character, or a hardcoded scale constant overrides `head_count` in the camera setup.  
**Fix:**
- Verify camera framing derives crop height from `head_count × HEAD_H` (not a hardcoded constant)
- If crop is fixed, derive it dynamically from registry `head_count`
- **Files:** `pipeline/render_batch.py`

---

## Stream 2 — Drawing Code Upgrade Track

### Upgrade 1: Eye/face fill clarity
**File:** `pipeline/character/infrastructure/gen_humanoid_template.py`  
**Changes:**
- Ensure eye materials (`GP.Eye.White`, `GP.Eye.Pupil`, iris fill) are created with `show_fill=True` — fills must render as solid colored areas
- Increase sclera outline stroke width from 1 to 8–12px
- Increase lid stroke (`mat_out`) from line_width=22 to 28–32 for boldness matching reference
- Add white catchlight dot (`bezier_oval`, radius ~0.015, `show_fill=True`) at upper-right of each iris — biggest perceptual improvement per line of code
- `_brows()`: add 5th control point midpoint for cleaner arch shape
- `_nose()`: reduce line_width from 15 to 10 — nose should read as accent, not dominant feature

### Upgrade 2: Stroke/outline line weight consistency
**Files:** `pipeline/character/infrastructure/gen_humanoid_template.py`, `pipeline/costume/infrastructure/costume_pieces.py`  
**Three-tier weight system:**
- **Silhouette/outer:** 26–30px (already correct in outline layer — preserve)
- **Major seams** (sleeve seams, waistband, lapel edges): 14–18px
- **Minor details** (buttons, collar points, stitching): 8–10px

**Apply to:** `_fill_torso`, `_fill_arm`, `_fill_leg`, `draw_blazer`, `draw_lapels`, `draw_trousers_slim`, `draw_shoes_heeled`. This is the single highest-impact visual change after the fill darkness bug is fixed.

### Upgrade 3: Hair volume and highlight
**File:** `pipeline/character/infrastructure/gen_humanoid_template.py`  
**Changes:**
- Reshape `_fill_hair_highlight()` control points from diagonal scratch to crescent following crown curve (match `_bob_pts` arc at top)
- Add second narrower catchlight closer to the part line
- Increase `_outline_hair_bob_front()` from line_width=28 to 32 so hair silhouette reads as boldly as head

### Upgrade 4: Blazer lapel and collar detail
**File:** `pipeline/costume/infrastructure/costume_pieces.py`  
**Changes:**
- Bump `draw_lapels()` fill stroke from line_width=1 to 14px
- Bump `draw_collar_points()` from line_width=1 to 10px
- Add `_draw_lapel_notch()` sub-function inside `draw_blazer` — draws the gorge line (cut between collar and lapel) as a 2-point stroke at 12px using coordinates already computed from existing landmarks. This single line makes lapels read as blazer lapels rather than V-neck.

### Upgrade 5: Eye parameters wired from registry
**File:** `pipeline/character/infrastructure/assemble_characters.py`  
**Changes:**
- Thread `eye_rx` and `eye_rz` from each character's `anatomy` block through `assemble_characters.py` into the `_eyes()` call
- Currently these exist in the registry JSON but `_eyes()` uses hardcoded defaults — wiring them enables per-character eye shape differentiation (Neil's wide alert eyes vs Sasha's narrower eyes)

---

## Stream 3 — Per-Character Tuning

### Character order (by reference completeness)

| Priority | Character | Reference | Notes |
|----------|-----------|-----------|-------|
| 1 | Sasha | front/side/back + silhouette + expressions + MP4 | Calibration character — validate pipeline first |
| 2 | Neil | front/side/back | Validate costume bug fix |
| 3 | Trevor | front/side/back | Known color validation failure |
| 4 | Lynx | front/side/back | Known color validation failure |
| 5 | Steve | front/side/back | Straightforward |
| 6 | Enforcer | reference_mockup.jpeg | Corp character |
| 7 | Cryptolocker | reference_mockup.jpeg | Corp character |
| 8 | Syndicate | reference_mockup.jpeg | Corp character |
| 9 | Auditor | front.jpeg | Least reference — rely on spec |

### Per-character iteration protocol

1. **Load reference** — view `characters/<name>/front.jpeg` + read `character_spec.md`. Note head count, build type, silhouette keywords, color palette, signature features.
2. **Build + render** — `assemble_characters.py --character <name>` → `render_batch.py --character <name>`
3. **Score with view_image** — all 12 renders against checklist; record category averages; any category below threshold → identify cause → adjust registry JSON → repeat
4. **MCP live inspection** (for issues needing deeper investigation) — use `mcp__blender__execute_blender_code` to inspect GP layer stack, material slots, landmark positions; adjust interactively before committing to registry
5. **Pass** — all categories ≥ threshold → open `.blend` in GUI → commit

### Parameter quick-reference

| Render failure | Registry parameter | Increment |
|----------------|--------------------|-----------|
| Silhouette squat | `head_count` ↑ | 0.25–0.5 |
| Silhouette boxy | `build` → lean/athletic | — |
| Shoulders wide/narrow | `torso_hw_s`, `shoulder_scale` | ±0.05 |
| Face wide/narrow | `face_width` | ±0.02 |
| Eyes small/large | `eye_rx`, `eye_rz` | ±0.01 |
| Brows heavy/light | `brow_weight` | 20–40 range |
| Skin tone off | `skin.tone` hex | match spec |
| Waist wrong | `waist_pinch` | 0.70–0.95 |
| Arms thin/thick | `arm_w` | ±0.02 |
| Legs thin/thick | `leg_w` | ±0.02 |
| Colors wrong | `looks.<variant>.colors` hex | match spec |

---

## Quality Gates

Every character must pass all five before moving to the next:

| Category | Threshold | Measured on |
|----------|-----------|-------------|
| Silhouettes | avg ≥ 7.0 | front/side/quarter silhouette renders |
| Turnarounds | avg ≥ 7.0 | front/side/quarter turnaround renders |
| Emotions | avg ≥ 7.0 | all 6 emotion renders |
| Technical | avg ≥ 8.0 | all renders (stroke quality, artifacts) |
| Color accuracy | ≥ 95% | `validate_blend_colors.py` |

### Completion

Each character concludes with:
1. `validate_blend_colors.py` pass ≥ 95%
2. Visual scores documented
3. `.blend` opened in Blender GUI for final sanity check
4. One-sentence CHANGELOG entry committed

All 9 characters passing = pipeline complete.
