# Next Session: Primitive Draw Engine — Phase 4

**Written 2026-10-03, at the close of Phase 3.** Supersedes the Phase 3 handoff.

## Where things stand

Phase 3 is **merged into master at `3eb7b90`** (fast-forward; nothing pushed, and `origin/master`
is 421 commits behind local). Every render was rebuilt from that commit with a clean
`build_all.py`: 0 tracebacks, 12 PNGs per character, 18 for sasha. The suite on master is
**1315 passing, 6 skipped (Phase 4 emotions), 2 xfailed** (the front's hair-dependent palette
and shoulder/head gates).

Sasha's side view scores IoU **0.8471** against `side.jpeg` (gate 0.84), her quarter view
passes its interpolation checks (no character has a quarter reference), and the front holds
at **0.8555** (gate 0.85). `characters/sasha/sasha.blend` was opened in the live Blender GUI
over MCP and rendered from its own front, side and quarter cameras; all three views and all
six look frames (1, 10, 20, 31, 40, 50) are populated on the eleven layers.

Derived views were decided **GO**: 5 of 57 parts (8.8%) carry a per-view override. The 25
legacy per-view functions are deleted, so the eight legacy characters' side and quarter
frames are empty until Phase 5.

Records: `docs/qa/sasha-side-quarter-iteration.md` (iteration log),
`docs/qa/derived-views-decision.md` (the decision), `docs/qa/depth-calibration.md` (depth
measurement) and `docs/qa/tier-b-baseline.md` (revised thresholds). The Phase 3 ledger, with
every ruling, is in the git-ignored
`.superpowers/sdd/2026-09-20-primitive-draw-engine-phase-3-side-quarter-views/progress.md`.

## Decide this before starting: Phase 3 is only partly at its bar

The Phase 4 plan depends on "Phases 0–3 complete (all exit criteria met)". Two are not:

- **Tier C** for side and quarter is 6 / 5.5 / 7.5 against 7 / 7 / 8, capped by the missing hair
  and face, as the front was in Phase 2. The GO decision is **conditional on re-scoring side
  and quarter after this phase**. If they stay below the bar while the front clears it,
  reopen `docs/qa/derived-views-decision.md`.
- **Two strict xfails remain** (front palette, front shoulder/head), both waiting on hair.

Both resolve inside Phase 4 if hair lands. Hair is the plan's **Task 10**, the last real task,
yet it unblocks every deferred gate in all three views. Consider taking Task 10 before Task 7
(emotions to the bar), so Tier C is scored once on a figure with hair rather than twice.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md)
first, especially **"Phase 3 findings carried forward"** (eight items). Then read
[the Phase 4 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-4-face-rig-emotions.md):
eleven tasks covering face anchors, nine feature files, emotion transforms, the
emotion-cannot-emit-geometry guarantee, wiring, generated `emotions` blocks, sasha's six
emotions to the bar, deleting `_EMOTION_SPECS`, skill docs, hair and parametric hands, and
the record. The spec is `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`;
where a plan and the spec disagree, the spec wins.

## Owed to Phase 4

- **Re-score Tier C for side and quarter** (above).
- **Lift the front's two hair xfails**, and add side palette and side shoulder/head gates.
  `docs/qa/tier-b-baseline.md` records them as deferred: side palette 90.41, side shoulder/head
  +14.6%, both missing only because of the bob.
- **The near hand is hidden in profile.** Hands are `body_base` and every garment draws above
  `body_base`, so a hand hanging in front of the blazer cannot show; the reference shows it
  below the cuff. Task 10 rebuilds hands. Decide there how an exposed limb crosses the
  body/garment layer boundary in side view.
- **The front hand is the wrong hand.** The front reference shows it edge-on (palm to thigh);
  the engine draws an open palm, which is right for side view. Task 10's parametric hand
  should differ per view.

## The Phase 4 plan predates Phase 3's changes

Check each task against the code:

- **Each view is drawn in the plane its sprite camera faces.** A `StrokeSpec` point is
  `(u·right.x, u·right.y, v)`, so screen-u is `p · screen_right(view)`, not `p[0]`, except in
  front. Any plan test that reads `p[0]` as u is wrong for side and quarter.
- **The per-view override budget will move.** Tasks 2 and 10 add `views` filters to face
  features and hair, and the plan (Task 2, "update the Phase 3 test's ceiling") expects to
  raise `TestPerViewOverrideBudget`'s 25% ceiling. Re-count the override share and update the
  GO decision's evidence table when you do. Face and hair are where spec §12 expected the
  escape hatch to be used.
- **Face features need surface placement in profile.** A feature placed by `du` along the
  screen sits on a flat sticker. `patch` now puts its centre on the anchor's elliptical
  cross-section and foreshortens by how far it faces the camera; eyes, brows and mouth in side
  and quarter will need the same treatment on the skull, or per-view points.
- **Face, hair and fx are never occluded** (`occlusion._NEVER_HIDDEN`), so the side pass
  will not drop them. It also will not hide a far eye; that is the `views` filter's job.
- **Posture is `anatomy.offsets`** (joint → [dx, dy, dz], keyed like girths, resolved key by
  key). Sasha's chest is at −0.08 y and her ankles at +0.11. Head features anchored to `head`
  are unaffected; anything anchored to `chest` or below moves in depth.
- **Z-order is `(layer, −(depth − order · LAYER_GAP))`.** `Path.order` is a piece's position
  in its look (bodyparts are 0) and `LAYER_GAP` is 0.05 head units. Face and hair live on
  their own layers, so this matters for them only within a layer.
- **Panels take the mean depth of their points**; patches drop when edge-on; panels in
  profile are one full-depth outline.
- **Goldens now record `order`.** `scripts/regen_golden.py` is still the only way they change.
- **The emotion frames** (Task 5's table) use frames 1, 10, 20 and the +30 look offset from
  `look_frames.look_frame`, which Phase 3 did not change.

## Things that will still bite you

**1. Blender's exit code is meaningless.** Judge every headless run by grepping its log for
`Traceback` and checking the artifacts exist.

**2. Use the project venv, and mind the path from a worktree.**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q          # from the repo root
../../.venv/Scripts/python.exe -m pytest tests/ -q    # from .worktrees/<name>
```

**3. Put worktrees under `.worktrees/`.** It is gitignored; `.claude/worktrees/` is not. The
native worktree tool branches from `origin/master`, which is 421 commits stale, so create the
worktree from local `master` with `git worktree add` and enter it by path.

**4. A fresh worktree has no `library/` or `renders/`.** A single-character legacy build fails
in `attach_hair` for want of the hair library, and the Tier B tests skip. Run
`pipeline/build_all.py` once before trusting either.

**5. Two Blender 5.1 traps, both fixed, both easy to reintroduce.** Strokes that share a
`fill_id` are filled as one even-odd shape; `add_curve_stroke` gives each stroke its own.
`World.use_nodes = False` is ignored; use `pipeline/shared/infrastructure/world.set_flat_background`.

**6. Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.

**7. PowerShell 5.1 `*>` buffers Python output** until the process ends. Use `python -u`.
Write build logs into the plan's `.superpowers/sdd/` directory.

**8. Two test files carry a UTF-8 BOM**: `tests/test_assemble_characters.py` and
`tests/test_costume_pieces.py`. Read or rewrite them with `encoding="utf-8-sig"`.

**9. Front IoU has 0.0055 of headroom** over its gate, less than its stroke-weight noise floor
(0.0092). Line-weight and outline changes can move it. The IoU metric crops to the bounding
box, so a pixel shift never moves it; erode/dilate the mask to measure noise.

**10. The live MCP loop is fast, and Blender is currently open on `characters/sasha/sasha.blend`.**
Before opening another file over MCP, check `bpy.data.is_dirty` and save a copy first. An
unsaved Phase 2 session was backed up to the Phase 3 session's scratchpad before this one
was opened.

## Still waiting for a human call

- **Phase 3 finding 3: the blazer is too long in every view.** Both references hem at about
  0.51 of the height and the panel ends at the crotch joint (0.60); the reference's crotch is
  also higher (0.555 vs 0.602). Fixing it means re-tuning Phase 2's front-calibrated segment
  fractions, two of them pinned by tests.
- **Phase 3 finding 5: legacy side and quarter frames are empty** until Phase 5. Any scene that
  puts a legacy character in a side or quarter shot renders nothing.
- Carried from Phase 2: `characters/characters_registry.json` (delete it or repoint four
  tools), per-look colour (needs per-look materials), and accessories and FX with no owning
  task.
- Carried from Phase 0: the two `__init__.py` files register different operator sets, the
  extension zip ships `tests/`, `docs/` and `registry/`, and `ISSUES.md` is stale.

## Verifying a build

```powershell
$env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
.venv\Scripts\python.exe -u pipeline/build_all.py *> .superpowers/sdd/<plan>/build.log

# judge by these two, never by the exit code:
(Select-String -Path .superpowers/sdd/<plan>/build.log -Pattern "Traceback" -SimpleMatch | Measure-Object).Count   # want 0
Get-ChildItem renders -Directory | ForEach-Object { "$($_.Name): $((Get-ChildItem $_.FullName -Filter *.png | Measure-Object).Count)" }
```

Expect 12 PNGs per character and 18 for sasha. To force a clean rebuild, clear only generated
output. **Never delete anything else under `characters/`**, because it holds the tracked
reference art.

```powershell
Remove-Item -Force library/*.blend -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force renders -ErrorAction SilentlyContinue
Get-ChildItem characters -Recurse -Filter *.blend | Remove-Item -Force
```
