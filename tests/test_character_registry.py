import json
import os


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
