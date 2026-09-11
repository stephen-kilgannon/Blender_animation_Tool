import dataclasses
import pytest
from pipeline.gp.domain.stroke_spec import StrokeSpec
from pipeline.gp.infrastructure.gp_utils import GpAdapter
from unittest.mock import MagicMock, patch


def test_stroke_spec_defaults():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit")
    assert spec.line_width == 25
    assert spec.cyclic is True
    assert spec.layer == "color"
    assert spec.taper == 0.0


def test_stroke_spec_is_immutable():
    spec = StrokeSpec(points=[], material="GP.Suit")
    with pytest.raises(dataclasses.FrozenInstanceError):
        spec.line_width = 10


def test_stroke_spec_no_fill_color_field():
    spec = StrokeSpec(points=[], material="GP.Suit")
    assert not hasattr(spec, "fill_color")


def test_stroke_spec_layer_line():
    spec = StrokeSpec(points=[(0,0,0)], material="GP.Outline", layer="line", taper=1.0)
    assert spec.layer == "line"
    assert spec.taper == 1.0


def test_gp_adapter_routes_to_correct_layer():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Suit", layer="color")
    color_frame = MagicMock()
    shadow_frame = MagicMock()
    layers = {"color": color_frame, "shadow": shadow_frame, "line": MagicMock()}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.gp.infrastructure.gp_utils.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        mock_add.assert_called_once()
        args = mock_add.call_args[0]
        assert args[0] is color_frame


def test_gp_adapter_routes_shadow_spec_to_shadow_layer():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Skin.Shadow", layer="shadow", taper=0.3)
    color_frame = MagicMock()
    shadow_frame = MagicMock()
    layers = {"color": color_frame, "shadow": shadow_frame, "line": MagicMock()}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Skin.Shadow"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.gp.infrastructure.gp_utils.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        args = mock_add.call_args[0]
        assert args[0] is shadow_frame


def test_gp_adapter_passes_taper_to_add_curve_stroke():
    spec = StrokeSpec(points=[(0,0,0),(1,0,0)], material="GP.Outline", layer="line", taper=1.0)
    layers = {"color": MagicMock(), "shadow": MagicMock(), "line": MagicMock(),
              "face": MagicMock(), "fx": MagicMock()}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Outline"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.gp.infrastructure.gp_utils.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        _, kwargs = mock_add.call_args
        assert kwargs["taper"] == 1.0


def test_gp_adapter_falls_back_to_color_layer_for_unknown_layer():
    spec = StrokeSpec(points=[(0,0,0)], material="GP.Suit", layer="nonexistent")
    color_frame = MagicMock()
    layers = {"color": color_frame}
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.gp.infrastructure.gp_utils.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        args = mock_add.call_args[0]
        assert args[0] is color_frame


def test_gp_adapter_skips_spec_when_no_valid_layer():
    spec = StrokeSpec(points=[(0,0,0)], material="GP.Suit", layer="nonexistent")
    layers = {}  # Neither spec.layer nor "color" key present
    mock_gp_data = MagicMock()
    mock_mat = MagicMock()
    mock_mat.name = "GP.Suit"
    mock_gp_data.materials = [mock_mat]

    with patch("pipeline.gp.infrastructure.gp_utils.add_curve_stroke") as mock_add:
        GpAdapter().apply(layers, [spec], mock_gp_data)
        mock_add.assert_not_called()
