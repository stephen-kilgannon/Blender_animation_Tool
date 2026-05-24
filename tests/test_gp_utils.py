from unittest.mock import MagicMock, patch
import pytest
from pipeline.gp_utils import hex_to_rgba


# ── hex_to_rgba (pure Python, no mock needed) ─────────────────────────────────

def test_hex_to_rgba_black():
    assert hex_to_rgba("#000000") == pytest.approx((0.0, 0.0, 0.0, 1.0))


def test_hex_to_rgba_white():
    assert hex_to_rgba("#FFFFFF") == pytest.approx((1.0, 1.0, 1.0, 1.0))


def test_hex_to_rgba_cyan():
    r, g, b, a = hex_to_rgba("#00FFFF")
    assert r == pytest.approx(0.0)
    assert g == pytest.approx(1.0)
    assert b == pytest.approx(1.0)
    assert a == pytest.approx(1.0)


def test_hex_to_rgba_charcoal():
    r, g, b, a = hex_to_rgba("#2C2C2C")
    # #2C = 0.173 sRGB → ≈0.025 linear
    assert r == pytest.approx(0.025, abs=0.003)
    assert g == pytest.approx(0.025, abs=0.003)
    assert b == pytest.approx(0.025, abs=0.003)


def test_hex_to_rgba_midgray_applies_gamma():
    r, g, b, a = hex_to_rgba("#808080")
    # #80 = 0.502 sRGB → ≈0.216 linear (standard sRGB linearisation)
    assert r == pytest.approx(0.216, abs=0.005)
    assert g == pytest.approx(0.216, abs=0.005)
    assert b == pytest.approx(0.216, abs=0.005)


def test_hex_to_rgba_no_hash():
    assert hex_to_rgba("FF0080") == hex_to_rgba("#FF0080")


# ── make_gp_material (bpy-dependent) ──────────────────────────────────────────

def test_make_gp_material_creates_material_with_fill():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        result = make_gp_material(
            "GP.Suit",
            fill_color=(0.17, 0.17, 0.17, 1.0),
            stroke_color=(0.0, 0.0, 0.0, 1.0),
        )

        mock_bpy.data.materials.new.assert_called_once_with(name="GP.Suit")
        mock_bpy.data.materials.create_gpencil_data.assert_called_once_with(mock_mat)
        assert mock_mat.grease_pencil.show_fill is True
        assert mock_mat.grease_pencil.fill_color == (0.17, 0.17, 0.17, 1.0)
        assert result == mock_mat
        assert mock_mat.grease_pencil.show_stroke is True
        assert mock_mat.grease_pencil.color == (0.0, 0.0, 0.0, 1.0)


def test_make_gp_material_no_fill_disables_fill():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Outline", fill_color=None, stroke_color=(0.0, 0.0, 0.0, 1.0))

        assert mock_mat.grease_pencil.show_fill is False


def test_make_gp_material_show_stroke_false_disables_stroke():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Skin.Shadow", fill_color=(0.5, 0.3, 0.2, 1.0), show_stroke=False)

        assert mock_mat.grease_pencil.show_stroke is False


def test_make_gp_material_show_stroke_defaults_true():
    with patch("pipeline.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp_utils import make_gp_material
        make_gp_material("GP.Suit", fill_color=(0.1, 0.2, 0.4, 1.0))

        assert mock_mat.grease_pencil.show_stroke is True


# ── add_rect_stroke (bpy-dependent) ───────────────────────────────────────────

def test_add_rect_stroke_creates_4_cyclic_points():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)

    with patch("pipeline.gp_utils.bpy"):
        from pipeline.gp_utils import add_rect_stroke
        add_rect_stroke(mock_frame, x0=-0.5, y0=-1.0, x1=0.5, y1=0.0, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([4])
    assert mock_stroke.cyclic is True
    assert mock_stroke.material_index == 0
    # 4 points should have position and radius set
    assert mock_stroke.points[0].radius == pytest.approx(0.025)
