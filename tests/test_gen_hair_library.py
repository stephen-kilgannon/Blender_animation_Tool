import pytest
from unittest.mock import MagicMock, patch


def _make_mock_gp_data():
    gp = MagicMock()
    gp.materials = []
    gp.layers = MagicMock()
    return gp


def test_hair_library_drawers_registered():
    from pipeline.gen_hair_library import _DRAWERS
    expected = {"bob", "tousled", "undercut", "styled", "braids", "buzzcut", "hood"}
    assert expected.issubset(set(_DRAWERS.keys()))


def test_visor_not_in_drawers():
    # visor is drawn inline by the assembler, not stored in the hair library
    from pipeline.gen_hair_library import _DRAWERS
    assert "visor" not in _DRAWERS


def test_bob_drawer_uses_polyline_stroke():
    from pipeline.gen_hair_library import _draw_bob
    with patch("pipeline.gen_hair_library.add_polyline_stroke") as mock_poly, \
         patch("pipeline.gen_hair_library.new_gp_layer") as mock_layer, \
         patch("pipeline.gen_hair_library.new_gp_frame") as mock_frame:
        mock_layer.return_value = MagicMock()
        mock_frame.return_value = MagicMock()
        gp = MagicMock()
        _draw_bob(gp, mat_idx=0)
        assert mock_poly.call_count >= 3  # fill + outline + parting + strands


def test_bob_drawer_strand_count_controls_strand_strokes():
    from pipeline.gen_hair_library import _draw_bob
    with patch("pipeline.gen_hair_library.add_polyline_stroke") as mock_poly, \
         patch("pipeline.gen_hair_library.new_gp_layer") as mock_layer, \
         patch("pipeline.gen_hair_library.new_gp_frame") as mock_frame:
        mock_layer.return_value = MagicMock()
        mock_frame.return_value = MagicMock()
        gp = MagicMock()
        _draw_bob(gp, mat_idx=0, strand_count=4)
        # fill + outline + parting + 4 strands + highlight = 8
        assert mock_poly.call_count >= 8


def test_tousled_drawer_registered():
    from pipeline.gen_hair_library import _draw_tousled
    assert callable(_draw_tousled)


def test_undercut_drawer_registered():
    from pipeline.gen_hair_library import _draw_undercut
    assert callable(_draw_undercut)
