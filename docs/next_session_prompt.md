# Next Session: Phase 6, the Final Gate of the Primitive Draw Engine

**Written 2026-10-10, at the close of Phase 5.** Supersedes the "human call after Phase 5 Task 3" handoff.

## Where things stand

Phase 5 is merged into `master` (branch `phase-5-nine-characters`, not pushed). **Eight of nine characters render
through `pipeline/draw/`**: sasha, trevor, neil, lynx, auditor, steve (the one bot), cryptolocker and enforcer.
**syndicate is still on the legacy path**: the user dropped her from Phase 5 after six iterations reached front IoU
0.665 against her only reference, a soft 258-pixel three-quarter crop from the old model sheet.

The suite is **2571 passed, 25 skipped**. `renders/` and `library/` were rebuilt clean with `build_all.py` on the
branch (exit 0, no tracebacks; 12 PNGs per character, 18 for sasha).

| Character | head_count | front IoU | side IoU | Notes |
|---|---|---|---|---|
| sasha | 6.0 | 0.8562 | 0.8768 | |
| trevor | 7.4 | 0.8888 | 0.8716 | |
| neil | 7.74 | 0.8826 | 0.8549 | |
| lynx | 6.92 | 0.9082 | 0.8750 | |
| auditor | 6.84 | 0.8890 | — | front art only |
| steve | 5.0 | 0.8587 | 0.8596 | bot archetype |
| cryptolocker | 7.4 | 0.8677 | — | masked humanoid (`FACELESS`), new art |
| enforcer | 8.0 | 0.8677 | — | armoured humanoid (`FACELESS`), new art |
| syndicate | — | 0.6029 (legacy render) | — | **legacy** |

Gates: front IoU 0.85, side 0.84, role colour 96.8, palette 54.21, proportions ±12%. **Tier C is below the bar for
every character** (roughly 5–6.5 per category), non-blocking by ruling. The Task 7, 8 and 10 commits were
self-scored and had no independent review.

## Phase 6 and its blocker

Phase 6 ([plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-6-final-gate.md)) is the last phase: it
deletes the legacy drawing path (`gen_humanoid_template.py`, the bot and mech templates, the costume path,
`draw_registry`, `compute_landmarks`, `registry/materials.json`) and the `"engine"` flag. It builds nothing new.

**Its Task 1 stops if any character is still legacy, and syndicate is.** Deleting the legacy path with her on it
would leave her with no renderer. Make this call first, with the user:

1. **Migrate syndicate first (recommended).** The user offered to draw a clean, front-facing, white-background
   `characters/syndicate/front.png` like cryptolocker's and enforcer's. Her work in progress is parked in the
   git-ignored ledger as `.superpowers/sdd/2026-09-20-primitive-draw-engine-phase-5-nine-characters/syndicate-wip-iter6.json`
   (sasha-based anatomy at head_count 6.6, her own face block and generated emotions, hand-on-hip `pose.targets`,
   the blazer closed with look param `open_front` 0.12, the committed `lapels` trim, head offsets −0.05). Copy it to
   `registry/characters/syndicate.json`, re-measure against the new art and iterate (Phase 5 template, rulings 1–10
   in the Task 4 brief). Then rerun Phase 5 Task 11's checks.
2. **Remove syndicate from the cast** (registry file, references, `ALL_NINE` and the other lists that name nine
   characters). Only if the user wants it.
3. **Keep a legacy renderer for one character.** This contradicts the spec's goal 4 (one drawing system); do not
   take it without the user's explicit say.

Then run Phase 6 as written: Task 1 pre-flight and render baseline, one deletion per commit, the suite green after
each, and renders byte-comparable against the baseline at Task 9.

## Start here

Read the [overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md), **"Phase 5 findings
carried forward"** first, then the Phase 6 plan. The spec is
`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`; where a plan and the spec disagree, the spec
wins. Per-character logs are `docs/qa/migration-<name>.md`; `docs/qa/migration-plan.md` has the piece and style
assignments. The Phase 5 SDD ledger with every ruling is
`.superpowers/sdd/2026-09-20-primitive-draw-engine-phase-5-nine-characters/progress.md` (git-ignored).

## Open items that are not Phase 6

- **Tier C below the bar everywhere.** The common caps: the rectilinear body (box torso, tube limbs), small hands,
  flat details. This primitive set may have a ceiling below 7 (Phase 4.6 checkpoint finding).
- **Exit-criteria gaps from Phase 5:** 25 skips (per-character gates for characters without side art, plus
  syndicate's); cryptolocker and trevor share head_count 7.4 (Task 9's distinctness check expects all different).
- **Enforcer's head ratio** is the tightest proportion (−10.9% of ±12%): the default skull is a fixed 1.0 × 0.84 blob
  his helmet must cover.
- Carried from earlier phases: `characters/characters_registry.json` (delete or repoint its five readers), per-look
  colour, accessories and FX with no owner, the two `__init__.py` operator sets, the extension zip shipping `tests/`,
  `docs/` and `registry/`, and a stale `ISSUES.md`.

## Things that will still bite you

1. **Blender's exit code is meaningless.** Judge every headless run by grepping its log for `Traceback` and checking
   the artifacts exist.
2. **Use the project venv:** `.venv\Scripts\python.exe -m pytest tests/ -q`.
3. **Branches, not worktrees.** Cut branches from local `master` in the main checkout.
4. **`renders/` and `library/` are gitignored and go stale on a branch switch or merge.** Run `pipeline/build_all.py`
   once before trusting Tier B.
5. **Prefer a WIP commit to `git stash`.**
6. **Goldens change only through `scripts/regen_golden.py`, which writes CRLF.** Judge by
   `git diff --ignore-space-at-eol`, restore CRLF-only files, and run `git update-index --refresh` if `git status`
   still lists them.
7. **Two test files carry a UTF-8 BOM** (`tests/test_assemble_characters.py`, `tests/test_costume_pieces.py`), and
   `CHANGELOG.md` and `docs/qa/migration-plan.md` contain a stray cp1252 byte: edit them with a byte-preserving
   decode (`errors="surrogateescape"`), or the write fails.
8. **Mirrored wardrobe parts are not x-flipped** for the R side: a mirrored blob must be symmetric about 0.
9. **The per-view filter share is near its 25% cap.** Prefer per-view point dicts (`"pts": {"front": …, "side": …}`)
   to `views` filters.
10. **Blob density floor is 48 points** (control points × subdivisions, checked per view).
11. **`pose.targets` do not carry child joints** (target hands as well as wrists), and offsets mirror x for `.L`
    joints while targets do not.
12. **IoU centres each silhouette on its bounding box**, so an asymmetric pose shifts the whole figure: the extremes
    (an outstretched elbow, a stepped-out foot) decide alignment.
13. **A reference's light details matter to the palette gate:** enforcer's palette fell from 59.9 to 18.1 once his
    silver logo and badge were drawn.
14. **JSON Schema traps.** A catch-all `patternProperties` disables `additionalProperties: false`; new palette roles
    must also go into the feature, wardrobe and bodypart schema `mat` enums.
15. **Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.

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
