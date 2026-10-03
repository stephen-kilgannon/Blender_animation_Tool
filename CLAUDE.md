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
- `library/` — Generated template .blend files (gitignored)
- `scenes/` — Assembled scene .blend files (gitignored)
- `output/` — Rendered PNG frame sequences (gitignored)

**Key files:**
- `registry/characters/<name>.json` — Per-character source of truth (9 files; each is self-contained)
- `registry/scenes/` — Scene-domain registries (shots, layouts, animations)
- `registry/render/` — Render profiles
- `pipeline/scene/application/shot_expander.py` — Expands shot templates into concrete shot dicts (pure Python)
- `pipeline/__init__.py` — Operator registration (follow `_classes` tuple pattern)
- `tests/conftest.py` — bpy mock fixtures for testing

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

After every significant commit, add a one-sentence summary to `CHANGELOG.md` immediately — include the short commit hash, date, and what changed. This is mandatory, not optional. Format:

```
**<short-hash>** - <one sentence describing what changed and why it matters>
```

Group entries under `## YYYY-MM-DD (<topic>)` headers. Update the existing header if commits are on the same day/topic.

## Visual Analysis Checklist (use with view_image)

Score each aspect 0-10. Pass thresholds:
- **Silhouettes/Turnarounds/Emotions**: avg ≥ 7.0
- **Technical Quality**: avg ≥ 8.0

Compare renders against `characters/<name>/<variant>_turnaround.jpeg` and `<variant>_silhouette.jpeg` at each step.

**Silhouettes** (front/side/quarter):
- Readability, shape language, distinctiveness
- **Reference check**: Does silhouette match reference shape?
- **If avg < 7.0**: Increase `head_count` by 0.25-0.5, or try different `build` variant

**Turnarounds** (front/side/quarter):
- Proportions, line weight, color blocking, composition
- **Reference check**: Do proportions and equipment match reference?
- **If avg < 7.0**: Adjust `head_count` ±0.25, or switch `build` (lean/athletic/stocky)

**Emotions** (neutral/angry/stressed/happy/focused/defeated):
- Expression clarity, pose support, emotional range
- **Reference check**: Does personality match character spec?
- **If avg < 7.0**: Remove face-covering `accessories`, or check emotion rig

**Technical** (all renders):
- Stroke quality, artifacts, intersections, material behavior
- **If avg < 8.0**: Report pipeline bug, check modifier stack order

## Wheels

Third-party dependencies are bundled as `.whl` files in `wheels/` and declared in `blender_manifest.toml`. When adding a new dependency, download the correct wheel for Python 3.11 / win_amd64 and add it to both places.

## Characters

9 characters: sasha, trevor, neil, lynx, steve (crew) + enforcer, cryptolocker, syndicate, auditor (corp). Each character has its own self-contained file under `registry/characters/<name>.json` — anatomy, hair, skin, colors, accessories, FX, and looks are all inline (DDD pattern, no shared lookup tables). Adding a new character = adding a JSON file only, no Python changes needed.

## Phase Status

- **Phase 1** ✅ — Python operators + registry (complete)
- **Phase 2** ✅ — Procedural Grease Pencil character generation (complete)
- **Phase 3** ⏳ — Scene assembly + animation loops (scene assembly done; gen_animation_clips.py remaining)
- **Phase 4** ⏳ — Production tooling: Kitsu, camera rigs, video export (not started)
- **Primitive Draw Engine — Phase 0** ✅ — Debt purge: mesh-era modules, the five import
  shims, PALETTE_COLORS and a shipped test file deleted; build commands repointed at real
  DDD paths; three debt-ratchet tests guard against regression (640 tests pass). See
  [docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md](docs/superpowers/plans/2026-09-20-primitive-draw-engine-overview.md).
- **Primitive Draw Engine — Phase 1** ✅ — Pure-Python core in `pipeline/draw/` (no bpy):
  3D skeleton solver, eight primitives, engine resolving `registry/bodyparts/` and
  `registry/wardrobe/` into `Path` lists, golden lists in `tests/golden/draw/` (regenerate
  with `scripts/regen_golden.py`). 1000 tests pass. Next: Phase 2, see
  [docs/next_session_prompt.md](docs/next_session_prompt.md).
