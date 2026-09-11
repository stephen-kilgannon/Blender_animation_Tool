import json
import os
import pytest

REGISTRY_PATH = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "characters", "characters_registry.json"
))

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


def test_all_characters_pass_schema_validation():
    from pipeline.character.domain.character_schema import validate_character
    data = _load()
    for name, cfg in data.items():
        validate_character(name, cfg)  # raises on failure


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


# ── Humanoid gen field presence ───────────────────────────────────────────────

def test_all_humanoids_have_skin_tone():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        assert "skin_tone" in data[name]["gen"], f"{name} missing skin_tone"


def test_all_humanoids_have_face_scale():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        assert "face_scale" in data[name]["gen"], f"{name} missing face_scale"


def test_all_humanoids_have_hair_dict():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        hair = data[name]["gen"]["hair"]
        assert isinstance(hair, dict), f"{name} hair must be a dict"
        assert "style" in hair and "color" in hair, f"{name} hair missing style or color"


def test_all_humanoids_have_costumes():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        has_look = data[name].get("looks") or data[name].get("look") or data[name].get("costumes")
        assert has_look, f"{name} missing costumes/look/looks block"


def test_all_humanoids_accessories_are_dicts():
    data = _load()
    humanoids = ["sasha", "trevor", "neil", "lynx", "enforcer", "syndicate", "auditor"]
    for name in humanoids:
        for acc in data[name]["gen"]["accessories"]:
            assert isinstance(acc, dict), f"{name} accessory must be dict, got {acc!r}"
            assert "type" in acc and "color" in acc and "attach" in acc


# ── Bot-specific fields ───────────────────────────────────────────────────────

def test_bots_have_bot_class():
    data = _load()
    assert data["steve"]["gen"]["bot_class"] == "companion"
    assert data["cryptolocker"]["gen"]["bot_class"] == "heavy_mech"


def test_bots_use_locomotion_not_wheel_base():
    data = _load()
    for name in ["steve", "cryptolocker"]:
        assert "locomotion" in data[name]["gen"], f"{name} missing locomotion"
        assert "wheel_base" not in data[name]["gen"], f"{name} still has deprecated wheel_base"


def test_steve_has_split_casing_colors():
    data = _load()
    colors = data["steve"]["colors"]
    assert "head_casing" in colors
    assert "torso_casing" in colors
    assert "chassis" not in colors, "Steve must use head_casing/torso_casing, not chassis"


# ── Spec-correct hex spot-checks ──────────────────────────────────────────────

def test_sasha_correct_skin_tone():
    data = _load()
    assert data["sasha"]["gen"]["skin_tone"] == "#B89870"


def test_sasha_correct_hair():
    data = _load()
    hair = data["sasha"]["gen"]["hair"]
    assert hair["style"] == "bob"
    assert hair["color"] == "#3D2B1A"


def test_trevor_head_count_is_7():
    data = _load()
    assert data["trevor"]["gen"]["head_count"] == pytest.approx(7.0)


def test_neil_build_is_lean():
    data = _load()
    assert data["neil"]["gen"]["build"] == "lean"


def test_enforcer_head_count_is_6_8():
    data = _load()
    assert data["enforcer"]["gen"]["head_count"] == pytest.approx(6.8)


def test_enforcer_visor_color():
    data = _load()
    assert data["enforcer"]["colors"]["visor"] == "#DC143C"


def test_cryptolocker_cage_color():
    data = _load()
    assert data["cryptolocker"]["colors"]["cage"] == "#FF00FF"


def test_auditor_silhouette_is_hunched():
    data = _load()
    assert data["auditor"]["gen"]["silhouette"] == "hunched"


def test_signature_fx_present_for_all():
    data = _load()
    for name, cfg in data.items():
        assert "signature_fx" in cfg["gen"], f"{name} missing signature_fx"
