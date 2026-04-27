# DevSecOps Pipeline — CLAUDE.md

## Project

Blender 5.0 Python extension for automating a 2D animated show — "DEVSECOPS: The Animated Series". 9 characters, 3 environments, satirical sci-fi aesthetic. This tool is both the developer and the artist: all assets are generated procedurally.

## Worktrees

Use `.worktrees/` for all feature branches (project-local, hidden).

## Architecture

Three layers:

| Layer | What it does |
|---|---|
| `pipeline/` | Blender operators + pure Python helpers |
| `characters/` | Registry JSON + per-character spec files + generated `.blend` files |
| `library/` | Generated template `.blend` files (gitignored) |

### Key files

- `blender_manifest.toml` — extension manifest (Blender 5.0 format)
- `characters/characters_registry.json` — single source of truth for all 9 characters
- `pipeline/__init__.py` — operator registration (follow existing `_classes` tuple pattern)
- `tests/conftest.py` — bpy mock fixtures, use these for all bpy-dependent tests

### Import paths inside Blender

Inside Blender 5.0, bare module names fail. Use the full extension namespace:
```python
import bl_ext.user_default.scifi_pipeline.pipeline.character_library
```
Outside Blender (tests, scripts), use bare imports as normal.

## Testing

```bash
pytest tests/ -v                    # full suite (excludes blender_smoke_test.py)
pytest tests/test_foo.py -v         # single file
```

- Pure Python functions: test directly
- bpy-dependent functions: patch via `with patch("pipeline.module.bpy")`
- Never test bpy internals — only test our code's behaviour
- Integration tests in `tests/test_character_pipeline_integration.py` use real registry

## Operators

All operators follow this pattern (see `pipeline/render_operators.py` for reference):
- `bl_idname`: `pipeline.<snake_case>`
- Return `{"CANCELLED"}` + `self.report({"ERROR"}, ...)` on bad input
- Return `{"FINISHED"}` + `self.report({"INFO"}, ...)` on success
- Register in `pipeline/__init__.py` `_classes` tuple

## Blender Generator Scripts

Phase 2 scripts that produce `.blend` files run headlessly:
```bash
blender --background --python pipeline/gen_humanoid_template.py -- library/humanoid_template.blend
```
Use `sys.argv[sys.argv.index("--") + 1]` to parse arguments after `--`.

## Code Style

- No comments unless the WHY is non-obvious
- No docstrings
- YAGNI — don't add features not in the spec
- Follow existing file structure; don't create new directories without plan guidance
- bpy-dependent code goes in separate functions from pure Python logic so tests can reach the pure Python parts

## Wheels

Third-party dependencies are bundled as `.whl` files in `wheels/` and declared in `blender_manifest.toml`. When adding a new dependency, download the correct wheel for Python 3.11 / win_amd64 and add it to both places.

## Characters

9 characters: sasha, trevor, neil, lynx, steve (crew) + enforcer, cryptolocker, syndicate, auditor (corp). All defined in `characters/characters_registry.json`. Adding a new character = adding a JSON entry only, no Python changes needed.

## Phase Status

- **Phase 1** ✅ — Python operators + registry (complete, all tests passing)
- **Phase 2** ✅ — Procedural Grease Pencil character generation (complete, 295 tests passing)
- **Phase 3** ⏳ — Scene files, animation loops, Kitsu integration (not started)
