from pipeline.character.domain.character_schema import VALID_BUILDS
from pipeline.character.domain.gen_params import get_build_params

def test_valid_builds_is_set():
    assert "lean" in VALID_BUILDS
    assert "athletic" in VALID_BUILDS

def test_get_build_params_lean():
    params = get_build_params("lean")
    assert isinstance(params, dict)
