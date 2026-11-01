---
name: gp-character-build
description: Use when starting any character build, quality iteration, or visual fix for the DevSecOps animated series — the entry point that routes to the specialist skills. Always invoke this first for character work.
---

# GP Character Build

The orchestrator for character work. Every character is registry data drawn by
`pipeline/draw/`; this skill is the loop around it.

**Before any edit, invoke `draw-engine-guardrails`** (change ladder, anti-goals, gates).

## Step 0 — Read the target

`characters/<name>/` holds the only target: `front`, `side`, `back` (`.jpeg` / `.png`) and
`expressions.jpeg` (sasha). auditor, syndicate, enforcer and cryptolocker have a front only.
Look at them yourself; never ask the user to describe them. `character_spec.md` gives
personality; the images win on looks. The style target is a clean 2D cartoon of the
reference, not the painterly look.

## Step 1 — Rebuild and render

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters characters --registry-dir registry --character <name>
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character <name>
```

All nine: `.venv\Scripts\python.exe pipeline/build_all.py` (background it; ≤ 3 workers on this
machine). Blender exits 0 even after a traceback: read the log, check the files.

Output in `renders/<name>/` — 12 images for the primary look (`<look>` is `office` for sasha,
`default` for everyone else; sasha's `field` look also renders):
`turnaround_<look>_{front,side,quarter}.png`, `silhouette_<look>_{front,side,quarter}.png`,
`emotion_{neutral,angry,stressed,happy,focused,defeated}.png`.

To keep a "before" set, run `render_batch.py` from another folder: it writes `renders/`
relative to the working directory.

## Step 2 — Evidence

```powershell
.venv\Scripts\python.exe scripts/contact_sheet.py <name>     # renders/contact/<name>.png
.venv\Scripts\python.exe scripts/measure_report.py <name>    # renders/measure/<name>/report.png
.venv\Scripts\python.exe -m pytest tests/test_draw_invariants.py tests/test_reference_metrics.py tests/test_character_migration.py -q
```

Tier A/B must pass before any visual judgement.

## Step 3 — Score

Invoke **`gp-visual-score`**. Your own read is for steering only; a category passes only
when the independent scorer says so. Bar: silhouette / turnaround / emotion ≥ 7.0,
technical ≥ 8.0.

## Step 4 — Route the failure

Fix technical first (it hides everything else), then head and face, then body shape.

| Symptom | Go to |
|---|---|
| Face or head wrong (blob head, dot nose, band of features, wrong jaw) | **`face-construction`** |
| Expression unclear, emotions alike | **`gp-character-design`** (emotions section) |
| Silhouette or proportions off | **`gp-character-design`** (body shape section) |
| Garment shape, missing equipment | the look's `registry/wardrobe/<piece>.json` (rung 2) |
| Key or block semantics, adding a field | **`character-registry`** |
| Line weight, taper, density, polygon edges | **`gp-line-quality`**, **`gp-stroke-geometry`** |
| Fills black/missing, wrong colour, layer stack | **`gp-material-setup`** |
| Inspect the live `.blend` | **`blender-mcp-iteration`** |
| Test failure | **`pipeline-testing`** |

## Step 5 — Gate and loop

After each change: rebuild + render **every character it touches** (shared parts: see the
users table in `draw-engine-guardrails`), contact sheets, full suite, IoU gates. A
shared-part change also needs a blind before/after pair. Regenerate goldens only after the
render review, in the same commit. Then back to Step 2.

## Step 6 — Finish

1. Open the `.blend` in the Blender GUI (or via MCP) and confirm it loads clean.
2. Commit on the feature branch; add the CHANGELOG line with the short hash.
3. Record scored checkpoints in `docs/qa/tier-c-lift-result.md` (create it at the first
   checkpoint).

## New character

`registry/characters/<name>.json` validated by `registry/schemas/character.schema.json`
(invoke `character-registry`); `scripts/migrate_character.py` scaffolds one from reference
measurements. Every piece a look names needs a wardrobe file. Then Steps 1–6.
