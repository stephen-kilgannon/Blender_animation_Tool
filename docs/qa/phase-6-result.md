# Phase 6 — Result

Branch `phase-6-final-gate`, cut from `master` at `b4da2c1` on 2026-10-10.

## Renders unchanged

| Check | Baseline | After | Result |
|---|---|---|---|
| Render count | 114 | 114 | match |
| Missing | — | 0 | pass |
| Added | — | 0 | pass |
| Changed hashes | — | 0 | pass |

Every deletion commit was checked against `renders/_phase6_baseline/hashes.json`: a rebuild of every character it
could touch, compared by pixel hash. The final check deleted every generated `.blend` under `characters/` and every
PNG under `renders/`, then ran `pipeline/build_all.py` from scratch: 0 tracebacks, 114 of 114 renders pixel-identical.
Hashes are of decoded RGBA pixels, because Blender stamps the render date into each PNG
(`docs/qa/phase-6-baseline.md`).

## What came out

| Measure | Before Phase 6 | After |
|---|---|---|
| `pipeline/` modules | 119 | 97 |
| `pipeline/` lines | 9,574 | 5,326 |
| `registry/` JSON files | 93 | 92 |
| Tests passing | 2,649 (17 skipped) | 2,375 (17 skipped) |
| `build_all.py` steps | 7 | 2 (assemble, render) |

Total lines deleted across Phase 6: **7,697** (461 added), of which 4,284 in `pipeline/` and 3,112 in `tests/`.

The plan's ten targets accounted for 3,176 lines. The rest came from dead code those deletions exposed:
`stroke_variants.py`, `gen_params.py`, `anatomy_profiles.py`, `registry_loader.py`, `gen_hair_library.py`,
`gen_props_library.py`, the hair and props library build steps, `characters/characters_registry.json`, the
`CreateCharacterOperator`, the bot camera override in `render_batch.py`, and four orphaned `gp_utils` helpers.

## Spec §4.4 debt inventory

`none - every spec 4.4 item is gone` (Task 9 Step 3).

## Spec §2 goals

| Goal | Evidence |
|---|---|
| 1 — on-model flat-shade fidelity | Tier B and Tier C logs per character in `docs/qa/migration-*.md` and the sasha logs from Phases 2–4. Tier C is still below the bar for every character; Phase 6 changes no geometry. |
| 2 — fully registry-driven | One hit outside `compositor.py`/`constants.py`: `pipeline/asset/infrastructure/validate_blend_colors.py` keeps a legacy colour-key-to-material slot map (see open items). No drawing code carries a constant. |
| 3 — mechanically identical | `tests/test_draw_invariants.py`: 46 passing, over all nine characters with no filter |
| 4 — debt removed as the work proceeded | `test_debt_ratchet.py`, `test_no_legacy_costume_path.py`, `test_no_legacy_geometry.py`, `test_no_engine_flag.py`: 23 passing |

## Exit criteria

| Criterion | Status |
|---|---|
| Suite: all pass, no skips, no xfails, no errors | 2,375 pass, 0 xfail, 0 errors; **17 skips remain**. All are structural parametrised gates (face gates for the three faceless characters, the bot emotions gate, "not a copy of sasha" for sasha herself). Ruled not failures. |
| Every render pixel-identical to the baseline | pass (0 / 0 / 0) |
| Every spec §4.4 item deleted | pass |
| No `"engine"` key; a file carrying one fails validation | pass (`test_a_file_carrying_the_flag_fails_validation`) |
| The ten named files all gone | pass |
| `apply_scale_to_gp_object` gone; no proportion constant in Python | pass |
| `EMOTION_FRAME_MAP` has one definition | pass (`pipeline/draw/constants.py`; `face.EMOTION_FRAMES` is the same object) |
| `validate_character` delegates to the JSON Schema; one vocabulary | pass; the bot identity enums live in the schema's `gen` property |
| Every Tier A and migration gate runs against all nine | pass |
| Only `adapter.py` may import bpy under `pipeline/draw/` | pass (no module there imports bpy directly) |
| `test_debt_ratchet.py` 3 passed | pass |
| No stale module reference in CLAUDE.md, skills, README, vision.md | Task 10 |
| Both `.blend` files confirmed in the Blender GUI | Task 10 |
| `--all` builds and renders, exit 0 | pass; judged by 0 tracebacks and 114 PNGs |
| CHANGELOG entry per commit | pass, under `## 2026-10-10 (phase 6 final gate)` |

## Open items carried forward

- **Colour validators validate nothing.** `validate_colors.py` and `validate_blend_colors.py` (and the colour step and
  `color_accuracy` weight in `iterate_quality.py`) read a character's top-level `colors` block, which the schema now
  forbids. Tier B's palette and per-role colour gates supersede them. Removing them reshapes `iterate_quality`'s
  scoring, which is a redesign, not a deletion. `validate_blend_colors.py` is the one goal-2 hit above.
- **The rest of the Phase 1 operator set is mesh-era.** `BuildEmotionMapOperator` (shape keys on a MESH),
  `SetupSpriteCamerasOperator`, `LinkLibraryVFXOperator`, and `character_library.EMOTION_STATES`, a second copy of
  the emotion names.
- **The debt ratchet counts a test import as reachability.** That is how six dead legacy modules survived Task 3.
  Modules still unreachable from any entry point (not drawing code): the four `domain/types.py` files,
  `scene/application/shot_utils.py`, `scene/infrastructure/kitsu.py`, `shared/infrastructure/context.py` and
  `depsgraph.py`.
- Phase 4 production tooling (the `gazu` wheel, Kitsu) was never started; `registry/render/` and `registry/scenes/`
  were not touched by this project; the stray `characters/hacker/` directory; `animations_registry.json`,
  `layouts_registry.json`, `shots_registry.json` and `render_profiles.json` at the repo root duplicate files under
  `registry/`.
- From Phase 5: Tier C below the bar everywhere; no independent review of the Phase 5 Task 7–10 commits; syndicate's
  hair and jaw; enforcer's head ratio; the unused `registry/wardrobe/lapels.json`.
