from unittest.mock import MagicMock


def test_insert_keyframes_safe_returns_count():
    from pipeline.animation.infrastructure.fcurves import insert_keyframes_safe
    obj = MagicMock()
    assert insert_keyframes_safe(obj, "location[0]", [1, 10, 20]) == 3


def test_insert_keyframes_safe_calls_keyframe_insert_for_each_frame():
    from pipeline.animation.infrastructure.fcurves import insert_keyframes_safe
    obj = MagicMock()
    insert_keyframes_safe(obj, "location[0]", [1, 10, 20])
    assert obj.keyframe_insert.call_count == 3


def test_insert_keyframes_bulk_returns_count():
    from pipeline.animation.infrastructure.fcurves import insert_keyframes_bulk
    obj = MagicMock()
    assert insert_keyframes_bulk(obj, "location[0]", [(1, 0.0), (10, 1.0)]) == 2


def test_insert_keyframes_bulk_calls_fcurve_update():
    from pipeline.animation.infrastructure.fcurves import insert_keyframes_bulk
    obj = MagicMock()
    fcurve = MagicMock()
    obj.animation_data.action.fcurves.find.return_value = fcurve
    insert_keyframes_bulk(obj, "location[0]", [(1, 0.0), (10, 1.0)])
    fcurve.update.assert_called_once()


def test_insert_keyframes_bulk_sets_interpolation_on_keyframe_points():
    from pipeline.animation.infrastructure.fcurves import insert_keyframes_bulk
    obj = MagicMock()
    kp = MagicMock()
    obj.animation_data.action.fcurves.find.return_value.keyframe_points.insert.return_value = kp
    insert_keyframes_bulk(obj, "location[0]", [(5, 1.0)], interpolation="BEZIER")
    assert kp.interpolation == "BEZIER"
