import pytest
from pipeline.character.domain.character_schema import validate_character


def test_humanoid_without_an_anatomy_block_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew",
        "gen": {"head_count": 6.8, "build": "athletic"},
        "looks": {"default": {"pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*anatomy"):
        validate_character("sasha", cfg)


def test_valid_bot_passes():
    cfg = {
        "archetype": "bot", "faction": "crew", "palette": "crew_cyan",
        "colors": {"head_casing": "#C8B89A", "torso_casing": "#606060",
                   "arm_casing": "#C8B89A", "display": "#00FFFF", "wheel": "#2A2A2A"},
        "gen": {
            "bot_class": "companion", "display_type": "crt_boxy",
            "locomotion": "gyro_single", "antenna_style": "dual_bent",
            "detail_stickers": True,
            "signature_fx": [{"type": "screen_glow", "color": "#00FFFF"}],
        },
        "looks": {"default": {"pieces": [], "colors": {}}},
    }
    validate_character("steve", cfg)  # must not raise


def test_bot_missing_bot_class_raises():
    cfg = {
        "archetype": "bot", "faction": "crew", "palette": "crew_cyan",
        "colors": {},
        "gen": {
            "display_type": "crt_boxy", "locomotion": "gyro_single",
            "antenna_style": "dual_bent", "detail_stickers": True,
            "signature_fx": [],
        },
    }
    with pytest.raises(ValueError, match="steve.*bot_class"):
        validate_character("steve", cfg)


def test_new_schema_humanoid_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"build": "athletic", "gender": "female", "head_count": 6.8},
        "face": {"preset": "oval_sharp", "scale": 1.15},
        "skin": {"tone": "#B89870"},
        "hair": {"style": "bob", "color": "#3D2B1A"},
        "accessories": [],
        "fx": [],
        "looks": {"office": {"pieces": ["blazer"], "colors": {"blazer": "#2A3447"}}},
    }
    validate_character("sasha", cfg)


def test_new_schema_invalid_build_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "anatomy": {"build": "superhero", "gender": "female"},
        "looks": {"default": {"pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*build.*superhero"):
        validate_character("sasha", cfg)


def test_new_schema_all_9_characters_in_registry_pass():
    import json, os, pathlib
    chars_dir = pathlib.Path(os.path.dirname(__file__)) / ".." / "registry" / "characters"
    for f in sorted(chars_dir.glob("*.json")):
        cfg = json.loads(f.read_text())
        validate_character(f.stem, cfg)
