from unittest.mock import MagicMock, patch
import pytest
from pipeline.gp.infrastructure.stroke_variants import (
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


def test_head_bounds_uses_5_head_template():
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    assert bounds["chin"] == pytest.approx(4.0)


def test_scale_6_8_expands_body():
    """A 6.8-head target applied to a 5.0-head template must stretch body downward.
    Chin stays fixed at 4.0; floor moves below 0 so total body height increases.
    A mid-body point moves DOWN (further from chin) for a taller character.
    """
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    pts = [(0.0, 0.0, 2.0)]
    scaled = scale_stroke_points_to_head_count(pts, bounds, target_head_count=6.8)
    assert scaled[0][2] < 2.0, (
        f"For 6.8 heads body stretches downward from chin=4.0, "
        f"so z=2.0 must decrease; got z={scaled[0][2]}"
    )
    # Verify floor at z=0 moves to chin - (chin-0)*scale = 4.0 - 4.0*(5.8/4.0) = -1.8
    floor_pts = [(0.0, 0.0, 0.0)]
    floor_scaled = scale_stroke_points_to_head_count(floor_pts, bounds, target_head_count=6.8)
    assert floor_scaled[0][2] == pytest.approx(4.0 - 4.0 * (5.8 / 4.0), abs=1e-6)


def test_scale_6_8_does_not_move_head_points():
    """Head points (z >= chin=4.0) must not be scaled."""
    bounds = compute_head_bounds(body_top=5.0, head_height=1.0)
    pts = [(0.0, 0.0, 4.5)]
    scaled = scale_stroke_points_to_head_count(pts, bounds, target_head_count=6.8)
    assert scaled[0][2] == pytest.approx(4.5)
