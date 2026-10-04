# Next Session: Primitive Draw Engine — Phase 5

**Written 2026-10-04, at the close of Phase 4.** Supersedes the Phase 4 handoff.

## Where things stand

Phase 4 is on branch **`phase-4-face-rig`** in `.worktrees/phase-4-face-rig`. It is **not
merged**: the branch is about 45 commits ahead of local `master` (`889395c`), and nothing has
been pushed. `origin/master` is 421 commits behind local. The suite on the branch is **1619
passing, 0 skipped, 1 xfailed** (the side palette strict xfail). A clean `build_all.py`
from the branch had 0 tracebacks and produced 12 PNGs per character, 18 for sasha.

Sasha's figures:
- front IoU **0.8718** (gate 0.85);
- side IoU **0.8479** (gate 0.84);
- front palette 37.50 and front shoulder/head +2.1%. Both pass, so both of the front's hair
  xfails are lifted.

`characters/sasha/sasha.blend` from the branch was opened in the live Blender GUI over MCP.
Face layers are keyed at frames 1–6, 10, 20, 31, 40 and 50, and the body holds through the
emotion frames.

Phase 4 delivered:
- nine face features from six files in `registry/features/`;
- emotions as transform sets over face anchors on an ellipsoid head, fitted to the drawn
  skull;
- six emotion goldens;
- generated `emotions` blocks for all seven humanoids;
- hair as a part list on `back_hair` and `front_hair`;
- parametric per-view hands (edge-on in front, open palm in profile);
- an `exposed` layer hint that puts the near hand over the blazer in profile.

`_EMOTION_SPECS`, `_resolve_emotion_spec` and `apply_emotion_specs` are deleted.

Records:
- `docs/qa/sasha-emotions-iteration.md`: hair, emotions and the views re-score, with the
  independent review's scores beside the log's;
- `docs/qa/derived-views-decision.md`: the Phase 4 re-score, with GO standing;
- `docs/qa/tier-b-baseline.md`: the side gates;
- the overview's **"Phase 4 findings carried forward"**.

The full ledger with rulings R1–R25 is in the git-ignored
`.superpowers/sdd/2026-09-20-primitive-draw-engine-phase-4-face-rig-emotions/progress.md`.

## Decide this before starting

**1. Merge.** Phase 5 should branch from Phase 4. Fast-forward `master` to `phase-4-face-rig`
first (it is a clean descendant of `889395c`), or branch Phase 5 from it directly.

**2. Phase 4 is only partly at its bar.** The Phase 5 plan depends on "Phases 0–4 complete
(all exit criteria met)". Two criteria are not met:
- **Tier C.**
  - Emotions average 7.03 by the log and about 6.9 by the independent review, so they are
    at the bar, not above it. Neutral, Happy and Focused are each below 7.
  - Technical is 7.5 against 8.0.
  - The views re-score is unchanged from Phase 3 (front turnaround 6.0, side 6, quarter
    5.5).
  - What caps the views is **body and garment shape**: the box blazer, straight legs, no
    lapels, the block neck. The face is not what limits them.
- **One strict xfail**: the side palette (92.16 vs 54.21) needs suit shading in profile.

Phase 5 adds eight characters on the same body and garment primitives. Every one will
inherit the same cap. Consider a short **body/garment shape pass on sasha first** (lapels,
blazer hem, neck, tapered legs, suit shading in profile). It would also settle the
long-blazer call below, and Tier C for Phase 5 would then be scored against a figure that
can pass.

**3. Face blockers that need Python.** Each needs a design decision; registry tuning cannot
reach them:
- the lid squashes the iris instead of covering it;
- there is no lip or iris colour role (`lip_color` and `iris_color` are unread);
- there is no upper-lid-only seam;
- there is no per-emotion pose (pose support is held at 5);
- `.shadow` and `.hi` seams render as near-invisible slivers.

They are cheaper to fix before eight more characters are tuned around them.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md)
first, especially **"Phase 4 findings carried forward"**. Then read
[the Phase 5 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-5-nine-characters.md),
which has eleven tasks:
- per-character gates and measurement tooling;
- moving sasha-specific values out of the archetype file;
- one task per character: trevor, neil, lynx, auditor, cryptolocker, enforcer, syndicate,
  and steve (the bot);
- the record.

The spec is `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`. Where a plan
and the spec disagree, the spec wins.

## What Phase 5 inherits

- **The legacy characters have no face at all.** R24 deleted the legacy emotion draw block,
  which also emptied the front frame-1 face. Their side and quarter frames are empty too
  (since Phase 3). Each one is faceless and front-only until its migration task lands.
- **Their emotion blocks are placeholders.** All six generated blocks equal
  `registry/faces/default.json`, and their `face` and `hair` blocks are in the legacy shape.
  Each migration must:
  - rewrite `face` into the seven-block form;
  - rewrite `hair` as a part list;
  - tune the emotions against the character's own expression art. Only sasha has
    `expressions.jpeg`.
- **The per-view override share is 19/80 (23.8%)**, 1.2 points under the 25% criterion.
  Nothing enforces that definition. Organic parts (other hair styles, beards, bot parts) will
  push past it. Revisit the ceiling, or share parts between views, before adding filters.
- **The new vocabulary:**
  - the `exposed` layer hint;
  - `depth_key` tie rounding;
  - `scale_from` as a string or a list of dotted paths, resolved strictly in
    `pipeline/draw/scaling.py`;
  - hair's `sub_layer` and `lock` part;
  - the `finger_spread`, `curl`, `thumb` and `spread_index` hand keys.

  `docs/qa/sasha-emotions-iteration.md` and the two updated skills
  (`gp-stroke-geometry`, `gp-character-design`) describe them.
- **R14 couples `face.py` to `head.json`'s first part.** In side and quarter, face points are
  pulled in to fit the drawn skull outline. A character with a different skull must keep its
  skull as `head.json`'s first part, or this coupling breaks.
- **Posture** (`anatomy.offsets`) must be measured from each character's `side.jpeg`. The
  four corp characters have none.

## The Phase 5 plan predates Phase 4's changes

Check each task against the code:
- Face and hair blocks have a new shape. Any plan step that edits `face` flat keys (`eye_style`,
  `mouth_style`) or the hair cap keys is stale: those keys are now validation errors.
- `scale_from` lives in `pipeline/draw/scaling.py`, not `engine.py`.
- Emotion frames key only face layers, so the body holds through frames 2–6. Do not key body
  layers at emotion frames.
- The plan's override-budget assumptions predate the 19/80 count.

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
worktree from local `master` (or `phase-4-face-rig`) with `git worktree add` and enter it by
path.

**4. A fresh worktree has no `library/` or `renders/`.** A single-character legacy build fails
in `attach_hair` for want of the hair library, and the Tier B tests skip. Run
`pipeline/build_all.py` once before trusting either.

**5. The git stash stack is shared across worktrees.** Never use a bare `git stash` or
`git stash pop`. Use a WIP commit instead.

**6. Two Blender 5.1 traps, both fixed, both easy to reintroduce.** Strokes that share a
`fill_id` are filled as one even-odd shape; `add_curve_stroke` gives each stroke its own.
`World.use_nodes = False` is ignored; use `pipeline/shared/infrastructure/world.set_flat_background`.

**7. Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.

**8. PowerShell 5.1 `*>` buffers Python output** until the process ends. Use `python -u`.
Write build logs into the plan's `.superpowers/sdd/` directory.

**9. Two test files carry a UTF-8 BOM**: `tests/test_assemble_characters.py` and
`tests/test_costume_pieces.py`. Read or rewrite them with `encoding="utf-8-sig"`.

**10. JSON Schema traps.** A catch-all `patternProperties` (`"^.*$"`) silently disables
`additionalProperties: false`. That is how an unknown face proportion validated until
`f62f2a4`. Use `propertyNames` with an enum instead. Mirrored R-side blobs must keep the
winding of their L twins; GP v3 inverts the fill of a clockwise stroke.

**11. Goldens change only through `scripts/regen_golden.py`.** It rewrites the look
goldens too; unchanged ones come out byte-identical.

**12. The live MCP session.** Blender was last on the **worktree's**
`characters/sasha/sasha.blend`, opened read-only for the GUI check and not saved. The main
checkout's dirty session was backed up to the Phase 4 session's scratchpad as
`sasha_gui_session_backup.blend`. Before opening another file over MCP, check
`bpy.data.is_dirty` and save a copy first.

## Still waiting for a human call

- **Merge `phase-4-face-rig`** (above).
- **A body/garment shape pass before Phase 5**, or accept Tier C below the bar for all nine
  (above).
- **The face Python blockers** (above): fix them before Phase 5, or carry them.
- **The blazer is too long in every view** (Phase 3 finding 3). Both references hem at about
  0.51 of the height, and the panel ends at the crotch joint (0.60). Fixing it means
  re-tuning Phase 2's front-calibrated segment fractions, two of them pinned by tests.
- **Legacy faces and side/quarter frames are empty** until each character migrates. Any
  scene that uses a legacy character renders it faceless, and nothing at all in side or
  quarter shots.
- Carried from Phase 2:
  - `characters/characters_registry.json`: delete it, or repoint the five modules that
    still default to it;
  - per-look colour, which needs per-look materials;
  - square shoulders;
  - palette rank pairing;
  - accessories and FX, with no owning task.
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
