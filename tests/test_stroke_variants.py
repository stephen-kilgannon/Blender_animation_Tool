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
