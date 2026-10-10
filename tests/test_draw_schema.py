import json
import pathlib

import pytest

from pipeline.draw.schema import (
    SCHEMA_NAMES, load_schema, validate, validate_registry,
)

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _sasha():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def test_all_four_schemas_load():
    for name in SCHEMA_NAMES:
        assert load_schema(name, REG)["title"] == name


def test_unknown_schema_raises_and_names_the_valid_ones():
    with pytest.raises(ValueError) as exc:
        load_schema("prop", REG)
    assert "character" in str(exc.value)


def test_the_whole_registry_validates():
    validate_registry(REG)


def test_sasha_validates_against_the_character_schema():
    validate("character", _sasha(), "sasha", REG)


def test_a_missing_palette_role_is_rejected():
    cfg = _sasha()
    cfg["palette"] = {k: v for k, v in cfg["palette"].items() if k != "suit"}
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "suit" in str(exc.value)


def test_a_malformed_hex_colour_is_rejected():
    cfg = _sasha()
    cfg["palette"]["suit"] = "2A3447"
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "palette" in str(exc.value)


def test_head_count_outside_the_numeric_range_is_rejected():
    cfg = _sasha()
    cfg["anatomy"]["head_count"] = 42.0
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "head_count" in str(exc.value)


def test_a_girth_with_one_number_is_rejected():
    cfg = _sasha()
    cfg["anatomy"]["girths"] = {"waist": [0.45]}
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_an_unknown_top_level_key_is_rejected():
    cfg = _sasha()
    cfg["mood"] = "brooding"
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "mood" in str(exc.value)


def test_an_unknown_face_proportion_key_is_rejected():
    cfg = _sasha()
    cfg["face"]["proportions"]["temple_line"] = 0.5
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "temple_line" in str(exc.value)


def test_a_face_proportion_out_of_range_is_rejected():
    cfg = _sasha()
    cfg["face"]["proportions"]["eye_line"] = 3.0
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_a_look_with_no_pieces_is_rejected():
    cfg = _sasha()
    look = next(iter(cfg["looks"]))
    cfg["looks"][look]["pieces"] = []
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_a_look_cannot_carry_its_own_colours_because_the_palette_is_the_one_source():
    cfg = _sasha()
    look = next(iter(cfg["looks"]))
    cfg["looks"][look]["colors"] = {"suit": "#3A4A5A"}
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "colors" in str(exc.value)


def test_the_error_message_names_the_instance_path():
    cfg = _sasha()
    cfg["style"]["shadow_shift"] = 5.0
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "style/shadow_shift" in str(exc.value)


def test_a_wardrobe_part_with_an_unknown_prim_is_rejected():
    doc = {"piece": "cape",
           "parts": [{"prim": "cylinder", "mat": "suit", "weight": "contour",
                      "layer_hint": "garment"}]}
    with pytest.raises(ValueError) as exc:
        validate("wardrobe", doc, "cape", REG)
    assert "prim" in str(exc.value)


def test_a_wardrobe_part_with_a_raw_line_width_is_rejected():
    doc = {"piece": "cape",
           "parts": [{"prim": "panel", "mat": "suit", "weight": "contour",
                      "layer_hint": "garment", "line_width": 16}]}
    with pytest.raises(ValueError) as exc:
        validate("wardrobe", doc, "cape", REG)
    assert "line_width" in str(exc.value)


def test_a_wardrobe_part_with_an_unknown_role_is_rejected():
    doc = {"piece": "cape",
           "parts": [{"prim": "panel", "mat": "leather", "weight": "contour",
                      "layer_hint": "garment"}]}
    with pytest.raises(ValueError):
        validate("wardrobe", doc, "cape", REG)


def test_a_bodypart_with_an_unknown_name_is_rejected():
    doc = {"part": "tail", "mirror": False,
           "parts": [{"prim": "tube", "mat": "skin", "weight": "contour",
                      "layer_hint": "body"}]}
    with pytest.raises(ValueError):
        validate("bodypart", doc, "tail", REG)


@pytest.mark.parametrize("offset", [[0.0, 0.1], [0.0, 0.1, 0.0, 0.0], [0.0, "x", 0.0], [0, 2.0, 0]])
def test_a_malformed_anatomy_offset_is_rejected(offset):
    cfg = _sasha()
    cfg["anatomy"]["offsets"] = {"knee": offset}
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "offsets" in str(exc.value)


@pytest.mark.parametrize("views", [[], ["back"], ["front", "front"], "front"])
def test_a_malformed_views_filter_is_rejected(views):
    doc = {"piece": "cape",
           "parts": [{"prim": "seam", "mat": "suit", "weight": "detail",
                      "layer_hint": "garment", "views": views}]}
    with pytest.raises(ValueError) as exc:
        validate("wardrobe", doc, "cape", REG)
    assert "views" in str(exc.value)


def test_a_views_filter_naming_known_views_is_accepted():
    doc = {"piece": "cape",
           "parts": [{"prim": "seam", "mat": "suit", "weight": "detail",
                      "layer_hint": "garment", "views": ["front", "quarter"]}]}
    validate("wardrobe", doc, "cape", REG)


def test_the_part_definition_is_identical_in_both_schemas():
    w = load_schema("wardrobe", REG)["$defs"]["part"]
    b = load_schema("bodypart", REG)["$defs"]["part"]
    assert w == b, "the two copies of the part definition have drifted"


def test_the_schema_role_enum_matches_the_role_vocabulary():
    from pipeline.draw.constants import ROLES
    assert set(load_schema("wardrobe", REG)["$defs"]["part"]["properties"]["mat"]["enum"]) == ROLES


@pytest.mark.parametrize("schema,keys,want", [
    ("feature", ("properties", "parts", "items", "properties", "mat", "enum"), "ROLES"),
    ("character", ("properties", "palette", "propertyNames", "enum"), "ROLES"),
    ("character", ("properties", "palette", "required"), "BASE_ROLES"),
])
def test_every_schema_role_list_matches_its_vocabulary(schema, keys, want):
    from pipeline.draw.constants import ROLES
    from pipeline.draw.palette import BASE_ROLES
    node = load_schema(schema, REG)
    for key in keys:
        node = node[key]
    assert sorted(node) == sorted({"ROLES": ROLES, "BASE_ROLES": BASE_ROLES}[want])


def test_the_legacy_humanoid_validator_is_gone():
    import pipeline.character.domain.character_schema as cs
    assert not hasattr(cs, "_validate_humanoid_legacy")
    assert not hasattr(cs, "_HUMANOID_REQUIRED_GEN")


def test_validate_character_still_accepts_every_registry_file():
    from pipeline.character.domain.character_schema import validate_character
    for path in (ROOT / "registry" / "characters").glob("*.json"):
        validate_character(path.stem, json.loads(path.read_text(encoding="utf-8")))


def test_validate_character_tolerates_a_missing_jsonschema_as_inside_blender():
    from unittest.mock import patch
    from pipeline.character.domain.character_schema import validate_character
    cfg = _sasha()
    cfg["mood"] = "brooding"
    with patch.dict("sys.modules", {"jsonschema": None}):
        validate_character("sasha", cfg)


def test_validate_character_routes_a_draw_bot_through_the_schema():
    from pipeline.character.domain.character_schema import validate_character
    cfg = json.loads((ROOT / "registry" / "characters" / "steve.json").read_text(encoding="utf-8"))
    validate_character("steve", cfg)
    cfg["mood"] = "brooding"
    with pytest.raises(ValueError) as exc:
        validate_character("steve", cfg)
    assert "mood" in str(exc.value)


def test_validate_character_routes_a_draw_character_through_the_schema():
    from pipeline.character.domain.character_schema import validate_character
    cfg = _sasha()
    cfg["mood"] = "brooding"
    with pytest.raises(ValueError) as exc:
        validate_character("sasha", cfg)
    assert "mood" in str(exc.value)


@pytest.mark.parametrize("block,key", [("eyes", "iris_color"), ("mouth", "lip_color")])
def test_the_old_face_colour_keys_are_schema_errors(block, key):
    cfg = _sasha()
    cfg["face"][block][key] = "#6E8E7A"
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert key in str(exc.value)


def test_a_faceless_humanoid_validates_without_face_and_emotions():
    cfg = _sasha()
    del cfg["face"], cfg["emotions"]
    validate("character", cfg, "masked", REG)


@pytest.mark.parametrize("drop", ["face", "emotions"])
def test_a_humanoid_with_only_one_of_face_and_emotions_fails(drop):
    cfg = _sasha()
    del cfg[drop]
    with pytest.raises(ValueError):
        validate("character", cfg, "half", REG)
