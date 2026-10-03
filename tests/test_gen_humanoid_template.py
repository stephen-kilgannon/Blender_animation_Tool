import pytest
from unittest.mock import MagicMock, patch
from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks


def _make_mock_frame():
    frame = MagicMock()
    frame.drawing = MagicMock()
    frame.drawing.strokes = MagicMock()
    frame.drawing.strokes.new = MagicMock(return_value=MagicMock())
    return frame


def test_eyes_draws_sclera_and_iris():
    """_eyes must draw sclera and iris strokes (no catchlight — removed for clarity)."""
    from pipeline.character.infrastructure.gen_humanoid_template import _eyes
    mi = {
        "GP.Hair": 0, "GP.Eye.White": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3,
        "GP.Eye.Iris": 4,
    }
    lm = {"eye_z": 5.2, "head_rx": 0.425}
    frame = _make_mock_frame()
    seen = []
    def capture(f, pts, mat_idx=0, **kw): seen.append(mat_idx)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _eyes(frame, lm, mi)
    sclera_calls = [m for m in seen if m == mi["GP.Eye.White"]]
    iris_calls   = [m for m in seen if m == mi["GP.Eye.Iris"]]
    assert len(sclera_calls) == 2, f"Expected 2 sclera strokes, got {len(sclera_calls)}"
    assert len(iris_calls)   == 2, f"Expected 2 iris strokes, got {len(iris_calls)}"


def test_ankle_above_floor_at_5_heads():
    lm = compute_landmarks({"head_count": 5.0})
    _, az = lm["ankle_left"]
    assert az > 0.0, f"ankle_z={az} is at or below floor"


def test_knee_above_floor_at_5_heads():
    lm = compute_landmarks({"head_count": 5.0})
    _, kz = lm["knee_left"]
    assert kz > 0.0, f"knee_z={kz} is at or below floor"


def test_shoe_top_above_floor_at_5_heads():
    lm = compute_landmarks({"head_count": 5.0})
    assert lm["shoe_top"] > 0.0


@pytest.mark.parametrize("hc", [4.8, 5.0, 6.0, 6.8, 7.0])
def test_ankle_above_floor_parametric(hc):
    lm = compute_landmarks({"head_count": hc})
    _, az = lm["ankle_left"]
    assert az > 0.0, f"ankle_z={az} at head_count={hc}"


@pytest.mark.parametrize("hc", [4.8, 5.0, 6.0, 6.8, 7.0])
def test_ankle_above_shoe_top(hc):
    lm = compute_landmarks({"head_count": hc})
    _, az = lm["ankle_left"]
    assert az > lm["shoe_top"], f"ankle_z={az} <= shoe_top={lm['shoe_top']} at hc={hc}"


def test_segments_scale_proportionally():
    lm5 = compute_landmarks({"head_count": 5.0})
    lm7 = compute_landmarks({"head_count": 7.0})
    _, knee5 = lm5["knee_left"]
    _, knee7 = lm7["knee_left"]
    # Knee at 7 heads should be higher (further from floor) proportionally
    assert knee7 > knee5


def test_landmarks_at_6_8_match_reference_calibration():
    # Locks the proportions measured from characters/sasha/front.jpeg.
    lm = compute_landmarks({"head_count": 6.8})
    _, neck_bot = lm["neck_bottom"]
    _, waist_z = lm["waist_left"]
    assert neck_bot == pytest.approx(5.41, abs=0.02)
    assert waist_z == pytest.approx(4.18, abs=0.02)


def test_total_height_equals_head_count():
    for hc in (5.0, 6.8):
        lm = compute_landmarks({"head_count": hc})
        assert lm["top"] == pytest.approx(hc)
        assert lm["floor"] == 0.0


def test_all_required_scalar_keys_present():
    lm = compute_landmarks({"head_count": 5.0})
    for key in ("top", "chin_z", "neck_bot", "torso_bot", "shoe_top", "floor",
                "head_cz", "eye_z", "brow_z", "nose_z", "mouth_z"):
        assert key in lm, f"Missing scalar key: {key}"


def test_all_required_tuple_keys_present():
    lm = compute_landmarks({"head_count": 5.0})
    for key in ("head_top", "chin", "neck_bottom", "shoulder_left", "shoulder_right",
                "armpit_left", "armpit_right", "waist_left", "waist_right",
                "hip_left", "hip_right", "crotch_left", "crotch_right",
                "knee_left", "knee_right", "ankle_left", "ankle_right",
                "elbow_left", "elbow_right", "wrist_left", "wrist_right"):
        assert key in lm, f"Missing tuple key: {key}"


def test_emotion_frame_map_present_in_template_module():
    from pipeline.character.infrastructure.gen_humanoid_template import EMOTION_FRAME_MAP
    assert isinstance(EMOTION_FRAME_MAP, dict)


def test_emotion_frame_map_has_6_entries():
    from pipeline.character.infrastructure.gen_humanoid_template import EMOTION_FRAME_MAP
    assert len(EMOTION_FRAME_MAP) == 6


def test_emotion_frame_map_neutral_is_frame_1():
    from pipeline.character.infrastructure.gen_humanoid_template import EMOTION_FRAME_MAP
    assert EMOTION_FRAME_MAP["Neutral"] == 1


def test_emotion_frame_map_all_states_present():
    from pipeline.character.infrastructure.gen_humanoid_template import EMOTION_FRAME_MAP
    expected = {"Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"}
    assert set(EMOTION_FRAME_MAP.keys()) == expected


def test_emotion_specs_has_all_emotions():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS, EMOTION_FRAME_MAP
    assert set(_EMOTION_SPECS.keys()) == set(EMOTION_FRAME_MAP.keys())


def test_emotion_specs_mouth_shapes_are_valid():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    valid = {"closed", "parted", "open_o", "grimace", "smile", "frown"}
    for name, spec in _EMOTION_SPECS.items():
        assert spec["mouth"] in valid, f"{name}: invalid mouth {spec['mouth']!r}"


def test_angry_brows_furrow_inward():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Angry"]["inner_dz"] < -0.10


def test_happy_brows_lift():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Happy"]["outer_dz"] > 0.08


def test_stressed_eyes_wide():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Stressed"]["openness"] > 1.2


def test_angry_eyes_narrow():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Angry"]["openness"] < 0.7


def test_defeated_brows_droop():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Defeated"]["outer_dz"] < -0.10


def test_emotion_specs_openness_values_in_range():
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    for name, spec in _EMOTION_SPECS.items():
        assert 0.3 <= spec["openness"] <= 1.6, \
            f"{name}: openness {spec['openness']} out of expected range"


def test_fill_hair_bob_uses_polyline_not_oval():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_hair_bob, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 5.0})
    frame = MagicMock()
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke") as mock_poly:
        _fill_hair_bob(frame, lm, mat_idx=0)
        assert mock_poly.call_count >= 1, "Expected at least one curve stroke"


def test_fill_hand_creates_cyclic_oval():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_hand, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 5.0})
    frame = MagicMock()
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke") as mock_curve:
        _fill_hand(frame, lm, mat_idx=0, side=1)
        assert mock_curve.call_count == 1
        _, call_kwargs = mock_curve.call_args
        assert call_kwargs.get("cyclic") is True


def test_fill_hand_both_sides_called_in_draw_front():
    from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks, LAYERS
    from pipeline.character.infrastructure.gen_humanoid_template import _draw_front
    from unittest.mock import MagicMock, patch, call

    lm = compute_landmarks({"head_count": 5.0})
    layers = {name: MagicMock() for name, _, _ in LAYERS}
    all_mats = [
        "GP.Outline", "GP.Skin", "GP.Skin.Shadow", "GP.Shirt",
        "GP.Suit", "GP.Suit.Fill", "GP.Suit.Shadow", "GP.Hair", "GP.Hair.Shadow",
        "GP.Hair.Hi", "GP.Eye.White", "GP.Eye.Pupil", "GP.Accent", "GP.Glow",
    ]
    mi = {name: i for i, name in enumerate(all_mats)}

    with patch("pipeline.character.infrastructure.gen_humanoid_template.new_gp_frame") as mock_frame, \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_hand") as mock_hand, \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_head"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_neck"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_hair_bob"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_suit_shadow"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_hair_shadow"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_skin_shadow"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._outline_front"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_torso"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_shirt_front"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_arm"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_leg"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._fill_shoe"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._brows"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._eyes"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._nose"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._mouth"):
        mock_frame.return_value = MagicMock()
        _draw_front(layers, mi, lm)
        assert mock_hand.call_count == 2  # left (side=-1) and right (side=1)


def test_fill_head_stops_below_crown():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_head, compute_landmarks, HEAD_H
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})
    captured = []
    def capture(frame, pts, **kw):
        captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _fill_head(MagicMock(), lm, mat_idx=0)
    max_z = max(p[2] for p in captured)
    assert max_z <= lm["chin_z"] + HEAD_H * 0.90, (
        f"Head fill reaches z={max_z:.3f}, should stop at hairline"
    )


def test_fill_hair_bob_frames_face_without_becoming_a_helmet():
    # Reference characters/sasha/front.jpeg: hair 152px across, face 138px.
    # Wider than the face so it reads, but only ~10% — beyond that the bob
    # stops reading as hair and becomes a helmet around the head.
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_hair_bob, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})
    captured = []
    def capture(frame, pts, **kw):
        captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _fill_hair_bob(MagicMock(), lm, mat_idx=0)
    max_x = max(abs(p[0]) for p in captured)
    head_rx = lm["head_rx"]
    assert max_x > head_rx * 1.04, (
        f"Bob max_x={max_x:.3f} must exceed head_rx={head_rx:.3f} to frame the face"
    )
    assert max_x < head_rx * 1.30, (
        f"Bob max_x={max_x:.3f} is more than 30% wider than head_rx={head_rx:.3f} — helmet"
    )


def test_fill_arm_reaches_wrist():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_arm, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_arm(MagicMock(), lm, mat_idx=0, side=1)
    min_z = min(p[2] for p in captured)
    assert min_z <= lm["wrist_right"][1] + 0.05


def test_outline_front_arm_reaches_wrist():
    from pipeline.character.infrastructure.gen_humanoid_template import _outline_front, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.new_gp_layer") as ml, \
         patch("pipeline.character.infrastructure.gen_humanoid_template.new_gp_frame") as mf:
        ml.return_value = MagicMock()
        mf.return_value = MagicMock()
        _outline_front(MagicMock(), lm, mat_idx=0)
    min_z = min(p[2] for p in captured)
    assert min_z <= lm["wrist_right"][1] + 0.05


def test_outline_front_head_uses_at_least_20_points():
    from pipeline.character.infrastructure.gen_humanoid_template import _outline_front, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})
    point_counts = []
    def capture(frame, pts, **kw):
        zs = [p[2] for p in pts]
        if min(zs) > lm["chin_z"] - 0.05 and max(zs) < lm["top"] + 0.15:
            point_counts.append(len(pts))
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _outline_front(MagicMock(), lm, mat_idx=0)
    assert any(c >= 20 for c in point_counts), (
        f"Head outline should use >=20 points for smooth oval; got counts={point_counts}"
    )


def test_fill_hair_bob_smooth_has_14_or_more_points():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_hair_bob, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _fill_hair_bob(MagicMock(), lm, mat_idx=0)
    assert len(captured) >= 100, f"Bob should have >=100 pts for smooth shape, got {len(captured)}"


def test_fill_torso_nips_at_waist():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_torso, compute_landmarks, TORSO_HW_S
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 7.0})
    waist_z = lm["waist_left"][1]
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _fill_torso(MagicMock(), lm, mat_idx=0)
    waist_pts = [p for p in captured if abs(p[2] - waist_z) < 0.10]
    assert waist_pts, "No points at waist level -- torso must have a waist nip vertex"
    max_waist_x = max(abs(p[0]) for p in waist_pts)
    assert max_waist_x < TORSO_HW_S, (
        f"Waist half-width {max_waist_x:.3f} must be narrower than shoulder {TORSO_HW_S}"
    )


def test_fill_shirt_front_v_width_exceeds_collar():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_shirt_front, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})
    captured = []
    def capture(frame, pts, **kw): captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_shirt_front(MagicMock(), lm, mat_idx=0)
    max_x = max(abs(p[0]) for p in captured)
    assert max_x > 0.20, f"Shirt V max_x={max_x:.3f} must exceed 0.20 for visible lapels"


def test_blazer_costume_draws_lapel_fold_lines():
    # Lapels belong to the blazer, not the bare humanoid. The base outline must
    # stay costume-agnostic so non-blazer characters get no stray chest lines.
    from pipeline.costume.infrastructure.costume_pieces import draw_office_blazer
    from pipeline.character.infrastructure.gen_humanoid_template import _outline_front, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 6.8})

    open_count = [0]
    def capture(frame, pts, **kw):
        if not kw.get("cyclic", True):
            open_count[0] += 1
    with patch("pipeline.costume.infrastructure.costume_pieces.add_polyline_stroke", side_effect=capture):
        draw_office_blazer(MagicMock(), lm, suit_mat_idx=0, out_mat_idx=1)
    assert open_count[0] >= 2, f"Expected >=2 lapel fold lines (non-cyclic), got {open_count[0]}"

    _, waist_z = lm["waist_left"]
    _, neck_z = lm["neck_bottom"]
    chest_lines = [0]
    def count_chest(frame, pts, **kw):
        if kw.get("cyclic", True):
            return
        if all(abs(p[0]) < 0.45 and waist_z <= p[2] <= neck_z + 0.1 for p in pts):
            chest_lines[0] += 1
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=count_chest),          patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=count_chest):
        _outline_front(MagicMock(), lm, mat_idx=0)
    assert chest_lines[0] == 0, "Base humanoid outline must not draw costume lapel lines"


def test_load_materials_returns_expected_entries():
    from pipeline.character.infrastructure.gen_humanoid_template import _load_materials
    entries = _load_materials()
    assert len(entries) == 20
    names = {e["name"] for e in entries}
    assert "GP.Suit.Fill" in names
    assert "GP.Eye.White" in names
    assert "GP.Eye.Pupil" in names


def test_load_materials_shadow_slots_have_show_stroke_false():
    from pipeline.character.infrastructure.gen_humanoid_template import _load_materials
    entries = _load_materials()
    shadow_names = {"GP.Skin.Shadow", "GP.Suit.Shadow", "GP.Hair.Shadow"}
    for entry in entries:
        if entry["name"] in shadow_names:
            assert entry["show_stroke"] is False, f"{entry['name']} should have show_stroke=False"


def test_load_materials_glow_has_no_stroke():
    from pipeline.character.infrastructure.gen_humanoid_template import _load_materials
    entries = _load_materials()
    glow = next(e for e in entries if e["name"] == "GP.Glow")
    assert glow["show_stroke"] is False
    assert glow["stroke"] is None


def test_layers_list_has_per_part_names():
    from pipeline.character.infrastructure.gen_humanoid_template import LAYERS
    layer_names = [l[0] for l in LAYERS]
    for expected in ("head", "hair", "neck", "torso",
                     "arm_l", "arm_r", "hand_l", "hand_r",
                     "leg_l", "leg_r", "shoe_l", "shoe_r",
                     "shadow", "face", "line", "fx"):
        assert expected in layer_names, f"Missing layer {expected!r}"
    assert len(LAYERS) == 16


def test_layers_all_regular_blend_mode():
    from pipeline.character.infrastructure.gen_humanoid_template import LAYERS
    for name, blend, opacity in LAYERS:
        assert blend == "REGULAR", f"Layer {name!r} uses {blend!r}, expected REGULAR"


def test_build_humanoid_sets_show_fill_on_material():
    from unittest.mock import MagicMock, patch
    with patch("pipeline.character.infrastructure.gen_humanoid_template.bpy") as mock_bpy, \
         patch("pipeline.character.infrastructure.gen_humanoid_template.make_gp_material") as mock_mkmat, \
         patch("pipeline.character.infrastructure.gen_humanoid_template.new_gp_layer") as mock_layer, \
         patch("pipeline.character.infrastructure.gen_humanoid_template.new_gp_frame"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template._draw_front"):
        mock_gp_obj = MagicMock()
        mock_gp_obj.data.materials.__len__ = MagicMock(return_value=0)
        mock_bpy.context.active_object = mock_gp_obj
        mock_layer.return_value = MagicMock()
        mock_mkmat.return_value = MagicMock()

        from pipeline.character.infrastructure.gen_humanoid_template import build_humanoid_template
        build_humanoid_template("test.blend")

        for call in mock_mkmat.call_args_list:
            assert "show_fill" in call.kwargs, \
                f"make_gp_material called without show_fill: {call}"


def test_fill_head_uses_high_pt_oval():
    from unittest.mock import MagicMock, patch
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_head, compute_landmarks
    lm = compute_landmarks({"head_count": 5.0})
    recorded = []
    def fake_curve(frame, pts, **kw):
        recorded.append(len(pts))
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=fake_curve):
        _fill_head(MagicMock(), lm, mat_idx=0)
    assert any(n >= 100 for n in recorded), f"Head fill needs >=100 pts, got {recorded}"


def test_draw_front_accepts_canonical_layers_dict():
    from unittest.mock import MagicMock, patch
    from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks, LAYERS
    from pipeline.character.infrastructure.gen_humanoid_template import _draw_front
    lm = compute_landmarks({"head_count": 5.0})
    all_mats = [
        "GP.Outline", "GP.Skin", "GP.Skin.Shadow", "GP.Shirt",
        "GP.Suit", "GP.Suit.Fill", "GP.Suit.Shadow", "GP.Hair", "GP.Hair.Shadow",
        "GP.Hair.Hi", "GP.Eye.White", "GP.Eye.Pupil", "GP.Accent", "GP.Glow",
    ]
    mi = {name: i for i, name in enumerate(all_mats)}
    layers = {name: MagicMock() for name, _, _ in LAYERS}

    with patch("pipeline.character.infrastructure.gen_humanoid_template.new_gp_frame") as mock_frame, \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke"), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.bezier_oval", return_value=[(0,0,0)]*200), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.catmull_rom", return_value=[(0,0,0)]*12):
        mock_frame.return_value = MagicMock()
        # Should not raise KeyError on old layer names like "fill.suit"
        _draw_front(layers, mi, lm)


def test_apply_fill_ids_removed():
    import pipeline.character.infrastructure.gen_humanoid_template as m
    assert not hasattr(m, "apply_fill_ids"), (
        "apply_fill_ids must be removed — stroke.fill_color is a no-op in GP v3"
    )


def test_fill_arm_stays_inside_shoulder_above_armpit():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_arm, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 5.0})
    _, armpit_z = lm["armpit_right"]
    sh_hw = lm["shoulder_hw"]
    captured = []
    def capture(frame, pts, **kw):
        captured.extend(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture):
        _fill_arm(MagicMock(), lm, mat_idx=0, side=1)
    # Wing artifact = sleeve flaring outside the shoulder line up at the
    # shoulder. At the shoulder the sleeve must sit inside the shoulder tip;
    # below it, it may widen but never past its armpit width.
    assert max(p[2] for p in captured) <= lm["neck_bot"], (
        "Sleeve must not rise above the shoulder line"
    )
    shoulder_band = [p for p in captured if p[2] >= lm["neck_bot"] - 0.15]
    assert shoulder_band, "sleeve should reach the shoulder"
    widest_top = max(abs(p[0]) for p in shoulder_band)
    assert widest_top <= sh_hw + 1e-6, (
        f"Sleeve reaches x={widest_top:.4f} at the shoulder, outside shoulder "
        f"half-width {sh_hw:.4f} — wing artifact"
    )
    arm_max = lm["arm_cx_armpit"] + lm["arm_hw"]
    above = [p for p in captured if p[2] > armpit_z]
    assert max(abs(p[0]) for p in above) <= arm_max + 1e-6, (
        "Upper sleeve bulges past its armpit width — wing artifact"
    )


def test_brows_match_reference_canon():
    from pipeline.character.infrastructure.gen_humanoid_template import _brows
    from unittest.mock import MagicMock, patch
    lm = {"brow_z": 5.5, "head_rx": 0.425}
    frame = MagicMock()
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke") as mock:
        _brows(frame, lm, mat_idx=0)
    assert mock.call_count == 2, f"Expected 2 brow calls (left + right), got {mock.call_count}"
    # Geometry, not point count: ref front.jpeg has brows 18px wide centred
    # +-26px on a 160px head, i.e. ~0.13 and ~0.38 of the skull half-width.
    head_rx = lm["head_rx"]
    for call in mock.call_args_list:
        pts = call.args[1]
        assert len(pts) >= 4, f"Brow needs >=4 points to curve, got {len(pts)}"
        xs = [abs(p[0]) for p in pts]
        width = max(xs) - min(xs)
        centre = (max(xs) + min(xs)) / 2
        assert 0.20 < width / head_rx < 0.34, f"Brow width {width/head_rx:.3f} of head_rx"
        assert 0.30 < centre / head_rx < 0.46, f"Brow centre {centre/head_rx:.3f} of head_rx"


def test_nose_draws_single_nostril_arc():
    from pipeline.character.infrastructure.gen_humanoid_template import _nose
    from unittest.mock import MagicMock, patch
    lm = {"nose_z": 5.0, "head_rx": 0.425}
    frame = MagicMock()
    captured = []
    def capture_calls(frame, pts, mat_idx=0, line_width=0, **kw):
        captured.append((pts, line_width))
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture_calls),          patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture_calls):
        _nose(frame, lm, mat_idx=0)
    assert captured, "nose drew nothing"
    assert len(captured) <= 2, f"Nose should be a nostril arc plus at most a bridge, got {len(captured)}"
    # The nostril arc is the heaviest stroke and straddles the centre line.
    arc = max(captured, key=lambda c: c[1])[0]
    assert min(p[0] for p in arc) < 0 < max(p[0] for p in arc), "nostril arc must span the centre"
    # Ref front.jpeg: nostrils span 21px on a 160px head => ~0.16 of head_rx each side.
    half = max(abs(p[0]) for p in arc) / lm["head_rx"]
    assert 0.10 < half < 0.24, f"Nose half-width {half:.3f} of head_rx out of range"


def test_fill_hair_highlight_draws_crescent_with_secondary_accent():
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_hair_highlight, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks({"head_count": 5.0})
    frame = MagicMock()
    captured = []
    def capture_calls(frame, pts, mat_idx, line_width, **kw):
        captured.append((len(pts), line_width))
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture_calls):
        _fill_hair_highlight(frame, lm, mat_idx=0)
    assert len(captured) == 2, f"Expected 2 strokes (primary crescent + secondary accent), got {len(captured)}"
    # Primary crescent: 5 points, line_width=18
    primary_pts, primary_lw = captured[0]
    assert primary_pts == 5, f"Expected primary crescent to have 5 points, got {primary_pts}"
    assert primary_lw == 18, f"Expected primary crescent line_width=18, got {primary_lw}"
    # Secondary accent: 3 points, line_width=10
    secondary_pts, secondary_lw = captured[1]
    assert secondary_pts == 3, f"Expected secondary accent to have 3 points, got {secondary_pts}"
    assert secondary_lw == 10, f"Expected secondary accent line_width=10, got {secondary_lw}"


def test_materials_json_contains_new_face_materials():
    import json, os
    path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..", "registry", "materials.json"
    )
    with open(path) as f:
        mats = json.load(f)
    names = {m["name"] for m in mats}
    assert "GP.Eye.Iris"       in names, "Missing GP.Eye.Iris"
    assert "GP.Lip"            in names, "Missing GP.Lip"
    assert "GP.Skin.Highlight" in names, "Missing GP.Skin.Highlight"


def test_brows_arch_raises_peak_above_endpoints():
    """With arch=0.1 the middle control point must be higher than both endpoints."""
    from pipeline.character.infrastructure.gen_humanoid_template import _brows
    from unittest.mock import MagicMock, patch
    lm = {"brow_z": 3.0, "head_rx": 0.425}
    frame = MagicMock()
    captured = []
    def capture_stroke(f, pts, **kw):
        captured.append(pts)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture_stroke):
        _brows(frame, lm, mat_idx=0, arch=0.1)
    assert len(captured) == 2, f"Expected 2 strokes (one per brow), got {len(captured)}"
    for pts in captured:
        zs = [p[2] for p in pts]
        assert max(zs) > zs[0] and max(zs) > zs[-1], \
            f"Arch peak not higher than endpoints: zs={zs}"


def test_eyes_uses_iris_material_when_present():
    """_eyes must draw the iris ring with GP.Eye.Iris material index when it exists."""
    from pipeline.character.infrastructure.gen_humanoid_template import _eyes
    mi = {
        "GP.Eye.White": 0, "GP.Eye.Iris": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3,
    }
    lm = {"eye_z": 3.2, "head_rx": 0.425}
    frame = MagicMock()
    iris_strokes = []
    def capture_poly(f, pts, mat_idx=0, **kw):
        iris_strokes.append(mat_idx)
    def capture_curve(f, pts, mat_idx=0, **kw):
        iris_strokes.append(mat_idx)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture_poly), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture_curve):
        _eyes(frame, lm, mi)
    assert mi["GP.Eye.Iris"] in iris_strokes, \
        f"GP.Eye.Iris (idx 1) never used. Stroke mat indices: {iris_strokes}"


def test_eyes_draws_lower_lid():
    """_eyes must draw 5 strokes per eye: sclera, iris, pupil, upper lid, lower lid."""
    from pipeline.character.infrastructure.gen_humanoid_template import _eyes
    mi = {"GP.Eye.White": 0, "GP.Eye.Iris": 1, "GP.Eye.Pupil": 2, "GP.Outline": 3}
    lm = {"eye_z": 3.2, "head_rx": 0.425}
    frame = MagicMock()
    stroke_count = [0]
    def count(*a, **k): stroke_count[0] += 1
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=count), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=count):
        _eyes(frame, lm, mi)
    assert stroke_count[0] >= 10, \
        f"Expected ≥10 strokes (5 per eye), got {stroke_count[0]}"


def test_mouth_uses_lip_material_for_fill():
    """_mouth must draw at least one stroke using GP.Lip material index."""
    from pipeline.character.infrastructure.gen_humanoid_template import _mouth
    mi = {"GP.Outline": 0, "GP.Lip": 1, "GP.Eye.White": 2}
    lm = {"mouth_z": 2.8, "head_rx": 0.425}
    frame = MagicMock()
    lip_used = []
    def capture(f, pts, mat_idx=0, **kw):
        lip_used.append(mat_idx)
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
         patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
        _mouth(frame, lm, mi, shape="parted")
    assert mi["GP.Lip"] in lip_used, \
        f"GP.Lip (idx 1) never used for 'parted'. Mat indices used: {lip_used}"


def test_mouth_draws_teeth_for_open_shapes():
    """open_o, smile, grimace must draw at least one white teeth stroke."""
    from pipeline.character.infrastructure.gen_humanoid_template import _mouth
    mi = {"GP.Outline": 0, "GP.Lip": 1, "GP.Eye.White": 2}
    lm = {"mouth_z": 2.8, "head_rx": 0.425}
    for shape in ("open_o", "smile", "grimace"):
        frame = MagicMock()
        white_used = []
        def capture(f, pts, mat_idx=0, **kw):
            white_used.append(mat_idx)
        with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=capture), \
             patch("pipeline.character.infrastructure.gen_humanoid_template.add_curve_stroke", side_effect=capture):
            _mouth(frame, lm, mi, shape=shape)
        assert mi["GP.Eye.White"] in white_used, \
            f"No teeth (GP.Eye.White) for mouth shape '{shape}'. Indices: {white_used}"


def test_fill_skin_highlight_draws_two_strokes():
    """Must draw one highlight per cheek — two total."""
    from pipeline.character.infrastructure.gen_humanoid_template import _fill_skin_highlight
    lm = compute_landmarks({"head_count": 5.0})
    frame = MagicMock()
    count = [0]
    def cap(*a, **k): count[0] += 1
    with patch("pipeline.character.infrastructure.gen_humanoid_template.add_polyline_stroke", side_effect=cap):
        _fill_skin_highlight(frame, lm, mat_idx=0)
    assert count[0] == 2, f"Expected 2 highlight strokes, got {count[0]}"


def test_resolve_emotion_spec_merges_override():
    from pipeline.character.infrastructure.gen_humanoid_template import _resolve_emotion_spec
    result = _resolve_emotion_spec("Angry", {"Angry": {"inner_dz": -0.99, "brow_arch": 0.5}})
    assert result["inner_dz"] == -0.99, "Override not applied"
    assert result["brow_arch"] == 0.5,  "New key not added"
    assert "openness" in result,         "Base key removed"


def test_resolve_emotion_spec_no_override_returns_base():
    from pipeline.character.infrastructure.gen_humanoid_template import _resolve_emotion_spec
    result = _resolve_emotion_spec("Happy", {})
    from pipeline.character.infrastructure.gen_humanoid_template import _EMOTION_SPECS
    assert result == _EMOTION_SPECS["Happy"]


def test_sasha_json_has_face_and_emotions_blocks():
    import json, os
    path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..", "registry", "characters", "sasha.json"
    )
    with open(path) as f:
        cfg = json.load(f)
    assert "face" in cfg, "sasha.json missing 'face' block"
    assert "emotions" in cfg, "sasha.json missing 'emotions' block"
    face = cfg["face"]
    assert "iris_color"  in face["eyes"], "face.eyes missing iris_color"
    assert "lip_color"   in face["mouth"], "face.mouth missing lip_color"
    assert "arch"        in face["brows"], "face.brows missing arch"
    emo = cfg["emotions"]
    expected = {"Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"}
    assert set(emo.keys()) == expected, f"emotions keys mismatch: {set(emo.keys())}"


def _template_source():
    import pathlib
    return (pathlib.Path(__file__).parent.parent / "pipeline" / "character"
            / "infrastructure" / "gen_humanoid_template.py").read_text(encoding="utf-8")


def test_no_per_view_side_or_quarter_functions_remain():
    import ast
    offenders = [
        n.name for n in ast.walk(ast.parse(_template_source()))
        if isinstance(n, ast.FunctionDef)
        and ("_side" in n.name or "_quarter" in n.name)
    ]
    assert not offenders, f"per-view functions still present: {offenders}"


def test_the_module_is_substantially_smaller():
    lines = len(_template_source().splitlines())
    assert lines < 800, f"{lines} lines; the per-view path should have taken it well under 800"


def test_the_front_view_path_still_exists():
    from pipeline.character.infrastructure.gen_humanoid_template import (
        build_humanoid_template, LAYERS, EMOTION_FRAME_MAP,
    )
    assert callable(build_humanoid_template)
    assert LAYERS
    assert EMOTION_FRAME_MAP
