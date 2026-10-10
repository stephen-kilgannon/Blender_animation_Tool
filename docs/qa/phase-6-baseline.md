# Phase 6 — Pre-Flight Baseline

Captured 2026-10-10, before any deletion, on branch `phase-6-final-gate` cut from `master` at `b4da2c1`.

**All nine characters on `engine: "draw"`:** confirmed
**Test suite:** 2649 passed, 17 skipped, 0 xfailed
**Renders archived to:** `renders/_phase6_baseline/` (114 PNG files: 12 per character, 18 for sasha)
**Hashes:** `renders/_phase6_baseline/hashes.json`

## The 17 skips are structural, not failures

All 17 are parametrised gates in `tests/test_character_migration.py` over characters a gate does not apply to: 12
face-feature gates for the three characters with no face (steve, cryptolocker, enforcer), 4 "not a copy of sasha's
face" checks (sasha herself and the three faceless), and 1 emotions gate that skips the bot. The plan's "no skips"
expectation predates Phase 5's faceless humanoids and bot; these skips stay.

## Hashes are of pixels, not file bytes

Blender stamps `Date`, `Time` and `RenderTime` into every PNG's metadata, so two renders of unchanged code differ in
file bytes. A re-render of sasha with no code change gave 18 byte-different files and 0 differing pixels. The
baseline therefore hashes each image's decoded RGBA pixels and size, which is what "byte-comparable" means for this
phase.

## Lines to be deleted

| File | Lines |
|---|---|
| gen_humanoid_template.py | 767 |
| gen_bot_template.py | 156 |
| gen_heavy_mech_template.py | 103 |
| body/geometry.py | 203 |
| costume_pieces.py | 1552 |
| bot_pieces.py | 211 |
| gen_costume_library.py | 47 |
| costume/domain/base.py | 9 |
| gp/application/draw_registry.py | 106 |
| registry/materials.json | 22 |
| **Total** | **3176** |

Plus `apply_scale_to_gp_object` in `stroke_variants.py` and the `"engine"` key in nine
registry files.

## Acceptance

Every render hash in `hashes.json` must be **pixel-identical** after this phase. This phase
changes no geometry; a changed render means a deletion removed something live.
