# Tech Debt Cleanup — Session Handover
**Date:** 2026-09-11
**Branch:** master (DDD migration merged — HEAD `157980a`)

---

## What was completed this session

The full DDD architecture migration (`feature/pipeline-domain-separation`) was completed and merged to master:

- `pipeline/` reorganised from 60+ flat files into 8 bounded contexts: `gp/`, `character/`, `costume/`, `scene/`, `render/`, `animation/`, `asset/`, `shared/`
- Each context has `domain/` (pure Python), `application/` (no bpy), `infrastructure/` (bpy ok)
- All 47 backward-compat shims removed; 63 files updated to canonical import paths
- 5 CLI entry points kept as thin wrappers: `gen_humanoid_template.py`, `assemble_characters.py`, `render_batch.py`, `render_scenes.py`, `shot_expander.py`
- 636 tests pass; 8 failures remain (pre-existing, see below)
- Full Blender rebuild + visual quality check passed by user before merge

---

## 8 pre-existing test failures to fix

All in `tests/test_gen_humanoid_template.py` (7) and `tests/test_piece_primitives.py` (1).

### Failure details

**1. `test_emotion_specs_openness_values_in_range`**
```
AssertionError: Stressed: openness 2.4 out of expected range
assert 2.4 <= 1.6
```
Location: `pipeline/character/infrastructure/gen_humanoid_template.py` — `_EMOTION_SPECS` has `stressed` openness value 2.4 but test expects ≤ 1.6.

**2. `test_fill_hand_both_sides_called_in_draw_front`**
```
KeyError: 'GP.Suit.Fill'
pipeline/character/infrastructure/gen_humanoid_template.py:961 in _draw_front
    _fill_arm(arm_l_f, lm, mi["GP.Suit.Fill"], -1)
```
`_draw_front` accesses `mi["GP.Suit.Fill"]` but the materials index built by tests doesn't include that key. Either the test's mock `mi` dict is missing the entry, or `_draw_front` should fall back gracefully.

**3. `test_outline_front_arm_reaches_wrist`**
```
assert 4.310799... <= (3.6191... + 0.05)
```
Outline arm doesn't reach the wrist z-coordinate. Drawing geometry has drifted from the test's expected threshold.

**4. `test_outline_front_head_uses_at_least_20_points`**
```
AssertionError: Head outline should use >=20 points for smooth oval; got counts=[]
```
No stroke matching "head outline" is being produced, or the layer/label the test searches for has changed name.

**5. `test_fill_shirt_front_v_width_exceeds_collar`**
```
AssertionError: Shirt V max_x=0.160 must exceed 0.20 for visible lapels
assert 0.16 > 0.2
```
Shirt V collar points moved inward; test expects ≥ 0.20 but actual is 0.16.

**6. `test_load_materials_returns_expected_entries`**
```
assert 17 == 14
```
`_load_materials()` now returns 17 entries; test expects 14. Three new materials were added (likely `GP.Suit.Fill`, `GP.Eye.White`, `GP.Eye.Pupil` from the June Sasha quality pass) but the test was never updated.

**7. `test_draw_front_accepts_canonical_layers_dict`**
Likely cascades from the `GP.Suit.Fill` KeyError above — `_draw_front` crashes before the assertion can be checked.

**8. `test_draw_blazer_returns_two_panels` (test_piece_primitives.py)**
```
(details not captured — run pytest tests/test_piece_primitives.py::test_draw_blazer_returns_two_panels -v --tb=long for full trace)
```

---

## Approach for the fix session

Run each failing test with `--tb=long` first to get the full trace, then fix the underlying code or update the test to match the current correct behaviour. The material count test (failure 6) is almost certainly a stale test — update the expected count and add assertions for the new materials rather than deleting them.

```powershell
.venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py tests/test_piece_primitives.py -v --tb=long
```

After all 8 pass, the full suite should be at **644 passed, 0 failed**.

---

## Other tech debt worth addressing (lower priority)

From the final DDD review — 12 minor findings deferred:

- `pipeline/shared/infrastructure/depsgraph.py` — docstring on `with_evaluated_mesh` violates no-docstrings rule
- `pipeline/character/infrastructure/gen_humanoid_template.py:380` — docstring on `_almond_pts`
- Several cross-context imports in infrastructure files still use same-context module references that could be tightened (not breaking, just untidy)

---

## Prompt to start the next session

> We just merged a full DDD architecture migration to master (HEAD `157980a`). The pipeline is clean — 8 bounded contexts, no flat shims, 636 tests passing. There are 8 pre-existing test failures that pre-dated the migration and were never fixed. Please fix all 8 so the suite reaches 644 passed / 0 failed.
>
> The failures are documented at `docs/superpowers/specs/2026-09-11-tech-debt-cleanup-handover.md` — read that first for error details and root-cause hints. Start by running:
> ```powershell
> .venv\Scripts\python.exe -m pytest tests/test_gen_humanoid_template.py tests/test_piece_primitives.py -v --tb=long
> ```
> Fix each failure in the canonical source file (`pipeline/character/infrastructure/gen_humanoid_template.py` for most), or update stale test expectations where the code is correct and the test is behind. Do not silence failures with `pytest.mark.skip` — fix the root cause. Commit when all 8 pass.
