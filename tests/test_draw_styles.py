import copy
import json
import pathlib
import shutil

import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths, load_bodypart
from pipeline.draw.face import _skull_outline, build_face_paths, resolve_emotion
from pipeline.draw.schema import validate, validate_registry
from tests.draw_helpers import REG, ROOT

BODYPARTS = pathlib.Path(REG) / "bodyparts"
STYLED = ("hair", "head")

_SPIKY = {
    "part": "hair",
    "mirror": False,
    "parts": [
        {"id": "mass", "prim": "blob", "anchor": "head", "mat": "hair",
         "weight": "silhouette", "layer_hint": "hair", "sub_layer": "back",
         "scale_from": "volume",
         "pts": [[0.0, 0.7], [0.5, 0.2], [0.0, -0.1], [-0.5, 0.2]]},
    ],
}


def _tiny_head():
    doc = json.loads((BODYPARTS / "head.json").read_text(encoding="utf-8"))
    skull = doc["parts"][0]
    skull["pts"] = {view: [[du * 0.6, dv * 0.6] for du, dv in pts]
                    for view, pts in skull["pts"].items()}
    doc["parts"].append(
        {"id": "stubble", "prim": "blob", "anchor": "head", "mat": "skin.shadow",
         "weight": "detail", "layer_hint": "body", "enabled_by": "face.detail.stubble",
         "pts": [[-0.2, -0.3], [0.2, -0.3], [0.0, -0.45]]})
    return doc


@pytest.fixture
def reg(tmp_path):
    for sub in ("anatomy", "bodyparts", "features", "wardrobe", "schemas"):
        shutil.copytree(ROOT / "registry" / sub, tmp_path / sub)
    for part, style, doc in (("hair", "spiky", _SPIKY), ("head", "tiny", _tiny_head())):
        (tmp_path / "bodyparts" / part).mkdir(exist_ok=True)
        (tmp_path / "bodyparts" / part / f"{style}.json").write_text(
            json.dumps(doc), encoding="utf-8")
    return str(tmp_path)


def _cfg(name="sasha"):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json")
                      .read_text(encoding="utf-8"))


def _styled(cfg, hair=None, head=None, stubble=None):
    out = copy.deepcopy(cfg)
    if hair is not None:
        out["hair"]["style"] = hair
    if head is not None:
        out["head"] = {"style": head}
    if stubble is not None:
        out["face"]["detail"]["stubble"] = stubble
    return out


def _look(cfg):
    return next(iter(cfg["looks"]))


def _hair(paths):
    return [p for p in paths if p.layer_hint == "hair"]


def test_a_styled_bodypart_loads_from_its_part_directory(reg):
    assert load_bodypart("hair", reg, style="spiky") == _SPIKY


def test_an_unknown_style_names_the_styles_that_exist(reg):
    with pytest.raises(FileNotFoundError) as exc:
        load_bodypart("hair", reg, style="mohawk")
    assert "mohawk" in str(exc.value) and "spiky" in str(exc.value)


@pytest.mark.parametrize("view", VIEWS)
def test_a_hair_style_replaces_the_default_hair_shapes(reg, view):
    cfg = _cfg()
    styled = _hair(build_paths(_styled(cfg, hair="spiky"), _look(cfg), view, reg))
    assert len(styled) == 1
    assert styled[0].sub_layer == "back"
    assert styled[0].points != _hair(build_paths(cfg, _look(cfg), view, reg))[0].points


def test_hair_style_none_draws_no_hair(reg):
    cfg = _cfg()
    bald = _styled(cfg)
    bald["hair"] = {"style": "none"}
    assert not _hair(build_paths(bald, _look(cfg), "front", reg))
    assert build_paths(bald, _look(cfg), "front", reg)


def test_a_head_style_replaces_the_skull(reg):
    cfg = _cfg()
    default = [p for p in build_paths(cfg, _look(cfg), "front", reg) if "#skull" in (p.source or "")]
    tiny = [p for p in build_paths(_styled(cfg, head="tiny"), _look(cfg), "front", reg)
            if "#skull" in (p.source or "")]
    # the style supplies the shape and height; the face's width keys set its widths
    span = lambda paths: max(v.z for v in paths[0].points) - min(v.z for v in paths[0].points)
    assert span(tiny) == pytest.approx(0.6 * span(default), rel=0.05)
    assert tiny[0].points != default[0].points


@pytest.mark.parametrize("view", VIEWS)
def test_the_skull_outline_reads_the_head_style(reg, view):
    tiny = _tiny_head()["parts"][0]["pts"][view]
    assert _skull_outline(reg, view, "tiny") == [tuple(p) for p in tiny]
    assert _skull_outline(reg, view) != _skull_outline(reg, view, "tiny")


@pytest.mark.parametrize("view", ("side", "quarter"))
def test_the_face_is_fitted_to_the_characters_own_skull(reg, view):
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.head_shape import head_targets
    from pipeline.draw.skeleton import solve_skeleton
    cfg = _styled(_cfg(), head="tiny")
    anatomy = resolve_anatomy(load_anatomy("humanoid", reg), cfg["anatomy"])
    skeleton = solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})
    targets = head_targets(cfg["face"], anatomy)
    emo = resolve_emotion(cfg["face"], cfg["emotions"], "Neutral")
    built = build_paths(cfg, _look(cfg), view, reg, emotion="Neutral")
    assert built == build_face_paths(skeleton, cfg["face"], emo, view, reg, head_style="tiny",
                                     head_targets=targets)
    assert built != build_face_paths(skeleton, cfg["face"], emo, view, reg, head_targets=targets)


@pytest.mark.parametrize("stubble,drawn", [(0.0, False), (0.6, True), (None, False)])
def test_a_gated_part_draws_only_when_its_value_is_positive(reg, stubble, drawn):
    cfg = _styled(_cfg(), head="tiny")
    if stubble is None:
        del cfg["face"]["detail"]["stubble"]
    else:
        cfg["face"]["detail"]["stubble"] = stubble
    count = lambda c: sum(1 for p in build_paths(c, _look(c), "front", reg)
                          if p.role == "skin.shadow" and p.closed)
    assert count(cfg) == count(_styled(cfg, stubble=0.0)) + int(drawn)


def test_the_character_schema_accepts_styles():
    validate("character", _styled(_cfg("trevor"), hair="spiky", head="tiny"), "trevor", REG)


def test_the_character_schema_accepts_a_bald_hair_block():
    cfg = _cfg("trevor")
    cfg["hair"] = {"style": "none"}
    validate("character", cfg, "trevor", REG)


@pytest.mark.parametrize("hair", [
    {"volume": 1.0},
    {"style": "none", "parts": {"mass": {"width": 1.0}}},
    {"style": "Bad Name", "parts": {"mass": {"width": 1.0}}},
])
def test_the_character_schema_rejects_bad_hair_blocks(hair):
    cfg = _cfg("trevor")
    cfg["hair"] = hair
    with pytest.raises(ValueError):
        validate("character", cfg, "trevor", REG)


@pytest.mark.parametrize("head", [{}, {"style": "none"}, {"style": "tiny", "jaw": 1.0}])
def test_the_character_schema_rejects_bad_head_blocks(head):
    cfg = _cfg("trevor")
    cfg["head"] = head
    with pytest.raises(ValueError):
        validate("character", cfg, "trevor", REG)


def test_the_bodypart_schema_types_enabled_by():
    doc = _tiny_head()
    validate("bodypart", doc, "tiny", REG)
    doc["parts"][-1]["enabled_by"] = 1
    with pytest.raises(ValueError):
        validate("bodypart", doc, "tiny", REG)


def test_validate_registry_checks_style_files(reg):
    bad = dict(_SPIKY, part="tail")
    (pathlib.Path(reg) / "bodyparts" / "hair" / "bad.json").write_text(
        json.dumps(bad), encoding="utf-8")
    (pathlib.Path(reg) / "characters").mkdir()
    with pytest.raises(ValueError) as exc:
        validate_registry(reg)
    assert "bad.json" in str(exc.value)


def _style_files():
    return [(part, path) for part in STYLED
            for path in sorted((BODYPARTS / part).glob("*.json"))]


@pytest.mark.parametrize("part,path", _style_files(), ids=lambda v: getattr(v, "stem", v))
def test_every_style_file_is_its_directorys_part(part, path):
    assert json.loads(path.read_text(encoding="utf-8"))["part"] == part


def _draw_characters():
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        yield path.stem, json.loads(path.read_text(encoding="utf-8"))


def test_every_style_a_character_names_exists():
    for name, cfg in _draw_characters():
        for part in STYLED:
            style = cfg.get(part, {}).get("style")
            if style not in (None, "none"):
                assert (BODYPARTS / part / f"{style}.json").exists(), (name, part, style)


def _signed_area(pts):
    return sum(u1 * v2 - u2 * v1 for (u1, v1), (u2, v2) in zip(pts, pts[1:] + pts[:1]))


@pytest.mark.parametrize("part,path", _style_files(), ids=lambda v: getattr(v, "stem", v))
def test_every_style_blob_winds_like_the_default_skull(part, path):
    for piece in json.loads(path.read_text(encoding="utf-8"))["parts"]:
        if piece["prim"] != "blob":
            continue
        pts = piece["pts"]
        for view, outline in (pts.items() if isinstance(pts, dict) else [("all", pts)]):
            assert _signed_area(outline) < 0, (path.name, piece.get("id"), view)


@pytest.mark.parametrize("stubble,drawn", [(0.0, False), (0.6, True)])
def test_a_gated_wardrobe_part_draws_only_when_its_value_is_positive(reg, stubble, drawn):
    cfg = _styled(_cfg(), stubble=stubble)
    piece = {"piece": "badge", "parts": [
        {"prim": "blob", "anchor": "chest", "mat": "accent", "weight": "detail",
         "layer_hint": "garment", "enabled_by": "face.detail.stubble",
         "pts": [[0.0, 0.1], [0.1, 0.0], [0.0, -0.1]]}]}
    (pathlib.Path(reg) / "wardrobe" / "badge.json").write_text(json.dumps(piece), encoding="utf-8")
    cfg["looks"] = {"only": {"pieces": ["badge"]}}
    accents = [p for p in build_paths(cfg, "only", "front", reg) if p.role == "accent"]
    assert bool(accents) is drawn
