# DevSecOps Asset Library — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the character registry JSON and two Python modules (`pipeline/character_library.py`, `pipeline/character_operators.py`) that automate per-character Blender file setup for the DevSecOps show.

**Architecture:** Registry-driven template generation — a JSON file declares each character's archetype, faction, and palette; five Blender operators read this registry and call helper functions in `character_library.py` to do the actual work. All bpy calls are isolated in library helpers so they can be patched in tests. No `.blend` files are created by this plan.

**Tech Stack:** Python 3.11, Blender 5.0 Extension Platform (bpy mocked via conftest.py), pytest, `unittest.mock.patch`

---

## File Map

| File | Status | Responsibility |
|---|---|---|
| `characters/characters_registry.json` | Create | Single source of truth: 9 characters × archetype/faction/palette |
| `pipeline/character_library.py` | Create | All character logic: registry I/O, palette constants, bpy helpers |
| `pipeline/character_operators.py` | Create | 5 Blender operators delegating to character_library |
| `tests/test_character_library.py` | Create | Unit tests for every character_library function |
| `tests/test_character_operators.py` | Create | Operator bl_idname, FINISHED/CANCELLED, library call assertions |
| `pipeline/__init__.py` | Modify | Import and register 5 new operator classes |

---

### Task 1: Character Registry JSON

**Files:**
- Create: `characters/characters_registry.json`
- Create (test): `tests/test_character_registry.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_character_registry.py
import json
import os


REGISTRY_PATH = os.path.join(
    os.path.dirname(__file__), "..", "characters", "characters_registry.json"
)

EXPECTED_CHARACTERS = [
    "sasha", "trevor", "neil", "lynx", "steve",
    "enforcer", "cryptolocker", "syndicate", "auditor",
]

VALID_ARCHETYPES = {"humanoid", "bot"}
VALID_FACTIONS = {"crew", "corp"}
VALID_PALETTES = {"crew_cyan", "corp_grey"}


def _load():
    with open(REGISTRY_PATH, "r") as f:
        return json.load(f)


def test_registry_file_exists():
    assert os.path.isfile(REGISTRY_PATH)


def test_registry_contains_all_nine_characters():
    data = _load()
    for name in EXPECTED_CHARACTERS:
        assert name in data, f"Missing character: {name}"


def test_registry_entries_have_valid_schema():
    data = _load()
    for name, config in data.items():
        assert "archetype" in config, f"{name} missing archetype"
        assert "faction" in config, f"{name} missing faction"
        assert "palette" in config, f"{name} missing palette"
        assert "colors" in config, f"{name} missing colors block"
        assert config["archetype"] in VALID_ARCHETYPES, f"{name} bad archetype: {config['archetype']}"
        assert config["faction"] in VALID_FACTIONS, f"{name} bad faction: {config['faction']}"
        assert config["palette"] in VALID_PALETTES, f"{name} bad palette: {config['palette']}"


def test_bot_characters_use_bot_archetype():
    data = _load()
    assert data["steve"]["archetype"] == "bot"
    assert data["cryptolocker"]["archetype"] == "bot"


def test_crew_characters_use_crew_faction():
    data = _load()
    for name in ["sasha", "trevor", "neil", "lynx", "steve"]:
        assert data[name]["faction"] == "crew"


def test_corp_characters_use_corp_faction():
    data = _load()
    for name in ["enforcer", "cryptolocker", "syndicate", "auditor"]:
        assert data[name]["faction"] == "corp"


def test_colors_block_contains_spec_hex_values():
    data = _load()
    # Spot-check a sample of spec-documented hex values so drift is caught
    assert data["sasha"]["colors"]["suit"] == "#2C2C2C"
    assert data["neil"]["colors"]["jumpsuit"] == "#BDB76B"
    assert data["lynx"]["colors"]["sneakers"] == "#D32F2F"
    assert data["enforcer"]["colors"]["visor"] == "#FF0000"
    assert data["cryptolocker"]["colors"]["cage"] == "#FF0080"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_character_registry.py -v
```

Expected: `FAILED test_registry_file_exists` (file doesn't exist yet)

- [ ] **Step 3: Create the registry JSON**

Hex values are sourced directly from character spec sheets in `characters/*/spec.md` and `characters/baddies/profile.md`. Do not invent colors — copy from spec.

```json
{
  "sasha": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"suit": "#2C2C2C", "undershirt": "#A2CFFE", "glow": "#00FFFF"}
  },
  "trevor": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"jacket": "#1A1A1A", "terminal": "#39FF14", "boots": "#4B3621"}
  },
  "neil": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"jumpsuit": "#BDB76B", "diagnostic": "#00FF41"}
  },
  "lynx": {
    "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
    "colors": {"hoodie": "#1A1A1A", "sneakers": "#D32F2F", "gloves": "#00FFFF"}
  },
  "steve": {
    "archetype": "bot", "faction": "crew", "palette": "crew_cyan",
    "colors": {"chassis": "#A0A0A0", "display": "#00FFFF"}
  },
  "enforcer": {
    "archetype": "humanoid", "faction": "corp", "palette": "corp_grey",
    "colors": {"chassis": "#1A1A1A", "visor": "#FF0000"}
  },
  "cryptolocker": {
    "archetype": "bot", "faction": "corp", "palette": "corp_grey",
    "colors": {"chassis": "#2C2C2C", "cage": "#FF0080"}
  },
  "syndicate": {
    "archetype": "humanoid", "faction": "corp", "palette": "corp_grey",
    "colors": {"suit": "#1A1A1A", "accent": "#FF0080"}
  },
  "auditor": {
    "archetype": "humanoid", "faction": "corp", "palette": "corp_grey",
    "colors": {"suit": "#6B6B6B"}
  }
}
```

Save as `characters/characters_registry.json`.

**Note on Cryptolocker:** archetype `"bot"` maps to `bot_template.blend` which has a gyroscopic wheel base. The spec (baddies/profile.md) describes a 4-legged tank — the artist must replace the wheel rig after template duplication. This is a known limitation; a `"tank"` archetype is deferred to a future plan.

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_character_registry.py -v
```

Expected: 6 PASSED

- [ ] **Step 5: Commit**

```bash
git add characters/characters_registry.json tests/test_character_registry.py
git commit -m "feat: add characters_registry.json with all 9 show characters"
```

---

### Task 2: character_library.py — Pure Python Functions

**Files:**
- Create: `pipeline/character_library.py`
- Create: `tests/test_character_library.py`

These functions have no bpy dependency and can be tested without any mocking.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_character_library.py
import json
import os
import tempfile
from unittest.mock import MagicMock, patch


# ── load_registry ─────────────────────────────────────────────────────────────

def test_load_registry_reads_json():
    data = {"sasha": {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(data, f)
        path = f.name
    try:
        from pipeline.character_library import load_registry
        result = load_registry(path)
        assert result == data
    finally:
        os.unlink(path)


def test_load_registry_raises_on_missing_file():
    from pipeline.character_library import load_registry
    import pytest
    with pytest.raises(FileNotFoundError):
        load_registry("/nonexistent/path/registry.json")


# ── get_character_config ───────────────────────────────────────────────────────

def test_get_character_config_returns_correct_entry():
    from pipeline.character_library import get_character_config
    registry = {
        "sasha": {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"},
        "steve": {"archetype": "bot", "faction": "crew", "palette": "crew_cyan"},
    }
    result = get_character_config(registry, "sasha")
    assert result == {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}


def test_get_character_config_raises_on_unknown_name():
    from pipeline.character_library import get_character_config
    import pytest
    with pytest.raises(KeyError, match="unknown_char"):
        get_character_config({}, "unknown_char")


# ── get_template_name ─────────────────────────────────────────────────────────

def test_get_template_name_humanoid():
    from pipeline.character_library import get_template_name
    assert get_template_name("humanoid") == "humanoid_template.blend"


def test_get_template_name_bot():
    from pipeline.character_library import get_template_name
    assert get_template_name("bot") == "bot_template.blend"


def test_get_template_name_raises_on_unknown_archetype():
    from pipeline.character_library import get_template_name
    import pytest
    with pytest.raises(ValueError, match="vehicle"):
        get_template_name("vehicle")


# ── get_palette_colors ────────────────────────────────────────────────────────

def test_get_palette_colors_crew_cyan_has_primary():
    from pipeline.character_library import get_palette_colors
    colors = get_palette_colors("crew_cyan")
    assert "primary" in colors
    assert colors["primary"] == (0.0, 1.0, 1.0, 1.0)


def test_get_palette_colors_crew_cyan_secondary_is_navy():
    # World.md crew palette: Cyan, Navy, Construction Orange — not sky blue
    from pipeline.character_library import get_palette_colors
    colors = get_palette_colors("crew_cyan")
    assert "secondary" in colors
    assert colors["secondary"] == (0.0, 0.118, 0.376, 1.0)  # navy #003060


def test_get_palette_colors_crew_cyan_accent_is_construction_orange():
    from pipeline.character_library import get_palette_colors
    colors = get_palette_colors("crew_cyan")
    assert "accent" in colors
    assert colors["accent"] == (1.0, 0.420, 0.0, 1.0)


def test_get_palette_colors_corp_grey_has_primary():
    from pipeline.character_library import get_palette_colors
    colors = get_palette_colors("corp_grey")
    assert "primary" in colors
    assert colors["primary"] == (0.173, 0.173, 0.173, 1.0)


def test_get_palette_colors_corp_grey_secondary_is_crimson():
    # baddies/profile.md + World.md: enforcer visor is red; corp palette = Magenta + Crimson
    from pipeline.character_library import get_palette_colors
    colors = get_palette_colors("corp_grey")
    assert "secondary" in colors
    assert colors["secondary"] == (0.863, 0.078, 0.235, 1.0)  # crimson #DC143C


def test_get_palette_colors_corp_grey_accent_is_magenta():
    # cryptolocker cage + syndicate accent = corp magenta
    from pipeline.character_library import get_palette_colors
    colors = get_palette_colors("corp_grey")
    assert "accent" in colors
    assert colors["accent"] == (1.0, 0.0, 0.502, 1.0)


def test_get_palette_colors_raises_on_unknown_palette():
    from pipeline.character_library import get_palette_colors
    import pytest
    with pytest.raises(KeyError, match="neon_pink"):
        get_palette_colors("neon_pink")
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_character_library.py -v
```

Expected: `ImportError` or `ModuleNotFoundError` — `pipeline.character_library` doesn't exist yet

- [ ] **Step 3: Create `pipeline/character_library.py` with pure-Python functions**

```python
import json
import bpy

# Sourced from World.md §5 and character spec sheets.
# crew palette: Cyan + Navy + Construction Orange  (World.md)
# corp palette: Magenta + Crimson + Terminal Green (World.md, baddies/profile.md)
PALETTE_COLORS = {
    "crew_cyan": {
        "primary":   (0.0,   1.0,   1.0,   1.0),  # crew cyan glow  #00FFFF
        "secondary": (0.0,   0.118, 0.376, 1.0),  # crew navy       #003060
        "accent":    (1.0,   0.420, 0.0,   1.0),  # construction orange #FF6B00
    },
    "corp_grey": {
        "primary":   (0.173, 0.173, 0.173, 1.0),  # corp charcoal   #2C2C2C
        "secondary": (0.863, 0.078, 0.235, 1.0),  # crimson red     #DC143C (enforcer visor)
        "accent":    (1.0,   0.0,   0.502, 1.0),  # corp magenta    #FF0080 (cryptolocker cage)
    },
}

FACTION_VFX = {
    "crew": "data_steam_blue",
    "corp": "laser_grid_red",
}

EMOTION_STATES = ["Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"]

SPRITE_ANGLES = {
    "front":   (1.5708, 0.0, 0.0),
    "side":    (1.5708, 0.0, 1.5708),
    "quarter": (1.5708, 0.0, 0.7854),
}


def load_registry(registry_path):
    with open(registry_path, "r") as f:
        return json.load(f)


def get_character_config(registry, name):
    if name not in registry:
        raise KeyError(f"Character '{name}' not found in registry")
    return registry[name]


def get_template_name(archetype):
    if archetype == "humanoid":
        return "humanoid_template.blend"
    if archetype == "bot":
        return "bot_template.blend"
    raise ValueError(f"Unknown archetype: {archetype!r}")


def get_palette_colors(palette_name):
    if palette_name not in PALETTE_COLORS:
        raise KeyError(f"Palette '{palette_name}' not defined")
    return PALETTE_COLORS[palette_name]


def setup_emotion_shape_keys(obj):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    for name in EMOTION_STATES:
        obj.shape_key_add(name=name)
    return EMOTION_STATES[:]


def setup_sprite_cameras(scene, character_name):
    camera_names = []
    for angle_name, rotation in SPRITE_ANGLES.items():
        cam_data = bpy.data.cameras.new(f"{character_name}_{angle_name}_cam")
        cam_obj = bpy.data.objects.new(f"{character_name}_{angle_name}_cam", cam_data)
        scene.collection.objects.link(cam_obj)
        cam_obj.rotation_euler = rotation
        camera_names.append(cam_obj.name)
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_end = 12
    return camera_names


def link_library_vfx(scene, faction, library_path):
    vfx_name = FACTION_VFX[faction]
    with bpy.data.libraries.load(library_path, link=True) as (data_from, data_to):
        if vfx_name in data_from.node_groups:
            data_to.node_groups = [vfx_name]
    return vfx_name
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_character_library.py -v
```

Expected: 12 PASSED (all pure-Python tests)

- [ ] **Step 5: Commit**

```bash
git add pipeline/character_library.py tests/test_character_library.py
git commit -m "feat: add character_library.py with registry I/O and palette constants"
```

---

### Task 3: character_library.py — bpy-Dependent Helper Tests

**Files:**
- Modify: `tests/test_character_library.py` — add tests for setup_emotion_shape_keys, setup_sprite_cameras, link_library_vfx

- [ ] **Step 1: Add the failing tests to `tests/test_character_library.py`**

Append these tests to the bottom of `tests/test_character_library.py`:

```python
# ── setup_emotion_shape_keys ──────────────────────────────────────────────────

def test_setup_emotion_shape_keys_adds_basis_if_no_shape_keys():
    from pipeline.character_library import setup_emotion_shape_keys
    obj = MagicMock()
    obj.data.shape_keys = None
    setup_emotion_shape_keys(obj)
    obj.shape_key_add.assert_any_call(name="Basis")


def test_setup_emotion_shape_keys_adds_all_six_emotion_states():
    from pipeline.character_library import setup_emotion_shape_keys, EMOTION_STATES
    obj = MagicMock()
    obj.data.shape_keys = MagicMock()
    setup_emotion_shape_keys(obj)
    calls = [c.kwargs["name"] for c in obj.shape_key_add.call_args_list]
    for state in EMOTION_STATES:
        assert state in calls, f"Missing shape key: {state}"


def test_setup_emotion_shape_keys_returns_emotion_state_names():
    from pipeline.character_library import setup_emotion_shape_keys, EMOTION_STATES
    obj = MagicMock()
    obj.data.shape_keys = MagicMock()
    result = setup_emotion_shape_keys(obj)
    assert result == EMOTION_STATES


# ── setup_sprite_cameras ──────────────────────────────────────────────────────

def test_setup_sprite_cameras_creates_three_cameras():
    from pipeline.character_library import setup_sprite_cameras
    scene = MagicMock()
    with patch("pipeline.character_library.bpy") as mock_bpy:
        mock_bpy.data.cameras.new.return_value = MagicMock()
        mock_cam_obj = MagicMock()
        mock_cam_obj.name = "test_front_cam"
        mock_bpy.data.objects.new.return_value = mock_cam_obj
        setup_sprite_cameras(scene, "sasha")
    assert mock_bpy.data.cameras.new.call_count == 3


def test_setup_sprite_cameras_returns_three_names():
    from pipeline.character_library import setup_sprite_cameras
    scene = MagicMock()
    with patch("pipeline.character_library.bpy") as mock_bpy:
        mock_bpy.data.cameras.new.return_value = MagicMock()
        mock_cam_obj = MagicMock()
        mock_cam_obj.name = "sasha_front_cam"
        mock_bpy.data.objects.new.return_value = mock_cam_obj
        result = setup_sprite_cameras(scene, "sasha")
    assert len(result) == 3


def test_setup_sprite_cameras_sets_resolution_and_frame_end():
    from pipeline.character_library import setup_sprite_cameras
    scene = MagicMock()
    with patch("pipeline.character_library.bpy") as mock_bpy:
        mock_bpy.data.cameras.new.return_value = MagicMock()
        mock_bpy.data.objects.new.return_value = MagicMock()
        setup_sprite_cameras(scene, "sasha")
    assert scene.render.resolution_x == 512
    assert scene.render.resolution_y == 512
    assert scene.frame_end == 12


# ── link_library_vfx ──────────────────────────────────────────────────────────

def test_link_library_vfx_returns_correct_vfx_name_for_crew():
    from pipeline.character_library import link_library_vfx
    scene = MagicMock()
    with patch("pipeline.character_library.bpy") as mock_bpy:
        data_from = MagicMock()
        data_from.node_groups = ["data_steam_blue"]
        data_to = MagicMock()
        mock_bpy.data.libraries.load.return_value.__enter__ = MagicMock(return_value=(data_from, data_to))
        mock_bpy.data.libraries.load.return_value.__exit__ = MagicMock(return_value=False)
        result = link_library_vfx(scene, "crew", "library/devsecops_library.blend")
    assert result == "data_steam_blue"


def test_link_library_vfx_returns_correct_vfx_name_for_corp():
    from pipeline.character_library import link_library_vfx
    scene = MagicMock()
    with patch("pipeline.character_library.bpy") as mock_bpy:
        data_from = MagicMock()
        data_from.node_groups = ["laser_grid_red"]
        data_to = MagicMock()
        mock_bpy.data.libraries.load.return_value.__enter__ = MagicMock(return_value=(data_from, data_to))
        mock_bpy.data.libraries.load.return_value.__exit__ = MagicMock(return_value=False)
        result = link_library_vfx(scene, "corp", "library/devsecops_library.blend")
    assert result == "laser_grid_red"
```

- [ ] **Step 2: Run the new tests to verify they pass (bpy mock from conftest already handles this)**

```bash
pytest tests/test_character_library.py -v
```

Expected: all tests PASSED (conftest.py mocks `bpy` at module level; the `patch` calls override it locally for bpy-dependent tests)

- [ ] **Step 3: Commit**

```bash
git add tests/test_character_library.py
git commit -m "test: add bpy-dependent helper tests for character_library"
```

---

### Task 4: CreateCharacterOperator + ApplyFactionPaletteOperator

**Files:**
- Create: `pipeline/character_operators.py`
- Create: `tests/test_character_operators.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_character_operators.py
from unittest.mock import MagicMock, patch


# ── CreateCharacterOperator ───────────────────────────────────────────────────

def test_create_character_operator_has_correct_bl_idname():
    from pipeline.character_operators import CreateCharacterOperator
    assert CreateCharacterOperator.bl_idname == "pipeline.create_character"


def test_create_character_operator_cancels_if_no_character_name():
    from pipeline.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = ""
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_character_operator_cancels_if_registry_file_not_found():
    from pipeline.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "sasha"
    op.registry_path = "/nonexistent/registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    with patch("pipeline.character_operators.load_registry", side_effect=FileNotFoundError("not found")):
        result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_character_operator_cancels_if_character_not_in_registry():
    from pipeline.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "ghost"
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    with patch("pipeline.character_operators.load_registry", return_value={}):
        with patch("pipeline.character_operators.get_character_config", side_effect=KeyError("ghost")):
            result = op.execute(context)
    assert result == {"CANCELLED"}


def test_create_character_operator_returns_finished_on_success():
    from pipeline.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "sasha"
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    config = {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}
    with patch("pipeline.character_operators.load_registry", return_value={"sasha": config}):
        with patch("pipeline.character_operators.get_character_config", return_value=config):
            with patch("pipeline.character_operators.get_template_name", return_value="humanoid_template.blend"):
                with patch("pipeline.character_operators.bpy") as mock_bpy:
                    result = op.execute(context)
    assert result == {"FINISHED"}


def test_create_character_operator_calls_wm_link_with_correct_path():
    from pipeline.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = "sasha"
    op.registry_path = "characters/characters_registry.json"
    op.library_dir = "library/"
    context = MagicMock()
    config = {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}
    with patch("pipeline.character_operators.load_registry", return_value={"sasha": config}):
        with patch("pipeline.character_operators.get_character_config", return_value=config):
            with patch("pipeline.character_operators.get_template_name", return_value="humanoid_template.blend"):
                with patch("pipeline.character_operators.bpy") as mock_bpy:
                    op.execute(context)
    mock_bpy.ops.wm.link.assert_called_once_with(
        filepath="library/humanoid_template.blend",
        directory="library/humanoid_template.blend/Collection/",
        filename="sasha",
    )


# ── ApplyFactionPaletteOperator ───────────────────────────────────────────────

def test_apply_faction_palette_operator_has_correct_bl_idname():
    from pipeline.character_operators import ApplyFactionPaletteOperator
    assert ApplyFactionPaletteOperator.bl_idname == "pipeline.apply_faction_palette"


def test_apply_faction_palette_operator_cancels_if_no_selection():
    from pipeline.character_operators import ApplyFactionPaletteOperator
    op = ApplyFactionPaletteOperator()
    op.palette_name = "crew_cyan"
    context = MagicMock()
    context.selected_objects = []
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_apply_faction_palette_operator_cancels_if_unknown_palette():
    from pipeline.character_operators import ApplyFactionPaletteOperator
    op = ApplyFactionPaletteOperator()
    op.palette_name = "neon_pink"
    context = MagicMock()
    context.selected_objects = [MagicMock()]
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_apply_faction_palette_operator_returns_finished():
    from pipeline.character_operators import ApplyFactionPaletteOperator
    op = ApplyFactionPaletteOperator()
    op.palette_name = "crew_cyan"
    context = MagicMock()
    mesh_obj = MagicMock()
    mesh_obj.type = "MESH"
    mesh_obj.material_slots = []
    context.selected_objects = [mesh_obj]
    result = op.execute(context)
    assert result == {"FINISHED"}
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_character_operators.py -v
```

Expected: `ImportError` — `pipeline.character_operators` doesn't exist yet

- [ ] **Step 3: Create `pipeline/character_operators.py` with the first two operators**

```python
import bpy
from pipeline.character_library import (
    load_registry,
    get_character_config,
    get_template_name,
    get_palette_colors,
    setup_emotion_shape_keys,
    setup_sprite_cameras,
    link_library_vfx,
    PALETTE_COLORS,
    FACTION_VFX,
)


class CreateCharacterOperator(bpy.types.Operator):
    bl_idname = "pipeline.create_character"
    bl_label = "Create Character"
    bl_options = {"REGISTER", "UNDO"}

    character_name: bpy.props.StringProperty(name="Character Name", default="")
    registry_path: bpy.props.StringProperty(
        name="Registry Path", default="characters/characters_registry.json"
    )
    library_dir: bpy.props.StringProperty(name="Library Dir", default="library/")

    def execute(self, context):
        if not self.character_name:
            self.report({"ERROR"}, "Character name is required")
            return {"CANCELLED"}
        try:
            registry = load_registry(self.registry_path)
            config = get_character_config(registry, self.character_name)
        except (FileNotFoundError, KeyError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        template_name = get_template_name(config["archetype"])
        template_path = f"{self.library_dir}{template_name}"
        bpy.ops.wm.link(
            filepath=template_path,
            directory=f"{template_path}/Collection/",
            filename=self.character_name,
        )
        self.report({"INFO"}, f"Created '{self.character_name}' from {template_name}")
        return {"FINISHED"}


class ApplyFactionPaletteOperator(bpy.types.Operator):
    bl_idname = "pipeline.apply_faction_palette"
    bl_label = "Apply Faction Palette"
    bl_options = {"REGISTER", "UNDO"}

    palette_name: bpy.props.StringProperty(name="Palette Name", default="crew_cyan")

    def execute(self, context):
        selected = context.selected_objects
        if not selected:
            self.report({"ERROR"}, "No objects selected")
            return {"CANCELLED"}
        if self.palette_name not in PALETTE_COLORS:
            self.report({"ERROR"}, f"Unknown palette: {self.palette_name!r}")
            return {"CANCELLED"}
        colors = PALETTE_COLORS[self.palette_name]
        for obj in selected:
            if obj.type == "MESH":
                for slot in obj.material_slots:
                    if slot.material and slot.material.use_nodes:
                        for node in slot.material.node_tree.nodes:
                            if node.type == "BSDF_PRINCIPLED":
                                node.inputs["Base Color"].default_value = colors["primary"]
        self.report(
            {"INFO"}, f"Applied palette '{self.palette_name}' to {len(selected)} objects"
        )
        return {"FINISHED"}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_character_operators.py -v
```

Expected: all 10 tests PASSED

- [ ] **Step 5: Run the full suite to confirm no regressions**

```bash
pytest tests/ -v
```

Expected: all existing tests + new tests PASSED

- [ ] **Step 6: Commit**

```bash
git add pipeline/character_operators.py tests/test_character_operators.py
git commit -m "feat: add CreateCharacterOperator and ApplyFactionPaletteOperator"
```

---

### Task 5: BuildEmotionMapOperator + SetupSpriteCamerasOperator

**Files:**
- Modify: `pipeline/character_operators.py` — add two operators
- Modify: `tests/test_character_operators.py` — add tests for both

- [ ] **Step 1: Add failing tests to `tests/test_character_operators.py`**

Append to the bottom of `tests/test_character_operators.py`:

```python
# ── BuildEmotionMapOperator ───────────────────────────────────────────────────

def test_build_emotion_map_operator_has_correct_bl_idname():
    from pipeline.character_operators import BuildEmotionMapOperator
    assert BuildEmotionMapOperator.bl_idname == "pipeline.build_emotion_map"


def test_build_emotion_map_operator_cancels_if_no_active_object():
    from pipeline.character_operators import BuildEmotionMapOperator
    op = BuildEmotionMapOperator()
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_build_emotion_map_operator_cancels_if_not_mesh():
    from pipeline.character_operators import BuildEmotionMapOperator
    op = BuildEmotionMapOperator()
    context = MagicMock()
    context.active_object.type = "ARMATURE"
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_build_emotion_map_operator_calls_setup_emotion_shape_keys():
    from pipeline.character_operators import BuildEmotionMapOperator
    op = BuildEmotionMapOperator()
    context = MagicMock()
    context.active_object.type = "MESH"
    with patch("pipeline.character_operators.setup_emotion_shape_keys", return_value=["Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"]) as mock_setup:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_setup.assert_called_once_with(context.active_object)


# ── SetupSpriteCamerasOperator ────────────────────────────────────────────────

def test_setup_sprite_cameras_operator_has_correct_bl_idname():
    from pipeline.character_operators import SetupSpriteCamerasOperator
    assert SetupSpriteCamerasOperator.bl_idname == "pipeline.setup_sprite_cameras"


def test_setup_sprite_cameras_operator_cancels_if_no_character_name():
    from pipeline.character_operators import SetupSpriteCamerasOperator
    op = SetupSpriteCamerasOperator()
    op.character_name = ""
    context = MagicMock()
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_setup_sprite_cameras_operator_calls_setup_sprite_cameras():
    from pipeline.character_operators import SetupSpriteCamerasOperator
    op = SetupSpriteCamerasOperator()
    op.character_name = "sasha"
    context = MagicMock()
    with patch("pipeline.character_operators.setup_sprite_cameras", return_value=["sasha_front_cam", "sasha_side_cam", "sasha_quarter_cam"]) as mock_setup:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_setup.assert_called_once_with(context.scene, "sasha")
```

- [ ] **Step 2: Run new tests to verify they fail**

```bash
pytest tests/test_character_operators.py::test_build_emotion_map_operator_has_correct_bl_idname tests/test_character_operators.py::test_setup_sprite_cameras_operator_has_correct_bl_idname -v
```

Expected: `ImportError` — classes not defined yet

- [ ] **Step 3: Append the two operators to `pipeline/character_operators.py`**

```python
class BuildEmotionMapOperator(bpy.types.Operator):
    bl_idname = "pipeline.build_emotion_map"
    bl_label = "Build Emotion Map"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        obj = context.active_object
        if obj is None:
            self.report({"ERROR"}, "No active object")
            return {"CANCELLED"}
        if obj.type != "MESH":
            self.report({"ERROR"}, "Active object must be a mesh")
            return {"CANCELLED"}
        states = setup_emotion_shape_keys(obj)
        self.report({"INFO"}, f"Created {len(states)} emotion shape keys: {', '.join(states)}")
        return {"FINISHED"}


class SetupSpriteCamerasOperator(bpy.types.Operator):
    bl_idname = "pipeline.setup_sprite_cameras"
    bl_label = "Setup Sprite Cameras"
    bl_options = {"REGISTER", "UNDO"}

    character_name: bpy.props.StringProperty(name="Character Name", default="character")

    def execute(self, context):
        if not self.character_name:
            self.report({"ERROR"}, "Character name is required")
            return {"CANCELLED"}
        camera_names = setup_sprite_cameras(context.scene, self.character_name)
        self.report(
            {"INFO"}, f"Created {len(camera_names)} sprite cameras: {', '.join(camera_names)}"
        )
        return {"FINISHED"}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_character_operators.py -v
```

Expected: all tests PASSED

- [ ] **Step 5: Commit**

```bash
git add pipeline/character_operators.py tests/test_character_operators.py
git commit -m "feat: add BuildEmotionMapOperator and SetupSpriteCamerasOperator"
```

---

### Task 6: LinkLibraryVFXOperator

**Files:**
- Modify: `pipeline/character_operators.py` — add final operator
- Modify: `tests/test_character_operators.py` — add tests

- [ ] **Step 1: Add failing tests to `tests/test_character_operators.py`**

Append to the bottom of `tests/test_character_operators.py`:

```python
# ── LinkLibraryVFXOperator ────────────────────────────────────────────────────

def test_link_library_vfx_operator_has_correct_bl_idname():
    from pipeline.character_operators import LinkLibraryVFXOperator
    assert LinkLibraryVFXOperator.bl_idname == "pipeline.link_library_vfx"


def test_link_library_vfx_operator_cancels_if_unknown_faction():
    from pipeline.character_operators import LinkLibraryVFXOperator
    op = LinkLibraryVFXOperator()
    op.faction = "villain"
    op.library_path = "library/devsecops_library.blend"
    context = MagicMock()
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_link_library_vfx_operator_calls_link_library_vfx():
    from pipeline.character_operators import LinkLibraryVFXOperator
    op = LinkLibraryVFXOperator()
    op.faction = "crew"
    op.library_path = "library/devsecops_library.blend"
    context = MagicMock()
    with patch("pipeline.character_operators.link_library_vfx", return_value="data_steam_blue") as mock_link:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_link.assert_called_once_with(context.scene, "crew", "library/devsecops_library.blend")


def test_link_library_vfx_operator_returns_finished_for_corp():
    from pipeline.character_operators import LinkLibraryVFXOperator
    op = LinkLibraryVFXOperator()
    op.faction = "corp"
    op.library_path = "library/devsecops_library.blend"
    context = MagicMock()
    with patch("pipeline.character_operators.link_library_vfx", return_value="laser_grid_red"):
        result = op.execute(context)
    assert result == {"FINISHED"}
```

- [ ] **Step 2: Run new tests to verify they fail**

```bash
pytest tests/test_character_operators.py::test_link_library_vfx_operator_has_correct_bl_idname -v
```

Expected: `ImportError` — `LinkLibraryVFXOperator` not defined yet

- [ ] **Step 3: Append the operator to `pipeline/character_operators.py`**

```python
class LinkLibraryVFXOperator(bpy.types.Operator):
    bl_idname = "pipeline.link_library_vfx"
    bl_label = "Link Library VFX"
    bl_options = {"REGISTER", "UNDO"}

    faction: bpy.props.StringProperty(name="Faction", default="crew")
    library_path: bpy.props.StringProperty(
        name="Library Path", default="library/devsecops_library.blend"
    )

    def execute(self, context):
        if self.faction not in FACTION_VFX:
            self.report({"ERROR"}, f"Unknown faction: {self.faction!r}")
            return {"CANCELLED"}
        vfx_name = link_library_vfx(context.scene, self.faction, self.library_path)
        self.report({"INFO"}, f"Linked VFX node group '{vfx_name}' from library")
        return {"FINISHED"}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_character_operators.py -v
```

Expected: all tests PASSED

- [ ] **Step 5: Commit**

```bash
git add pipeline/character_operators.py tests/test_character_operators.py
git commit -m "feat: add LinkLibraryVFXOperator"
```

---

### Task 7: Register the 5 New Operators in `pipeline/__init__.py`

**Files:**
- Modify: `pipeline/__init__.py`
- Modify: `tests/test_registration.py`

- [ ] **Step 1: Read the existing test to understand the registration pattern**

Open `tests/test_registration.py`. The test imports `_classes` from `pipeline` and checks the tuple length. Confirm the current count before editing.

```bash
grep -n "_classes\|len\|count" tests/test_registration.py
```

- [ ] **Step 2: Add the registration test**

Open `tests/test_registration.py` and add this test after the existing ones:

```python
def test_character_operators_are_registered():
    from pipeline import _classes
    from pipeline.character_operators import (
        CreateCharacterOperator,
        ApplyFactionPaletteOperator,
        BuildEmotionMapOperator,
        SetupSpriteCamerasOperator,
        LinkLibraryVFXOperator,
    )
    class_names = [cls.__name__ for cls in _classes]
    assert "CreateCharacterOperator" in class_names
    assert "ApplyFactionPaletteOperator" in class_names
    assert "BuildEmotionMapOperator" in class_names
    assert "SetupSpriteCamerasOperator" in class_names
    assert "LinkLibraryVFXOperator" in class_names
```

- [ ] **Step 3: Run the test to verify it fails**

```bash
pytest tests/test_registration.py::test_character_operators_are_registered -v
```

Expected: FAILED — operators not in `_classes` yet

- [ ] **Step 4: Update `pipeline/__init__.py`**

Add the import and extend `_classes`. The complete updated file:

```python
import bpy
from pipeline import handlers
from pipeline.operators import PipelineModalOperator
from pipeline.modeling_operators import (
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
)
from pipeline.rigging_operators import (
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
)
from pipeline.animation_operators import (
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
)
from pipeline.asset_operators import (
    MarkAssetOperator,
    ClearAssetOperator,
)
from pipeline.shot_operators import BuildShotCollectionsOperator
from pipeline.render_operators import (
    CreatePBRShaderOperator,
    SetRenderSettingsOperator,
)
from pipeline.character_operators import (
    CreateCharacterOperator,
    ApplyFactionPaletteOperator,
    BuildEmotionMapOperator,
    SetupSpriteCamerasOperator,
    LinkLibraryVFXOperator,
)

_classes = (
    PipelineModalOperator,
    ApplyBooleansOperator,
    GreebifyOperator,
    SmartUnwrapOperator,
    BuildBoneChainOperator,
    AddIKConstraintOperator,
    AddDriverOperator,
    InsertKeyframesOperator,
    BuildCameraRigOperator,
    DollyZoomOperator,
    MarkAssetOperator,
    ClearAssetOperator,
    BuildShotCollectionsOperator,
    CreatePBRShaderOperator,
    SetRenderSettingsOperator,
    CreateCharacterOperator,
    ApplyFactionPaletteOperator,
    BuildEmotionMapOperator,
    SetupSpriteCamerasOperator,
    LinkLibraryVFXOperator,
)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    handlers.register()


def unregister():
    handlers.unregister()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
```

- [ ] **Step 5: Run the full test suite**

```bash
pytest tests/ -v
```

Expected: all tests PASSED (129 existing + new character tests)

- [ ] **Step 6: Commit**

```bash
git add pipeline/__init__.py tests/test_registration.py
git commit -m "feat: register 5 character operators in extension lifecycle"
```

---

## Self-Review Checklist

- [x] **Registry JSON** — all 9 characters, correct schema, validation tests
- [x] **character_library.py** — load_registry, get_character_config, get_template_name, get_palette_colors, setup_emotion_shape_keys, setup_sprite_cameras, link_library_vfx — all covered
- [x] **CreateCharacterOperator** — bl_idname, cancel on empty name, cancel on missing file, cancel on unknown character, FINISHED on success, wm.link args verified
- [x] **ApplyFactionPaletteOperator** — bl_idname, cancel on empty selection, cancel on unknown palette, FINISHED on success
- [x] **BuildEmotionMapOperator** — bl_idname, cancel on no active object, cancel on non-mesh, calls setup_emotion_shape_keys
- [x] **SetupSpriteCamerasOperator** — bl_idname, cancel on empty name, calls setup_sprite_cameras with correct args
- [x] **LinkLibraryVFXOperator** — bl_idname, cancel on unknown faction, calls link_library_vfx with correct args, FINISHED for both factions
- [x] **Registration** — all 5 operators in _classes, verified by test
- [x] No placeholders or TBDs
- [x] All function names consistent across tasks
