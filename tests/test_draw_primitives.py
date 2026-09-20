import math

import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
from pipeline.draw.projection import half_extent, project
from tests.draw_helpers import (
    assert_density, assert_emits_in_every_view, assert_no_duplicate_consecutive_points,
    assert_wellformed, prim_defaults, projected_bounds, sasha_skeleton,
)


def _upper_arm(**over):
    base = dict(from_joint="shoulder.L", to_joint="elbow.L", role="skin",
                weight="contour", layer_hint="body", **prim_defaults("tube"))
    base.update(over)
    return TubeParams(**base)


def _shoulder_span(**over):
    base = dict(from_joint="shoulder.L", to_joint="shoulder.R", role="skin",
                weight="contour", layer_hint="body", **prim_defaults("tube"))
    base.update(over)
    return TubeParams(**base)


class TestTube:
    def test_emits_one_closed_path(self):
        paths = tube_emit(sasha_skeleton(), "front", _upper_arm())
        assert len(paths) == 1
        assert paths[0].closed is True

    def test_is_wellformed_and_dense_enough(self):
        paths = tube_emit(sasha_skeleton(), "front", _upper_arm())
        assert_wellformed(paths, "tube")
        assert_density(paths, "tube")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(tube_emit, sasha_skeleton(), _upper_arm(), "tube")

    def test_carries_its_role_and_weight_through(self):
        p = tube_emit(sasha_skeleton(), "front",
                      _upper_arm(role="suit", weight="silhouette"))[0]
        assert (p.role, p.weight) == ("suit", "silhouette")

    def test_spans_the_two_joints_vertically(self):
        s = sasha_skeleton()
        p = tube_emit(s, "front", _upper_arm())[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmin == pytest.approx(s["elbow.L"].pos.z, abs=0.05)
        assert vmax == pytest.approx(s["shoulder.L"].pos.z, abs=0.05)

    def test_width_at_each_end_matches_the_joint_girth(self):
        s = sasha_skeleton()
        p = tube_emit(s, "front", _upper_arm(taper=1.0, cap="flat"))[0]
        umin, umax, _, _ = projected_bounds(p, "front")
        widest = max(half_extent(s["shoulder.L"].girth, "front"),
                     half_extent(s["elbow.L"].girth, "front"))
        assert (umax - umin) == pytest.approx(2 * widest, rel=0.06)

    def test_taper_narrows_the_far_end(self):
        s = sasha_skeleton()
        wide = tube_emit(s, "front", _upper_arm(taper=1.0))[0]
        thin = tube_emit(s, "front", _upper_arm(taper=0.5))[0]

        def width_at_bottom(path):
            vs = [project(v, "front")[1] for v in path.points]
            lowest = min(vs)
            band = [project(v, "front")[0]
                    for v in path.points if project(v, "front")[1] < lowest + 0.02]
            return max(band) - min(band)

        assert width_at_bottom(thin) < width_at_bottom(wide)

    def test_taper_is_monotonic_along_the_axis(self):
        s = sasha_skeleton()
        p = tube_emit(s, "front", _upper_arm(taper=0.5, segments=20, cap="flat"))[0]
        n = 21
        left, right = p.points[:n], tuple(reversed(p.points[n:n + n]))
        widths = [abs(project(a, "front")[0] - project(b, "front")[0])
                  for a, b in zip(left, right)]
        assert widths == sorted(widths, reverse=True), widths

    def test_side_view_uses_depth_not_width(self):
        s = sasha_skeleton()
        front = tube_emit(s, "front", _upper_arm())[0]
        side = tube_emit(s, "side", _upper_arm())[0]
        fu = projected_bounds(front, "front")
        su = projected_bounds(side, "side")
        expected = 2 * half_extent(s["shoulder.L"].girth, "side")
        assert (su[1] - su[0]) == pytest.approx(expected, rel=0.06)
        assert (fu[1] - fu[0]) != pytest.approx(su[1] - su[0], rel=0.01)

    def test_a_circular_section_projects_to_the_same_width_in_all_views(self):
        # shoulder.L->elbow.L (the usual _upper_arm pair) has girth [0.665, 0.279],
        # which is not a circular cross-section, so its bounding-box width legitimately
        # differs per view (see test_side_view_uses_depth_not_width). To test genuine
        # view-independence we need a circular section: elbow.L->wrist.L, girths
        # [0.094, 0.094] and [0.070, 0.070], both w == d.
        #
        # We also can't use the whole-path bounding box even for a circular section:
        # elbow.L and wrist.L differ in x by 0.084, and that axis drift itself projects
        # differently per view. Instead we measure the tube's own cross-sectional width
        # at the "from" end: points[0] and points[-1] are that end's two edge points
        # (the path runs down one edge and back up the other), so their projected
        # separation is 2 * half_extent(from_joint.girth, view) with no axis-drift
        # contamination.
        s = sasha_skeleton()
        widths = []
        for view in VIEWS:
            p = tube_emit(s, view, _upper_arm(from_joint="elbow.L", to_joint="wrist.L"))[0]
            u0 = project(p.points[0], view)[0]
            u1 = project(p.points[-1], view)[0]
            widths.append(round(abs(u1 - u0), 6))
        assert len(set(widths)) == 1, widths
        assert widths[0] == pytest.approx(
            2 * half_extent(s["elbow.L"].girth, "front"), rel=0.02)

    def test_round_cap_adds_points_beyond_the_far_joint(self):
        s = sasha_skeleton()
        flat = tube_emit(s, "front", _upper_arm(cap="flat"))[0]
        round_ = tube_emit(s, "front", _upper_arm(cap="round"))[0]
        assert len(round_.points) > len(flat.points)
        assert projected_bounds(round_, "front")[2] < projected_bounds(flat, "front")[2]

    def test_round_cap_extends_along_the_axis_for_a_horizontal_joint_pair(self):
        # shoulder.L->shoulder.R runs purely along world x at constant z, so a cap that
        # (bug) bulges along world -z instead of the tube's own axis would dip its lowest
        # point below the to-joint's z; a cap that bulges along the axis stays level with
        # it and instead pushes further out in x, beyond the flat cap's edge.
        s = sasha_skeleton()
        flat = tube_emit(s, "front", _shoulder_span(cap="flat"))[0]
        round_ = tube_emit(s, "front", _shoulder_span(cap="round"))[0]
        flat_umax = projected_bounds(flat, "front")[1]
        round_umax = projected_bounds(round_, "front")[1]
        assert round_umax > flat_umax

        to_z = s["shoulder.R"].pos.z
        zs = [project(v, "front")[1] for v in round_.points]
        assert min(zs) == pytest.approx(to_z, abs=1e-9)

    def test_depth_is_the_mean_of_the_two_joint_depths(self):
        s = sasha_skeleton()
        p = tube_emit(s, "quarter", _upper_arm())[0]
        da = project(s["shoulder.L"].pos, "quarter")[2]
        db = project(s["elbow.L"].pos, "quarter")[2]
        assert p.depth == pytest.approx((da + db) / 2)

    def test_mirrored_limbs_are_mirror_images_in_front_view(self):
        s = sasha_skeleton()
        left = tube_emit(s, "front", _upper_arm())[0]
        right = tube_emit(s, "front", _upper_arm(
            from_joint="shoulder.R", to_joint="elbow.R"))[0]
        lb, rb = projected_bounds(left, "front"), projected_bounds(right, "front")
        assert lb[0] == pytest.approx(-rb[1])
        assert lb[1] == pytest.approx(-rb[0])

    def test_unknown_joint_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            tube_emit(sasha_skeleton(), "front", _upper_arm(from_joint="shoulder.Q"))
        assert "shoulder.L" in str(exc.value)

    def test_zero_length_tube_raises_rather_than_emitting_a_degenerate_path(self):
        with pytest.raises(ValueError) as exc:
            tube_emit(sasha_skeleton(), "front",
                      _upper_arm(from_joint="waist", to_joint="waist"))
        assert "waist" in str(exc.value)
