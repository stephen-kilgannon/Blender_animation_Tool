import importlib
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).parent.parent

GONE = (
    "pipeline.costume.infrastructure.costume_pieces",
    "pipeline.costume.infrastructure.bot_pieces",
    "pipeline.costume.infrastructure.gen_costume_library",
    "pipeline.costume.domain.base",
    "pipeline.gp.application.draw_registry",
)


@pytest.mark.parametrize("module", GONE)
def test_the_module_is_gone(module):
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(module)


# the fitter's gate sets the tests' registry override (tests/draw_helpers.py), which shares the old name
ENV_OVERRIDE_USERS = {("pipeline/qa/measure/fit.py", "DRAW_REGISTRY")}


def test_no_python_file_mentions_the_legacy_costume_path():
    offenders = []
    for path in ROOT.joinpath("pipeline").rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for name in ("costume_pieces", "bot_pieces", "draw_registry",
                     "DRAW_REGISTRY", "draw_look", "CostumePiece"):
            if name in text and (path.relative_to(ROOT).as_posix(), name) not in ENV_OVERRIDE_USERS:
                offenders.append(f"{path.relative_to(ROOT)}: {name}")
    assert not offenders, offenders


def test_garments_are_registry_only():
    wardrobe = sorted(p.stem for p in
                      ROOT.joinpath("registry", "wardrobe").glob("*.json"))
    assert wardrobe, "no wardrobe files"
    pieces = set()
    for path in ROOT.joinpath("registry", "characters").glob("*.json"):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        for look in cfg.get("looks", {}).values():
            for entry in look.get("pieces", []):
                pieces.add(entry if isinstance(entry, str) else entry["type"])
    assert pieces, "no look names a piece"
    missing = sorted(pieces - set(wardrobe))
    assert not missing, (
        f"these pieces are named by a look but have no wardrobe file: {missing}"
    )
