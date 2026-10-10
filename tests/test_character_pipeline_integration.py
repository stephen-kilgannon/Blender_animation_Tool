"""
Integration tests for the character pipeline.

These tests use the real registry/characters/ files and real library constants.
bpy is mocked via conftest.py. All character data flows from the actual registry
file so any drift between the registry and the library/operators is caught here.
"""
import os
import pytest
from unittest.mock import MagicMock, patch

REGISTRY_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "registry", "characters")
)

ALL_CHARACTERS = [
    "sasha", "trevor", "neil", "lynx", "steve",
    "enforcer", "cryptolocker", "syndicate", "auditor",
]


# ── Registry → library chain ──────────────────────────────────────────────────

@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_all_characters_load_from_real_registry(name):
    from pipeline.character.domain.registry import load_registry
    from pipeline.character.infrastructure.character_library import get_character_config
    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)
    assert "archetype" in config
    assert "faction" in config
    assert "palette" in config
    assert "colors" in config or "costumes" in config or "look" in config or "looks" in config


@pytest.mark.parametrize("name", ALL_CHARACTERS)
def test_all_characters_faction_maps_to_vfx_group(name):
    from pipeline.character.domain.registry import load_registry
    from pipeline.character.infrastructure.character_library import get_character_config, FACTION_VFX
    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)
    faction = config["faction"]
    assert faction in FACTION_VFX, f"'{name}' faction '{faction}' not in FACTION_VFX"


# ── VFX operators with real constants ───────────────────────────────────────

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
    Run the 3-operator pipeline for each character using real registry data:
    BuildEmotionMap (humanoids) → SetupSpriteCameras → LinkLibraryVFX
    """
    from pipeline.character.domain.registry import load_registry
    from pipeline.character.infrastructure.character_library import get_character_config
    from pipeline.character.infrastructure.character_operators import (
        BuildEmotionMapOperator,
        SetupSpriteCamerasOperator,
        LinkLibraryVFXOperator,
    )

    registry = load_registry(REGISTRY_PATH)
    config = get_character_config(registry, name)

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
