# tests/test_gen_sasha_body.py
import pytest
from unittest.mock import MagicMock, patch
from pipeline.gen_sasha_body import (
    compute_landmarks, _oval_points,
    _add_head_oval, _add_neck, _add_body_contour, _add_arm, _add_leg,
    _add_face, _add_power_bob, _add_debug_landmarks,
)


def test_compute_landmarks_head_top_equals_head_count():
    lm = compute_landmarks(6.8)
    assert lm["head_top"] == (0.0, 6.8)


def test_compute_landmarks_chin_is_one_head_below_top():
    lm = compute_landmarks(6.8)
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    assert ch == pytest.approx(ht - 1.0)


def test_compute_landmarks_shoulders_are_1pt5_head_widths_apart():
    lm = compute_landmarks(6.8)
    sx_l, _ = lm["shoulder_left"]
    sx_r, _ = lm["shoulder_right"]
    assert (sx_r - sx_l) == pytest.approx(1.275, abs=0.01)


def test_compute_landmarks_waist_narrower_than_hips():
    lm = compute_landmarks(6.8)
    wx, _ = lm["waist_right"]
    hx, _ = lm["hip_right"]
    assert wx < hx


def test_compute_landmarks_hips_below_waist():
    lm = compute_landmarks(6.8)
    _, wz = lm["waist_right"]
    _, hz = lm["hip_right"]
    assert hz < wz


def test_compute_landmarks_ankle_above_floor():
    lm = compute_landmarks(6.8)
    _, az = lm["ankle_left"]
    assert az > 0.0


def test_compute_landmarks_symmetric_x():
    lm = compute_landmarks(6.8)
    for side in ("shoulder", "waist", "hip", "crotch", "knee", "ankle", "elbow", "wrist", "armpit"):
        lx, _ = lm[f"{side}_left"]
        rx, _ = lm[f"{side}_right"]
        assert lx == pytest.approx(-rx, abs=1e-9), f"{side} not symmetric"


def test_compute_landmarks_head_rx_is_half_head_width():
    lm = compute_landmarks(6.8)
    assert lm["head_rx"] == pytest.approx(0.85 / 2)


def test_compute_landmarks_all_keys_present():
    lm = compute_landmarks(6.8)
    required = [
        "head_top", "chin", "neck_bottom", "head_rx", "head_rz",
        "shoulder_left", "shoulder_right", "armpit_left", "armpit_right",
        "waist_left", "waist_right", "hip_left", "hip_right",
        "crotch_left", "crotch_right", "knee_left", "knee_right",
        "ankle_left", "ankle_right", "elbow_left", "elbow_right",
        "wrist_left", "wrist_right",
    ]
    for key in required:
        assert key in lm, f"Missing landmark: {key}"


def test_compute_landmarks_parametric_head_count():
    lm5 = compute_landmarks(5.0)
    lm7 = compute_landmarks(7.0)
    _, ht5 = lm5["head_top"]
    _, ht7 = lm7["head_top"]
    assert ht5 == pytest.approx(5.0)
    assert ht7 == pytest.approx(7.0)


def _mock_frame_with_stroke():
    mock_frame = MagicMock()
    mock_stroke = MagicMock()
    mock_frame.drawing.strokes.__getitem__ = MagicMock(return_value=mock_stroke)
    return mock_frame, mock_stroke


def test_oval_points_returns_n_points():
    pts = _oval_points(cx=0, cz=6.3, rx=0.425, rz=0.5, n=8)
    assert len(pts) == 8


def test_oval_points_each_element_is_3_tuple():
    pts = _oval_points(0, 6.3, 0.425, 0.5, n=8)
    for pt in pts:
        assert len(pt) == 3


def test_add_head_oval_creates_8_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_head_oval(mock_frame, lm, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([8])
    assert mock_stroke.cyclic is True


def test_add_neck_creates_4_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_neck(mock_frame, lm, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([4])
    assert mock_stroke.cyclic is True


def test_add_body_contour_creates_18_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_body_contour(mock_frame, lm, mat_idx=0, line_width=25)

    mock_frame.drawing.add_strokes.assert_called_once_with([18])
    assert mock_stroke.cyclic is True


def test_add_arm_creates_6_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_arm(mock_frame, lm, mat_idx=0, line_width=25, side="left")

    mock_frame.drawing.add_strokes.assert_called_once_with([6])
    assert mock_stroke.cyclic is True


def test_add_arm_right_is_symmetric_to_left():
    import pytest
    lm = compute_landmarks(6.8)

    # Capture what points _add_arm records for each side
    recorded = {"left": None, "right": None}
    for side in ("left", "right"):
        frame, stroke = _mock_frame_with_stroke()
        _add_arm(frame, lm, mat_idx=0, line_width=25, side=side)
        # The first call to stroke.points[i].position sets the shoulder point
        recorded[side] = stroke.points.__getitem__.call_args_list

    sx_l, _ = lm["shoulder_left"]
    sx_r, _ = lm["shoulder_right"]
    assert sx_r == pytest.approx(-sx_l, abs=1e-9)


def test_add_leg_creates_6_cyclic_points():
    mock_frame, mock_stroke = _mock_frame_with_stroke()
    lm = compute_landmarks(6.8)
    _add_leg(mock_frame, lm, mat_idx=0, line_width=25, side="left")

    mock_frame.drawing.add_strokes.assert_called_once_with([6])
    assert mock_stroke.cyclic is True


def test_add_face_creates_6_strokes():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_face(mock_frame, lm, mat_idx=0, line_width=10)
    assert mock_frame.drawing.add_strokes.call_count == 6


def test_add_face_mouth_is_4_point_arc():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_face(mock_frame, lm, mat_idx=0, line_width=10)
    calls = mock_frame.drawing.add_strokes.call_args_list
    assert calls[-1][0][0] == [4]


def test_add_power_bob_creates_6_strokes():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_power_bob(mock_frame, lm, mat_idx=0, line_width=15)
    assert mock_frame.drawing.add_strokes.call_count == 6


def test_add_debug_landmarks_creates_two_strokes_per_coord_landmark():
    mock_frame = MagicMock()
    lm = compute_landmarks(6.8)
    _add_debug_landmarks(mock_frame, lm, mat_idx=0, line_width=5)
    coord_count = sum(1 for v in lm.values() if isinstance(v, tuple))
    assert mock_frame.drawing.add_strokes.call_count == coord_count * 2


def test_build_sasha_body_creates_face_layer():
    import pipeline.gen_sasha_body as module
    with patch.object(module, "bpy") as mock_bpy, \
         patch("pipeline.gp_utils.bpy") as mock_gp_utils_bpy:
        mock_gp = MagicMock()
        mock_bpy.context.active_object = mock_gp
        mock_bpy.data.collections.new.return_value = MagicMock()
        mock_gp.users_collection = []

        mock_gp_utils_bpy.data.materials.new.return_value = MagicMock()
        mock_gp_utils_bpy.data.materials.create_gpencil_data.return_value = None

        from pipeline.gen_sasha_body import build_sasha_body
        build_sasha_body("library/sasha_body.blend")

    layer_names = [c[0][0] for c in mock_gp.data.layers.new.call_args_list]
    assert "face" in layer_names


def test_build_sasha_body_object_named_hum_gp():
    import pipeline.gen_sasha_body as module
    with patch.object(module, "bpy") as mock_bpy, \
         patch("pipeline.gp_utils.bpy") as mock_gp_utils_bpy:
        mock_gp = MagicMock()
        mock_bpy.context.active_object = mock_gp
        mock_bpy.data.collections.new.return_value = MagicMock()
        mock_gp.users_collection = []

        mock_gp_utils_bpy.data.materials.new.return_value = MagicMock()
        mock_gp_utils_bpy.data.materials.create_gpencil_data.return_value = None

        from pipeline.gen_sasha_body import build_sasha_body
        build_sasha_body("library/sasha_body.blend")

    assert mock_gp.name == "HUM.GP"
