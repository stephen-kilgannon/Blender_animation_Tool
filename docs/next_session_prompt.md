# Next Session: Primitive Draw Engine — Phase 1

**Written 2026-09-20, at the close of Phase 0.** Supersedes the 2026-09-11 domain-separation
handoff, which is done — the DDD layout under `pipeline/` it asked for now exists.

## Where things stand

Phase 0 (debt purge) is **merged into master at `38a34ef`**. 24 commits, 48 files,
+484 / −967. The suite is **640 passing, 0 skipped**.

A genuinely clean rebuild renders all nine characters: 12 PNGs each, 18 for sasha (office plus
field looks). That was verified end to end against real Blender, not inferred from tests.

What Phase 0 removed: four mesh-era modules and their operators and tests; `PALETTE_COLORS`,
`get_palette_colors` and `ApplyFactionPaletteOperator`; a test file that shipped inside the
extension; five `pipeline/*.py` import shims. What it added: `--python-expr` repo-root prefixes
on every Blender invocation, five missing generator steps in `build_all.py`, and three
debt-ratchet guards.

## Start here

Read [the overview tracker](superpowers/plans/2026-09-20-primitive-draw-engine-overview.md)
first — it holds the cross-phase interface contract (exact signatures every phase must produce
and consume) and the seven carried-forward findings. Then
[the Phase 1 plan](superpowers/plans/2026-09-20-primitive-draw-engine-phase-1-skeleton-primitives-engine.md):
18 tasks building the pure-Python core — 3D skeleton solver, eight shape primitives, the engine,
and golden path lists.

Phase 1 is pure Python with no `bpy`, so it is fast to test and the whole phase should stay
green without Blender in the loop.

Phases 2–6 are already planned in the same directory. The spec they all argue from is
`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`; where a plan and the spec
disagree, the spec wins.

### Suggested execution

The same approach worked well for Phase 0: `superpowers:subagent-driven-development` with a
worktree under `.worktrees/`, a fresh implementer per task, and a review between tasks. Phase 0
ran 9 tasks with 2 fix rounds out of a possible 45.

## Three things that will bite you

**1. Blender's exit code is meaningless.** Blender 5.1 exits **0 even when a `--python` script
raises an unhandled exception** — verified by probe. So `build_all.py`'s `returncode` check and
`iterate_quality.py`'s `pipeline_success = all(rc == 0 …)` can never see a Python failure, and a
wholly failed build prints "All steps complete."

Judge any headless run by grepping the log for `Traceback` and checking artifacts exist:
`library/*.blend`, `characters/<name>/<name>.blend`, PNGs under `renders/<name>/`. This already
cost one smoke build that reported success while producing nothing.

**2. Use the project venv, and mind the path from a worktree.**

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q          # from the repo root
../../.venv/Scripts/python.exe -m pytest tests/ -q    # from a worktree — the venv is gitignored
```

**3. Two test files carry a UTF-8 BOM.** `tests/test_assemble_characters.py` and
`tests/test_costume_pieces.py`. Anything that `ast.parse`s files under `tests/` must read with
`encoding="utf-8-sig"` or it dies on `U+FEFF`. Files under `pipeline/` are BOM-free.

## Decisions waiting for you

**`pipeline/gp/infrastructure/stroke_variants.py` has an uncommitted change** in the working
tree — not from Phase 0, which deliberately never touched it. In `attach_accessory` it replaces
the conditional hide logic with an unconditional `hide_render = True` plus
`hide_viewport = True`, dropping the `acc_config.get("hide_mesh")` check:

```python
-        else:
-            prop_obj.hide_render = True
-        if acc_config.get("hide_mesh"):
-            prop_obj.hide_render = True
+        prop_obj.hide_render = True
+        prop_obj.hide_viewport = True
```

That hides **every** accessory prop unconditionally. It looks like a debugging experiment. Note
Phase 0's nine-character render verification ran in a worktree against the *committed* version,
so that result does not cover this change. Decide whether to keep, finish, or revert it before
trusting any local build.

`.claude/settings.local.json` is also modified locally; untouched by Phase 0.

**Three carried-forward findings need a human call**, not more cleanup (details in the tracker):

- **Divergent operator registration.** The repo-root `__init__.py` `_classes` registers 10
  classes; `pipeline/__init__.py` registers 16. `README.md` and `CLAUDE.md:34` describe the
  second, so the docs advertise operators the shipping addon does not register, and
  `tests/test_registration.py` loads the root file but asserts against `pipeline._classes`.
  Choosing which operators ship is a product decision.
- **The extension zip ships `tests/`, `docs/` and `registry/`** — `blender_manifest.toml` has no
  `[build]` section. A `paths_exclude_pattern` would close the class of problem that deleting
  `pipeline/test_headless_fill.py` only closed one instance of.
- **`ISSUES.md` is stale** — a dated April 2026 snapshot still carrying an open issue whose
  repro commands name pre-DDD-refactor paths. Left alone on purpose; rewriting a dated record
  falsifies it. Worth its own triage pass.

## Two traps to avoid

**Do not delete the `"palette"` field from `registry/characters/*.json`.** Nothing reads it
today — its only readers died in Phase 0 — and a reviewer has already concluded from that it is
dead data. It is not. The spec makes `palette` a Phase 2 input: Phase 2 rewrites the
`"crew_cyan"` string form into a role→hex block under the same key.

**Do not trust the debt ratchet further than it goes.** It is a regression lock, not a policy:

- The reachability guard is an import-graph check. A module with a `__main__` block, or one
  imported by anything in `tests/`, is treated as alive. 13 of 89 modules pass on an exemption
  rather than on a real reference — which is exactly how the dead
  `gen_costume_library.py` (it imports a nonexistent `MATERIALS` and cannot be imported at all)
  survives it.
- The `sys.path` guard bans one spelling. It matches `sys.path.insert/append/extend(...)` call
  shapes; `from sys import path; path.insert(...)`, `sys.path += [...]` and
  `sys.path[0:0] = [...]` all pass. That is deliberate — the AST form exists so the guard does
  not false-positive on the legitimate `--python-expr` strings in `build_all.py` and
  `iterate_quality.py` — but do not read it as "no module touches sys.path".

## Verifying a build

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$env:BLENDER_BIN = $b
.venv\Scripts\python.exe pipeline/build_all.py *> build.log

# judge by these two, never by the exit code:
(Select-String -Path build.log -Pattern "Traceback" -SimpleMatch | Measure-Object).Count   # want 0
Get-ChildItem renders -Directory | ForEach-Object { "$($_.Name): $((Get-ChildItem $_.FullName -Filter *.png | Measure-Object).Count)" }
```

Expect 12 PNGs per character and 18 for sasha. To force a genuinely clean rebuild, clear only
the generated `.blend` output — **never delete anything else under `characters/`**, which holds
the tracked reference art the body and face proportions are pixel-measured from:

```powershell
Remove-Item -Force library/*.blend -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force renders -ErrorAction SilentlyContinue
Get-ChildItem characters -Recurse -Filter *.blend | Remove-Item -Force
```
