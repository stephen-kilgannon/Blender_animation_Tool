import importlib
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).parent.parent


def _pipeline_sources():
    for path in ROOT.joinpath("pipeline").rglob("*.py"):
        if "__pycache__" not in path.parts:
            yield path, path.read_text(encoding="utf-8")


def test_the_landmark_solver_is_gone():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("pipeline.character.domain.body.geometry")


def test_the_scale_helper_is_gone():
    try:
        sv = importlib.import_module("pipeline.gp.infrastructure.stroke_variants")
    except ModuleNotFoundError:
        return
    assert not hasattr(sv, "apply_scale_to_gp_object")


def test_the_global_material_table_is_gone():
    assert not (ROOT / "registry" / "materials.json").exists()


def test_no_module_references_the_landmark_solver():
    offenders = [
        f"{path.relative_to(ROOT)}: {name}"
        for path, text in _pipeline_sources()
        for name in ("compute_landmarks", "BodyGeometry",
                     "apply_scale_to_gp_object", "materials.json")
        if name in text
    ]
    assert not offenders, offenders


def test_proportion_constants_have_exactly_one_home():
    offenders = [
        f"{path.relative_to(ROOT)}: {name}"
        for path, text in _pipeline_sources()
        for name in ("TORSO_HW_S", "WAIST_HW", "HIP_HW", "LEG_HW",
                     "NECK_HW", "ARM_W")
        if name in text
    ]
    assert not offenders, (
        f"measured proportions belong in registry JSON only, not Python: "
        f"{offenders}"
    )


def test_the_skeleton_no_longer_cross_checks_the_deleted_solver():
    src = (ROOT / "tests" / "test_draw_skeleton.py").read_text(encoding="utf-8")
    assert "compute_landmarks" not in src


def test_every_material_comes_from_a_character_palette():
    from pipeline.draw.constants import ROLES
    from pipeline.draw.palette import build_palette
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        assert set(build_palette(cfg["palette"], cfg["style"])) == ROLES, path.stem
