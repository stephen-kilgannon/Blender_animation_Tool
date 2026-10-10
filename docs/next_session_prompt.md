# Next Session: Phase 6, the Final Gate of the Primitive Draw Engine

**Written 2026-10-10, at the close of Phase 5.** This prompt is standalone: everything needed to start Phase 6 is here
or linked from here.

## Goal

Phase 6 is the last phase of the primitive draw engine. It **deletes the legacy drawing path** and the `"engine"`
flag, leaving one drawing system with no shim, no dead branch and no duplicated source of truth. It builds nothing new
and changes no geometry: renders must be byte-comparable before and after.

Plan: [`docs/superpowers/plans/2026-09-20-primitive-draw-engine-phase-6-final-gate.md`](superpowers/plans/2026-09-20-primitive-draw-engine-phase-6-final-gate.md).
Spec: `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md` (§2 goal 4, §4.4, §11). Where a plan and the
spec disagree, the spec wins.

## Where things stand

Phase 5 is merged into `master` (not pushed). **All nine characters render through `pipeline/draw/`**; the legacy path
has no users. The suite is **2649 passed, 17 skipped**. `renders/` and `library/` were rebuilt clean with
`pipeline/build_all.py` (no tracebacks; 12 PNGs per character, 18 for sasha).

| Character | Archetype | head_count | front IoU | side IoU | Notes |
|---|---|---|---|---|---|
| sasha | humanoid | 6.0 | 0.8562 | 0.8768 | two looks (office, field) |
| trevor | humanoid | 7.4 | 0.8888 | 0.8716 | |
| neil | humanoid | 7.74 | 0.8826 | 0.8549 | |
| lynx | humanoid | 6.92 | 0.9082 | 0.8750 | |
| auditor | humanoid | 6.84 | 0.8890 | — | front art only |
| steve | bot | 5.0 | 0.8587 | 0.8596 | `registry/anatomy/bot.json` |
| cryptolocker | humanoid, `FACELESS` | 7.45 | 0.8715 | — | masked hacker; front art only |
| enforcer | humanoid, `FACELESS` | 8.0 | 0.8677 | — | armoured trooper; front art only |
| syndicate | humanoid | 7.85 | 0.8656 | — | crimson overcoat; front art only |

Gates (Tier A and B, all passing): front IoU 0.85, side IoU 0.84, per-role colour 96.8, palette 54.21, proportions
±12%, head counts and face/emotion blocks distinct. **Tier C (the CLAUDE.md visual checklist) is below the bar for
every character**, roughly 5–6.5 per category; it was non-blocking by ruling throughout Phase 5. Phase 6 does not
change geometry, so it does not touch Tier C.

## What Phase 6 deletes, in order

Tasks 3–8 are strictly ordered: each removes the last consumer of the next one's target.

| Task | Deliverable |
|---|---|
| 1 | Pre-flight: verify the state, capture and hash a render baseline in `renders/_phase6_baseline/` |
| 2 | Relocate `EMOTION_FRAME_MAP` and the material table into `pipeline/draw/` |
| 3 | Delete the legacy branch in `assemble_characters.py` |
| 4 | Delete `gen_humanoid_template.py` |
| 5 | Delete `gen_bot_template.py` and `gen_heavy_mech_template.py` |
| 6 | Delete the costume path (`costume_pieces.py`, `bot_pieces.py`, `gen_costume_library.py`), `draw_registry` |
| 7 | Delete `compute_landmarks`, `apply_scale_to_gp_object`, `registry/materials.json` |
| 8 | Delete the `"engine"` key from all nine registry files and the schema (deleted, not defaulted) |
| 9 | Final verification: renders byte-comparable against the Task 1 baseline |
| 10 | Documentation and the phase result |

Rules from the plan: **verify before deleting** (prove nothing reachable depends on the target), **one deletion per
commit** with the full suite green, and a CHANGELOG line after every commit under
`## <date> (phase 6 final gate)`.

## Plan-versus-code mismatches to check first

The Phase 6 plan was written before Phase 5 ran. Check each step against today's code and log a ruling where they
differ. Known ones:

1. **Task 1 Step 2 expects no skips.** The suite has 17 by design: per-character side-IoU gates parametrised over
   characters without side art (auditor, cryptolocker, enforcer, syndicate) and similar. Decide whether those count;
   they are not failures.
2. **The draw path may still read the legacy template.** `build_all.py` runs `gen_humanoid_template.py` to produce
   `library/humanoid_template.blend`, and `assemble_characters.py` builds every character from a template `.blend`.
   Task 2 must find out what the draw path still takes from that template (object, materials, cameras, frame map)
   before Task 4 deletes the generator.
3. **Bot-specific legacy code paths added in Phase 5** to keep steve on the draw path: `render_batch` skips
   `_adjust_cameras_for_bot` for draw characters, and `character_schema._validate_bot` routes a draw bot through the
   schema. With the legacy path gone, both conditions become dead and should be simplified.
4. **`characters/characters_registry.json`** still has five readers that default to it; delete it or repoint them
   (carried from Phase 2).
5. **`gen` blocks** remain in steve's registry file (bot identity: `bot_class`, `display_type`, ...). `_validate_bot`
   reads them; decide their fate when the legacy bot templates go.
6. **`GP.Lip` shares its name** with a legacy `registry/materials.json` entry; it goes when `materials.json` goes.

## Start here

1. Read this file, then the [overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md)'s
   **"Phase 5 findings carried forward"**, then the Phase 6 plan in full.
2. Cut a branch from local `master` in the main checkout (`git switch -c phase-6-final-gate master`). No worktrees.
3. Run `pipeline/build_all.py` once and the suite once, and confirm the numbers above before Task 1.
4. Execute the plan task by task (the plan names `superpowers:subagent-driven-development` or
   `superpowers:executing-plans`).

Per-character logs are `docs/qa/migration-<name>.md`; `docs/qa/migration-plan.md` has the piece and style
assignments; `docs/qa/tier-b-baseline.md` has the gate derivations.

## Open items that are not Phase 6

- **Tier C below the bar everywhere.** The caps: the rectilinear body (box torso, tube limbs), small hands, flat
  details, shared skulls. The Phase 4.6 checkpoint suggested this primitive set may top out below 7.
- **No independent review** of the Phase 5 Task 7–10 commits (cryptolocker, enforcer, syndicate, steve).
- **Syndicate's hair** is trevor's tousled crop, not the reference's swept-back volume; a `slicked` hair style would
  fix it. His jaw needs a narrower, longer head style.
- **Enforcer's head ratio** is the tightest proportion (−10.9% of ±12%): the default skull is a fixed 1.0 × 0.84 blob
  his helmet must cover.
- `registry/wardrobe/lapels.json` was made for an earlier syndicate design and is now unused.
- Carried from Phase 0: the two `__init__.py` files register different operator sets, the extension zip ships
  `tests/`, `docs/` and `registry/`, and `ISSUES.md` is stale. Per-look colour and accessories/FX have no owner.

## Things that will still bite you

1. **Blender's exit code is meaningless.** Judge every headless run by grepping its log for `Traceback` and checking
   the artifacts exist.
2. **Use the project venv:** `.venv\Scripts\python.exe -m pytest tests/ -q`. System Python lacks the test deps.
3. **Branches, not worktrees.** One checkout, one `library/`, one `renders/`.
4. **`renders/` and `library/` are gitignored and go stale on a branch switch or merge.** Rebuild before trusting
   any render-based gate.
5. **Prefer a WIP commit to `git stash`.**
6. **A branch switch can half-complete** if `.git/HEAD` cannot be written (it happened once under the sandbox): the
   index and files move but HEAD does not. Check `git branch --show-current` after every switch.
7. **Goldens change only through `scripts/regen_golden.py`, which writes CRLF.** Judge by
   `git diff --ignore-space-at-eol`, `git checkout --` the CRLF-only files, then `git update-index --refresh`. Phase 6
   must leave every golden byte-identical in content.
8. **Two test files carry a UTF-8 BOM** (`tests/test_assemble_characters.py`, `tests/test_costume_pieces.py`), and
   `CHANGELOG.md`, `CLAUDE.md`, `docs/qa/migration-plan.md` and the overview contain a stray cp1252 byte: edit them with
   a byte-preserving decode (`errors="surrogateescape"`).
9. **Blender 5.1 traps, both fixed, easy to reintroduce:** strokes sharing a `fill_id` fill as one even-odd shape
   (`add_curve_stroke` gives each its own); `World.use_nodes = False` is ignored (use
   `pipeline/shared/infrastructure/world.set_flat_background`).
10. **Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.
11. **PowerShell 5.1 `*>` buffers Python output** until the process ends: use `python -u`.
12. **JSON Schema traps.** A catch-all `patternProperties` disables `additionalProperties: false`; use
    `propertyNames` with an enum.
13. **Only `pipeline/draw/adapter.py` may import bpy under `pipeline/draw/`**, and `tests/test_debt_ratchet.py`
    guards the Phase 0 deletions; both must stay green.

## Verifying a build

```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
.venv\Scripts\python.exe -u pipeline/build_all.py *> .superpowers/sdd/<plan>/build.log

# judge by these two, never by the exit code:
(Select-String -Path .superpowers/sdd/<plan>/build.log -Pattern "Traceback" -SimpleMatch | Measure-Object).Count   # want 0
Get-ChildItem renders -Directory | ForEach-Object { "$($_.Name): $((Get-ChildItem $_.FullName -Filter *.png | Measure-Object).Count)" }
```

Expect 12 PNGs per character and 18 for sasha. **Never delete anything under `characters/` except generated
`.blend` files**: it holds the tracked reference art.
