import json
import pathlib

ROOT = pathlib.Path(__file__).parent.parent


def test_no_character_file_carries_an_engine_key():
    offenders = []
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        if "engine" in json.loads(path.read_text(encoding="utf-8")):
            offenders.append(path.stem)
    assert not offenders, (
        f"the engine flag is a migration counter and the migration is done: "
        f"{offenders}"
    )


def test_the_schema_does_not_define_an_engine_property():
    schema = json.loads(
        (ROOT / "registry" / "schemas" / "character.schema.json").read_text(
            encoding="utf-8")
    )
    assert "engine" not in schema["properties"]


def test_a_file_carrying_the_flag_fails_validation():
    import pytest
    from pipeline.draw.schema import validate
    cfg = json.loads((ROOT / "registry" / "characters" / "sasha.json").read_text(
        encoding="utf-8"))
    cfg["engine"] = "draw"
    with pytest.raises(ValueError, match="engine"):
        validate("character", cfg, "sasha")


def test_no_python_module_reads_the_flag():
    offenders = []
    for folder in ("pipeline", "scripts"):
        for path in ROOT.joinpath(folder).rglob("*.py"):
            if "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            for name in ('"engine"', "'engine'", "uses_draw_engine"):
                if name in text:
                    offenders.append(f"{path.relative_to(ROOT)}: {name}")
    assert not offenders, offenders


def test_no_test_filters_characters_by_engine():
    offenders = []
    for path in ROOT.joinpath("tests").glob("*.py"):
        if path.name == pathlib.Path(__file__).name:
            continue
        text = path.read_text(encoding="utf-8-sig")
        if 'get("engine")' in text or '["engine"]' in text:
            offenders.append(path.name)
    assert not offenders, (
        f"these tests still filter by the deleted flag, so they would silently "
        f"test nothing: {offenders}"
    )


def test_every_gate_now_covers_all_nine_characters():
    from test_character_migration import ALL_NINE, _migrated
    assert sorted(_migrated()) == sorted(ALL_NINE)
    assert len(ALL_NINE) == 9
