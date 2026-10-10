from pipeline.character.domain.character_schema import VALID_BUILDS

def test_valid_builds_is_set():
    assert "lean" in VALID_BUILDS
    assert "athletic" in VALID_BUILDS
