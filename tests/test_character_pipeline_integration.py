"""
Integration tests for the character pipeline.

These tests use the real characters_registry.json and real library constants.
bpy is mocked via conftest.py. All character data flows from the actual registry
file so any drift between the registry and the library/operators is caught here.
"""
import os
import pytest
from unittest.mock import MagicMock, patch

REGISTRY_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "characters", "characters_registry.json")
)

ALL_CHARACTERS = [
    "sasha", "trevor", "neil", "lynx", "steve",
    "enforcer", "cryptolocker", "syndicate", "auditor",
]


# ── Registry → library chain ──────────────────────────────────────────────────

@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_all_characters_load_from_real_registry(name):
    from pipeline.character.infrastructure.character_library import load_registry, get_character_config
    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)
    assert "archetype" in config
    assert "faction" in config
    assert "palette" in config
    assert "colors" in config or "costumes" in config or "look" in config or "looks" in config


@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_all_characters_resolve_to_valid_template(name):
    from pipeline.character.infrastructure.character_library import load_registry, get_character_config, get_template_name
    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)
    template = get_template_name(config["archetype"])
    assert template in ("humanoid_template.blend", "bot_template.blend")


@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_all_characters_palette_has_primary_secondary_accent(name):
    from pipeline.character.infrastructure.character_library import load_registry, get_character_config, get_palette_colors
    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)
    colors = get_palette_colors(config["palette"])
    assert set(colors.keys()) == {"primary", "secondary", "accent"}
    for role, rgba in colors.items():
        assert len(rgba) == 4, f"{name} {role} color must be a 4-tuple RGBA"


@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_all_characters_faction_maps_to_vfx_group(name):
    from pipeline.character.infrastructure.character_library import load_registry, get_character_config, FACTION_VFX
    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)
    faction = config["faction"]
    assert faction in FACTION_VFX, f"'{name}' faction '{faction}' not in FACTION_VFX"


# ── CreateCharacterOperator with real registry ────────────────────────────────

@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_create_character_operator_returns_finished_for_all_characters(name):
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = name
    op.registry_path = REGISTRY_PATH
    op.library_dir = "library/"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.bpy"):
        result = op.execute(context)
    assert result == {"FINISHED"}, f"Expected FINISHED for '{name}', got {result}"


@pytest.mark.parametrize("name,expected_template", [
    ("sasha",       "humanoid_template.blend"),
    ("trevor",      "humanoid_template.blend"),
    ("neil",        "humanoid_template.blend"),
    ("lynx",        "humanoid_template.blend"),
    ("steve",       "bot_template.blend"),
    ("enforcer",    "humanoid_template.blend"),
    ("cryptolocker","bot_template.blend"),
    ("syndicate",   "humanoid_template.blend"),
    ("auditor",     "humanoid_template.blend"),
])
def test_create_character_operator_links_correct_template(name, expected_template):
    from pipeline.character.infrastructure.character_operators import CreateCharacterOperator
    op = CreateCharacterOperator()
    op.character_name = name
    op.registry_path = REGISTRY_PATH
    op.library_dir = "library/"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.bpy") as mock_bpy:
        op.execute(context)
    filepath = mock_bpy.ops.wm.link.call_args.kwargs["filepath"]
    assert expected_template in filepath, (
        f"'{name}': expected '{expected_template}' in filepath, got '{filepath}'"
    )


# ── Palette + VFX operators with real constants ───────────────────────────────

@pytest.mark.parametrize("palette_name", ["crew_cyan", "corp_grey"])
def test_apply_faction_palette_returns_finished_for_real_palettes(palette_name):
    from pipeline.character.infrastructure.character_operators import ApplyFactionPaletteOperator
    op = ApplyFactionPaletteOperator()
    op.palette_name = palette_name
    context = MagicMock()
    context.selected_objects = [MagicMock()]
    result = op.execute(context)
    assert result == {"FINISHED"}


@pytest.mark.parametrize("faction,expected_vfx", [
    ("crew", "data_steam_blue"),
    ("corp", "laser_grid_red"),
])
def test_link_library_vfx_operator_delegates_correctly_for_real_factions(faction, expected_vfx):
    from pipeline.character.infrastructure.character_operators import LinkLibraryVFXOperator
    op = LinkLibraryVFXOperator()
    op.faction = faction
    op.library_path = "library/devsecops_library.blend"
    context = MagicMock()
    with patch("pipeline.character.infrastructure.character_operators.link_library_vfx", return_value=expected_vfx) as mock_link:
        result = op.execute(context)
    assert result == {"FINISHED"}
    mock_link.assert_called_once_with(context.scene, faction, "library/devsecops_library.blend")


# ── Full pipeline walkthrough per character ───────────────────────────────────

@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_full_character_pipeline_walkthrough(name):
    """
    Run the 4-operator pipeline for each character using real registry data:
    CreateCharacter → BuildEmotionMap (humanoids) → SetupSpriteCameras → LinkLibraryVFX
    """
    from pipeline.character.infrastructure.character_library import load_registry, get_character_config
    from pipeline.character.infrastructure.character_operators import (
        CreateCharacterOperator,
        BuildEmotionMapOperator,
        SetupSpriteCamerasOperator,
        LinkLibraryVFXOperator,
    )

    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)

    # Step 1: Create character from real registry
    op = CreateCharacterOperator()
    op.character_name = name
    op.registry_path = REGISTRY_PATH
    op.library_dir = "library/"
    with patch("pipeline.character.infrastructure.character_operators.bpy"):
        assert op.execute(MagicMock()) == {"FINISHED"}, f"CreateCharacter failed for '{name}'"

    # Step 2: Build emotion map — humanoid characters only (bots use screen expressions)
    if config["archetype"] == "humanoid":
        op2 = BuildEmotionMapOperator()
        ctx2 = MagicMock()
        ctx2.active_object.type = "MESH"
        emotion_states = ["Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"]
        with patch("pipeline.character.infrastructure.character_operators.setup_emotion_shape_keys", return_value=emotion_states):
            assert op2.execute(ctx2) == {"FINISHED"}, f"BuildEmotionMap failed for '{name}'"

    # Step 3: Setup sprite cameras
    op3 = SetupSpriteCamerasOperator()
    op3.character_name = name
    cam_names = [f"{name}_front_cam", f"{name}_side_cam", f"{name}_quarter_cam"]
    with patch("pipeline.character.infrastructure.character_operators.setup_sprite_cameras", return_value=cam_names):
        assert op3.execute(MagicMock()) == {"FINISHED"}, f"SetupSpriteCameras failed for '{name}'"

    # Step 4: Link faction VFX using real faction from registry
    from pipeline.character.infrastructure.character_library import FACTION_VFX
    op4 = LinkLibraryVFXOperator()
    op4.faction = config["faction"]
    op4.library_path = "library/devsecops_library.blend"
    expected_vfx = FACTION_VFX[config["faction"]]
    with patch("pipeline.character.infrastructure.character_operators.link_library_vfx", return_value=expected_vfx):
        assert op4.execute(MagicMock()) == {"FINISHED"}, f"LinkLibraryVFX failed for '{name}'"
