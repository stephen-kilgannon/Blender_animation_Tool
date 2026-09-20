# Phase 0 — Debt Purge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove every piece of dead code and every import shim that the draw engine would
otherwise be built on top of, and add three ratchet tests so none of it comes back.

**Architecture:** Pure deletion plus three guard tests. No new behaviour. The extension's
`register()` entry point and the build commands in `CLAUDE.md` are repointed at real module
paths so the five `sys.path.insert` + star-import shims can go.

**Tech Stack:** Python 3.11, pytest 9.0.3, Blender 5.1.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md) — §4.4 (inventory of debt) and §9 (debt ratchet).

**Overview:** [`2026-09-20-primitive-draw-engine-overview.md`](2026-09-20-primitive-draw-engine-overview.md)

## Global Constraints

- **Blender:** `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`
- **Python:** always `.venv\Scripts\python.exe -m pytest tests/ -v`. Never system Python.
- **Imports:** inside Blender `bl_ext.user_default.scifi_pipeline.pipeline.<module>`;
  outside Blender bare `pipeline.<module>`.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI.
- **Dependencies:** `blender_manifest.toml` and `wheels/` are not extended. (Task 6
  *corrects* a manifest entry that names a missing file; it adds nothing.)
- **Test baseline:** 669 tests pass at `4a08813`. This phase deliberately reduces the count
  — each reduction must be in the same commit as the deletion of the code it covered.
- **CHANGELOG:** append `**<short-hash>** - <one sentence>` under
  `## 2026-09-20 (phase 0 debt purge)` after every commit in this phase.

## What this phase does NOT delete, and why

Two items from spec §11's Phase 0 row are deliberately deferred. Do not delete them here.

- **`registry/materials.json`** — live. `gen_humanoid_template.py:1247` calls
  `_load_materials()` to build the material stack for every legacy character, and legacy
  characters exist until Phase 5 completes. Deferred to **Phase 6**.
- **`pipeline/character/domain/body/geometry.py`** (`compute_landmarks`) — live, consumed by
  `assemble_characters.py:318` and `gen_costume_library.py:4`. Deferred to **Phase 6**.

`PALETTE_COLORS` *is* deleted here — see Task 3 for why it is dead.

---

## File Structure

**Deleted**

| Path | Lines | Why dead |
|---|---|---|
| `pipeline/uv_tools.py` | 69 | Mesh-era; reachable only from `modeling_operators.py` |
| `pipeline/greebling.py` | ~40 | Mesh-era; same |
| `pipeline/boolean_tools.py` | ~40 | Mesh-era; same |
| `pipeline/modeling_operators.py` | 62 | Wraps the three above as operators; no GP path reaches it |
| `tests/test_uv_tools.py` | — | Covers only the above |
| `tests/test_greebling.py` | — | Covers only the above |
| `tests/test_boolean_tools.py` | — | Covers only the above |
| `tests/test_modeling_operators.py` | — | Covers only the above |
| `pipeline/test_headless_fill.py` | 71 | A test file shipped inside the extension package; referenced by nothing |
| `pipeline/assemble_characters.py` | 11 | Shim |
| `pipeline/gen_humanoid_template.py` | 9 | Shim |
| `pipeline/render_batch.py` | 6 | Shim |
| `pipeline/render_scenes.py` | 6 | Shim |
| `pipeline/shot_expander.py` | 1 | Shim |
| `pytest_output.txt`, `test_output.log`, `test_output.txt` | 3 files | Build output tracked in git |

**Modified**

| Path | Change |
|---|---|
| `pipeline/__init__.py` | Drop the three mesh operators from imports and `_classes` |
| `__init__.py` (repo root) | Drop the three mesh operators from imports and `_classes` |
| `pipeline/character/infrastructure/character_library.py` | Delete `PALETTE_COLORS` and `get_palette_colors` |
| `pipeline/character/infrastructure/character_operators.py` | Delete `ApplyFactionPaletteOperator` and its import |
| `tests/test_registration.py` | Drop the `ApplyFactionPaletteOperator` assertion |
| `tests/test_character_library.py` | Drop palette tests |
| `pipeline/build_all.py` | Repoint at real module paths; fix the dead `registry/characters.json` arg |
| `CLAUDE.md` | Repoint every build command at real module paths |
| `blender_manifest.toml` | Remove the `gazu` wheel entry that names a missing file |
| `.gitignore` | Add the three build-output filenames |

**Created**

| Path | Responsibility |
|---|---|
| `tests/test_debt_ratchet.py` | Three guards: no `sys.path.insert`, no star imports, no unreachable modules under `pipeline/` |

---

### Task 1: Untrack build output and ignore it

**Files:**
- Delete: `pytest_output.txt`, `test_output.log`, `test_output.txt`
- Modify: `.gitignore`

**Interfaces:**
- Consumes: nothing.
- Produces: nothing. Independent of every other task.

- [ ] **Step 1: Confirm all three are tracked and nothing imports them**

```bash
git ls-files | grep -E "pytest_output.txt|test_output.log|test_output.txt"
grep -rn "pytest_output\|test_output" --include=*.py --include=*.toml --include=*.ini . | grep -v ".venv"
```

Expected: the three filenames from `git ls-files`, and **no** hits from `grep`. If `grep`
returns a hit, stop and report it — something reads these files.

- [ ] **Step 2: Remove them from the index and the working tree**

```bash
git rm --cached pytest_output.txt test_output.log test_output.txt
rm -f pytest_output.txt test_output.log test_output.txt
```

- [ ] **Step 3: Add them to `.gitignore`**

Append to `.gitignore`:

```
pytest_output.txt
test_output.log
test_output.txt
```

- [ ] **Step 4: Verify the tree is clean of them**

```bash
git status --porcelain | grep -E "output" || echo "clean"
```

Expected: `clean`, or only the three deletions staged.

- [ ] **Step 5: Run the suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: `669 passed`

- [ ] **Step 6: Commit**

```bash
git add -A .gitignore pytest_output.txt test_output.log test_output.txt
git commit -m "chore: untrack build output files and gitignore them

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG**

Add under a new `## 2026-09-20 (phase 0 debt purge)` header in `CHANGELOG.md`:

```
**<short-hash>** - Untracked pytest_output.txt/test_output.log/test_output.txt and added them to .gitignore so build artifacts stop landing in commits.
```

Commit it:

```bash
git add CHANGELOG.md
git commit -m "docs: CHANGELOG for build output untracking

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

---

### Task 2: Delete the mesh-era modules and their operators

**Files:**
- Delete: `pipeline/uv_tools.py`, `pipeline/greebling.py`, `pipeline/boolean_tools.py`, `pipeline/modeling_operators.py`
- Delete: `tests/test_uv_tools.py`, `tests/test_greebling.py`, `tests/test_boolean_tools.py`, `tests/test_modeling_operators.py`
- Modify: `pipeline/__init__.py:11-16,20-23`
- Modify: `__init__.py:4-8,26-29` (repo root)

**Interfaces:**
- Consumes: nothing.
- Produces: a `pipeline._classes` tuple with three fewer entries. Task 3 removes a fourth.

- [ ] **Step 1: Prove nothing outside these files and their tests reaches them**

```bash
grep -rn "uv_tools\|greebling\|boolean_tools\|modeling_operators\|smart_unwrap\|greebify\|apply_booleans\|find_overdense" --include=*.py . | grep -v ".venv"
```

Expected hits are confined to: the four modules themselves, the four test files,
`pipeline/__init__.py`, and the root `__init__.py`. Any other hit means the module is
live — stop and report.

- [ ] **Step 2: Delete the four modules and their four test files**

```bash
git rm pipeline/uv_tools.py pipeline/greebling.py pipeline/boolean_tools.py pipeline/modeling_operators.py
git rm tests/test_uv_tools.py tests/test_greebling.py tests/test_boolean_tools.py tests/test_modeling_operators.py
```

- [ ] **Step 3: Remove the operators from `pipeline/__init__.py`**

Delete these lines:

```python
# Operators that don't belong to any bounded context (3D modeling tools — not migrated)
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
```

and in `_classes` delete these three entries:

```python
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
```

The tuple becomes:

```python
_classes = (
    PipelineModalOperator,
    *_rig_ops._classes,
    *_anim_ops._classes,
    *_asset_ops._classes,
    *_render_ops._classes,
    *_char_ops._classes,
    *_scene_ops._classes,
)
```

- [ ] **Step 4: Remove the same three from the root `__init__.py`**

Delete this import block:

```python
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
```

and these three entries from its `_classes` tuple:

```python
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
```

- [ ] **Step 5: Run the suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS with a count **lower** than 669 by exactly the number of tests in the four
deleted files. Record the new number — it becomes the baseline for the next task. No
failures, no errors, no collection errors.

- [ ] **Step 6: Verify the extension still registers**

Run: `.venv\Scripts\python.exe -m pytest tests/test_registration.py tests/test_thin_init.py -v`
Expected: PASS for `test_register_does_not_raise`, `test_unregister_does_not_raise`,
`test_init_imports_from_contexts`.

- [ ] **Step 7: Commit**

```bash
git add -A pipeline/ tests/ __init__.py
git commit -m "chore: delete mesh-era modules and their operators

uv_tools, greebling, boolean_tools and modeling_operators are leftovers from
before the Grease Pencil pivot. No GP code path reaches them; they were live
only through the operator registration tuple.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted the four mesh-era modules (uv_tools, greebling, boolean_tools, modeling_operators), their three operators and four test files; nothing in the Grease Pencil pipeline reached them.
```

---

### Task 3: Delete `PALETTE_COLORS` and the faction-palette operator

**Files:**
- Modify: `pipeline/character/infrastructure/character_library.py:7-18,60-63`
- Modify: `pipeline/character/infrastructure/character_operators.py:8,46-72`
- Modify: `tests/test_registration.py:47`
- Modify: `tests/test_character_library.py`

**Interfaces:**
- Consumes: the `pipeline._classes` tuple as Task 2 left it.
- Produces: `character_library.py` with no palette table. Phase 2 introduces the
  replacement — a per-character `palette` dict resolved by
  `pipeline/draw/compositor.py:build_palette`.

**Why this is dead:** `PALETTE_COLORS` has three consumers.
`get_palette_colors()` in `character_library.py:60` is called by nothing.
`ApplyFactionPaletteOperator` (`character_operators.py:46`) iterates
`obj.material_slots` on objects where `obj.type == "MESH"` and writes
`node.inputs["Base Color"]` on `BSDF_PRINCIPLED` nodes — a Grease Pencil object is
`type == "GPENCIL"` and its materials are not node-based, so the operator can never affect
a character. It is mesh-era debt of the same class as Task 2's modules.

- [ ] **Step 1: Confirm the three consumers are the only ones**

```bash
grep -rn "PALETTE_COLORS\|get_palette_colors\|ApplyFactionPaletteOperator\|apply_faction_palette" --include=*.py --include=*.md . | grep -v ".venv"
```

Expected: only `character_library.py`, `character_operators.py`,
`tests/test_registration.py`, `tests/test_character_library.py`. Anything else — stop and
report.

- [ ] **Step 2: Write the failing guard test**

Add to `tests/test_character_library.py`:

```python
def test_palette_table_is_gone():
    import pipeline.character.infrastructure.character_library as cl
    assert not hasattr(cl, "PALETTE_COLORS")
    assert not hasattr(cl, "get_palette_colors")


def test_faction_palette_operator_is_gone():
    from pipeline import _classes
    names = [cls.__name__ for cls in _classes]
    assert "ApplyFactionPaletteOperator" not in names
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_character_library.py::test_palette_table_is_gone tests/test_character_library.py::test_faction_palette_operator_is_gone -v`
Expected: both FAIL — `assert not hasattr(cl, "PALETTE_COLORS")` is False, and
`"ApplyFactionPaletteOperator" not in names` is False.

- [ ] **Step 4: Delete `PALETTE_COLORS` and `get_palette_colors`**

In `pipeline/character/infrastructure/character_library.py`, delete the whole
`PALETTE_COLORS = {...}` literal (lines 7–18) and the function:

```python
def get_palette_colors(palette_name):
    if palette_name not in PALETTE_COLORS:
        raise KeyError(f"Palette '{palette_name}' not defined")
    return PALETTE_COLORS[palette_name]
```

- [ ] **Step 5: Delete the operator**

In `pipeline/character/infrastructure/character_operators.py`, remove `PALETTE_COLORS,`
from the import list at the top, and delete the entire `class ApplyFactionPaletteOperator`
block. Then remove `ApplyFactionPaletteOperator` from that module's `_classes` tuple.

- [ ] **Step 6: Drop the stale assertion in `tests/test_registration.py`**

In `test_character_operators_are_registered`, delete both the
`ApplyFactionPaletteOperator,` entry from the import list and this line:

```python
    assert "ApplyFactionPaletteOperator" in class_names
```

- [ ] **Step 7: Remove any test that called `get_palette_colors`**

```bash
grep -n "get_palette_colors\|PALETTE_COLORS" tests/test_character_library.py
```

Delete every test function that references either name — except the two guard tests added
in Step 2.

- [ ] **Step 8: Run the tests**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS. `test_palette_table_is_gone` and `test_faction_palette_operator_is_gone`
now pass; count is lower than Task 2's baseline by the number of deleted palette tests,
plus 2 for the new guards.

- [ ] **Step 9: Commit**

```bash
git add -A pipeline/ tests/
git commit -m "chore: delete PALETTE_COLORS and ApplyFactionPaletteOperator

The operator only writes BSDF_PRINCIPLED node inputs on MESH objects, so it
cannot reach a Grease Pencil character. get_palette_colors had no callers.
Per-character palettes replace this table in Phase 2.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted PALETTE_COLORS, get_palette_colors and ApplyFactionPaletteOperator; the operator only affected node-based MESH materials and could never reach a Grease Pencil character.
```

---

### Task 4: Delete the shipped test file inside the extension package

**Files:**
- Delete: `pipeline/test_headless_fill.py`

**Interfaces:**
- Consumes: nothing.
- Produces: nothing.

- [ ] **Step 1: Confirm nothing references it**

```bash
grep -rn "test_headless_fill" --include=*.py --include=*.md --include=*.ini --include=*.toml . | grep -v ".venv"
```

Expected: only `pipeline/test_headless_fill.py` itself, plus possibly a `docs/` mention.
`pytest.ini` sets `testpaths = tests`, so pytest never collects it; it ships inside the
extension for no reason.

- [ ] **Step 2: Delete it**

```bash
git rm pipeline/test_headless_fill.py
```

- [ ] **Step 3: Run the suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS, count unchanged from Task 3 (this file was never collected).

- [ ] **Step 4: Commit**

```bash
git commit -m "chore: delete pipeline/test_headless_fill.py

A test file shipped inside the extension package, collected by nothing.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted pipeline/test_headless_fill.py, a test file that shipped inside the extension package and was collected by nothing.
```

---

### Task 5: Repoint build commands and delete the five shims

**Files:**
- Delete: `pipeline/assemble_characters.py`, `pipeline/gen_humanoid_template.py`, `pipeline/render_batch.py`, `pipeline/render_scenes.py`, `pipeline/shot_expander.py`
- Modify: `pipeline/build_all.py:8-20`
- Modify: `CLAUDE.md` (Build Commands section)

**Interfaces:**
- Consumes: nothing.
- Produces: the canonical invocation paths that every later phase's build commands use:

```
pipeline/character/infrastructure/gen_humanoid_template.py
pipeline/character/infrastructure/assemble_characters.py
pipeline/render/infrastructure/render_batch.py
pipeline/render/infrastructure/render_scenes.py
pipeline/scene/infrastructure/scene_builder.py
```

**Why the shims exist:** each is a `sys.path.insert` plus `from ... import *` re-export of
the real DDD module, present only because `CLAUDE.md`'s build commands point at the
pre-refactor paths. Repointing the commands removes the reason for their existence.

- [ ] **Step 1: Confirm each shim's only job is re-export, and find every reference**

```bash
cat pipeline/assemble_characters.py pipeline/gen_humanoid_template.py pipeline/render_batch.py pipeline/render_scenes.py pipeline/shot_expander.py
grep -rn "pipeline/assemble_characters.py\|pipeline/gen_humanoid_template.py\|pipeline/render_batch.py\|pipeline/render_scenes.py\|pipeline/shot_expander.py" --include=*.py --include=*.md --include=*.ps1 . | grep -v ".venv"
grep -rn "^from pipeline.shot_expander\|^import pipeline.shot_expander\|from pipeline import shot_expander" --include=*.py . | grep -v ".venv"
```

Note every file that names one of these paths. All of them must be updated in this task.

- [ ] **Step 2: Verify the real modules run standalone under Blender**

The shims did two things the real modules must still do: put the repo root on `sys.path`,
and parse `sys.argv` after `--`. Check that the real modules handle their own argv:

```bash
grep -n "__main__" -A 12 pipeline/character/infrastructure/gen_humanoid_template.py
grep -n "__main__" -A 12 pipeline/character/infrastructure/assemble_characters.py
grep -n "__main__" -A 12 pipeline/render/infrastructure/render_batch.py
grep -n "__main__" -A 12 pipeline/render/infrastructure/render_scenes.py
```

Each must have an `if __name__ == "__main__":` block that reads
`sys.argv[sys.argv.index("--") + 1:]`. If one does not, add it in this task, matching the
argument handling the shim performed. The `sys.path` problem is solved in Step 3.

- [ ] **Step 3: Give Blender the repo root on `sys.path` via the command line**

Blender's `--python <file>` runs the file with its own directory on `sys.path`, not the
repo root, so `import pipeline.…` fails from a nested path. Fix it once, in the command,
not per-module: prefix every Blender invocation with `--python-expr`.

The canonical command shape, used everywhere from now on:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
& $b --factory-startup --background `
     --python-expr "import sys; sys.path.insert(0, r'$root')" `
     --python pipeline/character/infrastructure/gen_humanoid_template.py `
     -- library/humanoid_template.blend
```

- [ ] **Step 4: Rewrite `pipeline/build_all.py`**

Replace the whole `STEPS` list. Note the second step's argument: the old code passed
`registry/characters.json`, a path that no longer exists — the registry became the
directory `registry/characters/`, which is what
`pipeline/character/infrastructure/assemble_characters.py` expects.

```python
import os
import subprocess
import sys

BLENDER = os.environ.get("BLENDER_BIN", "blender")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

_B = [
    BLENDER, "--factory-startup", "--background",
    "--python-expr", f"import sys; sys.path.insert(0, r'{ROOT}')",
]

STEPS = [
    ("Humanoid template",
     [*_B, "--python", "pipeline/character/infrastructure/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend"]),
    ("Assemble characters",
     [*_B, "--python", "pipeline/character/infrastructure/assemble_characters.py",
      "--", "registry/characters", "library", "characters"]),
    ("Render all",
     [*_B, "--python", "pipeline/render/infrastructure/render_batch.py",
      "--", "--all"]),
]
```

Leave `run_step` and `main` unchanged.

- [ ] **Step 5: Write the failing test for `build_all`'s paths**

Create `tests/test_build_all.py`:

```python
import os
from pipeline.build_all import STEPS, ROOT


def test_no_step_references_a_shim_path():
    shims = (
        "pipeline/assemble_characters.py",
        "pipeline/gen_humanoid_template.py",
        "pipeline/render_batch.py",
        "pipeline/render_scenes.py",
        "pipeline/shot_expander.py",
    )
    for _, cmd in STEPS:
        for shim in shims:
            assert shim not in cmd, f"{shim} still invoked by build_all"


def test_every_script_path_exists():
    for _, cmd in STEPS:
        idx = cmd.index("--python")
        script = cmd[idx + 1]
        assert os.path.exists(os.path.join(ROOT, script)), f"missing: {script}"


def test_assemble_step_points_at_the_registry_directory():
    cmd = next(c for name, c in STEPS if name == "Assemble characters")
    assert "registry/characters" in cmd
    assert "registry/characters.json" not in cmd
    assert os.path.isdir(os.path.join(ROOT, "registry", "characters"))


def test_every_step_puts_repo_root_on_sys_path():
    for _, cmd in STEPS:
        assert "--python-expr" in cmd
        expr = cmd[cmd.index("--python-expr") + 1]
        assert "sys.path.insert" in expr
```

- [ ] **Step 6: Run it**

Run: `.venv\Scripts\python.exe -m pytest tests/test_build_all.py -v`
Expected: PASS all four (Step 4 already wrote the implementation). If
`test_every_script_path_exists` fails, the path in `STEPS` is wrong — fix it, do not
weaken the test.

- [ ] **Step 7: Delete the five shims**

```bash
git rm pipeline/assemble_characters.py pipeline/gen_humanoid_template.py pipeline/render_batch.py pipeline/render_scenes.py pipeline/shot_expander.py
```

- [ ] **Step 8: Rewrite the Build Commands section of `CLAUDE.md`**

Replace the whole `## Build Commands` fenced block with:

````markdown
## Build Commands

All commands run from repo root (or worktree root). Blender's `--python` puts the *script's*
directory on `sys.path`, not the repo root, so every invocation prefixes `--python-expr` to
insert it.

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")

# Full pipeline (all steps)
& .venv\Scripts\python.exe pipeline/build_all.py

# Individual steps:
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all

# Scene pipeline (Phase 3):
& $b @pre --python pipeline/scene/infrastructure/scene_builder.py -- registry/scenes/shots.json registry/scenes/layouts.json registry/render/render_profiles.json registry/scenes/animations.json characters library/animations_library.blend scenes
& $b @pre --python pipeline/render/infrastructure/render_scenes.py -- --all --scenes-dir scenes --output-dir output
```

**Fast rebuild — single character (copy-paste this):**
```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```
````

Then update every other file Step 1 found naming a shim path.

- [ ] **Step 9: Verify a real build still runs end to end**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
```

Expected: exit code 0 from both, and `characters/sasha/sasha.blend` written with a fresh
modification time. If either fails with `ModuleNotFoundError: No module named 'pipeline'`,
the `--python-expr` prefix is not reaching Blender — fix the quoting, not the module.

- [ ] **Step 10: Run the suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS, count up by 4 from Task 4 (the new `test_build_all.py` tests).

- [ ] **Step 11: Commit**

```bash
git add -A pipeline/ tests/ CLAUDE.md
git commit -m "chore: delete the five import shims, repoint build commands

Each shim was a sys.path.insert plus a star re-export, existing only because
CLAUDE.md's build commands named pre-refactor paths. Commands now invoke the
real DDD modules and prefix --python-expr to put the repo root on sys.path.
Also fixes build_all passing registry/characters.json, a path deleted when the
registry became a directory.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 12: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted the five pipeline/*.py import shims and repointed CLAUDE.md and build_all.py at the real DDD module paths, also fixing build_all's dead registry/characters.json argument.
```

---

### Task 6: Fix the manifest wheel entry that names a missing file

**Files:**
- Modify: `blender_manifest.toml:12`
- Modify: `tests/test_manifest.py`

**Interfaces:**
- Consumes: nothing.
- Produces: a manifest whose every declared wheel exists on disk. Later phases add no
  wheels, so this guard stays green.

**Why:** `blender_manifest.toml` declares `wheels/gazu-0.8.25-py3-none-any.whl`, but
`wheels/` contains only joblib, numpy, pillow, scikit_learn, scipy and threadpoolctl.
Extension install fails on a missing wheel, and `test_manifest.py` never checks. `gazu` is
imported by `pipeline/scene/infrastructure/kitsu.py`, which `tests/conftest.py` mocks —
Kitsu is Phase 4 production tooling, not started.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_manifest.py`:

```python
def test_every_declared_wheel_exists():
    missing = [w for w in _load().get("wheels", []) if not (ROOT / w).exists()]
    assert not missing, f"manifest declares wheels that are not in wheels/: {missing}"
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_manifest.py::test_every_declared_wheel_exists -v`
Expected: FAIL with
`manifest declares wheels that are not in wheels/: ['wheels/gazu-0.8.25-py3-none-any.whl']`

- [ ] **Step 3: Remove the entry**

In `blender_manifest.toml`, delete this line from the `wheels` array:

```toml
    "wheels/gazu-0.8.25-py3-none-any.whl",
```

- [ ] **Step 4: Run it to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_manifest.py -v`
Expected: PASS, including `test_every_declared_wheel_exists`.

- [ ] **Step 5: Leave a note where the dependency is actually needed**

In `pipeline/scene/infrastructure/kitsu.py`, directly above the `gazu` import, add the one
comment this phase permits — the WHY is not obvious from the code:

```python
# gazu is not bundled in wheels/; Kitsu integration is Phase 4 and unreachable until
# the wheel is added to both wheels/ and blender_manifest.toml.
```

- [ ] **Step 6: Commit**

```bash
git add blender_manifest.toml tests/test_manifest.py pipeline/scene/infrastructure/kitsu.py
git commit -m "fix: drop manifest wheel entry for a file not in wheels/

blender_manifest.toml declared wheels/gazu-0.8.25-py3-none-any.whl, which is
absent, so extension install would fail. Added a manifest test asserting every
declared wheel exists.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Removed the blender_manifest.toml gazu wheel entry naming a file absent from wheels/ (extension install would have failed) and added a test asserting every declared wheel exists.
```

---

### Task 7: The debt ratchet

**Files:**
- Create: `tests/test_debt_ratchet.py`

**Interfaces:**
- Consumes: the tree as Tasks 1–6 left it.
- Produces: three permanent guards. Every later phase runs them; they are why Phase 0's
  cleanup cannot silently regress.

**What each guard encodes (spec §9):** no module under `pipeline/` contains
`sys.path.insert`; no module under `pipeline/` uses a star import; no module under
`pipeline/` is unreachable from the extension entry point or the build scripts.

- [ ] **Step 1: Write the three failing tests**

Create `tests/test_debt_ratchet.py`:

```python
import ast
import pathlib

ROOT = pathlib.Path(__file__).parent.parent
PIPELINE = ROOT / "pipeline"

ENTRY_POINTS = (
    ROOT / "__init__.py",
    PIPELINE / "__init__.py",
    PIPELINE / "build_all.py",
    PIPELINE / "analyze_iteration.py",
    PIPELINE / "iterate_quality.py",
    PIPELINE / "operators.py",
)


def _modules():
    return sorted(p for p in PIPELINE.rglob("*.py") if "__pycache__" not in p.parts)


def _module_name(path):
    rel = path.relative_to(ROOT).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def test_no_module_uses_sys_path_insert():
    offenders = [
        str(p.relative_to(ROOT))
        for p in _modules()
        if "sys.path.insert" in p.read_text(encoding="utf-8")
    ]
    assert not offenders, f"sys.path.insert found in: {offenders}"


def test_no_module_uses_a_star_import():
    offenders = []
    for p in _modules():
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if any(a.name == "*" for a in node.names):
                    offenders.append(f"{p.relative_to(ROOT)}:{node.lineno}")
    assert not offenders, f"star imports found in: {offenders}"


def test_every_module_is_reachable():
    graph = {}
    for p in _modules():
        name = _module_name(p)
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        edges = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.startswith("pipeline"):
                    edges.add(node.module)
                    for a in node.names:
                        edges.add(f"{node.module}.{a.name}")
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.startswith("pipeline"):
                        edges.add(a.name)
        graph[name] = edges

    known = set(graph)
    reachable = set()
    frontier = [_module_name(p) for p in ENTRY_POINTS if p.exists() and p.is_relative_to(PIPELINE)]
    frontier += [
        m for m in known
        if m.rsplit(".", 1)[-1].startswith(("gen_", "assemble_", "render_", "build_",
                                            "validate_", "inspect_", "scene_", "shot_",
                                            "analyze_", "iterate_"))
    ]
    while frontier:
        mod = frontier.pop()
        if mod in reachable or mod not in known:
            continue
        reachable.add(mod)
        for edge in graph[mod]:
            for cand in (edge, edge.rsplit(".", 1)[0]):
                if cand in known and cand not in reachable:
                    frontier.append(cand)

    root_init = (ROOT / "__init__.py").read_text(encoding="utf-8")
    for mod in list(known):
        if mod in root_init:
            reachable.add(mod)

    orphans = sorted(m for m in known - reachable if not m.endswith("__init__"))
    assert not orphans, f"unreachable modules under pipeline/: {orphans}"
```

- [ ] **Step 2: Run the three tests**

Run: `.venv\Scripts\python.exe -m pytest tests/test_debt_ratchet.py -v`
Expected: all three PASS, because Tasks 1–6 already removed the offenders.

If `test_no_module_uses_sys_path_insert` fails, Task 5 missed a shim — delete it.
If `test_no_module_uses_a_star_import` fails, same.
If `test_every_module_is_reachable` reports orphans, decide per module: either it is dead
and gets deleted in this task, or the entry-point/prefix list in the test is wrong and gets
corrected. **Do not add a blanket exclusion list** — that defeats the guard.

- [ ] **Step 3: Prove each guard actually catches a regression**

A ratchet that cannot fail is worse than no ratchet. Verify each one:

```bash
printf 'import sys\nsys.path.insert(0, ".")\n' > pipeline/_ratchet_probe.py
.venv/Scripts/python.exe -m pytest tests/test_debt_ratchet.py -q
```

Expected: 2 failed (`sys_path_insert` and `every_module_is_reachable`), 1 passed.

```bash
printf 'from pipeline.gp.domain.stroke_spec import *\n' > pipeline/_ratchet_probe.py
.venv/Scripts/python.exe -m pytest tests/test_debt_ratchet.py -q
```

Expected: 2 failed (`star_import` and `every_module_is_reachable`), 1 passed.

```bash
rm pipeline/_ratchet_probe.py
.venv/Scripts/python.exe -m pytest tests/test_debt_ratchet.py -q
```

Expected: 3 passed.

- [ ] **Step 4: Run the full suite**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS, count up by 3 from Task 6.

- [ ] **Step 5: Commit**

```bash
git add tests/test_debt_ratchet.py
git commit -m "test: add the debt ratchet

Three guards making the Phase 0 cleanup permanent: no sys.path.insert, no star
imports, and no unreachable modules under pipeline/. Each verified to fail
against a deliberately planted probe module.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Update CHANGELOG and commit**

```
**<short-hash>** - Added tests/test_debt_ratchet.py: three permanent guards (no sys.path.insert, no star imports, no unreachable modules under pipeline/) that make the Phase 0 cleanup impossible to regress silently.
```

---

### Task 8: Record the phase result

**Files:**
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`
- Modify: `CLAUDE.md` (Phase Status section)

**Interfaces:**
- Consumes: the final test count from Task 7.
- Produces: an accurate tracker for whoever executes Phase 1.

- [ ] **Step 1: Capture the real numbers**

```bash
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3
git diff --stat 4a08813 HEAD -- pipeline/ tests/ | tail -1
```

Record the passing test count and the net lines removed.

- [ ] **Step 2: Mark Phase 0 done in the overview**

In the phase table, change the Phase 0 row's Status cell from `⬜ Not started` to
`✅ Done — <N> tests pass, <M> lines removed`, using the Step 1 numbers.

- [ ] **Step 3: Verify the whole suite one final time**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v`
Expected: PASS, zero failures, zero errors, zero skips.

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md CLAUDE.md
git commit -m "docs: mark Phase 0 debt purge complete

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Update CHANGELOG and commit**

```
**<short-hash>** - Phase 0 debt purge complete: mesh-era modules, the five import shims, PALETTE_COLORS and the shipped test file are gone, build commands point at real DDD paths, and three ratchet tests keep it that way.
```

---

## Phase exit criteria

All must hold before Phase 1 starts.

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` — all pass, no skips
- [ ] `tests/test_debt_ratchet.py` — 3 passed, and each proven to fail against a probe
- [ ] `grep -rn "sys.path.insert" pipeline/` — no output
- [ ] `grep -rn "import \*" pipeline/` — no output
- [ ] A real Blender build of sasha completes with exit code 0 using the new commands
- [ ] `registry/materials.json` still present and still loading (deferred to Phase 6)
- [ ] `CLAUDE.md` build commands match what actually works
- [ ] `CHANGELOG.md` has an entry per commit under `## 2026-09-20 (phase 0 debt purge)`
