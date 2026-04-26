# DevSecOps Asset Library — Design Spec

**Date:** 2026-04-26
**Phase:** 1 — Shared Asset Library (Python + JSON)

---

## Goal

Build the Python pipeline and registry JSON that automates per-character Blender file setup for the DevSecOps animated show. Artists add a JSON entry, run one operator, and get a fully wired character file linked to the shared library.

---

## Scope

**In scope (this phase):**
- `characters/characters_registry.json` — single source of truth for all 9 characters
- `pipeline/character_library.py` — helper functions: registry I/O, palette constants, bpy helpers
- `pipeline/character_operators.py` — 5 new Blender operators
- Tests for both Python modules
- Registration wiring in `pipeline/__init__.py`

**Out of scope (artist work, not code):**
- `library/devsecops_library.blend` — materials, VFX node groups, palette swatches
- `library/humanoid_template.blend` — FK/IK rig, NLA tracks, prop bones
- `library/bot_template.blend` — wheel base, CRT screen, antenna rig
- 9 character `.blend` files and 3 scene `.blend` files

---

## Architecture

Three ownership layers with hard boundaries:

| Layer | Owns | Never modifies |
|---|---|---|
| Library (`devsecops_library.blend`) | Shared materials, VFX node groups, NLA action tracks | — |
| Character file (`sasha.blend` etc.) | Mesh geometry, shape keys, sprite cameras | Library internals |
| Scene file (`brutalist_office.blend`) | Layout, lighting, camera paths | Character files |

The registry JSON is the single source of truth. The Python operators read it — adding a new character is just adding a JSON entry. Template duplication is Blender-native (via `bpy.ops.wm.link`); operators never hard-code character data.

---

## Character Registry

**File:** `characters/characters_registry.json`

```json
{
  "sasha":       {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"},
  "trevor":      {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"},
  "neil":        {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"},
  "lynx":        {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"},
  "steve":       {"archetype": "bot",      "faction": "crew", "palette": "crew_cyan"},
  "enforcer":    {"archetype": "humanoid", "faction": "corp", "palette": "corp_grey"},
  "cryptolocker":{"archetype": "bot",      "faction": "corp", "palette": "corp_grey"},
  "syndicate":   {"archetype": "humanoid", "faction": "corp", "palette": "corp_grey"},
  "auditor":     {"archetype": "humanoid", "faction": "corp", "palette": "corp_grey"}
}
```

**Schema rules:**
- `archetype`: `"humanoid"` or `"bot"` — determines which template blend file is used
- `faction`: `"crew"` or `"corp"` — determines VFX node group linked from library
- `palette`: `"crew_cyan"` or `"corp_grey"` — determines material colors applied

To add a new character: add an entry here. No Python changes needed.

---

## `pipeline/character_library.py`

**Responsibility:** All character pipeline logic that is not a Blender operator. Two groups:

**Group A — Pure Python (no bpy):**
- `load_registry(registry_path)` — opens JSON file, returns dict
- `get_character_config(registry, name)` — dict lookup with KeyError on unknown name
- `get_template_name(archetype)` — returns `"humanoid_template.blend"` or `"bot_template.blend"`, raises ValueError on unknown archetype
- `get_palette_colors(palette_name)` — returns RGBA tuple dict from PALETTE_COLORS constant

**Group B — bpy-dependent:**
- `setup_emotion_shape_keys(obj)` — adds Basis key if absent, then 6 named emotion keys (Neutral, Angry, Stressed, Happy, Focused, Defeated); returns list of names
- `setup_sprite_cameras(scene, character_name)` — creates 3 cameras (front/side/quarter), links them, sets scene resolution 512×512 and frame_end 12; returns list of camera object names
- `link_library_vfx(scene, faction, library_path)` — looks up VFX group name from FACTION_VFX constant, links it from library blend; returns group name

**Constants:**
```python
PALETTE_COLORS = {
    "crew_cyan": {"primary": (0.0, 1.0, 1.0, 1.0), "secondary": (0.635, 0.812, 1.0, 1.0), "accent": (1.0, 0.420, 0.0, 1.0)},
    "corp_grey": {"primary": (0.173, 0.173, 0.173, 1.0), "secondary": (0.541, 0.541, 0.541, 1.0), "accent": (1.0, 0.0, 0.502, 1.0)},
}

FACTION_VFX = {"crew": "data_steam_blue", "corp": "laser_grid_red"}

EMOTION_STATES = ["Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"]

SPRITE_ANGLES = {
    "front":   (1.5708, 0.0, 0.0),
    "side":    (1.5708, 0.0, 1.5708),
    "quarter": (1.5708, 0.0, 0.7854),
}
```

---

## `pipeline/character_operators.py`

**Five operators following the existing operator pattern (see `render_operators.py` for reference):**

| Operator | `bl_idname` | Key properties | Calls |
|---|---|---|---|
| `CreateCharacterOperator` | `pipeline.create_character` | `character_name`, `registry_path`, `library_dir` | `load_registry`, `get_character_config`, `get_template_name`, `bpy.ops.wm.link` |
| `ApplyFactionPaletteOperator` | `pipeline.apply_faction_palette` | `palette_name` | `get_palette_colors`, iterates `context.selected_objects` |
| `BuildEmotionMapOperator` | `pipeline.build_emotion_map` | — | `setup_emotion_shape_keys(context.active_object)` |
| `SetupSpriteCamerasOperator` | `pipeline.setup_sprite_cameras` | `character_name` | `setup_sprite_cameras(context.scene, character_name)` |
| `LinkLibraryVFXOperator` | `pipeline.link_library_vfx` | `faction`, `library_path` | `link_library_vfx(context.scene, faction, library_path)` |

**Error handling pattern (matching existing operators):**
- Return `{"CANCELLED"}` with `self.report({"ERROR"}, ...)` for invalid inputs
- Return `{"FINISHED"}` with `self.report({"INFO"}, ...)` on success
- `CreateCharacterOperator`: CANCELLED if `character_name` empty, registry file missing, or character not in registry
- `ApplyFactionPaletteOperator`: CANCELLED if no objects selected or unknown palette name
- `BuildEmotionMapOperator`: CANCELLED if no active object or active object is not a MESH
- `SetupSpriteCamerasOperator`: CANCELLED if `character_name` empty
- `LinkLibraryVFXOperator`: CANCELLED if faction not in FACTION_VFX

---

## Registration

`pipeline/__init__.py` — add imports and add 5 new classes to `_classes` tuple, matching the existing pattern.

---

## Extensibility

- **New character:** add JSON entry → run `CreateCharacterOperator`
- **New archetype:** add new template blend file → extend `get_template_name` with the new key
- **New palette:** add entry to `PALETTE_COLORS` → available to `ApplyFactionPaletteOperator` immediately
- **New VFX group:** add entry to `FACTION_VFX` → available to `LinkLibraryVFXOperator` immediately

---

## Testing

Follows existing test patterns in `tests/`:
- `tests/test_character_library.py` — pure-Python functions tested directly; bpy-dependent functions patched via `with patch("pipeline.character_library.bpy")`
- `tests/test_character_operators.py` — bl_idname checks, FINISHED/CANCELLED returns, library function calls verified with `patch`
- Conftest `bpy_mock` is already set up — no new fixture additions needed

All tests run with: `pytest tests/ -v`
