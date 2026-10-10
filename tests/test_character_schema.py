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


def test_no_template_generator_modules_remain():
    import importlib
    import pytest as _pytest
    for name in ("gen_bot_template", "gen_heavy_mech_template"):
        with _pytest.raises(ModuleNotFoundError):
            importlib.import_module(
                f"pipeline.character.infrastructure.{name}"
            )


def test_every_declared_bot_class_has_a_character_using_it():
    import glob
    import json
    from pipeline.character.domain.character_schema import VALID_BOT_CLASSES
    declared = set()
    for f in sorted(glob.glob("registry/characters/*.json")):
        cfg = json.loads(open(f, encoding="utf-8").read())
        bc = cfg.get("gen", {}).get("bot_class")
        if bc:
            declared.add(bc)
    unused = VALID_BOT_CLASSES - declared
    assert not unused, (
        f"these bot classes are in the enum but no character uses them: "
        f"{sorted(unused)}"
    )
