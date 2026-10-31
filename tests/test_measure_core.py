import copy
import json
import pathlib
import shutil

import pytest

from pipeline.qa.measure import TOOL_VERSION, plugins, reach, stages

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text())


def _copy_registry(tmp_path):
    dest = tmp_path / "registry"
    shutil.copytree(REG, dest)
    return str(dest)


def _touch_first_piece(reg, cfg):
    piece = cfg["looks"]["office"]["pieces"][0]
    path = pathlib.Path(reg) / "wardrobe" / f"{piece}.json"
    path.write_text(path.read_text() + "\n")


def test_reached_files_include_styled_bodyparts_and_every_look_piece():
    cfg = _cfg("lynx")
    files = reach.reached_files(cfg, "lynx", REG)
    assert files == sorted(files)
    assert "characters/lynx.json" in files and "anatomy/humanoid.json" in files
    for part in ("head", "hair"):
        assert f"bodyparts/{part}/{cfg[part]['style']}.json" in files
        assert f"bodyparts/{part}.json" not in files
    assert "bodyparts/torso.json" in files and "features/eye.json" in files
    for look in cfg["looks"].values():
        for piece in look["pieces"]:
            assert f"wardrobe/{piece if isinstance(piece, str) else piece['type']}.json" in files
    assert "measurement/vocabulary/base.json" in files
    assert "measurement/vocabulary/humanoid.json" in files


def test_an_unstyled_part_reaches_the_plain_file_and_a_none_style_nothing_reaches_the_plain_file_or_nothing():
    files = reach.reached_files(_cfg("sasha"), "sasha", REG)
    assert "bodyparts/head.json" in files and "bodyparts/hair.json" in files
    files = reach.reached_files(_cfg("enforcer"), "enforcer", REG)
    assert "bodyparts/hair.json" not in files and not [f for f in files if f.startswith("bodyparts/hair/")]


def test_a_faceless_character_reaches_no_feature_and_its_faceless_vocabulary():
    cfg = _cfg("enforcer")
    files = reach.reached_files(cfg, "enforcer", REG)
    assert not [f for f in files if f.startswith("features/")]
    assert "measurement/vocabulary/humanoid_faceless.json" in files


def test_a_bot_reaches_its_own_anatomy_and_no_feature():
    files = reach.reached_files(_cfg("steve"), "steve", REG)
    assert "anatomy/bot.json" in files and "bodyparts/chassis.json" in files
    assert not [f for f in files if f.startswith("features/")]


def test_reached_files_exist_for_every_character():
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        for rel in reach.reached_files(json.loads(path.read_text()), path.stem, REG):
            assert (ROOT / "registry" / rel).is_file(), rel


def test_registry_hash_changes_when_a_reached_file_changes(tmp_path):
    reg = _copy_registry(tmp_path)
    cfg = _cfg("sasha")
    before = reach.registry_hash(cfg, "sasha", reg)
    assert before == reach.registry_hash(cfg, "sasha", REG)
    _touch_first_piece(reg, cfg)
    assert reach.registry_hash(cfg, "sasha", reg) != before


def test_registry_hash_ignores_an_unreached_file(tmp_path):
    reg = _copy_registry(tmp_path)
    cfg = _cfg("sasha")
    before = reach.registry_hash(cfg, "sasha", reg)
    unreached = pathlib.Path(reg) / "wardrobe" / "crt_head.json"
    assert "wardrobe/crt_head.json" not in reach.reached_files(cfg, "sasha", reg)
    unreached.write_text(unreached.read_text() + "\n")
    (pathlib.Path(reg) / "characters" / "trevor.json").write_text("{}")
    assert reach.registry_hash(cfg, "sasha", reg) == before


def test_numeric_keys_excludes_bools_and_includes_array_items():
    assert reach.numeric_keys({"a": [1.0, 2], "b": True}) == ["/a/0", "/a/1"]
    assert reach.numeric_keys({"a/b": {"c~d": 1}, "s": "x"}) == ["/a~1b/c~0d"]


def test_set_key_round_trips(tmp_path):
    reg = _copy_registry(tmp_path)
    cfg = _cfg("sasha")
    key = "characters/sasha.json:/anatomy" + reach.numeric_keys(cfg["anatomy"])[0]
    old = reach.get_key(reg, key)
    reach.set_key(reg, key, old + 0.25)
    assert reach.get_key(reg, key) == old + 0.25
    assert reach.get_key(REG, key) == old
    after = json.loads((pathlib.Path(reg) / "characters" / "sasha.json").read_text())
    assert reach.numeric_keys(after) == reach.numeric_keys(cfg)


def test_set_key_rejects_a_non_number(tmp_path):
    reg = _copy_registry(tmp_path)
    with pytest.raises(ValueError, match="not a number"):
        reach.set_key(reg, "characters/sasha.json:/archetype", 1.0)


def test_metric_spec_rejects_an_unknown_need():
    with pytest.raises(ValueError, match="valid needs"):
        plugins.MetricSpec("m", "1.0.0", frozenset({"pixels"}), "head heights")


def test_the_shipped_lists_load():
    assert [m.SPEC.name for m in plugins.load_metrics(REG)] == [
        "landmark_error", "face_ratios", "region_agreement", "palette_roles", "expression_fit"]
    assert set(plugins.load_aids(REG)) == {"edge_snap", "region_fill", "mirror"}


def test_a_listed_metric_is_discovered_and_removing_one_breaks_nothing(tmp_path, monkeypatch):
    reg = pathlib.Path(_copy_registry(tmp_path))
    mods = tmp_path / "mods"
    mods.mkdir()
    for n in ("metric_a", "metric_b"):
        (mods / f"{n}.py").write_text(
            "from pipeline.qa.measure.plugins import MetricSpec\n"
            f"SPEC = MetricSpec('{n}', '1.0.0', frozenset({{'landmarks'}}), 'head heights')\n"
            "def compute(ctx):\n    return []\n")
    (mods / "aid_a.py").write_text(
        "NAME = 'aid_a'\nVERSION = '1.0.0'\ndef apply(image, point, params):\n    return {}\n")
    monkeypatch.syspath_prepend(str(mods))
    (reg / "measurement" / "metrics.json").write_text(json.dumps(["metric_a", "metric_b"]))
    (reg / "measurement" / "aids.json").write_text(json.dumps(["aid_a"]))
    assert [m.SPEC.name for m in plugins.load_metrics(str(reg))] == ["metric_a", "metric_b"]
    assert list(plugins.load_aids(str(reg))) == ["aid_a"]
    (reg / "measurement" / "metrics.json").write_text(json.dumps(["metric_b"]))
    assert [m.SPEC.name for m in plugins.load_metrics(str(reg))] == ["metric_b"]


def _header(reg, cfg=None):
    return stages.header("measure", cfg or _cfg("sasha"), "sasha", reg, {"front": "abc"}, {"m": "1.0.0"})


def test_header_records_tool_vocabulary_plugins_registry_and_references():
    h = _header(REG)
    assert h["tool"] == TOOL_VERSION and h["vocabulary"].startswith("base@")
    assert h["plugins"] == {"m": "1.0.0"} and h["reference_hashes"] == {"front": "abc"}
    assert h == _header(REG)


def test_stages_are_the_documented_order():
    assert stages.STAGES == ("declare", "annotate", "align", "reconstruct", "measure",
                             "sensitivity", "fit", "report")


def test_write_result_rejects_a_doc_missing_its_header(tmp_path):
    with pytest.raises(ValueError, match="header"):
        stages.write_result("measure", "sasha", {"values": []}, str(tmp_path))
    assert not list(tmp_path.iterdir())


def test_write_result_rejects_an_unknown_stage(tmp_path):
    with pytest.raises(ValueError, match="valid stages"):
        stages.write_result("polish", "sasha", {}, str(tmp_path))


def test_write_then_read_is_a_hit_with_matching_header(tmp_path):
    h = _header(REG)
    path = stages.write_result("measure", "sasha", {"header": h, "values": [1]}, str(tmp_path))
    assert pathlib.Path(path).is_file()
    assert stages.read_result("measure", "sasha", str(tmp_path), h)["values"] == [1]
    assert stages.read_result("align", "sasha", str(tmp_path), h) is None
    changed = copy.deepcopy(h)
    changed["reference_hashes"]["front"] = "def"
    assert stages.read_result("measure", "sasha", str(tmp_path), changed) is None


def test_read_result_is_a_miss_after_the_registry_changes(tmp_path):
    reg = _copy_registry(tmp_path)
    cfg = _cfg("sasha")
    out = str(tmp_path / "out")
    h = _header(reg, cfg)
    stages.write_result("measure", "sasha", {"header": h}, out, reg)
    assert stages.read_result("measure", "sasha", out, h) is not None
    _touch_first_piece(reg, cfg)
    assert stages.read_result("measure", "sasha", out, _header(reg, cfg)) is None
