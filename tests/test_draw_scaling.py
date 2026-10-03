import pytest

from pipeline.draw.scaling import block_number, scale_factor

BLOCK = {"parts": {"mass": {"width": 1.12, "height": 2.0}}, "curl": 0.15,
         "flag": True, "name": "bob"}


def test_a_dotted_path_reads_a_nested_number():
    assert block_number(BLOCK, "parts.mass.width", "hair", "hair part 'mass'") == 1.12


def test_a_top_level_path_reads_a_number():
    assert block_number(BLOCK, "curl", "hands", "finger") == 0.15


def test_a_missing_path_raises_and_names_the_path_the_block_and_the_owner():
    with pytest.raises(KeyError) as exc:
        block_number(BLOCK, "parts.mass.widht", "hair", "hair part 'mass'")
    msg = str(exc.value)
    assert "hair.parts.mass.widht" in msg and "'mass'" in msg


@pytest.mark.parametrize("path", ["flag", "name", "parts.mass"])
def test_a_path_to_a_non_number_raises(path):
    with pytest.raises(KeyError) as exc:
        block_number(BLOCK, path, "hair", "hair part 'mass'")
    assert path in str(exc.value)


def test_a_single_path_scales_by_its_value():
    assert scale_factor(BLOCK, "parts.mass.height", "hair", "x") == 2.0


def test_a_list_of_paths_multiplies_their_values():
    got = scale_factor(BLOCK, ["parts.mass.width", "parts.mass.height"], "hair", "x")
    assert got == pytest.approx(2.24)


def test_no_paths_is_identity():
    assert scale_factor(BLOCK, (), "hair", "x") == 1.0


def test_face_uses_the_shared_helper():
    import pipeline.draw.face as face
    assert not hasattr(face, "_face_number")
    assert not hasattr(face, "_scale_from")
