import pytest
from pipeline.character.domain.character_schema import validate_character


def test_valid_humanoid_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    validate_character("sasha", cfg)  # must not raise


def test_missing_gen_field_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic",
            # face_scale missing
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*face_scale"):
        validate_character("sasha", cfg)


def test_invalid_hair_style_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "mohawk", "color": "#000000"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*hair.*mohawk"):
        validate_character("sasha", cfg)


def test_invalid_accessory_type_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe",
            "accessories": [{"type": "jetpack", "color": "#000", "attach": "full_body"}],
            "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*accessory.*jetpack"):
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


def test_humanoid_missing_costumes_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        # costumes missing
    }
    with pytest.raises(ValueError, match="sasha.*costumes"):
        validate_character("sasha", cfg)


def test_hair_with_highlight_color_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A", "highlight_color": "#6B4A2A"},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    validate_character("sasha", cfg)  # must not raise


def test_hair_with_strand_count_passes():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A", "strand_count": 3},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    validate_character("sasha", cfg)  # must not raise


def test_hair_invalid_strand_count_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew", "palette": "crew_cyan",
        "gen": {
            "head_count": 6.8, "build": "athletic", "face_scale": 1.0,
            "body_template": "humanoid_template", "skin_tone": "#B89870",
            "hair": {"style": "bob", "color": "#3D2B1A", "strand_count": -1},
            "silhouette": "clean_severe", "accessories": [], "signature_fx": [],
        },
        "costumes": {"default": {"frame": 1, "pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="sasha.*strand_count"):
        validate_character("sasha", cfg)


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
