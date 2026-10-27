import glob
import json
import os
import pathlib

import pytest

from pipeline.draw.engine import build_paths
from pipeline.draw.face import FACE_FEATURES
from pipeline.draw.projection import VIEW_AZIMUTH
from pipeline.draw.skeleton import JOINT_NAMES
from pipeline.qa.measure import TOOL_VERSION, schema
from pipeline.qa.measure.vocabulary import (
    load_vocabulary, migrate_points, source_matches, vocabulary_for,
)

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
VOCAB_DIR = ROOT / "registry" / "measurement" / "vocabulary"
VOCAB_NAMES = sorted(p.stem for p in VOCAB_DIR.glob("*.json"))
CHARACTERS = sorted(pathlib.Path(p).stem for p in glob.glob(str(ROOT / "registry" / "characters" / "*.json")))


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text())


def _write(reg, name, doc):
    folder = reg / "measurement" / "vocabulary"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(doc))


def _tmp_registry(tmp_path):
    reg = tmp_path / "registry"
    (reg / "schemas").mkdir(parents=True)
    (reg / "schemas" / "vocabulary.schema.json").write_text(
        (ROOT / "registry" / "schemas" / "vocabulary.schema.json").read_text())
    return reg


def _lm(views=("front",), **extra):
    return {"group": "body", "views": list(views), "derive": {"joint": "crown"}, **extra}


def _doc(name, landmarks, version="1.0.0", **extra):
    return {"name": name, "version": version, "convention": ".R is +x", "landmarks": landmarks, **extra}


def _registry_sources():
    out = []
    for path in sorted(glob.glob(os.path.join(REG, "**", "*.json"), recursive=True)):
        rel = os.path.relpath(path, REG).replace(os.sep, "/")
        if not rel.startswith(("bodyparts/", "features/", "wardrobe/")):
            continue
        with open(path, encoding="utf-8") as f:
            parts = json.load(f)["parts"]
        for i, part in enumerate(parts):
            label = part.get("id", f"parts[{i}]")
            out.extend(f"{rel}#{label}{side}" for side in ("", ".L", ".R"))
    return out


def test_tool_version():
    assert TOOL_VERSION == "1.0.0"


@pytest.mark.parametrize("name", VOCAB_NAMES)
def test_every_vocabulary_file_passes_its_schema(name):
    doc = json.loads((VOCAB_DIR / f"{name}.json").read_text())
    schema.validate("vocabulary", doc, f"{name}.json", REG)
    assert doc["name"] == name
    assert ".R is +x" in doc["convention"]


def test_schema_rejects_an_unknown_pick_with_the_draw_error_format():
    doc = _doc("x", {"a": {"group": "body", "views": ["front"], "derive": {"part": "*", "pick": "top"}}})
    with pytest.raises(ValueError, match="x.json failed vocabulary schema validation"):
        schema.validate("vocabulary", doc, "x.json", REG)


def test_unknown_schema_name_is_rejected():
    with pytest.raises(ValueError, match="unknown schema"):
        schema.validate("nope", {}, "x", REG)


def test_extends_chain_merges_base_then_child_and_child_wins(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "root", _doc("root", {"a": _lm(), "b": _lm(views=["front"])},
                             regions={"r1": {"sources": ["bodyparts/*"]}}))
    _write(reg, "kid", _doc("kid", {"b": _lm(views=["side"]), "c": _lm()}, version="2.0.0",
                            extends="root", unit=["a", "c"],
                            regions={"r2": {"sources": ["wardrobe/*"]}}))
    vocab = load_vocabulary("kid", str(reg))
    assert list(vocab.landmarks) == ["a", "b", "c"]
    assert vocab.landmarks["b"]["views"] == ["side"]
    assert vocab.version == "root@1.0.0/kid@2.0.0"
    assert vocab.name == "kid"
    assert vocab.unit == ("a", "c")
    assert list(vocab.regions) == ["r1", "r2"]
    assert vocab.label_of("r2") == 2


def test_a_cycle_in_extends_is_rejected(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "p", _doc("p", {"a": _lm()}, extends="q", unit=["a", "a"]))
    _write(reg, "q", _doc("q", {"a": _lm()}, extends="p"))
    with pytest.raises(ValueError, match="cycle"):
        load_vocabulary("p", str(reg))


def test_vocabulary_for_picks_faceless_for_a_humanoid_without_face():
    assert vocabulary_for({"archetype": "humanoid"}, REG).name == "humanoid_faceless"
    assert vocabulary_for({"archetype": "humanoid", "face": {}}, REG).name == "humanoid"
    assert vocabulary_for({"archetype": "bot"}, REG).name == "bot"


@pytest.mark.parametrize("character", CHARACTERS)
def test_every_character_resolves_a_vocabulary(character):
    vocab = vocabulary_for(_cfg(character), REG)
    assert vocab.landmarks and vocab.regions


def test_faceless_keeps_crown_chin_and_ears_and_adds_mask_and_visor():
    vocab = load_vocabulary("humanoid_faceless", REG)
    face = [n for n, lm in load_vocabulary("humanoid", REG).landmarks.items() if lm["group"] == "face"]
    assert face
    assert not [n for n in face if n in vocab.landmarks]
    assert {"crown", "chin", "ear.top.L", "ear.bottom.R"} <= set(vocab.landmarks)
    assert any(n.startswith("mask.") for n in vocab.landmarks)
    assert any(n.startswith("visor.") for n in vocab.landmarks)


def _derives(vocab):
    for name, lm in vocab.landmarks.items():
        if "derive" in lm:
            yield name, lm["derive"]
        for view, derive in lm.get("derive_by_view", {}).items():
            yield f"{name}@{view}", derive


@pytest.mark.parametrize("name", VOCAB_NAMES)
def test_every_derive_names_a_joint_anchor_or_existing_registry_file(name):
    vocab = load_vocabulary(name, REG)
    sources = _registry_sources()
    for label, derive in _derives(vocab):
        if "joint" in derive:
            assert derive["joint"] in JOINT_NAMES, label
        elif "anchor" in derive:
            assert derive["anchor"] in FACE_FEATURES, label
        else:
            globs = derive["part"] if isinstance(derive["part"], list) else [derive["part"]]
            for g in globs:
                assert any(source_matches(g, s) for s in sources), f"{label}: {g} matches no registry part"


@pytest.mark.parametrize("name", VOCAB_NAMES)
def test_every_engine_view_a_landmark_is_visible_in_has_a_derivation(name):
    vocab = load_vocabulary(name, REG)
    for view in VIEW_AZIMUTH:
        for landmark in vocab.visible(view):
            lm = vocab.landmarks[landmark]
            assert "derive" in lm or view in lm.get("derive_by_view", {}), f"{landmark} in {view}"


@pytest.mark.parametrize("name", VOCAB_NAMES)
def test_every_landmark_with_a_twin_is_its_twins_twin(name):
    vocab = load_vocabulary(name, REG)
    for landmark, lm in vocab.landmarks.items():
        if "twin" in lm:
            assert lm["twin"] in vocab.landmarks, landmark
            assert vocab.landmarks[lm["twin"]].get("twin") == landmark, landmark


@pytest.mark.parametrize("name", VOCAB_NAMES)
def test_every_alignment_set_and_unit_names_declared_landmarks(name):
    vocab = load_vocabulary(name, REG)
    if name == "base":
        return
    assert len(vocab.unit) == 2
    for landmark in vocab.unit:
        assert landmark in vocab.landmarks
    assert vocab.alignment_sets
    for set_name, members in vocab.alignment_sets.items():
        assert len(members) >= 2, set_name
        for landmark in members:
            assert landmark in vocab.landmarks, f"{set_name}: {landmark}"


@pytest.mark.parametrize("name", VOCAB_NAMES)
def test_no_alignment_set_holds_a_limb_joint(name):
    # a joint centre in a reference is read off clothing cues, so it cannot anchor the frame
    vocab = load_vocabulary(name, REG)
    for set_name, members in vocab.alignment_sets.items():
        for landmark in members:
            lm = vocab.landmarks[landmark]
            assert not (lm["group"] == "body" and "joint" in lm.get("derive", {})), f"{set_name}: {landmark}"


def test_visible_lists_landmarks_in_vocabulary_order():
    vocab = load_vocabulary("humanoid", REG)
    front = vocab.visible("front")
    assert front == [n for n in vocab.landmarks if "front" in vocab.landmarks[n]["views"]]
    assert "eye.inner.R" in front and "eye.inner.R" not in vocab.visible("side")


def test_adding_a_landmark_needs_no_migration(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "v", _doc("v", {"a": _lm(), "b": _lm()}, version="1.1.0", unit=["a", "b"]))
    vocab = load_vocabulary("v", str(reg))
    assert migrate_points({"a": [1, 2]}, "v@1.0.0", vocab) == {"a": [1, 2]}


def test_a_rename_migration_moves_the_point(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "v", _doc("v", {"b": _lm()}, version="1.1.0", unit=["b", "b"],
                          migrations=[{"version": "1.1.0", "rename": {"a": "b"}, "remove": []}]))
    vocab = load_vocabulary("v", str(reg))
    assert migrate_points({"a": [1, 2]}, "v@1.0.0", vocab) == {"b": [1, 2]}
    assert migrate_points({"b": [3, 4]}, "v@1.1.0", vocab) == {"b": [3, 4]}


def test_a_remove_migration_drops_the_point(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "v", _doc("v", {"b": _lm()}, version="2.0.0", unit=["b", "b"],
                          migrations=[{"version": "1.2.0", "rename": {}, "remove": ["a"]}]))
    vocab = load_vocabulary("v", str(reg))
    assert migrate_points({"a": [1, 2], "b": [0, 0]}, "v@1.0.0", vocab) == {"b": [0, 0]}


def test_a_point_the_vocabulary_does_not_know_is_rejected(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "v", _doc("v", {"b": _lm()}, unit=["b", "b"]))
    vocab = load_vocabulary("v", str(reg))
    with pytest.raises(ValueError, match="'zz'"):
        migrate_points({"zz": [1, 2]}, "v@1.0.0", vocab)


def test_a_point_set_newer_than_the_vocabulary_is_rejected(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "v", _doc("v", {"b": _lm()}, unit=["b", "b"]))
    with pytest.raises(ValueError, match="newer"):
        migrate_points({}, "v@1.10.0", load_vocabulary("v", str(reg)))


def test_a_parent_rename_migrates_a_point_made_against_an_unchanged_child(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "parent", _doc("parent", {"menton": _lm()}, version="1.1.0", unit=["menton", "menton"],
                               migrations=[{"version": "1.1.0", "rename": {"chin": "menton"}, "remove": []}]))
    _write(reg, "child", _doc("child", {"mask": _lm()}, extends="parent"))
    vocab = load_vocabulary("child", str(reg))
    assert vocab.version == "parent@1.1.0/child@1.0.0"
    old = {"chin": [1, 2], "mask": [3, 4]}
    assert migrate_points(old, "parent@1.0.0/child@1.0.0", vocab) == {"menton": [1, 2], "mask": [3, 4]}


def test_points_from_a_different_layer_chain_are_rejected(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "v", _doc("v", {"b": _lm()}, unit=["b", "b"]))
    vocab = load_vocabulary("v", str(reg))
    with pytest.raises(ValueError, match="do not share the layers"):
        migrate_points({}, "w@1.0.0", vocab)
    with pytest.raises(ValueError, match="layer"):
        migrate_points({}, "1.0.0", vocab)


def test_only_whole_figure_extremes_are_flagged():
    vocab = load_vocabulary("base", REG)
    assert vocab.landmarks["ground"]["extreme"] == "bottom"
    assert "extreme" not in vocab.landmarks["crown"]


def test_a_removal_without_a_migration_entry_is_rejected(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "parent", _doc("parent", {"a": _lm(), "b": _lm()}, unit=["a", "b"]))
    _write(reg, "child", _doc("child", {"b": None}, extends="parent", unit=["a", "a"]))
    with pytest.raises(ValueError, match="'b'.*migration"):
        load_vocabulary("child", str(reg))
    _write(reg, "child", _doc("child", {"b": None}, extends="parent", unit=["a", "a"],
                              migrations=[{"version": "1.0.0", "rename": {}, "remove": ["b"]}]))
    assert list(load_vocabulary("child", str(reg)).landmarks) == ["a"]


def test_source_matches_treats_only_star_as_a_wildcard():
    assert source_matches("wardrobe/blazer.json#parts[1].L", "wardrobe/blazer.json#parts[1].L")
    assert not source_matches("wardrobe/blazer.json#parts[1].L", "wardrobe/blazer.json#parts1.L")
    assert source_matches("wardrobe/*.json#body", "wardrobe/blazer.json#body")
    assert source_matches("bodyparts/*", "bodyparts/head/angular.json#skull")
    assert source_matches("wardrobe/blazer.json", "wardrobe/blazer.json#parts[3].R")
    assert not source_matches("wardrobe/blazer.json", "wardrobe/blazer.json.bak#body")


def test_region_for_is_first_match_and_honours_roles(tmp_path):
    reg = _tmp_registry(tmp_path)
    _write(reg, "v", _doc("v", {"a": _lm()}, unit=["a", "a"], regions={
        "skin": {"sources": ["bodyparts/*"], "roles": ["skin"]},
        "suit": {"sources": ["bodyparts/*", "wardrobe/blazer.json"]},
        "lapel": {"sources": ["wardrobe/blazer.json#parts[2]"]},
    }))
    vocab = load_vocabulary("v", str(reg))
    assert vocab.region_for("bodyparts/arm.json#upper.L", "skin") == "skin"
    assert vocab.region_for("bodyparts/arm.json#upper.L", "suit") == "suit"
    assert vocab.region_for("wardrobe/blazer.json#parts[2]", "suit") == "suit"
    assert vocab.region_for("wardrobe/tie.json#blade", "suit") is None
    assert [vocab.label_of(r) for r in ("skin", "suit", "lapel")] == [1, 2, 3]
    with pytest.raises(KeyError, match="valid regions"):
        vocab.label_of("cape")


@pytest.mark.parametrize("name", VOCAB_NAMES)
def test_every_region_source_names_an_existing_registry_part(name):
    vocab = load_vocabulary(name, REG)
    sources = _registry_sources()
    for region, entry in vocab.regions.items():
        for g in entry["sources"]:
            assert any(source_matches(g, s) for s in sources), f"{region}: {g}"


def _builds(cfg):
    for look in cfg["looks"]:
        for view in VIEW_AZIMUTH:
            yield look, view, None
            if "emotions" in cfg:
                yield look, view, "Neutral"


@pytest.mark.parametrize("character", CHARACTERS)
def test_every_source_of_every_character_maps_to_one_region(character):
    cfg = _cfg(character)
    vocab = vocabulary_for(cfg, REG)
    for look, view, emotion in _builds(cfg):
        for path in build_paths(cfg, look, view, REG, emotion=emotion):
            assert vocab.region_for(path.source, path.role) is not None, path.source
