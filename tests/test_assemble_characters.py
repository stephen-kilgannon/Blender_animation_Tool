import pytest
from unittest.mock import patch, MagicMock, call
from pipeline.assemble_characters import (
    get_template_path,
    get_output_path,
    apply_color_overrides,
)


def test_get_template_path_humanoid():
    path = get_template_path("humanoid", library_dir="library")
    assert path == "library/humanoid_template.blend"


def test_get_template_path_bot():
    path = get_template_path("bot", library_dir="library")
    assert path == "library/bot_template.blend"


def test_get_template_path_unknown_raises():
    with pytest.raises(ValueError, match="Unknown"):
        get_template_path("alien", library_dir="library")


def test_get_template_path_unknown_raises_with_body_template():
    with pytest.raises(ValueError, match="Unknown template key: 'nonexistent'"):
        get_template_path("humanoid", library_dir="library", body_template="nonexistent")


def test_get_template_path_sasha_body_not_supported():
    with pytest.raises(ValueError, match="Unknown template key: 'sasha_body'"):
        get_template_path("humanoid", library_dir="library", body_template="sasha_body")


def test_get_output_path():
    path = get_output_path("sasha", base_dir="characters")
    assert path == "characters/sasha/sasha.blend"


def test_apply_color_overrides_sets_fill_on_matching_material():
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.assemble_characters.bpy"):
        from pipeline.assemble_characters import apply_color_overrides
        apply_color_overrides(
            mock_gp_data,
            colors={"suit": "#2C2C2C"},
            slot_map={"suit": "GP.Suit"},
        )
        assert mock_mat.grease_pencil.fill_color == pytest.approx(
            (0x2C/255, 0x2C/255, 0x2C/255, 1.0), abs=1e-3
        )


def test_build_costume_variants_creates_office_layer():
    from pipeline.assemble_characters import build_costume_variants
    from pipeline.gen_humanoid_template import compute_landmarks

    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []
    lm = compute_landmarks(6.8)
    costumes = {
        "office": {"frame": 1, "pieces": ["office_blazer"]},
    }

    with patch("pipeline.assemble_characters.new_gp_layer") as mock_layer, \
         patch("pipeline.assemble_characters.new_gp_frame") as mock_frame, \
         patch("pipeline.assemble_characters.draw_office_costume"), \
         patch("pipeline.assemble_characters.draw_field_costume"):
        build_costume_variants(mock_gp_obj, costumes, lm)

    layer_names = [c[0][1] for c in mock_layer.call_args_list]
    assert "costume.office" in layer_names


def test_build_costume_variants_skips_unknown_variant():
    from pipeline.assemble_characters import build_costume_variants
    from pipeline.gen_humanoid_template import compute_landmarks

    mock_gp_obj = MagicMock()
    mock_gp_obj.data.materials = []
    lm = compute_landmarks(6.8)
    costumes = {"unknown_variant": {"frame": 99, "pieces": []}}

    with patch("pipeline.assemble_characters.new_gp_layer"), \
         patch("pipeline.assemble_characters.new_gp_frame"), \
         patch("pipeline.assemble_characters.draw_office_costume"), \
         patch("pipeline.assemble_characters.draw_field_costume"):
        build_costume_variants(mock_gp_obj, costumes, lm)
