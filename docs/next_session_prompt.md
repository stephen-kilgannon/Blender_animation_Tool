# Next Session: after the Primitive Draw Engine

**Written 2026-10-10, at the close of Phase 6.** This prompt is standalone.

## Where things stand

Phase 6, the final gate, is done on branch **`phase-6-final-gate`** (cut from `master` at `b4da2c1`; **not merged,
not pushed**). Merging is a human call. The result is [`docs/qa/phase-6-result.md`](qa/phase-6-result.md); the
pre-flight baseline and its method are in [`docs/qa/phase-6-baseline.md`](qa/phase-6-baseline.md).

- One drawing path: `pipeline/draw/`. No template `.blend` files, no costume Python, no `engine` flag, no legacy
  registry. A character `.blend` starts from an empty Grease Pencil object plus registry data.
- `pipeline/build_all.py` is two steps: assemble, render. The assemble CLI is
  `assemble_characters.py -- <registry> <output_dir> [--character NAME]`; a third positional (the old `library`
  argument) is rejected.
- 2375 tests pass, 17 skipped (structural: face gates for faceless characters and the bot). A from-scratch build
  gives 0 tracebacks and all 114 renders pixel-identical to the pre-Phase-6 baseline.
- Character schema: `registry/schemas/character.schema.json` is the only validation vocabulary. Bot identity
  (`gen`) is typed there, required for bots and forbidden for humanoids; there is no top-level `colors` block.

## Before or after merging

1. Review the branch (`git log --oneline master..phase-6-final-gate`). Each deletion is its own commit, with a
   CHANGELOG line under `## 2026-10-10 (phase 6 final gate)`.
2. After merging, rebuild: `renders/` and `library/` are gitignored and go stale. `library/` no longer needs any
   template; the old `*_template.blend`, `hair_library.blend` and `props_library.blend` files there are unused.

## Open items

- **Tier C is below the bar for every character** (roughly 5–6.5 per category). The caps: rectilinear body (box
  torso, tube limbs), small hands, flat details, shared skulls. Phase 4.6 suggested this primitive set may top out
  below 7. This is the real next problem.
- **Colour validators validate nothing.** `validate_colors.py`, `validate_blend_colors.py` and the colour step in
  `iterate_quality.py` read a top-level `colors` block the schema now forbids. Tier B supersedes them; removing them
  reshapes `iterate_quality`'s scoring.
- **Mesh-era Phase 1 operators** remain registered: `BuildEmotionMapOperator`, `SetupSpriteCamerasOperator`,
  `LinkLibraryVFXOperator`, and `character_library.EMOTION_STATES` duplicates the emotion names.
- **`accessories` and `fx`** in character files are validated as arrays and drawn by nothing.
- **The debt ratchet** treats a test import as reachability, so dead modules with tests pass it.
- From Phase 5: no independent review of the Task 7–10 commits; syndicate's hair (needs a `slicked` style) and jaw;
  enforcer's head ratio (−10.9% of ±12%); `registry/wardrobe/lapels.json` unused.
- From Phase 0: the two `__init__.py` files register different operator sets; the extension zip ships `tests/`,
  `docs/` and `registry/`; `ISSUES.md` is stale. Root-level `*_registry.json` / `render_profiles.json` duplicate
  files under `registry/`; `characters/hacker/` is stray.

## Things that will still bite you

1. **Blender's exit code is meaningless.** Judge a headless run by grepping its log for `Traceback` and checking the
   artifacts exist.
2. **Use the project venv:** `.venv\Scripts\python.exe -m pytest tests/ -q`.
3. **Branches, not worktrees.**
4. **Rendered PNGs differ byte-for-byte between identical runs** (Blender stamps Date/Time/RenderTime). Compare
   renders by decoded pixels.
5. **Goldens change only through `scripts/regen_golden.py`, which writes CRLF.** Judge by
   `git diff --ignore-space-at-eol`.
6. **Two test files carry a UTF-8 BOM** (`tests/test_assemble_characters.py` among them), and `CHANGELOG.md`,
   `CLAUDE.md`, `docs/qa/migration-plan.md` and the overview contain a stray cp1252 byte: edit them with a
   byte-preserving decode (`errors="surrogateescape"`).
7. **Camera framing reads `bound_box`,** stale until `view_layer.update()`.
8. **JSON Schema traps.** A catch-all `patternProperties` disables `additionalProperties: false`; use
   `propertyNames` with an enum.
9. **Never delete anything under `characters/` except generated `.blend` files**: it holds the reference art.
