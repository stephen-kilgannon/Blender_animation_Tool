---
name: draw-engine-guardrails
description: Use before ANY edit that changes how a character looks (registry/characters, features, bodyparts, wardrobe, anatomy, schemas, pipeline/draw) — the change ladder, anti-goals checklist, gate commands, golden-regeneration rule, and how to find every character a shared part touches.
---

# Draw Engine Guardrails

Every character is a composition of registry parts drawn by `pipeline/draw/`. Quality work
must go **through** that engine. These rules are binding (spec:
`docs/superpowers/specs/2026-10-21-tier-c-quality-lift-design.md`).

## 1. The change ladder — cheapest rung first

Climb a rung only after showing the one above it cannot do the job.

| Rung | What changes | Blast radius |
|---|---|---|
| 1 | values in `registry/characters/<name>.json` | that character |
| 2 | a new or edited part in `registry/features/`, `registry/bodyparts/` (incl. `head/`, `hair/`) or `registry/wardrobe/` | **every character using it** |
| 3 | a schema field plus the engine code that reads it — generic, registry-driven, test-first | every character |
| 4 | a new shape primitive in `pipeline/draw/primitives/` (the only sanctioned Python growth) | every character |

Before a rung-1 edit, check the key is live: `registry/measurement/dead_keys.json` lists every
registry key no code reads (with the reason). Moving a dead key changes nothing.

## 2. Anti-goals — failure even if every score passes

- [ ] No per-character Python: no `if name == "sasha"`, no character-keyed constant in `pipeline/draw/`.
      Check: `git diff master -- pipeline/draw | grep -iE "sasha|trevor|neil|lynx|steve|enforcer|cryptolocker|syndicate|auditor"`
      (comments naming a reference value are fine; logic is not).
- [ ] No drawing constant in Python: a face proportion or shape lives in the registry.
- [ ] Derived views intact: front IoU ≥ 0.85 and side IoU ≥ 0.84 for all nine; quarter still interpolates.
- [ ] No blind golden regeneration (section 4).
- [ ] A shared-part edit is judged on every character that uses it (section 5), never one.
- [ ] No self-scoring: a category passes only by the independent scorer (`gp-visual-score`).
- [ ] Only `pipeline/draw/adapter.py` touches bpy.

## 3. Gate commands (every change ends with all of these)

```powershell
# full suite (always the venv)
.venv\Scripts\python.exe -m pytest tests/ -q

# Tier A/B: invariants, metrics, per-character IoU/palette/proportion gates
.venv\Scripts\python.exe -m pytest tests/test_draw_invariants.py tests/test_reference_metrics.py tests/test_character_migration.py -v
```

The IoU gates read the PNGs in `renders/`, so **rebuild and re-render first** (CLAUDE.md "Fast
rebuild"; `--character <name>` per touched character, or `pipeline/build_all.py` for all nine).
Blender can exit 0 after a traceback: judge a build by its log and its artifacts, never the
return code. Long runs: background, at most 3 workers.

Per touched character, also write the measurement report and the contact sheet:

```powershell
.venv\Scripts\python.exe scripts/measure_report.py <name>     # renders/measure/<name>/report.png
.venv\Scripts\python.exe scripts/contact_sheet.py <name>      # renders/contact/<name>.png
```

## 4. Golden rule

`tests/golden/draw/` holds the exact `Path` lists per character, look, view and emotion. A
drawing change is *supposed* to break them. Regenerate only after a render review of every
changed character, and commit the new goldens **in the same commit** as that review's
evidence (before/after contact sheets or the scorer's result):

```powershell
.venv\Scripts\python.exe scripts/regen_golden.py
git diff --stat tests/golden/draw/     # every changed file must belong to a character you reviewed
```

A golden that changes for a character you did not intend to touch is a bug in your change.

## 5. Who uses a shared part

```powershell
# wardrobe piece: which looks name it
.venv\Scripts\python.exe -c "import json,glob;p='blazer';print([f for f in glob.glob('registry/characters/*.json') if p in json.dumps(json.load(open(f))['looks'])])"
```

| Part | Used by |
|---|---|
| `features/*.json` (jaw, ear, eye, brow, nose, mouth) | every character with a `face` block that names no `face.styles` entry for that feature: sasha, trevor, neil, lynx, auditor, syndicate (`brow.json`: neil only) |
| `features/<feature>/<style>.json` | `face.styles.<feature>`: brow `tapered` sasha, `rough` trevor, `sharp` lynx, `bushy` auditor, `wedge` syndicate |
| `bodyparts/head.json` (default) | humanoids with no `head.style`: sasha, cryptolocker, enforcer (under mask/helmet) |
| `bodyparts/head/<style>.json` | `head.style`: `long` auditor, `sharp` lynx, `narrow` neil, `angular` trevor + syndicate |
| `bodyparts/hair.json` (default) | humanoids with no `hair.style`: sasha |
| `bodyparts/hair/<style>.json` | `receding` auditor, `undercut` lynx, `messy` neil, `tousled` trevor, `slick` syndicate; `none` draws no hair |
| `bodyparts/neck, torso, arm, hand, leg, foot` | all eight humanoids |
| `bodyparts/chassis, claw, wheel`, `anatomy/bot.json` | steve |
| `anatomy/humanoid.json` | all eight humanoids |

Re-check the table with the snippet above when looks or styles change. The test of "touched"
is the golden diff: every character whose goldens move must be rebuilt, rendered and reviewed.

## 6. Shared-part changes need a blind pair

Render before and after for every affected character, show them unlabelled to an independent
scorer, and keep the change only if it wins the majority (`gp-visual-score`, "Blind pair").
Keep the before renders: render into a separate folder by running `render_batch.py` from
that folder (it writes `renders/` relative to the working directory).

## 7. Commit hygiene

Feature branch in the main checkout, never a worktree. One CHANGELOG line per significant
commit with the short hash. Golden changes travel with their review.
