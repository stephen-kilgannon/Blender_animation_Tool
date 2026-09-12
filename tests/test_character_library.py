import json
import os
import pathlib
import tempfile
from unittest.mock import MagicMock, patch
import pytest


# ── load_registry ─────────────────────────────────────────────────────────────

def test_load_registry_reads_json():
    data = {"sasha": {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(data, f)
        path = f.name
    try:
        from pipeline.character.infrastructure.character_library import load_registry
        result = load_registry(path)
        assert result == data
    finally:
        os.unlink(path)


def test_load_registry_raises_on_missing_file():
    from pipeline.character.infrastructure.character_library import load_registry
    with pytest.raises(FileNotFoundError):
        load_registry("/nonexistent/path/registry.json")


def test_load_registry_from_directory(tmp_path):
    from pipeline.character.infrastructure.character_library import load_registry
    d = tmp_path / "chars"
    d.mkdir()
    (d / "alpha.json").write_text(json.dumps({"archetype": "humanoid"}))
    (d / "beta.json").write_text(json.dumps({"archetype": "bot"}))
    result = load_registry(str(d))
    assert result == {
        "alpha": {"archetype": "humanoid"},
        "beta":  {"archetype": "bot"},
    }


def test_load_registry_directory_sorted_by_name(tmp_path):
    from pipeline.character.infrastructure.character_library import load_registry
    d = tmp_path / "chars"
    d.mkdir()
    (d / "zebra.json").write_text(json.dumps({"archetype": "humanoid"}))
    (d / "alpha.json").write_text(json.dumps({"archetype": "bot"}))
    result = load_registry(str(d))
    assert list(result.keys()) == ["alpha", "zebra"]


def test_load_registry_file_path_still_works(tmp_path):
    from pipeline.character.infrastructure.character_library import load_registry
    f = tmp_path / "characters.json"
    f.write_text(json.dumps({"sasha": {"archetype": "humanoid"}}))
    result = load_registry(str(f))
    assert result == {"sasha": {"archetype": "humanoid"}}


# ── get_character_config ───────────────────────────────────────────────────────

def test_get_character_config_returns_correct_entry():
    from pipeline.character.infrastructure.character_library import get_character_config
    registry = {
        "sasha": {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"},
        "steve": {"archetype": "bot", "faction": "crew", "palette": "crew_cyan"},
    }
    result = get_character_config(registry, "sasha")
    assert result == {"archetype": "humanoid", "faction": "crew", "palette": "crew_cyan"}


def test_get_character_config_raises_on_unknown_name():
    from pipeline.character.infrastructure.character_library import get_character_config
    with pytest.raises(KeyError, match="unknown_char"):
        get_character_config({}, "unknown_char")


# ── get_template_name ─────────────────────────────────────────────────────────

def test_get_template_name_humanoid():
    from pipeline.character.infrastructure.character_library import get_template_name
    assert get_template_name("humanoid") == "humanoid_template.blend"


def test_get_template_name_bot():
    from pipeline.character.infrastructure.character_library import get_template_name
    assert get_template_name("bot") == "bot_template.blend"


def test_get_template_name_raises_on_unknown_archetype():
    from pipeline.character.infrastructure.character_library import get_template_name
    with pytest.raises(ValueError, match="vehicle"):
        get_template_name("vehicle")


# ── get_palette_colors ────────────────────────────────────────────────────────

def test_get_palette_colors_crew_cyan_has_primary():
    from pipeline.character.infrastructure.character_library import get_palette_colors
    colors = get_palette_colors("crew_cyan")
    assert "primary" in colors
    assert colors["primary"] == (0.0, 1.0, 1.0, 1.0)


def test_get_palette_colors_crew_cyan_secondary_is_navy():
    # World.md crew palette: Cyan, Navy, Construction Orange — not sky blue
    from pipeline.character.infrastructure.character_library import get_palette_colors
    colors = get_palette_colors("crew_cyan")
    assert "secondary" in colors
    assert colors["secondary"] == (0.0, 0.188, 0.376, 1.0)  # navy #003060


def test_get_palette_colors_crew_cyan_accent_is_construction_orange():
    from pipeline.character.infrastructure.character_library import get_palette_colors
    colors = get_palette_colors("crew_cyan")
    assert "accent" in colors
    assert colors["accent"] == (1.0, 0.420, 0.0, 1.0)


def test_get_palette_colors_corp_grey_has_primary():
    from pipeline.character.infrastructure.character_library import get_palette_colors
    colors = get_palette_colors("corp_grey")
    assert "primary" in colors
    assert colors["primary"] == (0.173, 0.173, 0.173, 1.0)


def test_get_palette_colors_corp_grey_secondary_is_crimson():
    # baddies/profile.md + World.md: enforcer visor is red; corp palette = Magenta + Crimson
    from pipeline.character.infrastructure.character_library import get_palette_colors
    colors = get_palette_colors("corp_grey")
    assert "secondary" in colors
    assert colors["secondary"] == (0.863, 0.078, 0.235, 1.0)  # crimson #DC143C


def test_get_palette_colors_corp_grey_accent_is_magenta():
    # cryptolocker cage + syndicate accent = corp magenta
    from pipeline.character.infrastructure.character_library import get_palette_colors
    colors = get_palette_colors("corp_grey")
    assert "accent" in colors
    assert colors["accent"] == (1.0, 0.0, 0.502, 1.0)


def test_get_palette_colors_raises_on_unknown_palette():
    from pipeline.character.infrastructure.character_library import get_palette_colors
    with pytest.raises(KeyError, match="neon_pink"):
        get_palette_colors("neon_pink")


# ── setup_emotion_shape_keys ──────────────────────────────────────────────────

def test_setup_emotion_shape_keys_adds_basis_if_no_shape_keys():
    from pipeline.character.infrastructure.character_library import setup_emotion_shape_keys
    obj = MagicMock()
    obj.data.shape_keys = None
    setup_emotion_shape_keys(obj)
    obj.shape_key_add.assert_any_call(name="Basis")


def test_setup_emotion_shape_keys_adds_all_six_emotion_states():
    from pipeline.character.infrastructure.character_library import setup_emotion_shape_keys, EMOTION_STATES
    obj = MagicMock()
    obj.data.shape_keys = MagicMock()
    setup_emotion_shape_keys(obj)
    calls = [c.kwargs["name"] for c in obj.shape_key_add.call_args_list]
    for state in EMOTION_STATES:
        assert state in calls, f"Missing shape key: {state}"


def test_setup_emotion_shape_keys_returns_emotion_state_names():
    from pipeline.character.infrastructure.character_library import setup_emotion_shape_keys, EMOTION_STATES
    obj = MagicMock()
    obj.data.shape_keys = MagicMock()
    result = setup_emotion_shape_keys(obj)
    assert result == EMOTION_STATES


# ── setup_sprite_cameras ──────────────────────────────────────────────────────

def test_setup_sprite_cameras_creates_three_cameras():
    from pipeline.character.infrastructure.character_library import setup_sprite_cameras
    scene = MagicMock()
    with patch("pipeline.character.infrastructure.character_library.bpy") as mock_bpy:
        mock_bpy.data.cameras.new.return_value = MagicMock()
        mock_cam_obj = MagicMock()
        mock_cam_obj.name = "test_front_cam"
        mock_bpy.data.objects.new.return_value = mock_cam_obj
        setup_sprite_cameras(scene, "sasha")
    assert mock_bpy.data.cameras.new.call_count == 3


def test_setup_sprite_cameras_returns_three_names():
    from pipeline.character.infrastructure.character_library import setup_sprite_cameras, SPRITE_ANGLES
    scene = MagicMock()
    with patch("pipeline.character.infrastructure.character_library.bpy") as mock_bpy:
        mock_bpy.data.cameras.new.return_value = MagicMock()
        mock_objs = []
        for angle in SPRITE_ANGLES:
            m = MagicMock()
            m.name = f"sasha_{angle}_cam"
            mock_objs.append(m)
        mock_bpy.data.objects.new.side_effect = mock_objs
        result = setup_sprite_cameras(scene, "sasha")
    expected = [f"sasha_{angle}_cam" for angle in SPRITE_ANGLES]
    assert result == expected


def test_setup_sprite_cameras_sets_resolution_and_frame_end():
    from pipeline.character.infrastructure.character_library import setup_sprite_cameras
    scene = MagicMock()
    with patch("pipeline.character.infrastructure.character_library.bpy") as mock_bpy:
        mock_bpy.data.cameras.new.return_value = MagicMock()
        mock_bpy.data.objects.new.return_value = MagicMock()
        setup_sprite_cameras(scene, "sasha")
    assert scene.render.resolution_x == 512
    assert scene.render.resolution_y == 512
    assert scene.frame_end == 12


# ── link_library_vfx ──────────────────────────────────────────────────────────

def test_link_library_vfx_returns_correct_vfx_name_for_crew():
    from pipeline.character.infrastructure.character_library import link_library_vfx
    scene = MagicMock()
    with patch("pipeline.character.infrastructure.character_library.bpy") as mock_bpy:
        data_from = MagicMock()
        data_from.node_groups = ["data_steam_blue"]
        data_to = MagicMock()
        mock_bpy.data.libraries.load.return_value.__enter__.return_value = (data_from, data_to)
        result = link_library_vfx(scene, "crew", "library/devsecops_library.blend")
    assert result == "data_steam_blue"


def test_link_library_vfx_returns_correct_vfx_name_for_corp():
    from pipeline.character.infrastructure.character_library import link_library_vfx
    scene = MagicMock()
    with patch("pipeline.character.infrastructure.character_library.bpy") as mock_bpy:
        data_from = MagicMock()
        data_from.node_groups = ["laser_grid_red"]
        data_to = MagicMock()
        mock_bpy.data.libraries.load.return_value.__enter__.return_value = (data_from, data_to)
        result = link_library_vfx(scene, "corp", "library/devsecops_library.blend")
    assert result == "laser_grid_red"


def test_link_library_vfx_skips_assignment_if_group_absent():
    from pipeline.character.infrastructure.character_library import link_library_vfx
    scene = MagicMock()
    with patch("pipeline.character.infrastructure.character_library.bpy") as mock_bpy:
        data_from = MagicMock()
        data_from.node_groups = []
        data_to = MagicMock()
        mock_bpy.data.libraries.load.return_value.__enter__.return_value = (data_from, data_to)
        result = link_library_vfx(scene, "crew", "library/devsecops_library.blend")
    assert result == "data_steam_blue"
    assert "node_groups" not in data_to.__dict__
