from unittest.mock import MagicMock, patch
import pytest
from pipeline.gp.infrastructure.stroke_variants import (
    shoulder_x_for_build,
)


def test_shoulder_x_for_build_athletic_wider_than_lean():
    from pipeline.gp.infrastructure.stroke_variants import shoulder_x_for_build
    athletic_x = shoulder_x_for_build("athletic", base_x=0.55)
    lean_x = shoulder_x_for_build("lean", base_x=0.55)
    assert athletic_x > lean_x


def test_shoulder_x_for_build_unknown_raises():
    from pipeline.gp.infrastructure.stroke_variants import shoulder_x_for_build
    with pytest.raises(ValueError):
        shoulder_x_for_build("invisible", base_x=0.55)


def test_attach_hair_bob_with_strands_draws_extra_strokes():
    from pipeline.gp.infrastructure.stroke_variants import attach_hair
    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [mock_mat]
    mock_gp_obj.data.layers = []

    hair_config = {
        "mode": "procedural",
        "color": "#3D2B1A",
        "cap_top_z": 5.05, "cap_bottom_z": 4.15, "cap_half_w": 0.38,
        "inward_curve": 0.05, "strand_count": 2, "strand_width": 15,
        "highlight_width": 15, "highlight_pts": [[-0.05, 5.10]],
        "highlight_color": "#6B4A2A",
    }
    with patch("pipeline.gp.infrastructure.stroke_variants.bpy"), \
         patch("pipeline.gp.infrastructure.stroke_variants.make_gp_material") as mock_make_mat, \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_layer") as mock_layer, \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_frame") as mock_frame_fn, \
         patch("pipeline.gp.infrastructure.stroke_variants.add_polyline_stroke") as mock_poly:
        mock_make_mat.return_value = MagicMock()
        mock_layer.return_value = MagicMock()
        mock_frame_fn.return_value = MagicMock()
        attach_hair(mock_scene, mock_gp_obj, hair_config, "dummy/path.blend")
        # strand_count=2 → 2 strand strokes + 1 highlight stroke = 3 overlay strokes
        assert mock_poly.call_count == 3


def test_attach_hair_bob_without_strands_skips_overlay():
    from pipeline.gp.infrastructure.stroke_variants import attach_hair
    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [mock_mat]
    mock_gp_obj.data.layers = []

    hair_config = {"style": "bob", "color": "#3D2B1A"}
    with patch("pipeline.gp.infrastructure.stroke_variants.bpy"), \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_layer") as mock_layer, \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_frame") as mock_frame_fn, \
         patch("pipeline.gp.infrastructure.stroke_variants.add_polyline_stroke") as mock_poly:
        mock_layer.return_value = MagicMock()
        mock_frame_fn.return_value = MagicMock()
        attach_hair(mock_scene, mock_gp_obj, hair_config, "dummy/path.blend")
        assert mock_poly.call_count == 0


def test_attach_hair_bob_reads_strand_width_from_registry():
    from unittest.mock import MagicMock, patch, call
    polyline_calls = []

    def fake_add_polyline(frame, pts, **kwargs):
        polyline_calls.append(kwargs)

    with patch("pipeline.gp.infrastructure.stroke_variants.bpy") as mock_bpy, \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_layer", return_value=MagicMock()), \
         patch("pipeline.gp.infrastructure.stroke_variants.new_gp_frame", return_value=MagicMock()), \
         patch("pipeline.gp.infrastructure.stroke_variants.add_polyline_stroke", side_effect=fake_add_polyline):
        mock_mat = MagicMock()
        mock_mat.name = "GP.Hair"
        mock_mat.grease_pencil = MagicMock()
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.materials = [mock_mat]
        from pipeline.gp.infrastructure.stroke_variants import attach_hair
        attach_hair(None, mock_gp_obj, {
            "mode": "procedural", "color": "#3D2B1A",
            "cap_top_z": 5.05, "cap_bottom_z": 4.15, "cap_half_w": 0.38,
            "inward_curve": 0.05, "strand_count": 2, "strand_width": 99,
            "highlight_width": 15, "highlight_pts": [[-0.05, 5.10]],
        }, "unused")

    assert any(c.get("line_width") == 99 for c in polyline_calls), \
        f"Expected strand_width=99 passed inline, got: {polyline_calls}"

