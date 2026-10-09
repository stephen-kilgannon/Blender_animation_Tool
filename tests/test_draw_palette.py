import json
import pathlib

import pytest

from pipeline.draw.constants import ROLES
from pipeline.draw.palette import (
    BASE_ROLES, DERIVED_SUFFIXES, build_palette, resolve_role, shift_hex,
)

ROOT = pathlib.Path(__file__).parent.parent


def _sasha():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def _built():
    cfg = _sasha()
    return build_palette(cfg["palette"], cfg["style"])


def _lum(h):
    return sum(int(h[i:i + 2], 16) for i in (1, 3, 5))


def test_base_roles_are_a_subset_of_the_role_vocabulary():
    assert set(BASE_ROLES) <= ROLES


def test_derived_suffixes_are_shadow_and_highlight():
    assert DERIVED_SUFFIXES == (".shadow", ".hi")


def test_sasha_palette_is_a_dict_not_a_faction_name():
    assert isinstance(_sasha()["palette"], dict)


def test_sasha_declares_every_base_role():
    assert set(BASE_ROLES) <= set(_sasha()["palette"])


def test_line_colour_is_a_warm_near_black_not_pure_black():
    line = _sasha()["palette"]["line"].lower()
    assert line != "#000000"
    r, g, b = (int(line[i:i + 2], 16) for i in (1, 3, 5))
    assert r > b, "line colour must be warm: red above blue"
    assert max(r, g, b) < 64, "line colour must still read as near-black"


def test_line_warm_is_lighter_than_line():
    p = _sasha()["palette"]
    assert _lum(p["line.warm"]) > _lum(p["line"])


def test_build_palette_resolves_every_role_in_the_vocabulary():
    assert set(_built()) == ROLES


def test_derived_shadow_is_darker_than_its_base():
    built = _built()
    for base in ("skin", "hair", "suit", "shirt"):
        assert _lum(built[f"{base}.shadow"]) < _lum(built[base]), base


def test_derived_highlight_is_lighter_than_its_base():
    built = _built()
    for base in ("skin", "hair"):
        assert _lum(built[f"{base}.hi"]) > _lum(built[base]), base


def test_the_shift_comes_from_the_style_block_not_a_hardcoded_darken():
    cfg = _sasha()
    mild = build_palette(cfg["palette"], {**cfg["style"], "shadow_shift": -0.10})
    harsh = build_palette(cfg["palette"], {**cfg["style"], "shadow_shift": -0.60})
    assert _lum(harsh["suit.shadow"]) < _lum(mild["suit.shadow"])


def test_an_explicit_derived_colour_overrides_the_derivation():
    cfg = _sasha()
    built = build_palette({**cfg["palette"], "suit.shadow": "#000102"}, cfg["style"])
    assert built["suit.shadow"].lower() == "#000102"


def test_a_missing_base_role_raises_and_names_it():
    cfg = _sasha()
    incomplete = {k: v for k, v in cfg["palette"].items() if k != "suit"}
    with pytest.raises(KeyError) as exc:
        build_palette(incomplete, cfg["style"])
    assert "suit" in str(exc.value)


def test_resolve_role_raises_on_an_unresolved_role_and_never_falls_back():
    built = _built()
    with pytest.raises(KeyError) as exc:
        resolve_role(built, "leather")
    assert "leather" in str(exc.value)
    assert "skin" in str(exc.value)


def test_resolve_role_returns_the_hex_for_a_known_role():
    assert resolve_role(_built(), "suit").lower() == "#2a3447"


def test_shift_hex_clamps_at_black_and_white():
    assert shift_hex("#000000", -1.0).lower() == "#000000"
    assert shift_hex("#FFFFFF", 1.0).lower() == "#ffffff"


def test_shift_hex_of_zero_is_the_identity():
    assert shift_hex("#2A3447", 0.0).lower() == "#2a3447"


def test_shift_hex_rejects_a_malformed_value():
    with pytest.raises(ValueError):
        shift_hex("2A3447", 0.1)


def test_style_weights_are_the_four_classes():
    assert set(_sasha()["style"]["weights"]) == {
        "silhouette", "contour", "edge", "detail",
    }


def test_sasha_is_flagged_for_the_draw_engine():
    assert _sasha()["engine"] == "draw"


def test_no_character_file_still_uses_a_faction_palette_string():
    for path in (ROOT / "registry" / "characters").glob("*.json"):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        palette = cfg.get("palette")
        if isinstance(palette, str):
            assert cfg.get("engine") != "draw", (
                f"{path.name} is on the draw engine but still has a palette string"
            )


def test_iris_and_lip_are_base_roles_a_palette_must_declare():
    assert {"iris", "lip"} <= set(BASE_ROLES)
    cfg = _sasha()
    palette = dict(cfg["palette"])
    del palette["lip"]
    with pytest.raises(KeyError, match="lip"):
        build_palette(palette, cfg["style"])


def test_sasha_declares_her_iris_and_lip_colours_in_the_palette():
    cfg = _sasha()
    assert cfg["palette"]["iris"] == "#6E8E7A"
    assert cfg["palette"]["lip"] == "#7A5548"
    assert "iris_color" not in cfg["face"]["eyes"]
    assert "lip_color" not in cfg["face"]["mouth"]


def test_trousers_and_its_shadow_are_roles():
    assert {"trousers", "trousers.shadow"} <= ROLES


def test_trousers_is_optional_and_falls_back_to_the_suit():
    built = _built()
    assert "trousers" not in _sasha()["palette"]
    assert built["trousers"] == built["suit"]
    assert built["trousers.shadow"] == built["suit.shadow"]


def test_a_declared_trousers_colour_is_used_and_shades_from_itself():
    cfg = _sasha()
    built = build_palette({**cfg["palette"], "trousers": "#4A5575"}, cfg["style"])
    assert built["trousers"] == "#4A5575"
    assert built["trousers.shadow"] == shift_hex("#4A5575", cfg["style"]["shadow_shift"])
    assert built["suit"] == cfg["palette"]["suit"]
