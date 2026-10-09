# Next Session: Human Call After Phase 5 Task 3

**Written 2026-10-09, at the close of Phase 5 Tasks 1–3 and their final-review fix pass.** Supersedes the Phase 4.6
handoff.

## Where things stand

Phase 5 Tasks 1–3 are done on the branch `phase-5-nine-characters`, cut from local `master` (`a018a83`) in the main
checkout. The branch is **not merged** and nothing has been pushed. The plan's errata stop here for a human call:
no Task 4 work starts until it is made.

The suite is **1938 passed, 29 skipped** (the skips are per-character render gates for characters not yet migrated).
`renders/` is current for sasha and trevor on this branch.

What landed:
- **Task 1:** `scripts/measure_character.py`, the `scripts/migrate_character.py` scaffold, per-character render
  gates, and the per-role colour gate (`role_colour_distances`, `ROLE_COLOUR_MAX` 96.8).
- **Task 2:** sasha-specific anatomy moved out of `registry/anatomy/humanoid.json`; the archetype carries neutral
  widths and girths. Phase 4.6's shared-file values were classified and none moved.
- **Task 3:** emotion frames 2–6 key every layer (3a); `pose.targets` (3b); trevor migrated, with five wardrobe
  pieces, an optional `trousers` role and mirrored right-facing side references (3c).
- **Final-review fix pass:** scaffold tests read legacy files frozen in `tests/fixtures/legacy/`; every migrated
  character gets sasha's palette ceiling and proportion tolerance, front and side; the side gate's derivation is
  re-measured; the load_mask key band is recorded.

## The human call

### Evidence

**trevor** (log: `docs/qa/migration-trevor.md`):

| Metric | trevor | Gate |
|---|---|---|
| front IoU | 0.8950 | 0.85 |
| side IoU (reference mirrored) | 0.8725 | 0.84 |
| worst role colour | 22.6 (skin) | 96.8 |
| palette front / side | 13.03 / 15.32 | 54.21 |
| Tier C silhouettes / turnarounds / emotions / technical | 5.67 / 5.17 / 6.17 / 6.50 | 7.0 / 7.0 / 7.0 / 8.0 |

Every Tier C category is below its bar. Under the Task 3 ruling this did not block landing. Sasha's numbers are
unchanged: front 0.8511 (margin 0.0011), side 0.8760, palettes 35.96 / 33.20. Her own Tier C (Phase 4.6
checkpoint) is 5.39 / 5.00 / 6.47 / 6.60.

**What limits trevor**, in order of cost:
- **Shared bob hair.** `registry/bodyparts/hair.json` is shared and scales uniformly, so his tousled, swept-back
  hair cannot be drawn. The head reads feminine in every view.
- **Shared skull, no jaw or stubble.** `head.json`'s skull is sasha's oval; `jaw_width` and `detail.stubble` have
  no consumer.
- **One pose for every view.** `pose.targets` has no per-view form, so side and quarter also show hands on hips,
  where the references hang the arms.
- **The rectilinear body**: box torso, tube limbs, column trousers (the cap every scorer has named since Phase 4.5).

### Questions

1. **Tasks 4–10: go or no-go?** Two characters now land Tier A and Tier B cleanly and sit near 5–6.5 on every Tier
   C category. Is migrating the other seven at that level worth it, or should the engine improve first?
2. **The remaining shape items:** waist and hem flare, the quarter arm gap, the profile chest/back curve and the
   seat-to-leg step. Worth doing, and before or after more characters?
3. **Is a new outline primitive needed?** The Phase 4.6 checkpoint found fixing one cap does not move a category.
   This primitive set may have a ceiling below 7.
4. **Per-character hair and skull.** Trevor needs both; most of the remaining humanoids will too. They need either
   per-character bodypart overrides or new hair shapes.
5. **Three plan conflicts** (`docs/qa/migration-plan.md`, "Plan conflicts for the human call after Task 3"):
   - cryptolocker is a bot, but the plan runs it as Task 7 before Task 10 builds the bot path;
   - enforcer has no face, but the gate requires six distinct emotions on every humanoid;
   - Task 8's preferred visor option uses a look-level `colors` block, which is a schema error for a draw character.
6. **Must land before Task 6: the load_mask key band** (`docs/qa/migration-plan.md`, "Must land before Task 6").
   The render background #7C7C7C sits inside `load_mask`'s tol 28, which keys out auditor's #8A8A7A and #7A7A7A and
   steve's #8B8B7A. Trevor's tee was darkened to escape it, and `role_colour_distances` silently drops a masked role.
   The two fixes are to key renders tightly against their exact flat background, or to move the render background
   off mid-grey. Either moves every Tier B number, including sasha's 0.0011 front margin, and needs re-derivation.
   Trevor's tee should then return to #6B6C66.
7. **Merge?** Whether `phase-5-nine-characters` merges into `master` now or after more tasks.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md), **"Phase 5 Tasks 1–3
findings carried forward"** first and then "Phase 4.6 findings carried forward". Then read
[the Phase 5 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-5-nine-characters.md), both errata
notes at its top, and `docs/qa/migration-plan.md`. The SDD ledger with every ruling is
`.superpowers/sdd/2026-09-20-primitive-draw-engine-phase-5-nine-characters/progress.md` (git-ignored).

The spec is `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`. Where a plan and the spec disagree,
the spec wins.

## Deferred minors (from the ledger)

- The "not sasha" thresholds (≤2 widths, ≤3 girths) are slack.
- The scaffold loads the `humanoid` archetype for every character, including the bots cryptolocker and steve.
- Mixed LF/CRLF in edited test files.
- `test_each_emotion_frame_differs_from_neutral` compares body+face to the neutral face, so it is trivially true.
- `test_emotion_frame_faces_are_that_emotions_only` repeats the production palette/height/composite setup.
- The unmoved-right-arm assertion in `test_draw_engine.py` filters by min x > 0.
- `pose.targets` apply in dict order, so a target may anchor on an already-moved joint (undocumented).
- The schema does not check that a target's anchor names a real joint (a runtime KeyError does).
- Every draw character's `.blend` gains unused `trousers` materials, and `line`/`line.warm` shift slot index.
- Profiles facing left is a comment, not a test.
- steve's `side.jpeg` faces right but is not in `SIDE_FACES_RIGHT` (the toe heuristic fails on his wheel); Task 10.
- `widths` and `girths` keys are not name-checked by the schema, so a typo falls back to the neutral value.
- No posed-character emotion-frame test (true by construction).

## Things that will still bite you

**1. Blender's exit code is meaningless.** Judge every headless run by grepping its log for `Traceback` and checking
the artifacts exist.

**2. Use the project venv.**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q
```

**3. Branches, not worktrees.** Work in the main checkout. Cut branches from local `master`; never create worktrees.

**4. `renders/` and `library/` are gitignored and go stale on a branch switch or merge.** Tier B tests fail against
stale renders. Run `pipeline/build_all.py` once after switching before trusting either.

**5. Prefer a WIP commit to `git stash`.**

**6. Two Blender 5.1 traps, both fixed, both easy to reintroduce.** Strokes that share a `fill_id` are filled as one
even-odd shape; `add_curve_stroke` gives each stroke its own. `World.use_nodes = False` is ignored; use
`pipeline/shared/infrastructure/world.set_flat_background`.

**7. Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.

**8. PowerShell 5.1 `*>` buffers Python output** until the process ends. Use `python -u`. Write build logs into the
plan's `.superpowers/sdd/` directory.

**9. Two test files carry a UTF-8 BOM**: `tests/test_assemble_characters.py` and `tests/test_costume_pieces.py`. Read
or rewrite them with `encoding="utf-8-sig"`. Shell heredocs through the tool layer can turn `\` + newline into a
literal `\n`; that is how two continuations in `test_assemble_characters.py` collapsed.

**10. JSON Schema traps.** A catch-all `patternProperties` (`"^.*$"`) silently disables `additionalProperties: false`.
Use `propertyNames` with an enum instead. Mirrored R-side blobs must keep the winding of their L twins; GP v3 inverts
the fill of a clockwise stroke. New palette roles must also be added to the feature, wardrobe and bodypart schema
`mat` enums. No part schema validates tube, sleeve or band params; a cap typo is caught only at emit time.

**11. Goldens change only through `scripts/regen_golden.py`.** It rewrites the look goldens too. **It writes CRLF**, so
a regenerated golden can differ byte for byte with unchanged content: check content diffs (`git diff`), not file
hashes.

**12. Front IoU has a 0.0011 margin** (0.8511 against 0.85). Any change to the neckline, shoulders, sleeves, a shared
value, or the mask can drop sasha below the gate. Re-check it first.

**13. A passing palette gate is not on-model.** `palette_distance` is a gross-error ceiling; the per-role colour gate
is the one that tells same-style characters apart.

**14. The side gate is not an identity gate.** With right-facing references mirrored, trevor's and neil's side
references score 0.8609 against each other, above the 0.84 gate. Treat side IoU as a regression floor. The front
gate discriminates for trevor, but neil's and lynx's front references score 0.8725 against each other, so for Tasks
4 and 5 identity rests on the role colours and Tier C.

**15. `load_mask` keys out anything within 28 of the grey render background (#7C7C7C).** A mid-grey fill becomes a
hole in the silhouette and vanishes from the role gate without an error. Until the fix lands, check every new
palette colour's max channel distance from #7C7C7C.

**16. `pose.targets` do not carry child joints.** Targeting a wrist leaves the hand where it was; target `hand.*` as
well (trevor does).

**17. `anatomy.offsets` mirror x for `.L` joints; `pose.targets` do not.** Give each side's target its own signed
`du`.

**18. `boots_combat` needs a toe offset.** It relies on trevor's `offsets` toe +0.258 to hide the shared foot tube
inside the boot. Any character reusing it needs the same offset.

**19. The `trousers` role is optional and falls back to `suit`.** Sasha's `trousers_slim` and `cargo_trousers` still
draw on `suit`; lynx (Task 5) and syndicate (Task 9) reuse them, so their trousers take the suit colour unless the
pieces move to `trousers`, which is a regression risk for sasha.

**20. Overlays occlude by depth in profile only.** In side view, a strictly nearer closed fill hides a `.shadow` or
`.hi` path it covers at ≥ `OVERLAP_MIN`. Front and quarter have no occlusion pass, so a shade band on a far limb
paints over the near limb.

**21. `collar_rise` above about 0.27 hides the neck in profile.** No test pins this.

**22. `GP.Lip` shares its name with the legacy `registry/materials.json` entry.** Delete the legacy entry when the last
legacy character migrates.

**23. The scaffold tests read frozen legacy files** in `tests/fixtures/legacy/` (taken from `a018a83`), not the live
registry, so rewriting a character's registry file does not break them. Pass `cfg=` to `scaffold()` to scaffold
from a given dict.

## Still waiting for a human call

- The questions above.
- **Legacy faces and side/quarter frames are empty** until each character migrates. Any scene that uses a legacy
  character renders it faceless, and nothing at all in side or quarter shots.
- Carried from Phase 2:
  - `characters/characters_registry.json`: delete it, or repoint the five modules that still default to it;
  - per-look colour, which needs per-look materials;
  - accessories and FX, with no owning task.
- Carried from Phase 0: the two `__init__.py` files register different operator sets, the extension zip ships
  `tests/`, `docs/` and `registry/`, and `ISSUES.md` is stale.

## Verifying a build

```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
.venv\Scripts\python.exe -u pipeline/build_all.py *> .superpowers/sdd/<plan>/build.log

# judge by these two, never by the exit code:
(Select-String -Path .superpowers/sdd/<plan>/build.log -Pattern "Traceback" -SimpleMatch | Measure-Object).Count   # want 0
Get-ChildItem renders -Directory | ForEach-Object { "$($_.Name): $((Get-ChildItem $_.FullName -Filter *.png | Measure-Object).Count)" }
```

Expect 12 PNGs per character and 18 for sasha. To force a clean rebuild, clear only generated output. **Never delete
anything else under `characters/`**, because it holds the tracked reference art.

```powershell
Remove-Item -Force library/*.blend -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force renders -ErrorAction SilentlyContinue
Get-ChildItem characters -Recurse -Filter *.blend | Remove-Item -Force
```
