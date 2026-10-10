import pytest
from pipeline.character.domain.character_schema import validate_character


def test_humanoid_without_an_anatomy_block_raises():
    cfg = {
        "archetype": "humanoid", "faction": "crew",
        "gen": {"head_count": 6.8, "build": "athletic"},
        "looks": {"default": {"pieces": [], "colors": {}}},
    }
    with pytest.raises(ValueError, match="(?s)sasha.*anatomy"):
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


def _steve():
    import json, pathlib
    path = pathlib.Path(__file__).parent.parent / "registry" / "characters" / "steve.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_a_bot_must_declare_its_gen_block():
    cfg = _steve()
    del cfg["gen"]
    with pytest.raises(ValueError, match="(?s)steve.*gen"):
        validate_character("steve", cfg)


def test_a_bot_class_outside_the_schema_vocabulary_fails():
    cfg = _steve()
    cfg["gen"]["bot_class"] = "heavy_mech"
    with pytest.raises(ValueError, match="(?s)steve.*bot_class"):
        validate_character("steve", cfg)


def test_a_humanoid_carries_no_gen_block():
    import json, pathlib
    path = pathlib.Path(__file__).parent.parent / "registry" / "characters" / "sasha.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["gen"] = {}
    with pytest.raises(ValueError, match="(?s)sasha.*gen"):
        validate_character("sasha", cfg)


def test_every_bot_class_in_the_schema_has_a_character_using_it():
    import glob, json
    from pipeline.draw.schema import load_schema
    enum = set(load_schema("character")["properties"]["gen"]["properties"]["bot_class"]["enum"])
    declared = {json.loads(open(f, encoding="utf-8").read()).get("gen", {}).get("bot_class")
                for f in glob.glob("registry/characters/*.json")} - {None}
    assert enum == declared


def test_the_python_validation_vocabulary_is_gone():
    import pipeline.character.domain.character_schema as cs
    assert not [n for n in dir(cs) if n.startswith("VALID_")]
