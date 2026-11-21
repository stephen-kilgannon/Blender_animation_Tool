import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from gen_emotions import emotions_for, insert_emotions, load_default  # noqa: E402

from pipeline.draw.face import EMOTIONS


def _default():
    return load_default(str(ROOT / "registry"))


def _sasha():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def test_the_default_declares_all_six():
    assert set(_default()) == set(EMOTIONS)


def test_generated_block_declares_all_six():
    assert set(emotions_for({"face": {}}, _default())) == set(EMOTIONS)


def test_generation_is_deterministic():
    cfg = {"face": {"brows": {"arch": 0.10}, "eyes": {"lid_cover": 0.30}}}
    assert emotions_for(cfg, _default()) == emotions_for(cfg, _default())


def test_a_higher_brow_arch_produces_a_different_block():
    flat = emotions_for({"face": {"brows": {"arch": 0.00}}}, _default())
    arched = emotions_for({"face": {"brows": {"arch": 0.18}}}, _default())
    assert flat != arched


def test_a_flat_legacy_brow_arch_is_honoured():
    flat_legacy = emotions_for({"face": {"brow_arch": 0.18}}, _default())
    nested = emotions_for({"face": {"brows": {"arch": 0.18}}}, _default())
    assert flat_legacy == nested
    assert flat_legacy != emotions_for({"face": {"scale": 1.0}}, _default())


def test_a_heavier_lid_cover_produces_a_different_block():
    open_ = emotions_for({"face": {"eyes": {"lid_cover": 0.10}}}, _default())
    hooded = emotions_for({"face": {"eyes": {"lid_cover": 0.40}}}, _default())
    assert open_ != hooded


def test_generation_does_not_mutate_the_default():
    default = _default()
    before = json.dumps(default, sort_keys=True)
    emotions_for({"face": {"brows": {"arch": 0.2}}}, default)
    assert json.dumps(default, sort_keys=True) == before


def test_every_generated_block_validates_against_the_schema():
    from pipeline.draw.schema import validate
    cfg = _sasha()
    cfg["emotions"] = emotions_for(cfg, _default())
    validate("character", cfg, "generated", str(ROOT / "registry"))


def test_every_generated_emotion_resolves():
    from pipeline.draw.face import resolve_emotion
    cfg = _sasha()
    generated = emotions_for(cfg, _default())
    for name in EMOTIONS:
        assert resolve_emotion(cfg["face"], generated, name)


def test_insert_emotions_is_purely_additive_and_keeps_line_endings():
    original = '{\r\n  "a": 1,\r\n  "b": {\r\n    "c": "é"\r\n  }\r\n}'
    out = insert_emotions(original, {"x": {"y": 1}})
    assert out.startswith(original[:-2].rstrip() + ",")
    assert "\n" not in out.replace("\r\n", "")
    assert json.loads(out) == {"a": 1, "b": {"c": "é"}, "emotions": {"x": {"y": 1}}}
    assert not out.endswith("\n")


def test_every_humanoid_registry_file_now_has_all_six_emotions():
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        # a masked humanoid declares neither face nor emotions (test_character_migration guards which)
        if cfg.get("archetype") != "humanoid" or "face" not in cfg:
            continue
        assert "emotions" in cfg, path.stem
        assert set(cfg["emotions"]) == set(EMOTIONS), path.stem


def test_the_generated_blocks_are_not_all_identical():
    blocks = {}
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if "emotions" not in cfg:
            continue
        blocks[path.stem] = json.dumps(cfg["emotions"], sort_keys=True)
    assert len(set(blocks.values())) > 1


def test_bots_are_skipped():
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if cfg.get("archetype") == "bot":
            # a bot's emotions are screen glyphs and poses, never generated face transforms
            assert all(set(v) <= {"screen", "pose"} for v in cfg.get("emotions", {}).values()), path.stem
