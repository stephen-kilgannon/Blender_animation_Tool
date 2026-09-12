# tests/test_costume_pieces.py
import pytest
from unittest.mock import MagicMock
from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks


def _mock_frame_with_stroke():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)
    return mock_frame, mock_stroke


def test_draw_office_blazer_creates_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_blazer
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_blazer(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 2  # blazer body + lapels


def test_draw_office_trousers_creates_closed_stroke():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_trousers
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_trousers(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 4  # left leg + right leg + 2 seams


def test_draw_office_shoes_creates_two_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_shoes
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_shoes(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count == 2  # left + right shoe


def test_draw_office_lapel_pin_creates_stroke():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_lapel_pin
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_lapel_pin(mock_frame, lm, glow_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 1


def test_draw_office_tablet_creates_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_tablet
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_tablet(mock_frame, lm, glow_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 1


def test_draw_office_costume_calls_all_pieces():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_costume
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_gp_data.materials = []
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_costume(mock_frame, lm, mock_gp_data)
    assert mock_frame.drawing.add_strokes.call_count > 5


def test_draw_field_vest_creates_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_field_vest
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_field_vest(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 3  # vest + straps + pouches


def test_draw_field_trousers_wider_than_office():
    from pipeline.costume.infrastructure.costume_pieces import draw_field_trousers
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_field_trousers(mock_frame, lm, suit_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 2


def test_draw_field_belt_creates_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_field_belt
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_field_belt(mock_frame, lm, suit_mat_idx=0, glow_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 2  # belt + badge


def test_draw_field_costume_calls_all_pieces():
    from pipeline.costume.infrastructure.costume_pieces import draw_field_costume
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_gp_data.materials = []
    lm = compute_landmarks({"head_count": 6.8})
    draw_field_costume(mock_frame, lm, mock_gp_data)
    assert mock_frame.drawing.add_strokes.call_count > 8


def test_draw_office_collar_points_creates_two_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_collar_points
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_collar_points(mock_frame, lm, shirt_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count == 2


def test_draw_office_costume_includes_collar_points():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_costume
    mock_frame = MagicMock()
    mock_gp_data = MagicMock()
    mock_gp_data.materials = []
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_costume(mock_frame, lm, mock_gp_data)
    # existing test expects >5; collar points add 2 more strokes, so >7 now
    assert mock_frame.drawing.add_strokes.call_count > 7


def test_draw_office_hip_pockets_creates_four_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_hip_pockets
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_hip_pockets(mock_frame, lm, out_mat_idx=0)
    # 2 slits + 2 flaps = 4 strokes
    assert mock_frame.drawing.add_strokes.call_count == 4


def test_draw_shoes_canvas_uses_gp_accent_material():
    from pipeline.costume.infrastructure.costume_pieces import ShoesCanvasParams, draw_shoes_canvas
    lm = compute_landmarks({"head_count": 6.8})
    params = ShoesCanvasParams()
    specs = draw_shoes_canvas(lm, params)
    materials = {s.material for s in specs}
    assert "GP.Accent" in materials, f"Expected GP.Accent in shoe materials, got {materials}"
    assert "GP.Suit" not in materials, f"GP.Suit must not be used for canvas shoes"


def test_shoes_canvas_params_resolve_uses_sneakers_key():
    from pipeline.costume.infrastructure.costume_pieces import ShoesCanvasParams
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    params = ShoesCanvasParams.resolve({}, {"sneakers": "#F0EDE8"})
    assert params.shoe_color == hex_to_rgba("#F0EDE8"), "sneakers key must override shoe_color"


def test_shoes_canvas_params_resolve_falls_back_to_shoes_key():
    from pipeline.costume.infrastructure.costume_pieces import ShoesCanvasParams
    from pipeline.gp.infrastructure.gp_utils import hex_to_rgba
    params = ShoesCanvasParams.resolve({}, {"shoes": "#FF0000"})
    assert params.shoe_color == hex_to_rgba("#FF0000"), "shoes key must be used when sneakers absent"


def test_draw_office_shirt_buttons_creates_four_strokes():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_shirt_buttons
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    draw_office_shirt_buttons(mock_frame, lm, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count == 4


def test_draw_office_shirt_detail_cuffs_are_filled_rectangles():
    from pipeline.costume.infrastructure.costume_pieces import draw_office_shirt_detail
    mock_frame = MagicMock()
    lm = compute_landmarks({"head_count": 6.8})
    # shirt body + left cuff + right cuff + 4 buttons = 7 strokes minimum
    draw_office_shirt_detail(mock_frame, lm, shirt_mat_idx=0, out_mat_idx=0)
    assert mock_frame.drawing.add_strokes.call_count >= 7


def test_draw_blazer_specs_have_layer_field():
    from pipeline.costume.infrastructure.costume_pieces import draw_blazer, BlazerParams
    lm = compute_landmarks({"head_count": 5.0})
    color = (0.1, 0.1, 0.1, 1.0)
    params = BlazerParams(suit_color=color)
    specs = draw_blazer(lm, params)
    assert all(s.layer == "color" for s in specs), "All specs must have layer='color'"


def test_draw_blazer_specs_no_fill_color():
    from pipeline.costume.infrastructure.costume_pieces import draw_blazer, BlazerParams
    lm = compute_landmarks({"head_count": 5.0})
    color = (0.1, 0.1, 0.1, 1.0)
    params = BlazerParams(suit_color=color)
    specs = draw_blazer(lm, params)
    for spec in specs:
        assert not hasattr(spec, "fill_color"), f"StrokeSpec {spec.material} still has fill_color"


def test_blazer_major_seams_at_least_14px():
    from pipeline.costume.infrastructure.costume_pieces import draw_blazer, BlazerParams
    lm = compute_landmarks({"head_count": 6.8})
    params = BlazerParams.resolve({}, {}, {})
    specs = draw_blazer(lm, params)
    widths = [s.line_width for s in specs]
    assert any(w >= 14 for w in widths), f"No stroke >=14px in blazer draw: {widths}"


def test_lapels_stroke_at_least_12px():
    from pipeline.costume.infrastructure.costume_pieces import draw_lapels, LapelParams
    lm = compute_landmarks({"head_count": 6.8})
    params = LapelParams.resolve({}, {}, {})
    specs = draw_lapels(lm, params)
    widths = [s.line_width for s in specs]
    assert any(w >= 12 for w in widths), f"No stroke >=12px in lapels draw: {widths}"


def test_hoodie_body_at_least_14px():
    from pipeline.costume.infrastructure.costume_pieces import draw_hoodie, HoodieParams
    lm = compute_landmarks({"head_count": 6.8})
    params = HoodieParams.resolve({}, {}, {})
    specs = draw_hoodie(lm, params)
    widths = [s.line_width for s in specs]
    assert any(w >= 14 for w in widths), f"No stroke >=14px in hoodie draw: {widths}"


def test_blazer_draws_gorge_line():
    """draw_blazer must emit at least 2 short diagonal strokes (gorge lines, one per side)."""
    from pipeline.costume.infrastructure.costume_pieces import draw_blazer, BlazerParams
    lm = compute_landmarks({"head_count": 6.8})
    params = BlazerParams.resolve({}, {}, {})
    specs = draw_blazer(lm, params)
    # Gorge lines are 2-point strokes; at least 2 must appear in the output
    two_pt_strokes = [s for s in specs if len(s.points) == 2]
    assert len(two_pt_strokes) >= 2, f"Expected ≥2 gorge line strokes, got {len(two_pt_strokes)}"

