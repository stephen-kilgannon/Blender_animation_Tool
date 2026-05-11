# DevSecOps Pipeline

Blender 5.0 Python extension for 2D animated show. 9 Grease Pencil characters generated procedurally from `characters/characters_registry.json`. This tool is both developer and artist: all assets generated via code.

## Critical Agent Expectations

When working on character builds or visual assets:

1. **Read character reference first** — Check `characters/<name>/` for variant prefixes (office_*, field_*), then view turnaround/equipment/expressions JPEGs and any MP4 animation references, read `character_spec.md` to understand target design
2. **Use the visual quality loop** — See [docs/workflows/character_build_workflow.md](docs/workflows/character_build_workflow.md) for complete process
3. **Use view_image to analyze renders** — Score each render 0-10 using checklist below
4. **Compare renders against reference** — Assess how well generated output matches target references and spec
5. **Iterate until quality passes** — All categories must meet thresholds (silhouette/turnaround/emotion ≥7.0, technical ≥8.0)
6. **Adjust registry parameters** — Use the parameter adjustment table in workflow doc
7. **Verify in Blender GUI** — Open final .blend to confirm before reporting success

## Architecture

**Three layers:**
- `pipeline/` — Blender operators + Python helpers
- `characters/` — Registry JSON + generated .blend files  
- `library/` — Generated template .blend files (gitignored)

**Key files:**
- `characters/characters_registry.json` — Single source of truth for all 9 characters
- `pipeline/__init__.py` — Operator registration (follow `_classes` tuple pattern)
- `tests/conftest.py` — bpy mock fixtures for testing

**Blender import paths:**
Inside Blender 5.0, use full extension namespace:
```python
import bl_ext.user_default.scifi_pipeline.pipeline.character_library
```
Outside Blender (tests/scripts), use bare imports.

## Environment

**Blender 5.0:**
```
C:\Program Files\Blender Foundation\Blender 5.0\blender.exe
```

**Python venv** (gitignored, at repo root — always use this, never system Python):
```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

## Build Commands

All commands run from repo root (or worktree root). Set `BLENDER_BIN` or use the full path.

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"

# Full pipeline (all steps)
& .venv\Scripts\python.exe pipeline/build_all.py

# Individual steps — run from repo/worktree root:
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --all
```

**Fast rebuild — single character (copy-paste this):**
```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
& $b --factory-startup --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
& $b --factory-startup --background --python pipeline/assemble_characters.py -- characters/characters_registry.json library characters --character sasha
& $b --factory-startup --background --python pipeline/render_batch.py -- --character sasha
```

**Render output:** `renders/<name>/` — turnaround_office_front.png, silhouette_office_front.png, emotion_neutral.png, etc.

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

After significant commits, add one-sentence summary to CHANGELOG.md with commit hash and date.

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

9 characters: sasha, trevor, neil, lynx, steve (crew) + enforcer, cryptolocker, syndicate, auditor (corp). All defined in `characters/characters_registry.json`. Adding a new character = adding a JSON entry only, no Python changes needed.

## Phase Status

- **Phase 1** ✅ — Python operators + registry (complete, all tests passing)
- **Phase 2** ✅ — Procedural Grease Pencil character generation (complete, 295 tests passing)
- **Phase 3** ⏳ — Scene files, animation loops, Kitsu integration (not started)
