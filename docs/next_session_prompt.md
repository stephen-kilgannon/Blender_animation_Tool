# Next Session: Primitive Draw Engine — Phase 5

**Written 2026-10-04, at the close of Phase 4.5.** Supersedes the Phase 4 handoff.

## Where things stand

Phase 4.5 (a body and garment shape pass on sasha, plus four face blockers) is **merged into master** by
fast-forward to `45e6ad6`. The branch and its worktree are deleted. Nothing has been pushed, and `origin/master` is
at `145a786`, so the 49 Phase 4.5 commits are the only unpushed work.

After the merge, the main checkout was rebuilt clean on master: `build_all.py` had 0 tracebacks and produced 12 PNGs
per character, 18 for sasha, so `renders/` is current. The suite against those renders is **1712 passing, 0
failed, 0 xfailed**.

Sasha's Tier B figures on master:
- front IoU **0.8610** (gate 0.85);
- side IoU **0.8636** (gate 0.84);
- front palette 36.02 and side palette 33.64 (gate 54.21, colour-paired metric);
- front shoulder/head +2.1%.

Before the fix wave, `characters/sasha/sasha.blend` was opened over MCP: 11 layers, 16 materials including `GP.Iris`
and `GP.Lip`, face keys at frames 1–6, 10, 20, 31, 40 and 50, and body keys at 1, 10, 20, 31, 40 and 50.

The Phase 4.5 build logs and the GUI screenshot are in `.superpowers/sdd/2026-10-04-phase-4-5-shape-pass/`, which is
git-ignored.

## The Tier C outcome, stated plainly

**The shape pass did not lift Tier C.** An independent opus scorer, blind to the iteration log, scored all 18 renders:

| Category | Score | Bar | Phase 4 end |
|---|---|---|---|
| Silhouettes (front 6.0 / side 5.5 / quarter 5.0) | 5.5 | 7.0 | 6.2 |
| Turnarounds (5.5 / 5.0 / 5.0) | 5.2 | 7.0 | 5.83 |
| Emotions | 6.5 | 7.0 | ~6.9 |
| Technical | 6.5 | 8.0 | ~7.0 |

All four fail and none improved. Scorer variance is about ±0.5, so most deltas are noise; the silhouette average and
the side turnaround fell by more than that. Emotion pose support is 4.5 on every emotion. The derived-views GO
condition is **still not met** (`docs/qa/derived-views-decision.md`, "Phase 4.5 re-score").

The objective gains are separate: side IoU 0.8479 to 0.8636, the side palette xfail lifted (by a metric fix), four
face blockers fixed, the stray hair stroke and the lid, lip and ear beads removed, and 1712 tests with 0 xfailed.

The scores above were taken **before** the final-review fix wave, which fixed two of the faults the scorer named:
- the placket dashes over the arm in profile (cause: `.shadow`/`.hi` overlays ignored depth; a strictly nearer
  closed fill now hides them in side view);
- a heel shadow spur outside each shoe in front and quarter (it now sits inside the shoe in every view; in profile
  it sits about 0.1 head forward of the reference, to stay within the 25% override budget).

Tier C was not re-scored after the fix wave. Expect the technical score to move a little, not the shape scores.

What the scorer named as the caps:
- box torso with a flat shoulder shelf in every view, no waist or flare, quarter arms fused into the torso;
- straight legs, the profile seat-to-leg step, blocky feet, a detached heel in the field side;
- head count about 5.7 against the spec's 6.8, with a long neck;
- technical faults: a translucent jaw band over the hair, a skin outline past the front sleeves, placket dashes over
  the arm in profile, the quarter near-eye ring outside the face, lapels with no shirt collar.

## Decide this before starting (human calls)

**1. Phase 5 go/no-go, given Tier C.** The Phase 5 plan depends on "Phases 0–4 complete (all exit criteria met)".
Tier C is not met and Phase 4.5 did not change that. Phase 5 adds eight characters on the same body and garment
primitives, and each will inherit the same cap.

**2. Another shape pass, given the scorer's caps?** The caps above are about the figure's overall shape (torso,
shoulders, proportions, feet), where Phase 4.5 moved IoU but not the scored read. Decide whether a second pass is
worth it before eight migrations, and whether the 5.7-head figure should move toward the spec's 6.8. Tier B
measured sasha's reference at 5.651 heads, so moving toward 6.8 trades away reference fidelity: the decision is the
spec against the reference.

**3. The palette metric.** `palette_distance` now pairs clusters by colour, but `PALETTE_DISTANCE_MAX = 54.21` is a
gross-error ceiling only: it does not tell same-style characters apart (the front render sits nearer neil's
reference, the side nearer trevor's). Decide whether Phase 5 needs a stronger metric, such as per-role colour checks.

**4. Per-emotion pose.** It needs `pose.targets` (Phase 5 Task 3) and then body keys at the emotion frames, which
contradicts the current rule that emotion frames key only face layers. It needs a design call.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md) first, especially
**"Phase 4.5 findings carried forward"**, then `docs/qa/sasha-shape-pass.md` for the log and Tier C scores. Then read
[the Phase 5 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-5-nine-characters.md), which has a dated
errata note at the top, and has eleven tasks:
- per-character gates and measurement tooling;
- moving sasha-specific values out of the archetype file;
- one task per character: trevor, neil, lynx, auditor, cryptolocker, enforcer, syndicate, and steve (the bot);
- the record.

The spec is `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`. Where a plan and the spec disagree,
the spec wins.

## What Phase 5 inherits

- **`palette` requires `iris` and `lip`.** `migrate_character.py`'s scaffold must emit them. The legacy
  `face.eyes.iris_color` and `face.mouth.lip_color` move into the palette, and the `face` block must drop them,
  otherwise the schema rejects it.
- **New vocabulary, available to every migration:** `hem_at`; `shade`, `shade_side`, `shade_views` on `panel` and
  `tube`; `seam.span`; `clip_to`; tube `extend_a`; notch `length` and `inset`; `OVERLAP_MIN` 0.80; `garment_shadow`
  opacity 1.0; colour-paired `palette_distance`.
- **Per-view overrides are exactly 25.0% (20/80), at the ceiling.** `TestPerViewOverrideBudget` counts only `views`
  filters (8/63); per-view `pts` have no automated guard. Organic parts of the next characters will push past it.
- **Sasha-tuned limits:** the profile seat-to-leg step; the neck's flat top under the chin; front trouser width
  0.03–0.08 head over the reference because the skin thigh sets the floor; no instep skin on the pump; syndicate wears
  `trousers_slim`, tuned on sasha (a `blob` seat with per-view points, legs with `extend_a`), and must re-check it.
- **`seam.offset` is a screen-x shift.** It stood the hair-mass seam outside the bob on a closed path. Other
  closed-path seams with a non-zero offset (e.g. the jaw `chin_shadow`) may share the trap.
- **The legacy characters have no face at all**, and their side and quarter frames are empty. Their emotion blocks are
  placeholders equal to `registry/faces/default.json`, and their `face` and `hair` blocks are in the legacy shape.
  Each migration must rewrite `face` into the seven-block form, rewrite `hair` as a part list, and tune emotions
  against the character's own expression art (only sasha has `expressions.jpeg`).
- **R14 couples `face.py` to `head.json`'s first part.** A character with a different skull must keep its skull as
  that file's first part.
- **Posture** (`anatomy.offsets`) must be measured from each character's `side.jpeg`. The four corp characters have
  none.

## The Phase 5 plan predates Phase 4's and 4.5's changes

Check each task against the code:
- Face and hair blocks have a new shape. A plan step that edits `face` flat keys (`eye_style`, `mouth_style`) or the
  hair cap keys is stale: those keys are validation errors.
- `scale_from` lives in `pipeline/draw/scaling.py`, not `engine.py`.
- Emotion frames key only face layers, so the body holds through frames 2–6.
- The plan's override-budget assumptions predate the 20/80 count.
- Palette gates assume the old rank-paired metric; the numbers are on the colour-paired one now.

## Things that will still bite you

**1. Blender's exit code is meaningless.** Judge every headless run by grepping its log for `Traceback` and checking
the artifacts exist.

**2. Use the project venv, and mind the path from a worktree.**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q          # from the repo root
../../.venv/Scripts/python.exe -m pytest tests/ -q    # from .worktrees/<name>
```

**3. Put worktrees under `.worktrees/`.** It is gitignored; `.claude/worktrees/` is not. The native worktree tool
branches from `origin/master`, which can lag local `master` (it is at `145a786` now), so create the worktree from local `master` with
`git worktree add` and enter it by path.

**4. A fresh worktree has no `library/` or `renders/`.** A single-character legacy build fails in `attach_hair` for
want of the hair library, and the Tier B tests skip. Run `pipeline/build_all.py` once before trusting either. After a
merge, the main checkout's gitignored `renders/` stay stale and Tier B tests fail against them until a rebuild.

**5. The git stash stack is shared across worktrees.** Never use a bare `git stash` or `git stash pop`. Use a WIP
commit.

**6. Two Blender 5.1 traps, both fixed, both easy to reintroduce.** Strokes that share a `fill_id` are filled as one
even-odd shape; `add_curve_stroke` gives each stroke its own. `World.use_nodes = False` is ignored; use
`pipeline/shared/infrastructure/world.set_flat_background`.

**7. Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.

**8. PowerShell 5.1 `*>` buffers Python output** until the process ends. Use `python -u`. Write build logs into the
plan's `.superpowers/sdd/` directory.

**9. Two test files carry a UTF-8 BOM**: `tests/test_assemble_characters.py` and `tests/test_costume_pieces.py`. Read
or rewrite them with `encoding="utf-8-sig"`.

**10. JSON Schema traps.** A catch-all `patternProperties` (`"^.*$"`) silently disables `additionalProperties: false`.
Use `propertyNames` with an enum instead. Mirrored R-side blobs must keep the winding of their L twins; GP v3 inverts
the fill of a clockwise stroke. New palette roles must also be added to the feature, wardrobe and bodypart schema
`mat` enums.

**11. Goldens change only through `scripts/regen_golden.py`.** It rewrites the look goldens too; unchanged ones come
out byte-identical.

**12. The palette gate flipped between 40 and 97 on sub-pixel changes** under rank pairing. That is fixed by colour
pairing, but a gate that is easy to pass can also hide a wrong shade. Do not read a passing palette as on-model.

**13. The live MCP session.** Blender was last on the Phase 4.5 worktree's `characters/sasha/sasha.blend`, opened
read-only and not saved. That worktree is now removed, so the open file's path no longer exists. Before opening
another file over MCP, check `bpy.data.is_dirty` and save a copy first.

**14. Overlays now occlude by depth in profile.** In side view, a strictly nearer closed fill hides a `.shadow` or
`.hi` path it covers at ≥ `OVERLAP_MIN`, whatever its layer. In front and quarter there is no occlusion pass, so a
shade band on a far limb will still paint over the near limb. That is why sasha's bands are `shade_views: ["side"]`.

**15. `GP.Lip` shares its name with the legacy `registry/materials.json` entry.** A draw character and a legacy
character built in one session share the material. Delete the legacy entry when the last legacy character migrates.

## Still waiting for a human call

- The four decisions above.
- **Legacy faces and side/quarter frames are empty** until each character migrates. Any scene that uses a legacy
  character renders it faceless, and nothing at all in side or quarter shots.
- Carried from Phase 2:
  - `characters/characters_registry.json`: delete it, or repoint the five modules that still default to it;
  - per-look colour, which needs per-look materials;
  - square shoulders (the scorer's flat shoulder shelf is the same thing);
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
