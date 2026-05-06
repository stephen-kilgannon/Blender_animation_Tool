from unittest.mock import MagicMock


def _make_mock_stroke(n_points=3):
    stroke = MagicMock()
    stroke.points = [MagicMock() for _ in range(n_points)]
    stroke.fill_color = (0.0, 0.0, 0.0, 1.0)
    stroke.fill_opacity = 0.0
    stroke.cyclic = False
    stroke.material_index = 0
    return stroke


def _make_mock_frame(stroke):
    drawing = MagicMock()
    drawing.add_strokes = MagicMock()
    drawing.strokes = [stroke]
    frame = MagicMock()
    frame.drawing = drawing
    return frame


def test_add_polyline_stroke_does_not_set_fill_color():
    from pipeline.gp_utils import add_polyline_stroke

    stroke = _make_mock_stroke(3)
    frame = _make_mock_frame(stroke)
    original_fill = stroke.fill_color

    add_polyline_stroke(frame, [(0, 0, 0), (1, 0, 0), (0, 0, 1)],
                        mat_idx=0, line_width=10, cyclic=True,
                        fill_color=(1.0, 0.0, 0.0, 1.0))

    assert stroke.fill_color == original_fill, (
        "stroke.fill_color must not be set — fill must come from material"
    )


def test_add_rect_stroke_does_not_set_fill_color():
    from pipeline.gp_utils import add_rect_stroke

    stroke = _make_mock_stroke(4)
    frame = _make_mock_frame(stroke)
    original_fill = stroke.fill_color

    add_rect_stroke(frame, 0.0, 0.0, 1.0, 1.0,
                    mat_idx=0, line_width=10,
                    fill_color=(1.0, 0.0, 0.0, 1.0))

    assert stroke.fill_color == original_fill, (
        "stroke.fill_color must not be set in add_rect_stroke"
    )
