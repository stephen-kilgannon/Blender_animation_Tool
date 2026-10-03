from unittest.mock import MagicMock, patch
import pytest
from pipeline.gp.infrastructure.gp_utils import hex_to_rgba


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

class _TrackedGP:
    """Minimal GP material stub that records which attributes were explicitly set."""
    def __init__(self):
        self._set_attrs = set()
        self.color = None

    def __setattr__(self, name, value):
        if not name.startswith("_"):
            self._set_attrs.add(name)
        object.__setattr__(self, name, value)


def test_make_gp_material_creates_material_with_fill():
    with patch("pipeline.gp.infrastructure.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp.infrastructure.gp_utils import make_gp_material
        result = make_gp_material(
            "GP.Suit",
            fill_color=(0.17, 0.17, 0.17, 1.0),
            stroke_color=(0.0, 0.0, 0.0, 1.0),
        )

        mock_bpy.data.materials.new.assert_called_once_with(name="GP.Suit")
        mock_bpy.data.materials.create_gpencil_data.assert_called_once_with(mock_mat)
        assert mock_mat.grease_pencil.fill_color == (0.17, 0.17, 0.17, 1.0)
        assert mock_mat.grease_pencil.color == (0.0, 0.0, 0.0, 1.0)
        assert result == mock_mat


def test_make_gp_material_no_fill_sets_transparent_fill():
    with patch("pipeline.gp.infrastructure.gp_utils.bpy") as mock_bpy:
        gp = _TrackedGP()
        mock_mat = MagicMock()
        mock_mat.grease_pencil = gp
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp.infrastructure.gp_utils import make_gp_material
        make_gp_material("GP.Outline", fill_color=None, stroke_color=(0.0, 0.0, 0.0, 1.0))

        assert gp.fill_color == (0.0, 0.0, 0.0, 0.0)


def test_make_gp_material_show_stroke_param_accepted():
    with patch("pipeline.gp.infrastructure.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat

        from pipeline.gp.infrastructure.gp_utils import make_gp_material
        make_gp_material("GP.Skin.Shadow", fill_color=(0.5, 0.3, 0.2, 1.0), show_stroke=False)
        assert mock_mat.grease_pencil.color == (0.0, 0.0, 0.0, 1.0)


# ── add_rect_stroke (bpy-dependent) ───────────────────────────────────────────

def test_add_rect_stroke_creates_4_cyclic_points():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)

    with patch("pipeline.gp.infrastructure.gp_utils.bpy"):
        from pipeline.gp.infrastructure.gp_utils import add_rect_stroke
        add_rect_stroke(mock_frame, x0=-0.5, y0=-1.0, x1=0.5, y1=0.0, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([4])
    assert mock_stroke.cyclic is True
    assert mock_stroke.material_index == 0
    # 4 points should have position and radius set
    assert mock_stroke.points[0].radius == pytest.approx(0.025)


# ── make_gp_material show_fill flag ──────────────────────────────────────────

def test_make_gp_material_sets_show_fill_true():
    with patch("pipeline.gp.infrastructure.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat
        from pipeline.gp.infrastructure.gp_utils import make_gp_material
        make_gp_material("GP.Skin", fill_color=(0.6, 0.4, 0.2, 1.0), show_stroke=True, show_fill=True)
        assert mock_mat.grease_pencil.show_fill is True

def test_make_gp_material_sets_show_stroke_false():
    with patch("pipeline.gp.infrastructure.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat
        from pipeline.gp.infrastructure.gp_utils import make_gp_material
        make_gp_material("GP.Skin.Shadow", fill_color=(0.3, 0.2, 0.1, 0.8), show_stroke=False, show_fill=True)
        assert mock_mat.grease_pencil.show_stroke is False
        assert mock_mat.grease_pencil.show_fill is True

def test_make_gp_material_sets_show_stroke_true():
    with patch("pipeline.gp.infrastructure.gp_utils.bpy") as mock_bpy:
        mock_mat = MagicMock()
        mock_bpy.data.materials.new.return_value = mock_mat
        from pipeline.gp.infrastructure.gp_utils import make_gp_material
        make_gp_material("GP.Outline", stroke_color=(0.0, 0.0, 0.0, 1.0), show_stroke=True, show_fill=False)
        assert mock_mat.grease_pencil.show_stroke is True
        assert mock_mat.grease_pencil.show_fill is False

# ── bezier_oval ───────────────────────────────────────────────────────────────

def test_bezier_oval_point_count():
    from pipeline.gp.infrastructure.gp_utils import bezier_oval
    pts = bezier_oval(0.0, 2.5, 0.4, 0.5, n=200)
    assert len(pts) == 200

def test_bezier_oval_is_closed_shape():
    from pipeline.gp.infrastructure.gp_utils import bezier_oval
    pts = bezier_oval(0.0, 2.5, 0.4, 0.5, n=200)
    assert pts[0] != pts[-1]

def test_bezier_oval_center():
    from pipeline.gp.infrastructure.gp_utils import bezier_oval
    import statistics
    pts = bezier_oval(1.0, 3.0, 0.5, 0.25, n=200)
    xs = [p[0] for p in pts]
    zs = [p[2] for p in pts]
    assert statistics.mean(xs) == pytest.approx(1.0, abs=0.01)
    assert statistics.mean(zs) == pytest.approx(3.0, abs=0.01)

# ── catmull_rom ───────────────────────────────────────────────────────────────

def test_catmull_rom_returns_smooth_curve():
    from pipeline.gp.infrastructure.gp_utils import catmull_rom
    ctrl = [(0,0,0),(1,0,0),(1,0,1),(0,0,1)]
    pts = catmull_rom(ctrl, subdivisions=10)
    assert len(pts) == 30

def test_catmull_rom_passes_through_interior_points():
    from pipeline.gp.infrastructure.gp_utils import catmull_rom
    ctrl = [(0,0,0),(1,0,0),(2,0,0),(3,0,0)]
    pts = catmull_rom(ctrl, subdivisions=10)
    xs = [p[0] for p in pts]
    assert any(abs(x - 1.0) < 0.05 for x in xs)

# ── add_curve_stroke ──────────────────────────────────────────────────────────

def test_add_curve_stroke_uniform_radius_when_taper_zero():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    n = 3
    mock_pts = [MagicMock() for _ in range(n)]
    mock_stroke.points = mock_pts
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)
    from pipeline.gp.infrastructure.gp_utils import add_curve_stroke
    pts = [(0,0,0),(1,0,0),(2,0,0)]
    add_curve_stroke(mock_frame, pts, mat_idx=0, line_width=20, cyclic=False, taper=0.0)
    r0 = mock_pts[0].radius
    r1 = mock_pts[1].radius
    assert r0 == pytest.approx(r1)

class _FakePoint:
    def __init__(self):
        self.position = None
        self.radius = 0.0
        self.opacity = 0.0


class _FakeStroke:
    def __init__(self, n):
        self.points = [_FakePoint() for _ in range(n)]
        self.material_index = 0
        self.cyclic = False
        self.fill_opacity = 0.0
        self.fill_id = 0


class _FakeDrawing:
    def __init__(self):
        self.strokes = []

    def add_strokes(self, counts):
        for n in counts:
            self.strokes.append(_FakeStroke(n))


class _FakeFrame:
    def __init__(self):
        self.drawing = _FakeDrawing()


def _radii(points, **kwargs):
    from pipeline.gp.infrastructure.gp_utils import add_curve_stroke
    frame = _FakeFrame()
    add_curve_stroke(frame, points, **kwargs)
    return [p.radius for p in frame.drawing.strokes[-1].points]


_LINE = [(float(i), 0.0, 0.0) for i in range(40)]


def test_cyclic_stroke_has_uniform_radius_even_with_taper():
    radii = _radii(_LINE, line_width=13, cyclic=True, taper=1.0)
    assert len(set(round(r, 12) for r in radii)) == 1


def test_cyclic_stroke_does_not_pinch_at_the_seam():
    radii = _radii(_LINE, line_width=13, cyclic=True, taper=1.0)
    assert radii[0] == pytest.approx(radii[-1])
    assert radii[0] == pytest.approx(max(radii))


def test_open_stroke_with_zero_taper_is_uniform():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.0)
    assert len(set(round(r, 12) for r in radii)) == 1


def test_open_taper_is_directional_not_a_mid_stroke_bulge():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.8)
    mid = radii[len(radii) // 2]
    assert mid < max(radii), "taper must not peak mid-stroke"


def test_open_taper_thins_toward_the_end():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.8)
    assert radii[-1] < radii[0]


def test_open_taper_is_monotonic_after_the_lead_in():
    radii = _radii(_LINE, line_width=13, cyclic=False, taper=0.8)
    tail = radii[8:]
    assert tail == sorted(tail, reverse=True), tail


def test_base_radius_is_line_width_over_one_thousand():
    radii = _radii(_LINE, line_width=21, cyclic=True, taper=0.0)
    assert radii[0] == pytest.approx(0.021)


def test_radius_is_always_positive():
    radii = _radii(_LINE, line_width=5, cyclic=False, taper=1.0)
    assert all(r > 0.0 for r in radii)


def test_a_two_point_stroke_does_not_divide_by_zero():
    radii = _radii([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)],
                   line_width=13, cyclic=False, taper=1.0)
    assert len(radii) == 2 and all(r > 0.0 for r in radii)


def test_a_single_point_stroke_does_not_divide_by_zero():
    radii = _radii([(0.0, 0.0, 0.0)], line_width=13, cyclic=False, taper=1.0)
    assert len(radii) == 1 and radii[0] > 0.0


def test_every_stroke_in_a_drawing_gets_its_own_nonzero_fill_id():
    from pipeline.gp.infrastructure.gp_utils import add_curve_stroke
    frame = _FakeFrame()
    for _ in range(3):
        add_curve_stroke(frame, _LINE, line_width=13, cyclic=True, taper=0.0)
    ids = [s.fill_id for s in frame.drawing.strokes]
    assert len(set(ids)) == 3, ids
    assert 0 not in ids and -1 not in ids, ids


def test_cyclic_flag_reaches_the_stroke():
    from pipeline.gp.infrastructure.gp_utils import add_curve_stroke
    frame = _FakeFrame()
    add_curve_stroke(frame, _LINE, line_width=13, cyclic=True, taper=0.0)
    assert frame.drawing.strokes[-1].cyclic is True

# ── darken / lighten ──────────────────────────────────────────────────────────

def test_darken_reduces_rgb():
    from pipeline.gp.infrastructure.gp_utils import darken
    result = darken((0.5, 0.4, 0.3, 1.0), 0.5)
    assert result[0] == pytest.approx(0.25)
    assert result[1] == pytest.approx(0.20)
    assert result[2] == pytest.approx(0.15)
    assert result[3] == pytest.approx(1.0)

def test_lighten_increases_rgb():
    from pipeline.gp.infrastructure.gp_utils import lighten
    result = lighten((0.2, 0.3, 0.4, 1.0), 0.5)
    assert result[0] == pytest.approx(0.6, abs=0.01)
    assert result[1] == pytest.approx(0.65, abs=0.01)
    assert result[2] == pytest.approx(0.7, abs=0.01)


