# DevSecOps Pipeline

Blender 5.1 Python extension for 2D animated show. 9 Grease Pencil characters generated procedurally from per-character JSON files under `registry/characters/`. This tool is both developer and artist: all assets generated via code.

## Critical Agent Expectations

When working on character builds or visual assets:

1. **Read character reference first** — Check `characters/<name>/` for variant prefixes (office_*, field_*), then view turnaround/equipment/expressions JPEGs and any MP4 animation references, read `character_spec.md` to understand target design
2. **Use the visual quality loop** — See [docs/workflows/character_build_workflow.md](docs/workflows/character_build_workflow.md) for complete process
3. **Use view_image to analyze renders** — Score each render 0-10 using checklist below
4. **Compare renders against reference** — Assess how well generated output matches target references and spec
5. **Iterate until quality passes** — All categories must meet thresholds (silhouette/turnaround/emotion ≥7.0, technical ≥8.0)
6. **Adjust registry parameters** — Use the parameter adjustment table in workflow doc
7. **Verify in Blender GUI** — Open final .blend to confirm before reporting success

## Vision

See [vision.md](vision.md) for the full show premise, character backgrounds, and pipeline roadmap.

## Architecture

**Layers:**
- `pipeline/` — Blender operators + Python helpers
- `characters/` — Registry JSON + generated .blend files
- `library/` — Generated library .blend files (gitignored)
- `scenes/` — Assembled scene .blend files (gitignored)
- `output/` — Rendered PNG frame sequences (gitignored)

**Key files:**
- `registry/characters/<name>.json` — per-character visual identity: palette, style, anatomy
  overrides, face, hair, looks (9 files; each is self-contained)
- `registry/anatomy/<archetype>.json` — shared mechanical constants: segment fractions,
  neutral girth defaults, primitive defaults
- `registry/wardrobe/<piece>.json` — garments as primitive stacks
- `registry/bodyparts/<part>.json` — body parts as primitive stacks
- `registry/features/<feature>.json` — face features as primitive stacks
- `registry/faces/default.json` — the documented emotion default
- `registry/schemas/*.schema.json` — JSON Schema per file type, enforced in tests and at
  build time
- `registry/scenes/` — Scene-domain registries (shots, layouts, animations)
- `registry/render/` — Render profiles
- `pipeline/draw/` — the draw engine: `skeleton.py`, `primitives/`, `engine.py`,
  `compositor.py`, `palette.py`, `face.py`, `occlusion.py`, `schema.py`. Only `adapter.py`
  may touch bpy
- `pipeline/character/infrastructure/assemble_characters.py` — builds a character .blend from an
  empty Grease Pencil object plus registry data
- `pipeline/qa/reference_metrics.py` — Tier B metrics: silhouette IoU, proportions, palette
- `pipeline/scene/application/shot_expander.py` — Expands shot templates into concrete shot dicts (pure Python)
- `pipeline/__init__.py` — Operator registration (follow `_classes` tuple pattern)
- `tests/conftest.py` — bpy mock fixtures for testing
- `tests/golden/draw/` — golden `Path` lists per character per view and per emotion

**Blender import paths:**
Inside Blender 5.1, use full extension namespace:
```python
import bl_ext.user_default.scifi_pipeline.pipeline.character_library
```
Outside Blender (tests/scripts), use bare imports.

## MCP Workflow

The primary development loop uses the **Blender MCP server** — a live bridge between Claude Code and a running Blender 5.1 session. Use MCP for all Blender-touching iteration; headless builds are for final output only.

**Inner loop:**
```
adjust code or params → execute in running Blender via MCP → see result in viewport → iterate
```

**Starting MCP:** In Blender 5.1: 3D viewport → press N → MCP tab → **Start MCP Server** (listens on `localhost:9876`).

Use `mcp__blender__execute_blender_code` to inspect GP layer stacks, material slots, object structure, and emotion frames directly. Also we can load updated materials or registry changes into the live session to see color updates without re-assembling the character. For scene assembly, build and inspect `.blend` files in a live session, placing characters in layout slots and adjusting camera framing interactively via MCP. We also have th rendered png output in the viewport for fast visual assessment during iteration.
    
---

## Environment

**Blender 5.1:**
```
C:\Program Files\Blender Foundation\Blender 5.1\blender.exe
```

**Python venv** (gitignored, at repo root — always use this, never system Python):
```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

## Build Commands

All commands run from repo root. Blender's `--python` puts the *script's*
directory on `sys.path`, not the repo root, so every invocation prefixes `--python-expr` to
insert it.

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
$root = (Get-Location).Path
$pre = @("--factory-startup", "--background", "--python-expr", "import sys; sys.path.insert(0, r'$root')")

# Full pipeline (all steps)
& .venv\Scripts\python.exe pipeline/build_all.py

# Individual steps:
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters characters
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
& $b @pre --python pipeline/character/infrastructure/assemble_characters.py -- registry/characters characters --character sasha
& $b @pre --python pipeline/render/infrastructure/render_batch.py -- --character sasha
```

**Character render output:** `renders/<name>/` — turnaround_office_front.png, silhouette_office_front.png, emotion_neutral.png, etc.

**Scene render output:** `output/<shot_name>/` — frame_0001.png, frame_0002.png, etc.

## Testing

```powershell
# Always use venv (system Python lacks fake-bpy-module)
.venv\Scripts\python.exe -m pytest tests/ -v              # full suite
.venv\Scripts\python.exe -m pytest tests/test_foo.py -v  # single file
```

- Pure Python functions: test directly
- bpy-dependent functions: patch via `with patch("pipeline.module.bpy")`
- Never test bpy internals — only test our code's behaviour

## Code Style

- No comments unless the WHY is non-obvious
- No docstrings
- YAGNI — don't add features not in the spec
- bpy-dependent code in separate functions so tests can reach pure Python parts

## Git Workflow

**Use branches, not worktrees.** Do all work in the main checkout on a feature branch cut from local `master`
(`git switch -c <name> master`). Never create git worktrees, never use the native worktree tool, and never dispatch
subagents with `isolation: "worktree"`. One checkout means one `library/`, one `renders/` and one venv path.

After every significant commit, add a one-sentence summary to `CHANGELOG.md` immediately — include the short commit hash, date, and what changed. This is mandatory, not optional. Format:

```
**<short-hash>** - <one sentence describing what changed and why it matters>
```

Group entries under `## YYYY-MM-DD (<topic>)` headers. Update the existing header if commits are on the same day/topic.

## Visual Analysis Checklist (use with view_image)

**Run Tier A and Tier B before spending any Tier C judgement** — they are cheap, objective
and blocking:

```powershell
.venv\Scripts\python.exe -m pytest tests/test_draw_invariants.py tests/test_reference_metrics.py -v
```

Thresholds and their derivation: `docs/qa/tier-b-baseline.md`.

Score each aspect 0-10. Pass thresholds:
- **Silhouettes/Turnarounds/Emotions**: avg ≥ 7.0
- **Technical Quality**: avg ≥ 8.0

Compare renders against `characters/<name>/<variant>_turnaround.jpeg` and `<variant>_silhouette.jpeg` at each step.

**Silhouettes** (front/side/quarter):
- Readability, shape language, distinctiveness
- **Reference check**: Does silhouette match reference shape?
- **If avg < 7.0**: adjust `anatomy.widths` / `anatomy.girths.<joint>` widths, or `anatomy.head_count`, in
  `registry/characters/<name>.json`. Depth girths only affect side and quarter.

**Turnarounds** (front/side/quarter):
- Proportions, line weight, color blocking, composition
- **Reference check**: Do proportions and equipment match reference?
- **If avg < 7.0**: `anatomy.widths`, `anatomy.segments` overrides, or the relevant
  `registry/wardrobe/<piece>.json`

**Emotions** (neutral/angry/stressed/happy/focused/defeated):
- Expression clarity, pose support, emotional range
- **Reference check**: Does personality match character spec?
- **If avg < 7.0**: `emotions.<name>` transform magnitudes, or `face.brows` / `face.eyes`
  for the resting face

**Technical** (all renders):
- Stroke quality, artifacts, intersections, material behavior
- **If avg < 8.0**: raise `segments` / `subdivisions` in `anatomy.primitive_defaults`; a
  genuine pipeline bug means a failing test in `tests/test_draw_invariants.py`

## Wheels

Third-party dependencies are bundled as `.whl` files in `wheels/` and declared in `blender_manifest.toml`. When adding a new dependency, download the correct wheel for Python 3.11 / win_amd64 and add it to both places.

## Characters

9 characters: sasha, trevor, neil, lynx, steve (crew) + enforcer, cryptolocker, syndicate,
auditor (corp). A character's **visual identity** lives entirely in
`registry/characters/<name>.json` — palette, style, anatomy overrides, face, hair,
accessories, FX and looks. **Mechanical** constants identical across all nine live in
shared files, with one documented resolution order: `registry/anatomy/<archetype>.json`
provides defaults, the character file overrides key by key, and no other source
contributes.

```
registry/anatomy/<archetype>.json    segment fractions, girth defaults, style,
                                     primitive defaults
registry/wardrobe/<piece>.json       garments as primitive stacks
registry/bodyparts/<part>.json       head, neck, torso, arm, hand, leg, foot
registry/characters/<name>.json      identity + overrides
registry/schemas/*.schema.json       JSON Schema per file type, enforced in tests
```

Adding a character, a costume piece, a look or a body part is a JSON change. Only adding a
new *shape primitive* is Python. The build is look-agnostic: looks are whatever a
character's `looks` block names, and their frames follow the order it lists them in.

All nine characters render through `pipeline/draw/`, the only drawing path: Phase 6 deleted the legacy path,
the template `.blend` files and the `engine` flag. A character's
`palette` is its one colour source; its looks carry no `colors` block. A humanoid declares `face` and `emotions`
together or not at all: cryptolocker (mask) and enforcer (visor) are `FACELESS` and carry neither; steve is the
one bot.

## Phase Status

- **Phase 1** ✅ — Python operators + registry (complete)
- **Phase 2** ✅ — Procedural Grease Pencil character generation (complete)
- **Phase 3** ⏳ — Scene assembly + animation loops (scene assembly done; gen_animation_clips.py remaining)
- **Phase 4** ✖ — Production tooling (Kitsu, camera rigs, episode export): out of scope since 2026-10-21; the
  pipeline is a character engine producing stitchable segments. Roadmap: [vision.md](vision.md) Part 2.
- **Primitive Draw Engine — Phase 0** ✅ — Debt purge: mesh-era modules, the five import
  shims, PALETTE_COLORS and a shipped test file deleted; build commands repointed at real
  DDD paths; three debt-ratchet tests guard against regression (640 tests pass). See
  [docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md](docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md).
- **Primitive Draw Engine — Phase 1** ✅ — Pure-Python core in `pipeline/draw/` (no bpy):
  3D skeleton solver, eight primitives, engine resolving `registry/bodyparts/` and
  `registry/wardrobe/` into `Path` lists, golden lists in `tests/golden/draw/` (regenerate
  with `scripts/regen_golden.py`). 1000 tests pass.
- **Primitive Draw Engine — Phase 2** ⚠️ — Palette, compositor, adapter, JSON schemas and
  look-agnostic routing; sasha builds through `pipeline/draw/` (eleven layers, fourteen role
  materials) with Tier A/B gates. Front IoU 0.855 passes; palette, shoulder/head and Tier C
  wait on Phase 4 hair and face. 1222 tests pass. Findings in the overview tracker.
- **Primitive Draw Engine — Phase 3** ✅ — Girth depths measured from `side.jpeg`, occlusion
  pass, per-view overrides, posture (`anatomy.offsets`); every view drawn in the plane its
  camera faces. Sasha side IoU 0.847 (gate 0.84), quarter passes its interpolation checks,
  front held at 0.8555. Derived views: **GO**, with Tier C re-scored after Phase 4 hair and
  face. The 25 legacy per-view functions are deleted; legacy side/quarter frames are empty
  until Phase 5. 1315 tests pass. Findings in the overview tracker.
- **Primitive Draw Engine — Phase 4** ⚠️ — Nine face features from `registry/features/`,
  emotions as registry transform sets over face anchors on the head surface, six emotion
  goldens, generated `emotions` blocks for all seven humanoids, hair as a part list,
  parametric per-view hands, `_EMOTION_SPECS` deleted. Front IoU 0.8718, side 0.8479; both
  front hair xfails lifted. Open at the time: emotions 7.03 (at the bar), technical 7.5 (< 8.0), views
  unchanged and capped by body and garment shape, face blockers that need Python, and a
  side palette strict xfail (Phase 4.5 resolved the side palette xfail and four of the five face blockers;
  per-emotion pose is still open). Legacy characters' faces are empty until Phase 5. 1619 tests
  pass. Merged into master 2026-10-04. Findings in the overview tracker.
- **Primitive Draw Engine — Phase 4.5** ⚠️ — Shape pass on sasha plus four face blockers:
  `hem_at`, `shade*`, `seam.span`, `clip_to`, tube `extend_a`, notch `length`/`inset`, `iris` and
  `lip` roles, colour-paired `palette_distance` (side palette xfail lifted); overlays hidden by
  depth in profile. Front IoU 0.8610, side 0.8636, 1712 tests pass, 0 xfailed. Merged into
  master 2026-10-04 (fast-forward to `45e6ad6`). **Tier C was not lifted**: an independent scorer gave
  silhouettes 5.5, turnarounds 5.2, emotions 6.5, technical 6.5 (all below the bar), and the
  derived-views GO condition is still not met. Phase 5 go/no-go is a human call. Findings in
  the overview tracker.
- **Primitive Draw Engine — Phase 4.6** ⚠️ — Sasha's shoulder line: `shoulder_drop_frac`, tube `cap_a`, sleeve
  `head_cap`, panel `collar_rise` (0.25 on blazer and shirt_v: sloped shoulders and a shorter neck in every view), the
  skin upper arm inside every sleeve (invariant test), a field-vest fix; no collar band change (it read as a neck
  brace). Front IoU 0.8511 (gate 0.85, margin 0.0011), side 0.8760, palettes 35.96 / 33.20; 1744 tests pass, 0 xfailed. Merged into master 2026-10-04 (fast-forward to `354684f`) and rebuilt clean. Blind
  checkpoint: 18/18 pairwise votes for the change, but **it FAILS on its absolute criterion** (mean front silhouette
  5.83, turnaround 5.67, against 7.0 / 6.25); category means 5.39 / 5.00 / 6.47 / 6.60. The field look was not
  tuned. Does not block Phase 5 Tasks 1–3. Findings in the overview tracker.
- **Primitive Draw Engine — Phase 5** ✅ — All nine characters migrated to the draw engine, merged into master
  2026-10-10. Per-character gates (front/side IoU, per-role colour, palette ceiling, proportions), `measure_character.py`,
  the `migrate_character.py` scaffold, `pose.targets`, the optional `trousers` role, per-character hair and head styles,
  the P2 render mask, a bot archetype (`bot.json`, chassis/claw/wheel) and faceless humanoids. Front IoU: sasha 0.8562,
  trevor 0.8888, neil 0.8826, lynx 0.9082, auditor 0.8890, steve 0.8587, cryptolocker 0.8715, enforcer 0.8677,
  syndicate 0.8656 (gate 0.85); side IoU sasha 0.8768, trevor 0.8716, neil 0.8549, lynx 0.8750, steve 0.8596 (gate
  0.84). Head counts, faces and emotion blocks are all distinct. cryptolocker, enforcer and syndicate were rebuilt
  from new clean art. **Tier C is below the bar for every character** (about 5–6.5 per category; non-blocking by
  ruling), and the Tasks 7–10 commits had no independent review. 2649 tests pass, 17 skipped. Findings in the overview
  tracker.
- **Primitive Draw Engine — Phase 6** ✅ — The final gate: the legacy drawing path deleted with every render
  pixel-identical (114 of 114 against `renders/_phase6_baseline/`, from a clean build). Gone: the humanoid, bot
  and heavy-mech template generators and the template load (a character starts from an empty Grease Pencil
  object), both costume systems, the 2D landmark solver, the post-hoc Z scale, the global material table, the
  hair/props/build-variant path, the stale legacy cast registry, the `engine` flag and the last
  hand-written validation vocabulary (bot identity enums now live in the schema's `gen`). `EMOTION_FRAME_MAP` has
  one definition in `pipeline/draw/constants.py`; `build_all.py` is assemble plus render; the assemble CLI takes
  `<registry> <output_dir>`. 7,697 lines deleted, 2375 tests pass, 17 skipped (structural). Result:
  [docs/qa/phase-6-result.md](docs/qa/phase-6-result.md).