import math

import pytest

from pipeline.draw.types import Vec3, Girth
from pipeline.draw.constants import VIEWS
from pipeline.draw.projection import VIEW_AZIMUTH, project, half_extent, screen_right


def test_azimuths_match_the_sprite_cameras():
    assert VIEW_AZIMUTH == {
        "front": 0.0,
        "quarter": math.pi / 4,
        "side": math.pi / 2,
    }


def test_every_view_has_an_azimuth():
    assert set(VIEW_AZIMUTH) == set(VIEWS)


def test_front_is_the_identity_on_x_and_z():
    u, v, d = project(Vec3(0.7, 0.2, 4.0), "front")
    assert u == pytest.approx(0.7)
    assert v == pytest.approx(4.0)
    assert d == pytest.approx(0.2)


def test_side_swaps_x_for_y():
    u, v, d = project(Vec3(0.7, 0.2, 4.0), "side")
    assert u == pytest.approx(0.2)
    assert v == pytest.approx(4.0)
    assert d == pytest.approx(-0.7)


def test_quarter_mixes_x_and_y_evenly():
    k = math.sqrt(0.5)
    u, v, d = project(Vec3(1.0, 0.0, 4.0), "quarter")
    assert u == pytest.approx(k)
    assert v == pytest.approx(4.0)
    assert d == pytest.approx(-k)


def test_height_is_never_foreshortened():
    for view in VIEWS:
        _, v, _ = project(Vec3(0.3, -0.4, 5.5), view)
        assert v == pytest.approx(5.5)


def test_projection_preserves_distance_in_the_uv_plus_depth_space():
    p = Vec3(0.3, -0.4, 5.5)
    for view in VIEWS:
        u, v, d = project(p, view)
        assert u * u + d * d == pytest.approx(p.x * p.x + p.y * p.y)


def test_unknown_view_raises_and_names_the_valid_ones():
    with pytest.raises(ValueError) as exc:
        project(Vec3(0, 0, 0), "back")
    assert "front" in str(exc.value) and "side" in str(exc.value)


def test_half_extent_is_width_at_front_and_depth_at_side():
    g = Girth(0.40, 0.18)
    assert half_extent(g, "front") == pytest.approx(0.40)
    assert half_extent(g, "side") == pytest.approx(0.18)


def test_half_extent_at_quarter_lies_between_width_and_depth():
    g = Girth(0.40, 0.18)
    q = half_extent(g, "quarter")
    assert 0.18 < q < 0.40
    assert q == pytest.approx(math.sqrt((0.40 * math.sqrt(0.5)) ** 2
                                        + (0.18 * math.sqrt(0.5)) ** 2))


def test_half_extent_of_a_circular_section_is_view_independent():
    g = Girth(0.25, 0.25)
    assert {round(half_extent(g, v), 9) for v in VIEWS} == {0.25}


def test_half_extent_is_never_negative():
    for view in VIEWS:
        assert half_extent(Girth(0.0, 0.0), view) == pytest.approx(0.0)


def test_screen_right_is_the_x_axis_in_front_view():
    r = screen_right("front")
    assert (r.x, r.y, r.z) == pytest.approx((1.0, 0.0, 0.0))


def test_screen_right_matches_cos_sin_of_its_azimuth():
    r = screen_right("quarter")
    a = VIEW_AZIMUTH["quarter"]
    assert (r.x, r.y, r.z) == pytest.approx((math.cos(a), math.sin(a), 0.0))
