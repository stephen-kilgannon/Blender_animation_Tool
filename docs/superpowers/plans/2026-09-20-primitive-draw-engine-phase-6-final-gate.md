# Phase 6 — Final Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Delete the legacy drawing path entirely — `gen_humanoid_template.py`, the legacy
costume path, `gen_costume_library.py`, `registry/materials.json`, `compute_landmarks`,
`apply_scale_to_gp_object` and the `"engine"` flag — and leave one drawing system with no
shim, no dead branch and no duplicated source of truth.

**Architecture:** Pure deletion plus three relocations. `EMOTION_FRAME_MAP` and the material
table move out of `gen_humanoid_template.py` before it goes. Nothing new is built.

**Tech Stack:** Python 3.11, Blender 5.1 Grease Pencil v3, pytest.

**Spec:** [`docs/superpowers/specs/2026-09-19-primitive-draw-engine-design.md`](../specs/2026-09-19-primitive-draw-engine-design.md) — §2 goal 4, §4.4, §11 (Phase 6).

**Overview:** [`2026-09-20-primitive-draw-engine-overview.md`](2026-09-20-primitive-draw-engine-overview.md)

**Depends on:** Phases 0–5 complete. **In particular: all nine characters on
`"engine": "draw"`.** Task 1 verifies this before anything is deleted; if a character is
still on the legacy path, stop and finish Phase 5.

## Global Constraints

- **Python:** always `.venv\Scripts\python.exe -m pytest tests/ -v`. Never system Python.
- **Verify before deleting.** Every deletion task begins by proving nothing reachable
  depends on the target. CLAUDE.md's own guidance: look at the target before deleting or
  overwriting.
- **One deletion per commit**, each with the full suite green. A single "delete everything"
  commit cannot be bisected when something breaks three weeks later.
- **Renders must be byte-comparable before and after.** This phase changes no geometry. Task
  1 captures a render baseline; Task 9 compares against it. A render that changes means a
  deletion removed something live.
- **The `"engine"` flag is deleted, not defaulted.** Leaving it as a no-op key that every
  file still carries would be exactly the shim this spec exists to remove.
- **Code style:** no comments unless the WHY is non-obvious. No docstrings. YAGNI.
- **Blender commands** use the Phase 0 form, with the `--python-expr` prefix.
- **CHANGELOG:** append `**<short-hash>** - <one sentence>` under
  `## 2026-09-20 (phase 6 final gate)` after every commit.

---

## File Structure

**Deleted**

| Path | Size at Phase 0 | Why it can go |
|---|---|---|
| `pipeline/character/infrastructure/gen_humanoid_template.py` | 1282 lines, ~800 after Phase 3 | No character renders through it |
| `pipeline/character/infrastructure/gen_bot_template.py` | 156 lines | steve renders through the draw engine since Phase 5 |
| `pipeline/character/infrastructure/gen_heavy_mech_template.py` | 103 lines | No registry character has `bot_class: "heavy_mech"` — verify in Task 5 |
| `pipeline/character/domain/body/geometry.py` | 203 lines | `compute_landmarks` has no callers left |
| `pipeline/costume/infrastructure/costume_pieces.py` | 1552 lines | Both paths superseded by `registry/wardrobe/` |
| `pipeline/costume/infrastructure/bot_pieces.py` | 211 lines | Superseded by steve's wardrobe files |
| `pipeline/costume/infrastructure/gen_costume_library.py` | 46 lines | Only consumer of the legacy `draw_office_*` path |
| `pipeline/costume/domain/base.py` | 10 lines | An abstract `CostumePiece` no code implements |
| `pipeline/gp/application/draw_registry.py` | 106 lines | The 37-entry `DRAW_REGISTRY` and `draw_look` |
| `registry/materials.json` | 22 lines | Superseded by per-character `palette` |
| `apply_scale_to_gp_object` | in `stroke_variants.py` | The post-hoc Z scale the solver replaced |
| The `"engine"` key in all nine registry files | 9 lines | Migration counter, fully migrated |

**Modified**

| Path | Change |
|---|---|
| `pipeline/draw/constants.py` | Gains `EMOTION_FRAME_MAP` |
| `pipeline/render/infrastructure/render_batch.py` | Imports the frame map from `pipeline/draw/constants.py` |
| `pipeline/character/infrastructure/assemble_characters.py` | The legacy branch and its helpers deleted |
| `pipeline/gp/infrastructure/stroke_variants.py` | `apply_scale_to_gp_object` deleted |
| `pipeline/character/domain/character_schema.py` | Delegates entirely to `pipeline/draw/schema.py` |
| `registry/schemas/character.schema.json` | `engine` removed from `properties` |
| `pipeline/build_all.py` | The template-generation step removed |
| `CLAUDE.md` | Build commands, architecture, phase status |
| `.claude/skills/*/SKILL.md` | Any remaining reference to a deleted module |
| Tests covering deleted code | Deleted alongside |

---

## Task index

| Task | Deliverable |
|---|---|
| 1 | Pre-flight: verify the state and capture a render baseline |
| 2 | Relocate `EMOTION_FRAME_MAP` and the material table |
| 3 | Delete the legacy branch in `assemble_characters` |
| 4 | Delete `gen_humanoid_template.py` |
| 5 | Delete the bot and mech templates |
| 6 | Delete the costume path, `draw_registry` and `gen_costume_library` |
| 7 | Delete `compute_landmarks`, `apply_scale_to_gp_object` and `registry/materials.json` |
| 8 | Delete the `"engine"` flag |
| 9 | Final verification against the Task 1 baseline |
| 10 | Documentation and the phase result |

Tasks 3–8 are strictly ordered: each removes the last consumer of the next one's target.
Doing them out of order means deleting something still live.

---

### Task 1: Pre-flight — verify the state and capture a render baseline

**Files:**
- Create: `docs/qa/phase-6-baseline.md`
- Create: `renders/_phase6_baseline/` (gitignored — `renders/` already is)

**Interfaces:**
- Consumes: the repo as Phase 5 left it.
- Produces: the evidence every later task in this phase checks itself against.

**Why a baseline.** This phase deletes about 3,700 lines. The only reliable statement that
nothing live was removed is that the renders are unchanged. Capture them first, in a
directory the later tasks compare against.

- [ ] **Step 1: Verify all nine are migrated**

```bash
.venv/Scripts/python.exe -c "
import json, glob, sys
legacy = []
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f, encoding='utf-8'))
    if cfg.get('engine') != 'draw':
        legacy.append(f.split('/')[-1][:-5])
if legacy:
    print('STOP: still on the legacy engine:', legacy)
    sys.exit(1)
print('all nine on the draw engine')
"
```

Expected: `all nine on the draw engine`, exit 0. **If this fails, stop.** Finish Phase 5;
this phase cannot start.

- [ ] **Step 2: Verify the suite is green with no skips or xfails**

```bash
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -5
```

Expected: all pass, and the summary line contains no `skipped`, `xfailed` or `xpassed`.
Record the count.

- [ ] **Step 3: Build and render all nine, and archive the result**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/gen_humanoid_template.py -- library/humanoid_template.blend
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all
New-Item -ItemType Directory -Force renders/_phase6_baseline | Out-Null
Copy-Item -Recurse -Force renders/* renders/_phase6_baseline/ -Exclude "_phase6_baseline"
```

Expected: exit 0 from all three, and a populated `renders/_phase6_baseline/`.

- [ ] **Step 4: Hash every render**

```bash
.venv/Scripts/python.exe -c "
import glob, hashlib, json, os
out = {}
for f in sorted(glob.glob('renders/*/*.png')):
    if '_phase6_baseline' in f:
        continue
    with open(f, 'rb') as fh:
        out[f.replace(os.sep, '/')] = hashlib.sha256(fh.read()).hexdigest()[:16]
with open('renders/_phase6_baseline/hashes.json', 'w') as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
print(len(out), 'renders hashed')
"
```

Record the count. Task 9 recomputes these and requires an exact match.

- [ ] **Step 5: Inventory what is about to be deleted**

```bash
.venv/Scripts/python.exe -c "
import os
targets = [
    'pipeline/character/infrastructure/gen_humanoid_template.py',
    'pipeline/character/infrastructure/gen_bot_template.py',
    'pipeline/character/infrastructure/gen_heavy_mech_template.py',
    'pipeline/character/domain/body/geometry.py',
    'pipeline/costume/infrastructure/costume_pieces.py',
    'pipeline/costume/infrastructure/bot_pieces.py',
    'pipeline/costume/infrastructure/gen_costume_library.py',
    'pipeline/costume/domain/base.py',
    'pipeline/gp/application/draw_registry.py',
    'registry/materials.json',
]
total = 0
for t in targets:
    n = len(open(t, encoding='utf-8').read().splitlines()) if os.path.exists(t) else 0
    total += n
    print(f'{n:6d}  {t}' + ('' if n else '   (already gone)'))
print(f'{total:6d}  TOTAL')
"
```

Record the total.

- [ ] **Step 6: Write `docs/qa/phase-6-baseline.md`**

```markdown
# Phase 6 — Pre-Flight Baseline

Captured 2026-09-20, before any deletion.

**All nine characters on `engine: "draw"`:** <fill: confirmed / the blockers>
**Test suite:** <fill> passed, 0 skipped, 0 xfailed
**Renders archived to:** `renders/_phase6_baseline/` (<fill> PNG files)
**Hashes:** `renders/_phase6_baseline/hashes.json`

## Lines to be deleted

| File | Lines |
|---|---|
| gen_humanoid_template.py | <fill> |
| gen_bot_template.py | <fill> |
| gen_heavy_mech_template.py | <fill> |
| body/geometry.py | <fill> |
| costume_pieces.py | <fill> |
| bot_pieces.py | <fill> |
| gen_costume_library.py | <fill> |
| costume/domain/base.py | <fill> |
| gp/application/draw_registry.py | <fill> |
| registry/materials.json | <fill> |
| **Total** | **<fill>** |

Plus `apply_scale_to_gp_object` in `stroke_variants.py` and the `"engine"` key in nine
registry files.

## Acceptance

Every render hash in `hashes.json` must be **byte-identical** after this phase. This phase
changes no geometry; a changed render means a deletion removed something live.
```

Fill every `<fill>`.

- [ ] **Step 7: Commit the baseline document**

`renders/` is gitignored, so only the document is committed. Note in the commit that the
archive is local — if it is lost, re-run Steps 3–4 before proceeding.

```bash
git add docs/qa/phase-6-baseline.md
git commit -m "docs: capture the Phase 6 pre-flight baseline

All nine characters confirmed on the draw engine, the suite green with no
skips, and every render hashed. renders/ is gitignored so the archive is local;
if lost, re-run the capture before deleting anything.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Captured the Phase 6 pre-flight baseline: all nine characters on the draw engine, <fill> tests green, and every render hashed so the deletions can be proven not to change output.
```

---

### Task 2: Relocate `EMOTION_FRAME_MAP` and the material table

**Files:**
- Modify: `pipeline/draw/constants.py`
- Modify: `pipeline/render/infrastructure/render_batch.py:6,173`
- Modify: `pipeline/draw/face.py`
- Test: `tests/test_draw_types.py`, `tests/test_render_batch.py`

**Interfaces:**
- Produces: `EMOTION_FRAME_MAP` in `pipeline/draw/constants.py`, and `render_batch.py`
  importing it from there.

**Why this is first.** `render_batch.py:6` does
`from pipeline.character.infrastructure.gen_humanoid_template import EMOTION_FRAME_MAP`.
Deleting that module without moving the map breaks rendering for all nine. The map is
already duplicated as `EMOTION_FRAMES` in `pipeline/draw/face.py` — two sources of truth
that spec §2 goal 4 forbids — so this task collapses them into one.

- [ ] **Step 1: Confirm the duplication and find every consumer**

```bash
grep -rn "EMOTION_FRAME_MAP\|EMOTION_FRAMES" --include=*.py . | grep -v ".venv"
```

Expected: the definition in `gen_humanoid_template.py`, the definition in `face.py`, the
import and use in `render_batch.py`, and tests.

- [ ] **Step 2: Write the failing test**

Append to `tests/test_draw_types.py`:

```python
def test_the_emotion_frame_map_lives_in_constants():
    from pipeline.draw.constants import EMOTION_FRAME_MAP
    assert EMOTION_FRAME_MAP == {
        "Neutral": 1, "Angry": 2, "Stressed": 3,
        "Happy": 4, "Focused": 5, "Defeated": 6,
    }


def test_the_frame_map_has_one_definition():
    from pipeline.draw.constants import EMOTION_FRAME_MAP
    from pipeline.draw.face import EMOTION_FRAMES
    assert EMOTION_FRAMES is EMOTION_FRAME_MAP, (
        "face.py must re-export the constant, not define a second copy"
    )


def test_the_emotion_names_are_in_frame_order():
    from pipeline.draw.constants import EMOTION_FRAME_MAP, EMOTIONS
    assert list(EMOTIONS) == sorted(EMOTION_FRAME_MAP,
                                    key=EMOTION_FRAME_MAP.get)


def test_the_frame_numbers_are_one_through_six():
    from pipeline.draw.constants import EMOTION_FRAME_MAP
    assert sorted(EMOTION_FRAME_MAP.values()) == [1, 2, 3, 4, 5, 6]
```

And append to `tests/test_render_batch.py`:

```python
def test_render_batch_imports_the_frame_map_from_draw_constants():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "render"
           / "infrastructure" / "render_batch.py").read_text(encoding="utf-8")
    assert "from pipeline.draw.constants import EMOTION_FRAME_MAP" in src
    assert "gen_humanoid_template" not in src


def test_render_batch_still_sees_all_six_frames():
    from pipeline.render.infrastructure.render_batch import EMOTION_FRAME_MAP
    assert len(EMOTION_FRAME_MAP) == 6
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_types.py tests/test_render_batch.py -v -k "frame_map or emotion"`
Expected: FAIL — `cannot import name 'EMOTION_FRAME_MAP' from 'pipeline.draw.constants'`.

- [ ] **Step 4: Add it to `pipeline/draw/constants.py`**

```python
EMOTIONS = ("Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated")

EMOTION_FRAME_MAP = {name: i + 1 for i, name in enumerate(EMOTIONS)}
```

- [ ] **Step 5: Make `face.py` re-export rather than redefine**

In `pipeline/draw/face.py`, replace:

```python
EMOTIONS = ("Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated")
EMOTION_FRAMES = {name: i + 1 for i, name in enumerate(EMOTIONS)}
```

with:

```python
from pipeline.draw.constants import EMOTION_FRAME_MAP, EMOTIONS  # noqa: F401

EMOTION_FRAMES = EMOTION_FRAME_MAP
```

- [ ] **Step 6: Repoint `render_batch.py`**

Change line 6 from:

```python
from pipeline.character.infrastructure.gen_humanoid_template import EMOTION_FRAME_MAP
```

to:

```python
from pipeline.draw.constants import EMOTION_FRAME_MAP
```

`render_batch.py` imports `bpy` at module scope, and `pipeline/draw/constants.py` does not,
so this import strictly reduces coupling.

- [ ] **Step 7: Move the material table out of `gen_humanoid_template.py`**

`_load_materials()` at line 50 reads `registry/materials.json`, and the `MATERIALS` name it
feeds is imported by `gen_costume_library.py:4`. That file is deleted in Task 6, so nothing
needs relocating here — verify:

```bash
grep -rn "MATERIALS\b\|_load_materials" --include=*.py . | grep -v ".venv"
```

Expected: only `gen_humanoid_template.py` and `gen_costume_library.py`. **If any other file
imports `MATERIALS`, relocate it into `pipeline/draw/constants.py` now** and say so in the
commit message; otherwise nothing to do in this step, and the table dies with its module in
Task 4.

- [ ] **Step 8: Run the tests, then the suite**

Run: `.venv\Scripts\python.exe -m pytest tests/test_draw_types.py tests/test_render_batch.py tests/test_draw_face.py -v`
Expected: PASS.

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

- [ ] **Step 9: Verify a render still works**

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

```bash
.venv/Scripts/python.exe -c "
import glob, hashlib, json
base = json.load(open('renders/_phase6_baseline/hashes.json'))
bad = []
for f in sorted(glob.glob('renders/sasha/*.png')):
    key = f.replace('\\\\', '/')
    with open(f, 'rb') as fh:
        got = hashlib.sha256(fh.read()).hexdigest()[:16]
    if base.get(key) != got:
        bad.append(key)
print('changed renders:', bad or 'none')
"
```

Expected: `none`.

- [ ] **Step 10: Commit**

```bash
git add pipeline/draw/constants.py pipeline/draw/face.py pipeline/render/infrastructure/render_batch.py tests/
git commit -m "refactor: one definition of EMOTION_FRAME_MAP, in draw/constants

The map was defined twice — in gen_humanoid_template.py and again as
EMOTION_FRAMES in face.py — which is the duplicated source of truth spec goal 4
forbids. Now defined once in pipeline/draw/constants.py and re-exported;
render_batch imports it from there, which also drops its last dependency on
the module about to be deleted. Sasha's renders are byte-identical.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 11: Update CHANGELOG and commit**

```
**<short-hash>** - Collapsed the two definitions of the emotion frame map into one in pipeline/draw/constants.py and repointed render_batch, removing its last dependency on gen_humanoid_template.
```

---

### Task 3: Delete the legacy branch in `assemble_characters`

**Files:**
- Modify: `pipeline/character/infrastructure/assemble_characters.py`
- Modify: `tests/test_assemble_characters.py`

**Interfaces:**
- Consumes: Task 2.
- Produces: `assemble_characters.py` with one drawing path.

**What goes.** The `else` branch added in Phase 2 Task 8, `_legacy_looks`, the
`compute_landmarks` import, the `LAYERS as _CANONICAL_LAYERS` import, the `draw_look`
import, `apply_color_overrides` if it has no other caller, `HUMANOID_SLOT_MAP`,
`BOT_SLOT_MAP`, and the bot branch (`elif gp_obj and archetype == "bot"`) — steve goes
through `_draw_engine_looks` now.

- [ ] **Step 1: Inventory the legacy branch and its helpers**

```bash
grep -n "uses_draw_engine\|_legacy_looks\|_CANONICAL_LAYERS\|_draw_look\|compute_landmarks\|HUMANOID_SLOT_MAP\|BOT_SLOT_MAP\|apply_color_overrides\|apply_signature_fx\|archetype == \"bot\"" pipeline/character/infrastructure/assemble_characters.py
```

For each name, check whether anything else uses it:

```bash
for n in HUMANOID_SLOT_MAP BOT_SLOT_MAP apply_color_overrides apply_signature_fx apply_face_materials apply_face_scale apply_skin_tone; do
  echo "=== $n"
  grep -rn "\b$n\b" --include=*.py . | grep -v ".venv" | grep -v "infrastructure/assemble_characters.py"
done
```

Anything with hits outside `assemble_characters.py` and its tests stays for now; note it and
handle it in Task 7.

- [ ] **Step 2: Write the failing test**

Append to `tests/test_assemble_characters.py`:

```python
def test_there_is_no_legacy_drawing_branch():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
           / "infrastructure" / "assemble_characters.py").read_text(
               encoding="utf-8")
    for name in ("_legacy_looks", "_CANONICAL_LAYERS", "_draw_look",
                 "compute_landmarks", "HUMANOID_SLOT_MAP", "BOT_SLOT_MAP"):
        assert name not in src, f"{name} is still present"


def test_it_does_not_import_the_legacy_modules():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
           / "infrastructure" / "assemble_characters.py").read_text(
               encoding="utf-8")
    assert "gen_humanoid_template" not in src
    assert "draw_registry" not in src
    assert "costume_pieces" not in src


def test_bots_go_through_the_draw_engine_too():
    import pathlib
    src = (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
           / "infrastructure" / "assemble_characters.py").read_text(
               encoding="utf-8")
    assert 'archetype == "bot"' not in src


def test_the_draw_engine_function_survives():
    from pipeline.character.infrastructure.assemble_characters import (
        _draw_engine_looks,
    )
    assert callable(_draw_engine_looks)
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_assemble_characters.py -v -k "legacy or bot or draw_engine"`
Expected: the first three FAIL.

- [ ] **Step 4: Delete the branch**

Replace the whole `if uses_draw_engine(cfg): ... else: ...` construct with an unconditional
call, and delete the bot branch so bots take the same path:

```python
        _draw_engine_looks(gp_obj, cfg, anatomy)
```

Delete `_legacy_looks`, `HUMANOID_SLOT_MAP`, `BOT_SLOT_MAP`, and the
`elif gp_obj and archetype == "bot":` block entirely. Keep `uses_draw_engine` for now —
Task 8 deletes it with the flag.

**`_draw_engine_looks` reads `cfg["palette"]` and `cfg["style"]`, which steve now has**
(Phase 5 Task 10), and it reads `anatomy["head_count"]`, which steve's `bot.json` archetype
supplies. But it calls `load_anatomy("humanoid", ...)` indirectly via `build_paths`, which
reads `cfg["archetype"]` — so a bot resolves against `bot.json`. Verify that rather than
assuming:

```bash
grep -n "archetype" pipeline/draw/engine.py
```

Expected: `archetype = cfg.get("archetype", "humanoid")` in `build_paths`. Good.

- [ ] **Step 5: Delete every test that patched the legacy path**

```bash
grep -n "apply_scale_to_gp_object\|_draw_look\|HUMANOID_SLOT_MAP\|BOT_SLOT_MAP\|apply_color_overrides" tests/test_assemble_characters.py
```

Delete those tests. `apply_scale_to_gp_object` is still patched in five places per the
Phase 0 audit; those patches become no-ops referencing a name that still exists until
Task 7 — remove the patch lines now, since the legacy scale step is gone.

- [ ] **Step 6: Run the tests and build all nine**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS with a lower count. Record it.

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all
```

```bash
.venv/Scripts/python.exe -c "
import glob, hashlib, json, os
base = json.load(open('renders/_phase6_baseline/hashes.json'))
bad = []
for f in sorted(glob.glob('renders/*/*.png')):
    if '_phase6_baseline' in f:
        continue
    key = f.replace(os.sep, '/')
    with open(f, 'rb') as fh:
        got = hashlib.sha256(fh.read()).hexdigest()[:16]
    if base.get(key) != got:
        bad.append(key)
print('changed:', len(bad))
for b in bad[:10]:
    print(' ', b)
"
```

Expected: `changed: 0`. **A non-zero count means the deleted branch was live for some
character** — investigate before committing. The most likely cause is a character still
carrying a stale `colors` block that `apply_color_overrides` was applying.

- [ ] **Step 7: Commit**

```bash
git add pipeline/character/infrastructure/assemble_characters.py tests/test_assemble_characters.py
git commit -m "chore: delete the legacy drawing branch from assemble_characters

One drawing path. Bots take it too, so the archetype == 'bot' branch, the two
slot maps and the legacy look-resolution chain are gone. All nine renders are
byte-identical to the Phase 6 baseline.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted the legacy drawing branch, the two slot maps and the separate bot path from assemble_characters; all nine characters now take one path and every render is byte-identical.
```

---

### Task 4: Delete `gen_humanoid_template.py`

**Files:**
- Delete: `pipeline/character/infrastructure/gen_humanoid_template.py`
- Delete: `tests/test_gen_humanoid_template.py`
- Modify: `pipeline/build_all.py`
- Modify: `CLAUDE.md` (build commands)
- Test: `tests/test_build_all.py`

**Interfaces:**
- Consumes: Tasks 2–3.
- Produces: no humanoid template step in the build at all.

**The build step goes too.** `build_all.py`'s first step generates
`library/humanoid_template.blend`, and `assemble_characters.py` loads it via
`get_template_path`. With the draw engine, a character is built from an empty Grease Pencil
object plus registry data — there is no template to load. Verify that before deleting:

- [ ] **Step 1: Check whether `assemble_characters` still loads a template**

```bash
grep -n "get_template_path\|TEMPLATE_MAP\|humanoid_template\|append\|link" pipeline/character/infrastructure/assemble_characters.py | head -30
```

If `assemble_characters` still loads `library/humanoid_template.blend`, it is loading a
template whose strokes the draw engine then draws over — which means every character carries
dead legacy geometry. Check:

```bash
.venv/Scripts/python.exe -c "
import re, pathlib
src = pathlib.Path('pipeline/character/infrastructure/assemble_characters.py').read_text(encoding='utf-8')
for m in re.finditer(r'.*template.*', src, re.IGNORECASE):
    print(m.group(0).strip())
"
```

Then confirm in Blender:

```python
import bpy
gp = bpy.data.objects["sasha"].data
for layer in gp.layers:
    f = next((fr for fr in layer.frames if fr.frame_number == 1), None)
    print(f"{layer.name:16s} {len(f.drawing.strokes) if f else 0} strokes")
```

Compare that stroke count against what the compositor produced:

```bash
.venv/Scripts/python.exe -c "
import json
from pipeline.draw.compositor import composite
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette
cfg = json.load(open('registry/characters/sasha.json', encoding='utf-8'))
specs = composite(build_paths(cfg, 'office', 'front', 'registry'), 'front',
                  cfg['style'], build_palette(cfg['palette'], cfg['style']), 6.0)
from collections import Counter
print(Counter(s.layer for s in specs))
print('total', len(specs))
"
```

If Blender shows more strokes than the compositor produced, the template's geometry is still
in the file. **Then the template load must go in this task**, replaced by creating an empty
Grease Pencil object. Write the change and a test asserting the stroke counts match
exactly — that is a real cleanup, and finding it now is the point of checking.

- [ ] **Step 2: Confirm nothing else imports the module**

```bash
grep -rn "gen_humanoid_template" --include=*.py --include=*.md --include=*.toml --include=*.ini . | grep -v ".venv"
```

Expected: only `tests/test_gen_humanoid_template.py`, `pipeline/build_all.py`, `CLAUDE.md`
and this plan set. Any other Python hit means Task 3 missed a consumer.

- [ ] **Step 3: Write the failing test**

Append to `tests/test_build_all.py`:

```python
def test_no_step_generates_a_humanoid_template():
    from pipeline.build_all import STEPS
    for name, cmd in STEPS:
        joined = " ".join(cmd)
        assert "gen_humanoid_template" not in joined, name
        assert "humanoid_template.blend" not in joined, name


def test_the_module_is_gone():
    import importlib
    import pytest as _pytest
    with _pytest.raises(ModuleNotFoundError):
        importlib.import_module(
            "pipeline.character.infrastructure.gen_humanoid_template"
        )


def test_the_build_still_has_an_assemble_and_a_render_step():
    from pipeline.build_all import STEPS
    names = [n for n, _ in STEPS]
    assert any("ssemble" in n for n in names)
    assert any("ender" in n for n in names)
```

- [ ] **Step 4: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_build_all.py -v`
Expected: the first two FAIL.

- [ ] **Step 5: Delete the module and its tests**

```bash
git rm pipeline/character/infrastructure/gen_humanoid_template.py
git rm tests/test_gen_humanoid_template.py
```

- [ ] **Step 6: Remove the build step**

In `pipeline/build_all.py`, delete the `("Humanoid template", [...])` entry from `STEPS`.
`STEPS` becomes two entries.

- [ ] **Step 7: Remove it from `CLAUDE.md`**

Delete the `gen_humanoid_template.py` line from both the individual-steps block and the
fast-rebuild block in the Build Commands section. The fast rebuild becomes:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

- [ ] **Step 8: Run the tests, build and render all nine, compare hashes**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS with a lower count.

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all
```

Re-run Task 3 Step 6's hash comparison. Expected: `changed: 0` — **unless** Step 1 found the
template was contributing geometry, in which case the renders legitimately change and the
baseline must be re-captured with a note in `docs/qa/phase-6-baseline.md` explaining that
the template's dead geometry was removed.

- [ ] **Step 9: Commit**

```bash
git add -A pipeline/ tests/ CLAUDE.md
git commit -m "chore: delete gen_humanoid_template.py

The last consumer went in Task 3. The template-generation build step goes too:
a character is now built from an empty Grease Pencil object plus registry data,
so there is no template to load.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted gen_humanoid_template.py and the template-generation build step; a character is built from registry data and an empty Grease Pencil object.
```

---

### Task 5: Delete the bot and mech templates

**Files:**
- Delete: `pipeline/character/infrastructure/gen_bot_template.py`
- Delete: `pipeline/character/infrastructure/gen_heavy_mech_template.py`
- Delete: `tests/test_gen_heavy_mech_template.py`
- Modify: `pipeline/character/domain/character_schema.py` (the `heavy_mech` enum, if unused)

**Interfaces:**
- Consumes: Task 4.
- Produces: no template generators at all.

**Check `heavy_mech` first.** `character_schema.VALID_BOT_CLASSES` includes `heavy_mech`,
and `gen_heavy_mech_template.py` exists — but no registry character may declare it. Verify
before deciding whether the enum value goes too.

- [ ] **Step 1: Check whether any character is a heavy mech**

```bash
.venv/Scripts/python.exe -c "
import json, glob
for f in sorted(glob.glob('registry/characters/*.json')):
    cfg = json.load(open(f, encoding='utf-8'))
    bc = cfg.get('gen', {}).get('bot_class')
    if bc:
        print(f.split('/')[-1][:-5], bc)
"
grep -rn "heavy_mech\|gen_bot_template\|gen_heavy_mech" --include=*.py --include=*.json --include=*.md . | grep -v ".venv"
```

If no character declares `heavy_mech`, the value and its template are both dead. If one does,
**stop and reconsider**: that character needs a bot archetype migration like steve's, which
belongs in Phase 5, not here.

- [ ] **Step 2: Write the failing test**

Append to `tests/test_character_schema.py`:

```python
def test_no_template_generator_modules_remain():
    import importlib
    import pytest as _pytest
    for name in ("gen_bot_template", "gen_heavy_mech_template"):
        with _pytest.raises(ModuleNotFoundError):
            importlib.import_module(
                f"pipeline.character.infrastructure.{name}"
            )


def test_every_declared_bot_class_has_a_character_using_it():
    import glob
    import json
    from pipeline.character.domain.character_schema import VALID_BOT_CLASSES
    declared = set()
    for f in sorted(glob.glob("registry/characters/*.json")):
        cfg = json.loads(open(f, encoding="utf-8").read())
        bc = cfg.get("gen", {}).get("bot_class")
        if bc:
            declared.add(bc)
    unused = VALID_BOT_CLASSES - declared
    assert not unused, (
        f"these bot classes are in the enum but no character uses them: "
        f"{sorted(unused)}"
    )
```

- [ ] **Step 3: Run it to verify it fails, then delete**

Run: `.venv\Scripts\python.exe -m pytest tests/test_character_schema.py -v -k "template or bot_class"`
Expected: both FAIL.

```bash
git rm pipeline/character/infrastructure/gen_bot_template.py
git rm pipeline/character/infrastructure/gen_heavy_mech_template.py
git rm tests/test_gen_heavy_mech_template.py
```

Then in `pipeline/character/domain/character_schema.py`, reduce:

```python
VALID_BOT_CLASSES = {"companion"}
```

and delete `VALID_DISPLAY_TYPES`'s `industrial_lock` entry if no character uses it — check
the same way.

- [ ] **Step 4: Run the tests, build, compare hashes**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters --character steve
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character steve
```

Re-run the hash comparison for steve. Expected: unchanged.

- [ ] **Step 5: Commit, then update CHANGELOG**

```bash
git add -A pipeline/ tests/
git commit -m "chore: delete the bot and heavy-mech template generators

steve renders through the draw engine since Phase 5, and no registry character
declares bot_class heavy_mech, so both generators and the unused enum value
are dead. A test now asserts every declared bot class has a character using it.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Deleted gen_bot_template.py and gen_heavy_mech_template.py plus the unused heavy_mech bot class, and added a test asserting every enum value has a character using it.
```

---

### Task 6: Delete the costume path, `draw_registry` and `gen_costume_library`

**Files:**
- Delete: `pipeline/costume/infrastructure/costume_pieces.py`
- Delete: `pipeline/costume/infrastructure/bot_pieces.py`
- Delete: `pipeline/costume/infrastructure/gen_costume_library.py`
- Delete: `pipeline/costume/domain/base.py`
- Delete: `pipeline/gp/application/draw_registry.py`
- Delete: `tests/test_costume_pieces.py`, `test_parametric_pieces.py`, `test_piece_primitives.py`, `test_draw_registry.py`, `test_costume_domain.py`
- Modify: `pipeline/costume/__init__.py` and its subpackage `__init__.py` files

**Interfaces:**
- Consumes: Tasks 3–5.
- Produces: no costume Python at all. Garments are entirely `registry/wardrobe/`.

**This is the largest single deletion** — about 1,900 lines across five modules, including
both of spec §4.2's "two competing costume systems".

- [ ] **Step 1: Confirm nothing reachable imports any of them**

```bash
for m in costume_pieces bot_pieces gen_costume_library draw_registry CostumePiece DRAW_REGISTRY draw_look; do
  echo "=== $m"
  grep -rn "\b$m\b" --include=*.py . | grep -v ".venv" | grep -v "^./pipeline/costume/" | grep -v "^./pipeline/gp/application/draw_registry.py" | grep -v "^./tests/test_costume" | grep -v "^./tests/test_parametric" | grep -v "^./tests/test_piece" | grep -v "^./tests/test_draw_registry"
done
```

Expected: no output. Any hit is a live consumer.

Also check the curve helper that `costume_pieces.py:4` imports from `gp_utils` — deleting
the costume module may leave `add_polyline_stroke` with no callers:

```bash
for f in add_polyline_stroke add_rect_stroke bezier_oval bezier_oval_side darken lighten _get_fill_color; do
  echo "=== $f"
  grep -rn "\b$f\b" --include=*.py . | grep -v ".venv"
done
```

Note which become unused; Task 7 handles them.

- [ ] **Step 2: Write the failing test**

Create `tests/test_no_legacy_costume_path.py`:

```python
import importlib
import pathlib

import pytest

ROOT = pathlib.Path(__file__).parent.parent

GONE = (
    "pipeline.costume.infrastructure.costume_pieces",
    "pipeline.costume.infrastructure.bot_pieces",
    "pipeline.costume.infrastructure.gen_costume_library",
    "pipeline.costume.domain.base",
    "pipeline.gp.application.draw_registry",
)


@pytest.mark.parametrize("module", GONE)
def test_the_module_is_gone(module):
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(module)


def test_no_python_file_mentions_the_legacy_costume_path():
    offenders = []
    for path in ROOT.joinpath("pipeline").rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for name in ("costume_pieces", "bot_pieces", "draw_registry",
                     "DRAW_REGISTRY", "draw_look", "CostumePiece"):
            if name in text:
                offenders.append(f"{path.relative_to(ROOT)}: {name}")
    assert not offenders, offenders


def test_garments_are_registry_only():
    wardrobe = sorted(p.stem for p in
                      ROOT.joinpath("registry", "wardrobe").glob("*.json"))
    assert wardrobe, "no wardrobe files"
    pieces = set()
    import json
    for path in ROOT.joinpath("registry", "characters").glob("*.json"):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        for look in cfg.get("looks", {}).values():
            for entry in look.get("pieces", []):
                pieces.add(entry if isinstance(entry, str) else entry["type"])
    missing = sorted(pieces - set(wardrobe))
    assert not missing, (
        f"these pieces are named by a look but have no wardrobe file: {missing}"
    )
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_no_legacy_costume_path.py -v`
Expected: the five module tests FAIL; `test_garments_are_registry_only` should PASS (Phase 5
created every needed wardrobe file). If it fails, a look names a piece with no wardrobe
file — Phase 5 is incomplete for that character.

- [ ] **Step 4: Delete them**

```bash
git rm pipeline/costume/infrastructure/costume_pieces.py
git rm pipeline/costume/infrastructure/bot_pieces.py
git rm pipeline/costume/infrastructure/gen_costume_library.py
git rm pipeline/costume/domain/base.py
git rm pipeline/gp/application/draw_registry.py
git rm tests/test_costume_pieces.py tests/test_parametric_pieces.py tests/test_piece_primitives.py tests/test_draw_registry.py tests/test_costume_domain.py
```

- [ ] **Step 5: Decide the fate of the empty `pipeline/costume/` package**

```bash
find pipeline/costume -name "*.py" | xargs wc -l
```

If only `__init__.py` files remain, the whole bounded context is empty. Delete it:

```bash
git rm -r pipeline/costume
```

Then check nothing imported the package itself:

```bash
grep -rn "pipeline.costume" --include=*.py . | grep -v ".venv"
```

Expected: no output. The debt ratchet's reachability test would have flagged an empty package
as unreachable anyway.

Do the same check for `pipeline/gp/application/` — if `draw_registry.py` was its only
module, the `application` layer is now an empty directory.

- [ ] **Step 6: Run the tests, build all nine, compare hashes**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS with a substantially lower count. Record the reduction.

Run: `.venv\Scripts\python.exe -m pytest tests/test_debt_ratchet.py -v`
Expected: 3 passed. If `test_every_module_is_reachable` now reports an orphan, an
`__init__.py` was left behind with nothing under it.

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all
```

Re-run the hash comparison. Expected: `changed: 0`.

- [ ] **Step 7: Commit**

```bash
git add -A pipeline/ tests/
git commit -m "chore: delete the costume Python, both systems

Spec 4.2's 'two competing costume systems' — the hardcoded draw_office_*
path and the StrokeSpec + DRAW_REGISTRY path — plus bot_pieces,
gen_costume_library and the unimplemented CostumePiece ABC. Garments are
registry/wardrobe/ only, and a test asserts every piece a look names has a
wardrobe file. All nine renders are byte-identical.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 8: Update CHANGELOG and commit**

```
**<short-hash>** - Deleted both competing costume systems (~1,900 lines across costume_pieces, bot_pieces, gen_costume_library, the CostumePiece ABC and draw_registry); garments are registry JSON only.
```

---

### Task 7: Delete `compute_landmarks`, `apply_scale_to_gp_object` and `registry/materials.json`

**Files:**
- Delete: `pipeline/character/domain/body/geometry.py`
- Delete: `registry/materials.json`
- Delete: `tests/test_compute_landmarks.py`, `tests/test_body_geometry.py`
- Modify: `pipeline/gp/infrastructure/stroke_variants.py`
- Modify: `pipeline/gp/infrastructure/gp_utils.py` (unused helpers found in Task 6 Step 1)
- Modify: `tests/test_draw_skeleton.py` (the cross-check test against `compute_landmarks`)

**Interfaces:**
- Consumes: Tasks 3–6.
- Produces: the last three items on spec §4.4's debt inventory gone.

**The cross-check test must go with it.** Phase 1 Task 5 Step 5 added
`test_agrees_with_the_legacy_landmark_solver_on_shared_landmarks`, comparing
`solve_skeleton` against `compute_landmarks`, and noted "This test is deleted in Phase 6
along with `compute_landmarks`". That is now.

- [ ] **Step 1: Confirm no callers remain**

```bash
for n in compute_landmarks BodyGeometry apply_scale_to_gp_object materials.json TORSO_HW_S ARM_W NECK_HW WAIST_HW HIP_HW LEG_HW; do
  echo "=== $n"
  grep -rn "\b$n\b" --include=*.py --include=*.json --include=*.md . | grep -v ".venv" | grep -v "docs/superpowers" | grep -v ".superpowers/"
done
```

Expected hits: only the definitions themselves and their tests. `TORSO_HW_S` and friends were
copied into `registry/anatomy/humanoid.json` in Phase 1 Task 4 and into `sasha.json` in
Phase 5 Task 2, so the Python constants are now a third copy — exactly the duplicated source
of truth spec goal 4 forbids.

- [ ] **Step 2: Write the failing test**

Create `tests/test_no_legacy_geometry.py`:

```python
import importlib
import pathlib

import pytest

ROOT = pathlib.Path(__file__).parent.parent


def test_the_landmark_solver_is_gone():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("pipeline.character.domain.body.geometry")


def test_the_scale_helper_is_gone():
    import pipeline.gp.infrastructure.stroke_variants as sv
    assert not hasattr(sv, "apply_scale_to_gp_object")


def test_the_global_material_table_is_gone():
    assert not (ROOT / "registry" / "materials.json").exists()


def test_no_module_references_the_landmark_solver():
    offenders = []
    for path in ROOT.joinpath("pipeline").rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for name in ("compute_landmarks", "BodyGeometry",
                     "apply_scale_to_gp_object", "materials.json"):
            if name in text:
                offenders.append(f"{path.relative_to(ROOT)}: {name}")
    assert not offenders, offenders


def test_proportion_constants_have_exactly_one_home():
    offenders = []
    for path in ROOT.joinpath("pipeline").rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for name in ("TORSO_HW_S", "WAIST_HW", "HIP_HW", "LEG_HW",
                     "NECK_HW", "ARM_W"):
            if name in text:
                offenders.append(f"{path.relative_to(ROOT)}: {name}")
    assert not offenders, (
        f"measured proportions belong in registry JSON only, not Python: "
        f"{offenders}"
    )


def test_the_skeleton_no_longer_cross_checks_the_deleted_solver():
    src = (ROOT / "tests" / "test_draw_skeleton.py").read_text(encoding="utf-8")
    assert "compute_landmarks" not in src


def test_every_material_comes_from_a_character_palette():
    import json
    from pipeline.draw.constants import ROLES
    from pipeline.draw.palette import build_palette
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        assert set(build_palette(cfg["palette"], cfg["style"])) == ROLES, path.stem
```

- [ ] **Step 3: Run it to verify it fails, then delete**

Run: `.venv\Scripts\python.exe -m pytest tests/test_no_legacy_geometry.py -v`
Expected: the first six FAIL; the last PASSES.

```bash
git rm pipeline/character/domain/body/geometry.py
git rm registry/materials.json
git rm tests/test_compute_landmarks.py tests/test_body_geometry.py
```

Delete `apply_scale_to_gp_object` from `pipeline/gp/infrastructure/stroke_variants.py`
(line 45 onward), and delete
`test_agrees_with_the_legacy_landmark_solver_on_shared_landmarks` from
`tests/test_draw_skeleton.py`.

If `pipeline/character/domain/body/` is now empty but for `__init__.py`, delete the
directory.

- [ ] **Step 4: Delete the `gp_utils` helpers Task 6 left unused**

From Task 6 Step 1's list, delete every helper with no remaining caller. Likely
`add_polyline_stroke`, `add_rect_stroke`, `bezier_oval_side`, `darken` and `lighten` — but
**verify each** rather than deleting the list:

```bash
for f in add_polyline_stroke add_rect_stroke bezier_oval bezier_oval_side darken lighten; do
  n=$(grep -rn "\b$f\b" --include=*.py pipeline/ tests/ scripts/ | grep -v "def $f" | wc -l)
  echo "$f: $n remaining references"
done
```

Delete only those at 0. Delete their tests in the same commit.

- [ ] **Step 5: Run everything, build, compare hashes**

Run: `.venv\Scripts\python.exe -m pytest tests/ -q`
Expected: PASS.

Run: `.venv\Scripts\python.exe -m pytest tests/test_debt_ratchet.py -v`
Expected: 3 passed.

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all
```

Re-run the hash comparison. Expected: `changed: 0`.

- [ ] **Step 6: Commit, then update CHANGELOG**

```bash
git add -A pipeline/ registry/ tests/
git commit -m "chore: delete compute_landmarks, the Z-scale helper and materials.json

The 2D landmark solver with its fifteen denormalised width scalars, the
post-hoc apply_scale_to_gp_object that made all nine characters one stretched
5-head template, and the global material table that gave them all the same
navy suit. The measured proportion constants now live in registry JSON only,
asserted by a test. Deferred here from Phase 0 because the legacy path needed
them until Phase 5 finished.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Deleted compute_landmarks, apply_scale_to_gp_object and registry/materials.json, leaving the measured proportions with exactly one home in registry JSON.
```

---

### Task 8: Delete the `"engine"` flag

**Files:**
- Modify: all nine `registry/characters/*.json`
- Modify: `registry/schemas/character.schema.json`
- Modify: `pipeline/character/infrastructure/assemble_characters.py`
- Modify: `pipeline/character/domain/character_schema.py`
- Modify: `tests/test_character_migration.py`, `test_draw_invariants.py`, `test_assemble_characters.py`, `test_draw_palette.py`

**Interfaces:**
- Consumes: Tasks 3–7.
- Produces: no flag. Spec §11: "The flag is a **migration counter, not a feature** — the
  final character commit deletes it."

**Every test that filters on the flag must be rewritten**, not just have the filter removed.
`_migrated()` in `tests/test_character_migration.py` and `_draw_characters()` in
`tests/test_draw_invariants.py` both select by `engine == "draw"`. With the flag gone they
must select **all nine**, which strengthens every gate they feed.

- [ ] **Step 1: Find every reader of the flag**

```bash
grep -rn "\"engine\"\|'engine'\|uses_draw_engine\|engine ==" --include=*.py --include=*.json . | grep -v ".venv" | grep -v "docs/superpowers"
```

- [ ] **Step 2: Write the failing test**

Create `tests/test_no_engine_flag.py`:

```python
import json
import pathlib

ROOT = pathlib.Path(__file__).parent.parent


def test_no_character_file_carries_an_engine_key():
    offenders = []
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        if "engine" in json.loads(path.read_text(encoding="utf-8")):
            offenders.append(path.stem)
    assert not offenders, (
        f"the engine flag is a migration counter and the migration is done: "
        f"{offenders}"
    )


def test_the_schema_does_not_define_an_engine_property():
    schema = json.loads(
        (ROOT / "registry" / "schemas" / "character.schema.json").read_text(
            encoding="utf-8")
    )
    assert "engine" not in schema["properties"]


def test_no_python_module_reads_the_flag():
    offenders = []
    for path in ROOT.joinpath("pipeline").rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for name in ('"engine"', "'engine'", "uses_draw_engine"):
            if name in text:
                offenders.append(f"{path.relative_to(ROOT)}: {name}")
    assert not offenders, offenders


def test_no_test_filters_characters_by_engine():
    offenders = []
    for path in ROOT.joinpath("tests").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        if 'engine") == "draw"' in text or "engine'] == 'draw'" in text:
            offenders.append(path.name)
    assert not offenders, (
        f"these tests still filter by the deleted flag, so they would silently "
        f"test nothing: {offenders}"
    )


def test_every_gate_now_covers_all_nine_characters():
    from tests.test_character_migration import ALL_NINE, _migrated
    assert sorted(_migrated()) == sorted(ALL_NINE)
```

- [ ] **Step 3: Run it to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_no_engine_flag.py -v`
Expected: all five FAIL.

- [ ] **Step 4: Remove the key from all nine files**

```bash
.venv/Scripts/python.exe -c "
import json, glob
for f in sorted(glob.glob('registry/characters/*.json')):
    with open(f, encoding='utf-8') as fh:
        cfg = json.load(fh)
    if cfg.pop('engine', None) is None:
        continue
    with open(f, 'w', encoding='utf-8') as fh:
        json.dump(cfg, fh, indent=2)
        fh.write('\n')
    print('removed from', f)
"
git diff --stat registry/characters/
```

Expected: nine files changed, one line removed from each. Check one diff by eye to confirm
nothing else moved.

- [ ] **Step 5: Remove it from the schema and the Python**

In `registry/schemas/character.schema.json`, delete the `"engine"` property. Since
`additionalProperties` is `false`, a file still carrying the key now fails validation — which
is the guard that stops it creeping back.

In `pipeline/character/infrastructure/assemble_characters.py`, delete `uses_draw_engine`.

In `pipeline/character/domain/character_schema.py`, `_validate_humanoid` currently branches
on the flag. Collapse it to delegate unconditionally:

```python
def validate_character(name: str, cfg: dict) -> None:
    from pipeline.draw.schema import validate
    validate("character", cfg, name)
```

and delete `_validate_humanoid`, `_validate_humanoid_new`, `_validate_bot` and every
`VALID_*` set they used, **unless** something else reads them:

```bash
for n in VALID_BUILDS VALID_HAIR_STYLES VALID_SILHOUETTES VALID_ACCESSORY_TYPES VALID_ATTACH_POINTS VALID_FX_TYPES VALID_BOT_CLASSES VALID_LOCOMOTION VALID_DISPLAY_TYPES VALID_ANTENNA_STYLES; do
  echo "=== $n"
  grep -rn "\b$n\b" --include=*.py . | grep -v ".venv" | grep -v "domain/character_schema.py"
done
```

Anything with a hit outside `character_schema.py` stays, and its values move into the JSON
Schema's enums so there is one vocabulary. Spec §6.4: "The three existing validation
vocabularies collapse into one." This is the last of the three.

- [ ] **Step 6: Rewrite the two test selectors**

In `tests/test_character_migration.py`:

```python
def _migrated():
    return list(ALL_NINE)
```

Keep the function name — every test uses it, and renaming it is churn. But add a comment,
since the WHY is not obvious:

```python
def _migrated():
    # The engine flag is gone: every character renders through the draw engine,
    # so every gate below covers all nine.
    return list(ALL_NINE)
```

In `tests/test_draw_invariants.py`, change `_draw_characters()` the same way: return every
character, dropping the `engine` check.

In `tests/test_draw_palette.py`, delete `test_sasha_is_flagged_for_the_draw_engine` and
`test_no_character_file_still_uses_a_faction_palette_string`'s flag condition — the latter
becomes an unconditional assertion that no palette is a string.

In `tests/test_assemble_characters.py`, delete the three `uses_draw_engine` tests.

- [ ] **Step 7: Run everything, build, compare hashes**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v`
Expected: PASS. The invariant and migration gates now run against all nine, so the count
goes **up**, not down. Record it.

```powershell
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters library characters
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --all
```

Re-run the hash comparison. Expected: `changed: 0`.

- [ ] **Step 8: Commit, then update CHANGELOG**

```bash
git add -A registry/ pipeline/ tests/
git commit -m "chore: delete the engine flag and the last validation vocabulary

The flag was a migration counter and the migration is done. Because
additionalProperties is false, a file carrying it now fails validation, which
is what stops it creeping back. The two test selectors that filtered on it now
return all nine characters, so every Tier A and migration gate covers the
whole cast rather than a subset. character_schema delegates entirely to the
JSON Schema, collapsing the last of spec 6.4's three vocabularies.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Deleted the engine migration flag and the last hand-written validation vocabulary; every Tier A and migration gate now covers all nine characters instead of a filtered subset.
```

---

### Task 9: Final verification against the Task 1 baseline

**Files:**
- Modify: `docs/qa/phase-6-baseline.md`
- Create: `docs/qa/phase-6-result.md`

**Interfaces:**
- Consumes: Tasks 1–8.
- Produces: the evidence that ~3,700 lines came out and nothing changed.

- [ ] **Step 1: Compare every render hash**

```bash
.venv/Scripts/python.exe -c "
import glob, hashlib, json, os
base = json.load(open('renders/_phase6_baseline/hashes.json'))
now = {}
for f in sorted(glob.glob('renders/*/*.png')):
    if '_phase6_baseline' in f:
        continue
    with open(f, 'rb') as fh:
        now[f.replace(os.sep, '/')] = hashlib.sha256(fh.read()).hexdigest()[:16]
missing = sorted(set(base) - set(now))
added   = sorted(set(now) - set(base))
changed = sorted(k for k in set(base) & set(now) if base[k] != now[k])
print(f'baseline {len(base)} renders, now {len(now)}')
print(f'missing  {len(missing)}'); [print('  -', k) for k in missing[:10]]
print(f'added    {len(added)}');   [print('  +', k) for k in added[:10]]
print(f'changed  {len(changed)}'); [print('  ~', k) for k in changed[:10]]
"
```

Expected: `missing 0`, `added 0`, `changed 0`.

A **missing** render means a character or a pass stopped being produced — a real regression.
A **changed** render means a deletion removed live geometry. Either way, find the deletion
responsible with `git bisect` over this phase's commits before proceeding.

- [ ] **Step 2: Measure what came out**

```bash
git diff --stat <Task-1-commit>..HEAD -- pipeline/ registry/ tests/ | tail -3
.venv/Scripts/python.exe -c "
import glob
print('pipeline modules:', len([f for f in glob.glob('pipeline/**/*.py', recursive=True) if '__pycache__' not in f]))
total = sum(len(open(f, encoding='utf-8').read().splitlines())
            for f in glob.glob('pipeline/**/*.py', recursive=True)
            if '__pycache__' not in f)
print('pipeline lines:', total)
print('registry JSON files:', len(glob.glob('registry/**/*.json', recursive=True)))
"
.venv/Scripts/python.exe -m pytest tests/ -q 2>&1 | tail -3
```

- [ ] **Step 3: Confirm every spec §4.4 debt item is gone**

```bash
.venv/Scripts/python.exe -c "
import os
gone = [
    'pipeline/uv_tools.py', 'pipeline/greebling.py', 'pipeline/boolean_tools.py',
    'pipeline/modeling_operators.py', 'pipeline/test_headless_fill.py',
    'pipeline/assemble_characters.py', 'pipeline/gen_humanoid_template.py',
    'pipeline/render_batch.py', 'pipeline/render_scenes.py',
    'pipeline/shot_expander.py',
    'pipeline/character/infrastructure/gen_humanoid_template.py',
    'pipeline/character/infrastructure/gen_bot_template.py',
    'pipeline/character/infrastructure/gen_heavy_mech_template.py',
    'pipeline/character/domain/body/geometry.py',
    'pipeline/costume/infrastructure/costume_pieces.py',
    'pipeline/costume/infrastructure/bot_pieces.py',
    'pipeline/costume/infrastructure/gen_costume_library.py',
    'pipeline/costume/domain/base.py',
    'pipeline/gp/application/draw_registry.py',
    'registry/materials.json',
    'pytest_output.txt', 'test_output.log', 'test_output.txt',
]
still = [p for p in gone if os.path.exists(p)]
print('still present:', still or 'none — every spec 4.4 item is gone')
"
```

Expected: `none — every spec 4.4 item is gone`.

- [ ] **Step 4: Confirm the four goals of spec §2**

```bash
echo "=== goal 2: registry-driven. Any drawing constant left in Python?"
grep -rn "0\.665\|0\.456\|0\.606\|#1A3466\|#C49D6C\|GP\.Suit\"\|GP\.Skin\"" --include=*.py pipeline/ | grep -v "compositor.py" | grep -v "constants.py"

echo "=== goal 3: mechanically identical"
.venv/Scripts/python.exe -m pytest tests/test_draw_invariants.py -q 2>&1 | tail -2

echo "=== goal 4: no shim, no dead branch, no duplicated truth"
.venv/Scripts/python.exe -m pytest tests/test_debt_ratchet.py tests/test_no_legacy_costume_path.py tests/test_no_legacy_geometry.py tests/test_no_engine_flag.py -q 2>&1 | tail -2
```

Expected: no drawing constants outside `compositor.py` and `constants.py`, and all four test
files passing.

Goal 1 — on-model fidelity — is the Tier B and Tier C evidence in each phase's iteration log,
not a command.

- [ ] **Step 5: Write `docs/qa/phase-6-result.md`**

```markdown
# Phase 6 — Result

## Renders unchanged

| Check | Baseline | After | Result |
|---|---|---|---|
| Render count | <fill> | <fill> | <fill> |
| Missing | — | <fill> | <fill> |
| Added | — | <fill> | <fill> |
| Changed hashes | — | <fill> | <fill> |

Every deletion in this phase was verified against `renders/_phase6_baseline/hashes.json`.

## What came out

| Measure | Before Phase 6 | After |
|---|---|---|
| `pipeline/` modules | <fill> | <fill> |
| `pipeline/` lines | <fill> | <fill> |
| `registry/` JSON files | <fill> | <fill> |
| Tests passing | <fill> | <fill> |

Total lines deleted across Phase 6: **<fill>**

## Spec §4.4 debt inventory

<fill: the output of Task 9 Step 3.>

## Spec §2 goals

| Goal | Evidence |
|---|---|
| 1 — on-model flat-shade fidelity | Tier B and Tier C logs per character in `docs/qa/migration-*.md` and the sasha logs from Phases 2-4 |
| 2 — fully registry-driven | <fill: the grep result — any drawing constant left in Python> |
| 3 — mechanically identical | `tests/test_draw_invariants.py`: <fill> passing |
| 4 — debt removed as the work proceeded | `test_debt_ratchet.py`, `test_no_legacy_costume_path.py`, `test_no_legacy_geometry.py`, `test_no_engine_flag.py`: <fill> passing |

## Open items carried forward

<fill: anything deliberately left, with the reason. Candidates: the gazu wheel and the
Kitsu integration (Phase 4 production tooling, never started); `registry/render/` and
`registry/scenes/` untouched by this project; the stray `characters/hacker/` directory;
`animations_registry.json`, `layouts_registry.json`, `shots_registry.json` and
`render_profiles.json` at the repo root, which duplicate files under `registry/`. "None" if
none.>
```

Fill every `<fill>`.

- [ ] **Step 6: Commit**

```bash
git add docs/qa/phase-6-result.md docs/qa/phase-6-baseline.md
git commit -m "docs: Phase 6 result — every render byte-identical

<fill: lines deleted, tests passing, and confirmation that all four spec goals
have evidence behind them.>

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

- [ ] **Step 7: Update CHANGELOG and commit**

```
**<short-hash>** - Phase 6 verification: <fill> lines deleted with every one of <fill> renders byte-identical to the pre-deletion baseline.
```

---

### Task 10: Documentation and the phase result

**Files:**
- Modify: `CLAUDE.md`
- Modify: `.claude/skills/*/SKILL.md` (any remaining reference to a deleted module)
- Modify: `docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md`

**Interfaces:**
- Consumes: Tasks 1–9.
- Produces: documentation with no reference to a module that no longer exists. Spec §2
  goal 4: stale documentation is debt.

- [ ] **Step 1: Find every stale reference**

```bash
grep -rn "gen_humanoid_template\|costume_pieces\|draw_registry\|compute_landmarks\|materials.json\|bot_pieces\|gen_costume_library\|apply_scale_to_gp_object\|gen_bot_template\|heavy_mech" CLAUDE.md .claude/skills/ README.md vision.md 2>/dev/null
```

Every hit is a reference to something deleted. Fix each.

- [ ] **Step 2: Update `CLAUDE.md`'s Architecture section**

Replace the Key files list with what actually exists:

```markdown
**Key files:**
- `registry/characters/<name>.json` — per-character visual identity: palette, style, anatomy
  overrides, face, hair, accessories, FX, looks
- `registry/anatomy/<archetype>.json` — shared mechanical constants: segment fractions,
  neutral girth defaults, primitive defaults
- `registry/wardrobe/<piece>.json` — garments as primitive stacks
- `registry/bodyparts/<part>.json` — body parts as primitive stacks
- `registry/features/<feature>.json` — face features as primitive stacks
- `registry/faces/default.json` — the documented emotion default
- `registry/schemas/*.schema.json` — JSON Schema per file type, enforced in tests and at
  build time
- `pipeline/draw/` — the draw engine: `skeleton.py`, `primitives/`, `engine.py`,
  `compositor.py`, `palette.py`, `face.py`, `occlusion.py`, `schema.py`. Only `adapter.py`
  imports bpy
- `pipeline/character/infrastructure/assemble_characters.py` — builds a character .blend
- `pipeline/qa/reference_metrics.py` — Tier B metrics
- `pipeline/scene/application/shot_expander.py` — expands shot templates (pure Python)
- `pipeline/__init__.py` — operator registration (follow the `_classes` tuple pattern)
- `tests/conftest.py` — bpy mock fixtures
- `tests/golden/draw/` — golden `Path` lists per character per view and per emotion
```

- [ ] **Step 3: Update `CLAUDE.md`'s Phase Status**

```markdown
## Phase Status

- **Phase 1** ✅ — Python operators + registry (complete)
- **Phase 2** ✅ — Procedural Grease Pencil character generation (complete)
- **Phase 2.5** ✅ — Primitive draw engine: all nine characters registry-driven across three
  views and six emotions; the legacy drawing path deleted
  ([plans](docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md))
- **Phase 3** ⏳ — Scene assembly + animation loops (scene assembly done;
  `gen_animation_clips.py` remaining)
- **Phase 4** ⏳ — Production tooling: Kitsu, camera rigs, video export (not started; the
  `gazu` wheel is not bundled — see `pipeline/scene/infrastructure/kitsu.py`)
```

- [ ] **Step 4: Update `CLAUDE.md`'s quality-loop section**

The Critical Agent Expectations reference the parameter adjustment table in the workflow
doc. Check it still exists and still names live parameters:

```bash
ls docs/workflows/character_build_workflow.md 2>/dev/null && grep -n "head_count\|build\|accessories\|gen_humanoid" docs/workflows/character_build_workflow.md | head -20
```

If that file names deleted parameters — `build` as a template switch, or `head_count` as a Z
scale — correct it to the registry parameters that now exist. If it does not exist, correct
the CLAUDE.md reference to point at the parameter tables in the phase plans instead.

Also update the Visual Analysis Checklist's fix routing, which still says things like
"Increase `head_count` by 0.25-0.5, or try a different `build` variant":

```markdown
**Silhouettes** (front/side/quarter):
- Readability, shape language, distinctiveness
- **Reference check**: does the silhouette match the reference shape?
- **If avg < 7.0**: adjust `anatomy.girths.<joint>` widths, or `anatomy.head_count`, in
  `registry/characters/<name>.json`. Depth girths only affect side and quarter.

**Turnarounds** (front/side/quarter):
- Proportions, line weight, colour blocking, composition
- **Reference check**: do proportions and equipment match the reference?
- **If avg < 7.0**: `anatomy.widths`, `anatomy.segments` overrides, or the relevant
  `registry/wardrobe/<piece>.json`

**Emotions** (neutral/angry/stressed/happy/focused/defeated):
- Expression clarity, pose support, emotional range
- **Reference check**: does personality match the character spec?
- **If avg < 7.0**: `emotions.<name>` transform magnitudes, or `face.brows` / `face.eyes`
  for the resting face

**Technical** (all renders):
- Stroke quality, artifacts, intersections, material behaviour
- **If avg < 8.0**: raise `segments` / `subdivisions` in `anatomy.primitive_defaults`; a
  genuine pipeline bug means a failing test in `tests/test_draw_invariants.py`
```

- [ ] **Step 5: Fix the skill documents**

For each hit from Step 1 in `.claude/skills/`, replace the reference with the live
equivalent. The likely ones:

- `gp-character-build/SKILL.md` — the build command sequence and the routing table
- `gp-character-design/SKILL.md` — `head_count` and `build` as template switches
- `character-registry/SKILL.md` — this documents the **old** character JSON schema in full,
  and is now substantially wrong. Rewrite its schema section against
  `registry/schemas/character.schema.json`, which is the authority.
- `gp-material-setup/SKILL.md` — any remaining `materials.json` reference

`character-registry/SKILL.md` is the largest job here. Its description promises "full JSON
schema, parameter semantics, required vs optional fields" — all of which changed. Rewrite it
rather than patching it, and point it at the schema files as the source of truth so it cannot
drift again the same way.

- [ ] **Step 6: Verify no stale reference remains**

```bash
grep -rn "gen_humanoid_template\|costume_pieces\|draw_registry\|compute_landmarks\|materials.json\|bot_pieces\|gen_costume_library\|apply_scale_to_gp_object" CLAUDE.md .claude/skills/ README.md vision.md 2>/dev/null
```

Expected: no output.

```bash
.venv/Scripts/python.exe -c "
import glob, pathlib, re
docs = ['CLAUDE.md'] + glob.glob('.claude/skills/*/SKILL.md')
missing = []
for d in docs:
    for m in re.finditer(r'\`(pipeline/[\w/]+\.py|registry/[\w/]+\.json)\`', pathlib.Path(d).read_text(encoding='utf-8')):
        p = m.group(1)
        if '<' in p or '*' in p:
            continue
        if not pathlib.Path(p).exists():
            missing.append(f'{d}: {p}')
print('\n'.join(missing) if missing else 'every referenced path exists')
"
```

Expected: `every referenced path exists`.

- [ ] **Step 7: Mark Phase 6 and the project done in the overview**

Change the Phase 6 row's Status to
`✅ Done — <N> lines deleted, <M> tests pass, every render byte-identical`, and add at the
top of the phase table:

```markdown
**Project complete.** All six phases landed. Result:
[`docs/qa/phase-6-result.md`](../../qa/phase-6-result.md).
```

- [ ] **Step 8: Run the full suite one final time**

Run: `.venv\Scripts\python.exe -m pytest tests/ -v`
Expected: PASS, zero failures, zero errors, zero skips, zero xfails.

```bash
.venv/Scripts/python.exe -m pytest tests/test_debt_ratchet.py -v
```

Expected: 3 passed.

- [ ] **Step 9: Verify in the Blender GUI**

Per CLAUDE.md's seventh Critical Agent Expectation, open two final files and confirm before
reporting success:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/sasha/sasha.blend
```

Confirm: eleven layers in order, fourteen `GP.*` materials, frames 1/10/20 for the three
views, frames 1–6 for the emotions, and no stray geometry.

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" characters/steve/steve.blend
```

Confirm the same eleven layers on a bot, with `body_*` carrying chassis.

- [ ] **Step 10: Commit, then update CHANGELOG**

```bash
git add CLAUDE.md .claude/skills/ docs/
git commit -m "docs: reconcile CLAUDE.md and the skills with the final architecture

Every reference to a deleted module removed, the architecture and phase status
updated, the visual-analysis checklist routed at the registry parameters that
now exist, and character-registry/SKILL.md rewritten against
registry/schemas/character.schema.json so it cannot drift the same way again.
A check asserts every path either doc names exists on disk.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

```
**<short-hash>** - Primitive draw engine complete: all nine characters registry-driven across three views and six emotions, the legacy path and ~3,700 lines deleted with every render byte-identical, and CLAUDE.md plus the skill docs reconciled with the result.
```

---

## Phase exit criteria

All must hold for the project to be complete.

- [ ] `.venv\Scripts\python.exe -m pytest tests/ -v` — all pass, no skips, no xfails, no
      errors
- [ ] Every render byte-identical to `renders/_phase6_baseline/hashes.json`: 0 missing,
      0 added, 0 changed
- [ ] Every item on spec §4.4's debt inventory deleted, verified by Task 9 Step 3
- [ ] No `"engine"` key in any registry file; a file carrying one fails validation
- [ ] `gen_humanoid_template.py`, `gen_bot_template.py`, `gen_heavy_mech_template.py`,
      `costume_pieces.py`, `bot_pieces.py`, `gen_costume_library.py`,
      `costume/domain/base.py`, `draw_registry.py`, `body/geometry.py` and
      `registry/materials.json` all gone
- [ ] `apply_scale_to_gp_object` gone; no measured proportion constant remains in Python
- [ ] `EMOTION_FRAME_MAP` has exactly one definition
- [ ] `character_schema.validate_character` delegates entirely to the JSON Schema; one
      validation vocabulary
- [ ] Every Tier A and migration gate runs against all nine characters, not a filtered subset
- [ ] `pipeline/draw/adapter.py` is the only module under `pipeline/draw/` importing bpy
- [ ] `tests/test_debt_ratchet.py` — 3 passed
- [ ] No stale module reference in `CLAUDE.md`, `.claude/skills/`, `README.md` or
      `vision.md`; every path either names exists on disk
- [ ] `docs/qa/phase-6-result.md` complete, with no `<fill>` remaining
- [ ] Both `sasha.blend` and `steve.blend` confirmed in the Blender GUI
- [ ] `--all` builds and renders with exit code 0
- [ ] `CHANGELOG.md` has an entry per commit under `## 2026-09-20 (phase 6 final gate)`
