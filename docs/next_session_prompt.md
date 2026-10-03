# Next Session: Primitive Draw Engine — Phase 2

**Written 2026-10-03, at the close of Phase 1.** Supersedes the 2026-09-20 Phase 1 handoff.

## Where things stand

Phase 1 (pure-Python core) is **merged into master at `ccb6acd`**. The suite is **1000 passing,
0 skipped, 0 xfailed**. `pipeline/draw/` holds the skeleton solver, eight primitives and the
engine, with no bpy anywhere in it. Golden path lists for sasha's office look sit under
`tests/golden/draw/`, at 111/104/111 paths for front/side/quarter. Regenerate them with
`.venv\Scripts\python.exe scripts/regen_golden.py` and review the diff whenever a primitive or
registry value changes on purpose.

Nothing renders through the new engine yet. Phase 2 does that.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md)
first, especially its new **"Phase 1 findings carried forward"** section. Then read
[the Phase 2 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-2-compositor-sasha-front.md).
It has 13 tasks: palette and style, compositor, adapter, schemas, wiring behind
`"engine": "draw"`, Tier A/B checks, and sasha's front view iterated to the quality bar.

The spec is `docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`. Where a plan
and the spec disagree, the spec wins.

## Decide this before Task 8: sasha's looks

Phase 2 Task 8's `_draw_engine_looks` calls `build_paths` for **every** look in `sasha.json`.
Today that fails on both looks:

- **`office`** still uses the legacy costume vocabulary. Its pieces include `lapels`,
  `collar_points`, `shirt_buttons`, `cuffs` and `lapel_pin`. Its params include
  `lapel_width`, `button_count`, `cuff_visible`, `collar_spread`, `visible_buttons`,
  `leg_taper`, `centre_crease` and `heel_height`. No primitive accepts any of these, and the
  engine rejects unknown params loudly.
- **`field`** names `field_vest`, `shirt_collar`, `cargo_trousers`, `boots_tactical` and
  `belt_glow`, and none of these has a `registry/wardrobe/` file yet.

Phase 1 left `sasha.json` alone because the legacy build still read it. Its tests draw from
`tests/draw_helpers.sasha_draw_cfg()`, which swaps in the four Phase 1 pieces. **No phase plan
owns this migration.** Once Task 1 sets `"engine": "draw"` on sasha, the legacy assembler stops
reading her looks, which is the natural moment to migrate:

1. Rewrite `office.pieces` to the four wardrobe names, and fold the legacy detail pieces into
   `notch`/`band`/`patch` parts.
2. Write the field-look wardrobe files, or have Task 8 skip looks the engine can't draw, as a
   ledgered ruling.

When the migration lands, `test_the_literal_sasha_office_look_is_not_yet_in_the_wardrobe_vocabulary`
will start failing. That failure is intended: delete the test, delete `sasha_draw_cfg`, and
delete `DRAW_CFGS` in `scripts/regen_golden.py` in the same commit.

## Other Phase 1 debts Phase 2 will meet

- **Shoes are a placeholder.** Each shoe body is an ankle-to-toe tube (the plan's blobs left
  the figure floating 0.46 above the floor), and the heel detail blobs sit in the upper shoe.
  Task 11's visual loop owns the real shape.
- **Right hand and right foot blobs are unflipped**, so in front view the right thumb is on the
  wrong side. A part-level `"mirror"` means side-expansion to the engine, so `BlobParams.mirror`
  cannot be set from JSON. Expect to see this in the first front render.
- **Garment points carry no genuine depth (y)**, because `panel` builds them along
  screen-right. That is fine for front view; it matters for compositor z-order in Phase 3.

## Three things that will still bite you

**1. Blender's exit code is meaningless.** Blender 5.1 exits 0 even when a `--python` script
raises. Judge every headless run by grepping its log for `Traceback` and checking the artifacts
exist: `library/*.blend`, `characters/<name>/<name>.blend`, and PNGs under `renders/<name>/`.

**2. Use the project venv, and mind the path from a worktree.**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q          # from the repo root
../../.venv/Scripts/python.exe -m pytest tests/ -q    # from a worktree
```

**3. Two test files carry a UTF-8 BOM**: `tests/test_assemble_characters.py` and
`tests/test_costume_pieces.py`. Anything that `ast.parse`s them needs `encoding="utf-8-sig"`.

## Still waiting for a human call

These are carried over from Phase 0 and are detailed in the tracker:

- The repo-root `__init__.py` and `pipeline/__init__.py` register different operator sets.
- The extension zip ships `tests/`, `docs/` and `registry/`, because there is no `[build]`
  exclude.
- `ISSUES.md` is a stale April snapshot.

## Records

Phase 1's full decision log, rulings R1–R42, is in the git-ignored
`.superpowers/sdd/2026-09-20-primitive-draw-engine-phase-1-skeleton-primitives-engine/progress.md`.
Its load-bearing rulings are summarised in the tracker. Delete the directory once that summary
is enough.

## Verifying a build

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$env:BLENDER_BIN = $b
.venv\Scripts\python.exe pipeline/build_all.py *> build.log

# judge by these two, never by the exit code:
(Select-String -Path build.log -Pattern "Traceback" -SimpleMatch | Measure-Object).Count   # want 0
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
