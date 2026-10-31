import math

import pytest

from pipeline.draw.projection import project
from pipeline.draw.types import Vec3
from pipeline.qa.measure.manifest import Unit
from pipeline.qa.measure.reconstruct import predict, prior_from_views, reconstruct

POINT = Vec3(0.3, -0.2, 5.0)


def _unit(view, projection="orthographic"):
    return Unit(image="img", panel=None, view=view, kind="turnaround", look="office", emotion=None,
                projection=projection, facing=None, align="figure", box=None)


def _seen(name, view, point=POINT):
    if isinstance(view, dict):
        a = math.radians(view["angle"])
        return {name: (point.x * math.cos(a) + point.y * math.sin(a), point.z)}
    if view == "back":
        return {name: (-point.x, point.z)}
    u, v, _ = project(point, view)
    return {name: (u, v)}


def _entry(view, name="wrist.L", point=POINT, projection="orthographic"):
    return (_unit(view, projection), _seen(name, view, point))


def test_front_and_side_recover_a_known_point():
    rec = reconstruct([_entry("front"), _entry("side")], {})
    x, y, z = rec.targets["wrist.L"]
    assert (x, y, z) == pytest.approx((0.3, -0.2, 5.0))
    assert rec.prior_axes["wrist.L"] == []
    assert rec.consistency["wrist.L"] == pytest.approx(0.0, abs=1e-9)
    assert rec.weights["wrist.L"] == pytest.approx(1.0)


def test_a_back_view_adds_constraints_without_special_code():
    rec = reconstruct([_entry("front"), _entry("back")], {"wrist.L": Vec3(9.0, 0.7, 9.0)})
    assert rec.targets["wrist.L"] == pytest.approx((0.3, 0.7, 5.0))
    assert rec.prior_axes["wrist.L"] == ["y"]
    assert rec.consistency["wrist.L"] == pytest.approx(0.0, abs=1e-9)
    three = reconstruct([_entry("front"), _entry("side"), _entry("back")], {})
    assert three.targets["wrist.L"] == pytest.approx((0.3, -0.2, 5.0))


def test_inconsistent_views_raise_the_landmark_residual_and_lower_its_weight():
    good = reconstruct([_entry("front"), _entry("side")], {})
    shifted = (_unit("side"), {"wrist.L": (-0.2 + 0.1, 5.1)})
    bad = reconstruct([_entry("front"), shifted], {})
    assert bad.consistency["wrist.L"] > 0.02 * 0.5
    assert bad.weights["wrist.L"] < good.weights["wrist.L"]
    assert bad.weights["wrist.L"] == pytest.approx(1 / (1 + (bad.consistency["wrist.L"] / 0.02) ** 2))


def test_one_view_landmark_takes_depth_from_the_prior_and_says_so():
    prior = {"wrist.L": Vec3(0.0, 0.4, 0.0)}
    front = reconstruct([_entry("front")], prior)
    assert front.targets["wrist.L"] == pytest.approx((0.3, 0.4, 5.0))
    assert front.prior_axes["wrist.L"] == ["y"]
    side = reconstruct([_entry("side")], prior)
    assert side.targets["wrist.L"] == pytest.approx((0.0, -0.2, 5.0))
    assert side.prior_axes["wrist.L"] == ["x"]
    quarter = reconstruct([_entry("quarter")], {"wrist.L": POINT})
    assert quarter.targets["wrist.L"] == pytest.approx(tuple(POINT.__dict__.values()))
    assert quarter.prior_axes["wrist.L"] == ["x", "y"]


def test_prediction_projects_into_an_unreferenced_view():
    rec = reconstruct([_entry("front"), _entry("side")], {})
    assert predict(rec, "quarter")["wrist.L"] == pytest.approx(project(POINT, "quarter")[:2])
    a = math.radians(30)
    assert predict(rec, {"angle": 30})["wrist.L"] == pytest.approx(
        (0.3 * math.cos(a) - 0.2 * math.sin(a), 5.0))


def test_non_orthographic_units_are_ignored_and_unseen_landmarks_are_absent():
    rec = reconstruct([_entry("front"), _entry("side"), _entry("side", "ear.L", projection="perspective")], {})
    assert set(rec.targets) == {"wrist.L"}
    assert set(rec.consistency) == set(rec.weights) == set(rec.prior_axes) == {"wrist.L"}


def test_a_landmark_that_needs_a_prior_but_has_none_raises():
    with pytest.raises(ValueError, match="wrist.L"):
        reconstruct([_entry("front")], {})


def test_prior_from_views_solves_without_a_prior():
    prior = prior_from_views({"front": _seen("wrist.L", "front"), "side": _seen("wrist.L", "side")})
    assert (prior["wrist.L"].x, prior["wrist.L"].y, prior["wrist.L"].z) == pytest.approx((0.3, -0.2, 5.0))
    with pytest.raises(ValueError, match="wrist.L"):
        prior_from_views({"front": _seen("wrist.L", "front")})
