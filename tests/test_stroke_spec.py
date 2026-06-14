import dataclasses
import pytest
from pipeline.stroke_spec import StrokeSpec, GpAdapter
from unittest.mock import MagicMock, patch, call

def test_stroke_spec_defaults():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit")
    assert spec.line_width == 25
    assert spec.cyclic == True
    assert spec.fill_color is None

def test_stroke_spec_is_immutable():
    spec = StrokeSpec(points=[], material="GP.Suit")
    with pytest.raises(dataclasses.FrozenInstanceError):
        spec.line_width = 10

def test_gp_adapter_calls_add_polyline_stroke():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit", line_width=30, cyclic=False)
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_mat.grease_pencil.fill_color = (0.0, 0.0, 0.0, 0.0)  # alpha=0 → no fill
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_polyline_stroke") as mock_add:
        adapter = GpAdapter()
        adapter.apply(mock_frame, [spec], mock_gp_data)
        mock_add.assert_called_once()
        _, kwargs = mock_add.call_args
        assert kwargs["mat_idx"] == 0
        assert kwargs["line_width"] == 30
        assert kwargs["cyclic"] == False
        assert kwargs["fill_color"] is None

def test_gp_adapter_uses_fill_color_override():
    spec = StrokeSpec(points=[(0,0,0)], material="GP.Suit", fill_color=(1.0, 0.0, 0.0, 1.0))
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.stroke_spec.add_polyline_stroke") as mock_add:
        GpAdapter().apply(mock_frame, [spec], mock_gp_data)
        _, kwargs = mock_add.call_args
        assert kwargs["fill_color"] == (1.0, 0.0, 0.0, 1.0)
