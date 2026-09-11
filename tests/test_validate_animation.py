from pipeline.animation.infrastructure.validate_animation import positions_differ, compare_frames


def test_positions_differ_returns_true_when_location_changes():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    pos_b = ((0.0, 0.0, 0.05), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    assert positions_differ(pos_a, pos_b) is True


def test_positions_differ_returns_false_when_identical():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    pos_b = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    assert positions_differ(pos_a, pos_b) is False


def test_positions_differ_returns_false_below_threshold():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    pos_b = ((0.0, 0.0, 1e-5), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    assert positions_differ(pos_a, pos_b) is False


def test_positions_differ_detects_scale_change():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    pos_b = ((0.0, 0.0, 0.0), (1.008, 1.0, 1.0), (0.0, 0.0, 0.0))
    assert positions_differ(pos_a, pos_b) is True


def test_positions_differ_detects_rotation_change():
    pos_a = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))
    pos_b = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.05))
    assert positions_differ(pos_a, pos_b) is True


def test_compare_frames_returns_true_when_object_moves():
    frame0 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))}
    frame24 = {"sasha.GP": ((0.0, 0.0, 0.04), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))}
    assert compare_frames(frame0, frame24) is True


def test_compare_frames_returns_false_when_all_static():
    frame0 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))}
    frame24 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))}
    assert compare_frames(frame0, frame24) is False


def test_compare_frames_ignores_objects_not_in_both():
    frame0 = {"sasha.GP": ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))}
    frame24 = {"trevor.GP": ((0.0, 0.0, 0.04), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))}
    assert compare_frames(frame0, frame24) is False
