import pytest

from pipeline.draw.types import Vec3
from pipeline.draw.curves import (
    lerp, lerp_vec, catmull_rom, catmull_rom_chain, catmull_rom_closed, mirror_x, resample,
)

SQUARE = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)]


def test_lerp_endpoints_and_midpoint():
    assert lerp(2.0, 4.0, 0.0) == pytest.approx(2.0)
    assert lerp(2.0, 4.0, 1.0) == pytest.approx(4.0)
    assert lerp(2.0, 4.0, 0.5) == pytest.approx(3.0)


def test_lerp_vec_interpolates_each_axis():
    got = lerp_vec(Vec3(0, 0, 0), Vec3(2, 4, 6), 0.5)
    assert (got.x, got.y, got.z) == pytest.approx((1.0, 2.0, 3.0))


def test_catmull_rom_density_is_subdivisions_per_segment():
    assert len(catmull_rom(SQUARE, subdivisions=12)) == 3 * 12


def test_catmull_rom_closed_wraps_every_segment():
    assert len(catmull_rom_closed(SQUARE, subdivisions=12)) == 4 * 12


def test_catmull_rom_closed_has_no_seam_corner():
    pts = catmull_rom_closed(SQUARE, subdivisions=24)
    first, last = pts[0], pts[-1]
    step = max(abs(a - b) for a, b in zip(pts[0], pts[1]))
    seam = max(abs(a - b) for a, b in zip(first, last))
    assert seam <= step * 1.5


def test_catmull_rom_passes_through_its_control_points():
    pts = catmull_rom(SQUARE, subdivisions=12)
    assert pts[0] == pytest.approx(SQUARE[0])
    assert pts[12] == pytest.approx(SQUARE[1])


def test_catmull_rom_short_input_is_returned_unchanged():
    assert catmull_rom([(0, 0, 0)]) == [(0, 0, 0)]
    assert catmull_rom_closed([(0, 0, 0), (1, 0, 0)]) == [(0, 0, 0), (1, 0, 0)]


def test_catmull_rom_never_reaches_its_last_control_point():
    pts = catmull_rom(SQUARE, subdivisions=12)
    assert pts[-1] != pytest.approx(SQUARE[-1])


def test_catmull_rom_chain_reaches_its_last_control_point_exactly():
    pts = catmull_rom_chain(SQUARE, subdivisions=12)
    assert pts[-1] == pytest.approx(SQUARE[-1])


def test_catmull_rom_chain_is_one_point_longer_than_catmull_rom():
    assert len(catmull_rom_chain(SQUARE, subdivisions=12)) == \
        len(catmull_rom(SQUARE, subdivisions=12)) + 1


def test_catmull_rom_chain_short_input_is_returned_unchanged():
    assert catmull_rom_chain([(0, 0, 0)]) == [(0, 0, 0)]


def test_mirror_x_negates_only_x():
    got = mirror_x((Vec3(0.5, 0.2, 3.0), Vec3(-0.1, 0.4, 2.0)))
    assert (got[0].x, got[0].y, got[0].z) == pytest.approx((0.1, 0.4, 2.0))
    assert (got[1].x, got[1].y, got[1].z) == pytest.approx((-0.5, 0.2, 3.0))


def test_mirror_x_reverses_winding():
    src = (Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(1, 0, 1))
    got = mirror_x(src)
    assert (got[0].x, got[0].z) == pytest.approx((-1.0, 1.0))


def test_mirror_x_twice_is_the_identity():
    src = (Vec3(0.3, 0.1, 2.0), Vec3(0.7, 0.2, 3.0), Vec3(0.1, 0.0, 4.0))
    got = mirror_x(mirror_x(src))
    for a, b in zip(src, got):
        assert (a.x, a.y, a.z) == pytest.approx((b.x, b.y, b.z))


def test_resample_hits_the_requested_count():
    src = tuple(Vec3(float(i), 0.0, 0.0) for i in range(5))
    assert len(resample(src, 40)) == 40


def test_resample_keeps_the_endpoints():
    src = tuple(Vec3(float(i), 0.0, 0.0) for i in range(5))
    got = resample(src, 40)
    assert (got[0].x, got[-1].x) == pytest.approx((0.0, 4.0))


def test_resample_of_a_straight_line_stays_straight():
    src = (Vec3(0, 0, 0), Vec3(4, 0, 0))
    for p in resample(src, 17):
        assert (p.y, p.z) == pytest.approx((0.0, 0.0))


def test_gp_utils_reexports_the_same_functions():
    from pipeline.gp.infrastructure import gp_utils
    assert gp_utils.catmull_rom is catmull_rom
    assert gp_utils.catmull_rom_closed is catmull_rom_closed
