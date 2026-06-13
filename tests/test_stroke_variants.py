from unittest.mock import MagicMock, patch
import pytest
from pipeline.stroke_variants import (
    compute_head_bounds,
    scale_stroke_points_to_head_count,
    shoulder_x_for_build,
)


def test_compute_head_bounds_5_heads():
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    assert bounds["top"] == pytest.approx(5.0)
    assert bounds["chin"] == pytest.approx(4.0)
    assert bounds["centre_y"] == pytest.approx(4.5)


def test_scale_stroke_points_to_head_count_scales_body():
    pts = [(0.0, 0.0, 4.5), (0.0, 0.0, 3.0), (0.0, 0.0, 0.0)]
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    result = scale_stroke_points_to_head_count(pts, bounds, target_head_count=5.5)
    assert result[0][2] == pytest.approx(4.5)
    assert result[1][2] < 3.0 or result[1][2] > 3.0  # scaled, not identical


def test_shoulder_x_for_build_athletic_wider_than_lean():
    from pipeline.stroke_variants import shoulder_x_for_build
    athletic_x = shoulder_x_for_build("athletic", base_x=0.55)
    lean_x = shoulder_x_for_build("lean", base_x=0.55)
    assert athletic_x > lean_x


def test_shoulder_x_for_build_unknown_raises():
    from pipeline.stroke_variants import shoulder_x_for_build
    with pytest.raises(ValueError):
        shoulder_x_for_build("invisible", base_x=0.55)


def test_attach_hair_bob_with_strands_draws_extra_strokes():
    from pipeline.stroke_variants import attach_hair
    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [mock_mat]
    mock_gp_obj.data.layers = []

    hair_config = {
        "style": "bob",
        "color": "#3D2B1A",
        "strand_count": 2,
        "highlight_color": "#6B4A2A",
    }
    with patch("pipeline.stroke_variants.bpy"), \
         patch("pipeline.stroke_variants.make_gp_material") as mock_make_mat, \
         patch("pipeline.stroke_variants.new_gp_layer") as mock_layer, \
         patch("pipeline.stroke_variants.new_gp_frame") as mock_frame_fn, \
         patch("pipeline.stroke_variants.add_polyline_stroke") as mock_poly:
        mock_make_mat.return_value = MagicMock()
        mock_layer.return_value = MagicMock()
        mock_frame_fn.return_value = MagicMock()
        attach_hair(mock_scene, mock_gp_obj, hair_config, "dummy/path.blend")
        # strand_count=2 → 2 strand strokes + 1 highlight stroke = 3 overlay strokes
        assert mock_poly.call_count == 3


def test_attach_hair_bob_without_strands_skips_overlay():
    from pipeline.stroke_variants import attach_hair
    mock_scene = MagicMock()
    mock_gp_obj = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Hair"
    mock_gp_obj.data.materials = [mock_mat]
    mock_gp_obj.data.layers = []

    hair_config = {"style": "bob", "color": "#3D2B1A"}
    with patch("pipeline.stroke_variants.bpy"), \
         patch("pipeline.stroke_variants.new_gp_layer") as mock_layer, \
         patch("pipeline.stroke_variants.new_gp_frame") as mock_frame_fn, \
         patch("pipeline.stroke_variants.add_polyline_stroke") as mock_poly:
        mock_layer.return_value = MagicMock()
        mock_frame_fn.return_value = MagicMock()
        attach_hair(mock_scene, mock_gp_obj, hair_config, "dummy/path.blend")
        assert mock_poly.call_count == 0


def test_attach_hair_bob_reads_cap_from_registry():
    import os, json
    registry_dir = os.path.join(os.path.dirname(__file__), "..", "registry")
    hair_styles = json.load(open(os.path.join(registry_dir, "hair_styles.json")))
    bob_def = hair_styles["bob"]
    assert bob_def["mode"] == "procedural"
    assert "cap_top_z" in bob_def
    assert "cap_half_w" in bob_def
    assert "inward_curve" in bob_def
    assert "strand_width" in bob_def
    assert "highlight_pts" in bob_def
