# Next Session: Primitive Draw Engine — Phase 3

**Written 2026-10-03, at the close of Phase 2.** Supersedes the Phase 2 handoff.

## Where things stand

Phase 2 is **merged into master at `af0ace0`**. The suite is **1222 passing, 6 skipped (Phase 4
emotions), 2 xfailed (hair-dependent Tier B gates)**. Sasha now builds through `pipeline/draw/`:
the template's legacy GP data is cleared, and `DrawAdapter` writes the eleven `LAYER_STACK`
layers and fourteen role materials from her `palette` and `style` blocks. The other eight
characters still build through the legacy path.

Sasha's front view went from silhouette IoU 0.383 to **0.855**, clearing the 0.85 floor. The
iteration log is `docs/qa/sasha-front-iteration.md`; thresholds and their derivation are in
`docs/qa/tier-b-baseline.md`.

## Decide this before starting: Phase 2 is only partly at its bar

The Phase 3 plan says it depends on "Phases 0–2 complete (all exit criteria met)". They are not
all met:

- **Palette distance** (87.6 vs ≤ 54.21) and **shoulder/head** (15% off vs ±12%) fail because
  the reference's second colour and head width come from the bob. The draw engine draws no hair
  until Phase 4 Task 10. Both are strict xfails naming that reason; the thresholds are unchanged.
- **Tier C** scores 5 / 5 / 6.5 against 7 / 7 / 8, because the figure has no face or hair.

Either accept these as deferred to Phase 4 and start Phase 3, or pull a minimal hair and face
pass forward first. Side and quarter silhouettes will also lack the bob, so the same gap will
show in Phase 3's Tier B numbers.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md)
first, especially **"Phase 2 findings carried forward"** (nine items). Then read
[the Phase 3 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-3-side-quarter-views.md).
It has 9 tasks: measure real depth from `side.jpeg`, an occlusion pass, per-view overrides,
side and quarter views to the bar, a go/no-go on derived views, deleting the ~60 per-view
functions, revisiting Tier B with three views, and recording the result.

The spec is `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`. Where a plan
and the spec disagree, the spec wins.

## The Phase 3 plan predates Phase 2's changes

Check each task against the code, not the plan's assumptions:

- **The front-view guard.** The plan says front IoU may not fall below "the Phase 2 figure
  recorded in `docs/qa/tier-b-baseline.md`". That doc records the 0.383 *baseline*; the Phase 2
  result is **0.855**, and the gate is `SILHOUETTE_IOU_MIN = 0.85` in
  `tests/test_reference_metrics.py`. Task 1's girth recalibration will move the front view, so
  re-run the front metrics after it.
- **Looks are data, not code.** No Python names a look. Frames come from a look's position in
  the JSON via `pipeline/character/domain/look_frames.look_frame(index, view)`: front 1, side 10,
  quarter 20, plus 30 per look. Keep it that way; the user asked for the tool to stay agnostic.
- **Goldens cover every look of every draw character** (`sasha_office_*` and `sasha_field_*`).
  `sasha_draw_cfg` and `DRAW_CFGS` no longer exist; `scripts/regen_golden.py` reads the registry.
- **The palette is the one colour source.** Looks carry no `colors` block, and the schema rejects
  one.
- **`sleeve` has `girth_a`** for its upper tube. The shoulder joint's girth is the torso width,
  so without it a sleeve is 1.33 wide.
- **Shoulders read square.** The sleeve's upper tube starts at the shoulder joint, which sits at
  `neck_z`, with a flat cap. That is a primitive limit worth fixing in Phase 3's visual work.
- **`panel` emits only its R half in side view.** Garment points still carry no real depth (y);
  the occlusion pass is where that starts to matter.
- **Hands anchor at the wrist and scale 1.5×.** The right hand and foot are still unflipped.

## Things that will still bite you

**1. Blender's exit code is meaningless.** Judge every headless run by grepping its log for
`Traceback` and checking the artifacts exist.

**2. Use the project venv, and mind the path from a worktree.**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q          # from the repo root
../../.venv/Scripts/python.exe -m pytest tests/ -q    # from .worktrees/<name>
```

**3. Tier B tests read the gitignored `renders/`.** After switching checkouts or merging, rebuild
before trusting `tests/test_reference_metrics.py`. Stale renders fail the IoU gate.

**4. Two Blender 5.1 traps, both fixed, both easy to reintroduce.** Strokes that share a
`fill_id` are filled as one even-odd shape, so overlapping fills cancel; `add_curve_stroke` gives
each stroke its own. `World.use_nodes = False` is ignored, so set the Background node via
`pipeline/shared/infrastructure/world.set_flat_background`.

**5. Camera framing reads `bound_box`,** which is stale until `view_layer.update()`.
`_add_sprite_cameras` does this; keep it if you touch cameras.

**6. PowerShell 5.1 `*>` buffers Python output** until the process ends. Use `python -u` for a
log you want to watch. Write build logs into the plan's `.superpowers/sdd/` directory, not the
repo root, where `build.log` is not gitignored.

**7. Two test files carry a UTF-8 BOM**: `tests/test_assemble_characters.py` and
`tests/test_costume_pieces.py`. Anything that reads or rewrites them needs
`encoding="utf-8-sig"`.

**8. The live MCP loop is fast.** With Blender running and the MCP server started, open
`characters/sasha/sasha.blend` and inspect layers, strokes and fills directly. That is how the
`fill_id` bug was found.

## Still waiting for a human call

- **Phase 2's deferred gates** (above).
- **`characters/characters_registry.json`** is a stale, gen-only duplicate registry. Four tools
  still default to it: `character_operators`, `validate_colors`, `validate_blend_colors` and
  `iterate_quality`. Delete it, or repoint those tools.
- **Per-look colour** needs per-look materials. Phase 2 dropped sasha's field trousers' slate
  `#3A4A5A` and her office shoes' `#1E2535`.
- **Accessories and FX** (the lapel pin, the tablet, the lapel glow) have no owning task in the
  draw engine.
- Carried from Phase 0: the repo-root `__init__.py` and `pipeline/__init__.py` register different
  operator sets; the extension zip ships `tests/`, `docs/` and `registry/`; `ISSUES.md` is stale.

## Records

Phase 2's decision log, 30 rulings, is in the git-ignored
`.superpowers/sdd/2026-09-20-primitive-draw-engine-phase-2-compositor-sasha-front/progress.md`,
with the build logs beside it. Its load-bearing findings are in the tracker.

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
