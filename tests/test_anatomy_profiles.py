from pipeline.character.application.anatomy_profiles import resolve_anatomy


def test_resolve_anatomy_returns_anatomy_block():
    gen = {"anatomy": {"head_count": 6.8, "hip_hw": 0.72}}
    result = resolve_anatomy(gen)
    assert result["head_count"] == 6.8
    assert result["hip_hw"] == 0.72


def test_resolve_anatomy_empty_gen_gives_default_head_count():
    result = resolve_anatomy({})
    assert result["head_count"] == 5.0


def test_resolve_anatomy_head_count_from_gen_when_not_in_anatomy():
    result = resolve_anatomy({"head_count": 7.0})
    assert result["head_count"] == 7.0


def test_resolve_anatomy_anatomy_head_count_wins_over_gen():
    gen = {"head_count": 7.0, "anatomy": {"head_count": 6.2}}
    result = resolve_anatomy(gen)
    assert result["head_count"] == 6.2


def test_resolve_anatomy_returns_all_anatomy_fields():
    anat = {"head_count": 5.0, "torso_hw_s": 0.5, "hip_hw": 0.62}
    result = resolve_anatomy({"anatomy": anat})
    assert result == anat
