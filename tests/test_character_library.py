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
