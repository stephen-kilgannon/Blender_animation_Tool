import math

import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.primitives.band import BandParams, emit as band_emit
from pipeline.draw.primitives.blob import BlobParams, emit as blob_emit
from pipeline.draw.primitives.notch import NotchParams, emit as notch_emit
from pipeline.draw.primitives.panel import PanelParams, emit as panel_emit
from pipeline.draw.primitives.patch import PATCH_KINDS, PatchParams, emit as patch_emit
from pipeline.draw.primitives.seam import SeamParams, emit as seam_emit
from pipeline.draw.primitives.sleeve import SleeveParams, emit as sleeve_emit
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
        # view-independence we need a circular section at the tube's "from" end.
        #
        # We also can't use the whole-path bounding box even for a circular section:
        # knee.L and ankle.L differ in x, and that axis drift itself projects
        # differently per view. Instead we measure the tube's own cross-sectional width
        # at the "from" end: points[0] and points[-1] are that end's two edge points
        # (the path runs down one edge and back up the other), so their projected
        # separation is 2 * half_extent(from_joint.girth, view) with no axis-drift
        # contamination.
        # Measured depths made the knee oval (Phase 3), so pin a circular section here.
        from dataclasses import replace
        from pipeline.draw.types import Girth, Skeleton
        base = sasha_skeleton()
        knee = replace(base["knee.L"], girth=Girth(0.098, 0.098))
        s = Skeleton(joints={**base.joints, "knee.L": knee},
                     head_count=base.head_count, head_h=base.head_h)
        widths = []
        for view in VIEWS:
            p = tube_emit(s, view, _upper_arm(from_joint="knee.L", to_joint="ankle.L"))[0]
            u0 = project(p.points[0], view)[0]
            u1 = project(p.points[-1], view)[0]
            widths.append(round(abs(u1 - u0), 6))
        assert len(set(widths)) == 1, widths
        assert widths[0] == pytest.approx(
            2 * half_extent(s["knee.L"].girth, "front"), rel=0.02)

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


def _leg(**over):
    base = dict(from_joint="hip.L", to_joint="ankle.L", role="suit",
                weight="contour", layer_hint="garment", **prim_defaults("tube"))
    base.update(over)
    return TubeParams(**base)


class TestTubeExtend:
    @pytest.mark.parametrize("view", VIEWS)
    def test_extend_a_zero_is_byte_identical_to_the_default(self, view):
        sk = sasha_skeleton()
        assert tube_emit(sk, view, _leg()) == tube_emit(sk, view, _leg(extend_a=0.0))
        assert (tube_emit(sk, view, _leg(shade=0.3))
                == tube_emit(sk, view, _leg(shade=0.3, extend_a=0.0)))

    def test_extend_a_carries_the_start_past_the_from_joint_along_the_axis(self):
        sk = sasha_skeleton()
        hip, ankle = sk["hip.L"].pos.z, sk["ankle.L"].pos.z
        p = tube_emit(sk, "front", _leg(extend_a=0.5))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmax == pytest.approx(hip + 0.5 * (hip - ankle), abs=1e-9)
        assert vmin == pytest.approx(ankle, abs=1e-9)

    def test_the_extension_keeps_the_from_end_girth(self):
        sk = sasha_skeleton()
        p = tube_emit(sk, "front", _leg(extend_a=0.5, taper=0.5, cap="flat"))[0]
        top = abs(project(p.points[0], "front")[0] - project(p.points[-1], "front")[0])
        assert top == pytest.approx(2 * half_extent(sk["hip.L"].girth, "front"), rel=1e-9)

    def test_the_shade_band_extends_with_the_fill(self):
        sk = sasha_skeleton()
        fill, band = tube_emit(sk, "side", _leg(extend_a=0.4, shade=0.3))
        assert projected_bounds(band, "side")[3] == pytest.approx(
            projected_bounds(fill, "side")[3], abs=1e-9)

    def test_a_negative_extend_a_raises(self):
        with pytest.raises(ValueError, match="extend_a"):
            tube_emit(sasha_skeleton(), "front", _leg(extend_a=-0.1))

    def test_depth_still_comes_from_the_two_joints(self):
        sk = sasha_skeleton()
        assert (tube_emit(sk, "quarter", _leg(extend_a=0.5))[0].depth
                == tube_emit(sk, "quarter", _leg())[0].depth)

    @pytest.mark.parametrize("view", VIEWS)
    def test_extend_b_zero_is_byte_identical_to_the_default(self, view):
        sk = sasha_skeleton()
        assert tube_emit(sk, view, _leg(shade=0.3)) == tube_emit(sk, view, _leg(shade=0.3, extend_b=0.0))
        assert tube_emit(sk, view, _leg(cap="round")) == tube_emit(sk, view, _leg(cap="round", extend_b=0.0))

    def test_extend_b_carries_the_end_past_the_to_joint_along_the_axis(self):
        sk = sasha_skeleton()
        hip, ankle = sk["hip.L"].pos.z, sk["ankle.L"].pos.z
        p = tube_emit(sk, "front", _leg(extend_b=0.1))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmin == pytest.approx(ankle - 0.1 * (hip - ankle), abs=1e-9)
        assert vmax == pytest.approx(hip, abs=1e-9)

    def test_the_end_extension_keeps_the_to_end_girth(self):
        sk = sasha_skeleton()
        p = tube_emit(sk, "front", _leg(extend_b=0.1, taper=0.5, cap="flat"))[0]
        n = len(p.points) // 2
        bottom = abs(project(p.points[n - 1], "front")[0] - project(p.points[n], "front")[0])
        plain = tube_emit(sk, "front", _leg(taper=0.5, cap="flat"))[0]
        m = len(plain.points) // 2
        assert bottom == pytest.approx(
            abs(project(plain.points[m - 1], "front")[0] - project(plain.points[m], "front")[0]), rel=1e-6)

    def test_a_negative_extend_b_raises(self):
        with pytest.raises(ValueError, match="extend_b"):
            tube_emit(sasha_skeleton(), "front", _leg(extend_b=-0.1))


def _blazer(**over):
    base = dict(from_joint="shoulder", to_joint="hip", role="suit",
                weight="contour", layer_hint="garment", **prim_defaults("panel"))
    base.update(over)
    return PanelParams(**base)


class TestPanel:
    def test_front_view_emits_two_closed_halves(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer())
        assert len(paths) == 2
        assert all(p.closed for p in paths)

    def test_is_wellformed_and_dense_enough(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer())
        assert_wellformed(paths, "panel")
        assert_density(paths, "panel")
        assert_no_duplicate_consecutive_points(paths)

    def _lowest(self, paths):
        return min(p.z for path in paths for p in path.points)

    @pytest.mark.parametrize("view", VIEWS)
    def test_hem_at_one_is_byte_identical_to_the_default(self, view):
        sk = sasha_skeleton()
        assert panel_emit(sk, view, _blazer()) == panel_emit(sk, view, _blazer(hem_at=1.0))

    @pytest.mark.parametrize("view", VIEWS)
    def test_hem_at_raises_the_hem_between_waist_and_hip(self, view):
        sk = sasha_skeleton()
        waist_z, hip_z = sk["waist"].pos.z, sk["hip.L"].pos.z
        expected = waist_z + 0.55 * (hip_z - waist_z)
        assert self._lowest(panel_emit(sk, view, _blazer(hem_at=0.55))) == pytest.approx(
            expected, abs=0.02)

    def test_a_raised_hem_keeps_the_panel_wellformed_and_dense(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer(hem_at=0.55))
        assert_wellformed(paths, "panel")
        assert_density(paths, "panel")
        assert_no_duplicate_consecutive_points(paths)

    @pytest.mark.parametrize("bad", [0.0, -0.1, 1.01])
    def test_hem_at_out_of_range_raises(self, bad):
        with pytest.raises(ValueError, match="hem_at"):
            panel_emit(sasha_skeleton(), "front", _blazer(hem_at=bad))

    @pytest.mark.parametrize("view", VIEWS)
    def test_skirt_zero_is_byte_identical_to_the_default(self, view):
        sk = sasha_skeleton()
        assert panel_emit(sk, view, _blazer()) == panel_emit(
            sk, view, _blazer(skirt=0.0, skirt_flare=0.3, skirt_open=0.7))

    @pytest.mark.parametrize("view", VIEWS)
    def test_skirt_carries_the_panel_below_the_hem_in_head_heights(self, view):
        sk = sasha_skeleton()
        head = sk["crown"].pos.z - sk["chin"].pos.z
        expected = sk["hip.L"].pos.z - 1.5 * head
        assert self._lowest(panel_emit(sk, view, _blazer(skirt=1.5))) == pytest.approx(
            expected, abs=0.01)

    def test_skirt_hem_runs_from_the_opening_to_the_flared_outer_edge(self):
        sk = sasha_skeleton()
        head = sk["crown"].pos.z - sk["chin"].pos.z
        left, _ = panel_emit(sk, "front", _blazer(skirt=1.5, hem_flare=0.2,
                                                  skirt_flare=0.1, skirt_open=0.5))
        hem_z = sk["hip.L"].pos.z - 1.5 * head
        us = [abs(project(v, "front")[0]) for v in left.points
              if abs(project(v, "front")[1] - hem_z) < 1e-6]
        outer = half_extent(sk["hip.L"].girth, "front") * 1.2 * 1.1
        assert max(us) == pytest.approx(outer, abs=1e-6)
        assert min(us) == pytest.approx(0.5 * outer, abs=1e-6)

    @pytest.mark.parametrize("view", VIEWS)
    def test_a_skirt_hangs_no_farther_than_the_nearer_leg_at_its_hem(self, view):
        from pipeline.draw.types import Vec3
        sk = sasha_skeleton()
        head = sk["crown"].pos.z - sk["chin"].pos.z

        def leg_at_hem(s):
            hip, knee = sk[f"hip.{s}"].pos, sk[f"knee.{s}"].pos
            t = min(1.0, 1.5 * head / (hip.z - knee.z))
            return project(Vec3(hip.x + t * (knee.x - hip.x), hip.y + t * (knee.y - hip.y),
                                hip.z + t * (knee.z - hip.z)), view)[2]

        near = min(leg_at_hem(s) for s in ("L", "R"))
        for path in panel_emit(sk, view, _blazer(skirt=1.5)):
            assert path.depth <= near + 1e-9

    def test_a_skirted_panel_stays_wellformed_and_dense(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer(skirt=1.5))
        assert_wellformed(paths, "panel")
        assert_density(paths, "panel")
        assert_no_duplicate_consecutive_points(paths)

    @pytest.mark.parametrize("over", [dict(skirt=-0.1), dict(skirt=1.0, skirt_open=1.0),
                                      dict(skirt=1.0, skirt_open=-0.1),
                                      dict(skirt=1.0, skirt_flare=-1.0)])
    def test_bad_skirt_values_raise(self, over):
        with pytest.raises(ValueError, match="skirt"):
            panel_emit(sasha_skeleton(), "front", _blazer(**over))

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(panel_emit, sasha_skeleton(), _blazer(), "panel")

    def test_side_view_emits_a_single_closed_body(self):
        paths = panel_emit(sasha_skeleton(), "side", _blazer())
        assert len(paths) == 1 and paths[0].closed
        assert_density(paths, "panel")
        assert_no_duplicate_consecutive_points(paths)

    def test_side_view_spans_the_full_depth_front_to_back(self):
        # In profile a garment body reaches from its front edge to its back edge;
        # one half alone left the front of the torso bare. The archetype has no
        # posture offsets, so the outline is symmetric about the centre line.
        from pipeline.draw.anatomy import load_anatomy
        from pipeline.draw.skeleton import solve_skeleton
        s = solve_skeleton(load_anatomy("humanoid", "registry"))
        (body,) = panel_emit(s, "side", _blazer())
        umin, umax, _, _ = projected_bounds(body, "side")
        assert umin == pytest.approx(-umax, abs=1e-6)
        assert umax >= half_extent(s["armpit.R"].girth, "side") - 1e-6

    def test_the_body_follows_its_joints_depth_offsets(self):
        # Posture moves joints in y; the garment wraps the centre line where it is.
        from dataclasses import replace
        from pipeline.draw.types import Skeleton, Vec3
        base = sasha_skeleton()
        joints = {n: replace(j, pos=Vec3(j.pos.x, j.pos.y - 0.1, j.pos.z))
                  for n, j in base.joints.items()}
        moved = Skeleton(joints=joints, head_count=base.head_count, head_h=base.head_h)
        (a,) = panel_emit(base, "side", _blazer())
        (b,) = panel_emit(moved, "side", _blazer())
        ab, bb = projected_bounds(a, "side"), projected_bounds(b, "side")
        assert bb[0] == pytest.approx(ab[0] - 0.1) and bb[1] == pytest.approx(ab[1] - 0.1)
        fa = panel_emit(base, "front", _blazer())
        fb = panel_emit(moved, "front", _blazer())
        for p, q in zip(fa, fb):
            assert [project(v, "front")[:2] for v in p.points] == pytest.approx(
                [project(v, "front")[:2] for v in q.points])

    def test_the_two_halves_are_mirror_images(self):
        left, right = panel_emit(sasha_skeleton(), "front", _blazer())
        lb, rb = projected_bounds(left, "front"), projected_bounds(right, "front")
        assert lb[0] == pytest.approx(-rb[1], abs=1e-6)
        assert lb[1] == pytest.approx(-rb[0], abs=1e-6)

    def test_one_half_stays_on_its_own_side_of_the_midline(self):
        left, right = panel_emit(sasha_skeleton(), "front", _blazer())
        assert projected_bounds(left, "front")[1] <= 1e-6
        assert projected_bounds(right, "front")[0] >= -1e-6

    def test_the_halves_leave_a_front_opening(self):
        left, right = panel_emit(sasha_skeleton(), "front", _blazer(open_front=0.34))
        gap = projected_bounds(right, "front")[0] - projected_bounds(left, "front")[1]
        assert gap > 0.0

    def test_a_wider_open_front_widens_the_gap(self):
        def gap(of):
            l, r = panel_emit(sasha_skeleton(), "front", _blazer(open_front=of))
            return projected_bounds(r, "front")[0] - projected_bounds(l, "front")[1]

        assert gap(0.50) > gap(0.20)

    def test_zero_open_front_closes_the_panel_at_the_midline(self):
        left, _ = panel_emit(sasha_skeleton(), "front", _blazer(open_front=0.0))
        assert projected_bounds(left, "front")[1] == pytest.approx(0.0, abs=1e-6)

    def test_it_spans_the_collar_to_the_hip(self):
        s = sasha_skeleton()
        left, _ = panel_emit(s, "front", _blazer())
        _, _, vmin, vmax = projected_bounds(left, "front")
        assert vmax == pytest.approx(s["neck"].pos.z, abs=0.08)
        assert vmin == pytest.approx(s["hip.C"].pos.z, abs=0.101)

    def test_hem_flare_widens_the_hem_not_the_shoulder(self):
        s = sasha_skeleton()

        def hem_u(flare):
            left, _ = panel_emit(s, "front", _blazer(hem_flare=flare))
            near = [project(v, "front")[0] for v in left.points
                    if abs(project(v, "front")[1] - s["hip.L"].pos.z) < 0.05]
            return min(near)

        assert hem_u(0.20) < hem_u(0.0)

    def test_waist_suppression_narrows_the_waist(self):
        s = sasha_skeleton()

        def waist_u(ws):
            left, _ = panel_emit(s, "front", _blazer(waist_suppression=ws))
            near = [project(v, "front")[0] for v in left.points
                    if abs(project(v, "front")[1] - s["waist"].pos.z) < 0.05]
            return min(near)

        assert waist_u(0.70) > waist_u(1.00)

    def test_shoulder_slope_pulls_the_shoulder_point_inward(self):
        s = sasha_skeleton()

        def shoulder_u(slope):
            left, _ = panel_emit(s, "front", _blazer(shoulder_slope=slope))
            near = [project(v, "front")[0] for v in left.points
                    if abs(project(v, "front")[1] - s["shoulder.L"].pos.z) < 0.05]
            return min(near)

        assert shoulder_u(0.25) > shoulder_u(0.0)

    def test_each_half_takes_the_mean_depth_of_its_own_points(self):
        # Even the far half of a jacket is its front, so a half is as deep as
        # its outline, not as its side's joints.
        s = sasha_skeleton()
        for view in ("front", "quarter"):
            for half in panel_emit(s, view, _blazer()):
                mean = sum(project(p, view)[2] for p in half.points) / len(half.points)
                assert half.depth == pytest.approx(mean)

    def test_role_and_layer_hint_carry_through(self):
        paths = panel_emit(sasha_skeleton(), "front",
                           _blazer(role="shirt", layer_hint="garment"))
        assert {p.role for p in paths} == {"shirt"}
        assert {p.layer_hint for p in paths} == {"garment"}


def _sleeve(**over):
    base = dict(arm="arm.L", role="suit", weight="contour",
                layer_hint="garment", **prim_defaults("sleeve"))
    base.setdefault("segments", 50)
    base.update(over)
    return SleeveParams(**base)


class TestSleeve:
    def test_girth_a_sizes_the_sleeve_at_the_shoulder(self):
        s = sasha_skeleton()
        full = sleeve_emit(s, "front", _sleeve(girth_a=1.0))
        slim = sleeve_emit(s, "front", _sleeve(girth_a=0.35))

        def width(paths):
            b = projected_bounds(paths[0], "front")
            return b[1] - b[0]

        assert width(slim) < width(full) * 0.6
        seam_full = projected_bounds(full[2], "front")
        seam_slim = projected_bounds(slim[2], "front")
        assert (seam_slim[1] - seam_slim[0]) < (seam_full[1] - seam_full[0]) * 0.6

    def test_girth_a_leaves_the_forearm_alone(self):
        s = sasha_skeleton()
        a = sleeve_emit(s, "front", _sleeve(girth_a=1.0))[1]
        b = sleeve_emit(s, "front", _sleeve(girth_a=0.35))[1]
        assert a.points == b.points

    def test_emits_two_tubes_a_seam_and_a_cuff(self):
        paths = sleeve_emit(sasha_skeleton(), "front", _sleeve())
        assert len(paths) == 4
        assert sum(1 for p in paths if p.closed) == 2

    @pytest.mark.parametrize("view", ["front", "side", "quarter"])
    def test_no_elbow_seam_draws_one_outline_over_both_tubes(self, view):
        s = sasha_skeleton()
        split = [p for p in sleeve_emit(s, view, _sleeve()) if p.closed]
        joined = [p for p in sleeve_emit(s, view, _sleeve(elbow_seam=False)) if p.closed]
        assert len(joined) == 1
        a, b = (projected_bounds(p, view) for p in split)
        union = (min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]))
        assert projected_bounds(joined[0], view) == pytest.approx(union, abs=1e-9)

    @pytest.mark.parametrize("view", ["front", "side", "quarter"])
    def test_no_elbow_seam_has_no_stroke_across_the_elbow(self, view):
        s = sasha_skeleton()
        ev = project(s["elbow.L"].pos, view)[1]
        half = half_extent(s["elbow.L"].girth, view)

        def crossings(paths):
            n = 0
            for p in paths:
                if not p.closed:
                    continue
                uv = [project(v, view)[:2] for v in p.points]
                for (u0, v0), (u1, v1) in zip(uv, uv[1:] + uv[:1]):
                    if abs(v0 - ev) < 0.05 and abs(v1 - ev) < 0.05 and abs(u1 - u0) > half:
                        n += 1
            return n

        assert crossings(sleeve_emit(s, view, _sleeve())) >= 1
        assert crossings(sleeve_emit(s, view, _sleeve(elbow_seam=False))) == 0

    def test_no_elbow_seam_keeps_the_shoulder_seam_and_cuff(self):
        paths = sleeve_emit(sasha_skeleton(), "front", _sleeve(elbow_seam=False))
        assert len(paths) == 3
        assert sum(1 for p in paths if not p.closed) == 2

    @pytest.mark.parametrize("elbow_seam", [True, False])
    def test_is_wellformed_and_the_closed_tubes_are_dense(self, elbow_seam):
        paths = sleeve_emit(sasha_skeleton(), "front", _sleeve(elbow_seam=elbow_seam))
        assert_wellformed(paths, "sleeve")
        assert_density(paths, "sleeve")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(sleeve_emit, sasha_skeleton(), _sleeve(), "sleeve")

    def test_uses_a_three_tier_weight_hierarchy(self):
        weights = {p.weight for p in sleeve_emit(sasha_skeleton(), "front", _sleeve())}
        assert weights == {"contour", "edge", "detail"}

    def test_zero_cuff_drops_the_cuff_line(self):
        paths = sleeve_emit(sasha_skeleton(), "front", _sleeve(cuff=0.0))
        assert len(paths) == 3
        assert "detail" not in {p.weight for p in paths}

    def test_the_right_arm_mirrors_the_left(self):
        s = sasha_skeleton()
        left = sleeve_emit(s, "front", _sleeve(arm="arm.L"))
        right = sleeve_emit(s, "front", _sleeve(arm="arm.R"))
        assert len(left) == len(right)
        for l, r in zip(left, right):
            lb, rb = projected_bounds(l, "front"), projected_bounds(r, "front")
            assert lb[0] == pytest.approx(-rb[1], abs=1e-6)

    def test_it_spans_shoulder_to_wrist(self):
        s = sasha_skeleton()
        paths = sleeve_emit(s, "front", _sleeve())
        vmin = min(projected_bounds(p, "front")[2] for p in paths)
        vmax = max(projected_bounds(p, "front")[3] for p in paths)
        assert vmax == pytest.approx(s["shoulder.L"].pos.z, abs=0.08)
        cap = half_extent(s["wrist.L"].girth, "front")
        assert vmin == pytest.approx(s["wrist.L"].pos.z, abs=cap + 0.02)

    def test_taper_narrows_the_forearm_relative_to_the_upper_arm(self):
        s = sasha_skeleton()
        paths = sleeve_emit(s, "front", _sleeve(taper=0.6))
        tubes = [p for p in paths if p.closed]
        upper, fore = sorted(tubes, key=lambda p: projected_bounds(p, "front")[3])[::-1]
        ub = projected_bounds(upper, "front")
        fb = projected_bounds(fore, "front")
        assert (fb[1] - fb[0]) < (ub[1] - ub[0])

    def test_the_cuff_sits_near_the_break_point_not_at_the_wrist(self):
        s = sasha_skeleton()
        paths = sleeve_emit(s, "front", _sleeve(break_at=0.60))
        cuff = next(p for p in paths if p.weight == "detail")
        _, _, vmin, vmax = projected_bounds(cuff, "front")
        span = s["shoulder.L"].pos.z - s["wrist.L"].pos.z
        expected = s["shoulder.L"].pos.z - span * 0.60
        assert (vmin + vmax) / 2 == pytest.approx(expected, abs=0.08)

    def test_the_shoulder_seam_is_an_open_path(self):
        seam = next(p for p in sleeve_emit(sasha_skeleton(), "front", _sleeve())
                    if p.weight == "edge")
        assert seam.closed is False

    def test_unknown_arm_raises_naming_the_valid_values(self):
        with pytest.raises(ValueError) as exc:
            sleeve_emit(sasha_skeleton(), "front", _sleeve(arm="leg.L"))
        assert "arm.L" in str(exc.value)


def _band(**over):
    base = dict(at="waist", role="suit", weight="edge",
                layer_hint="garment", **prim_defaults("band"))
    base.update(over)
    return BandParams(**base)


class TestBand:
    def test_emits_one_closed_path(self):
        paths = band_emit(sasha_skeleton(), "front", _band())
        assert len(paths) == 1 and paths[0].closed

    def test_is_wellformed_and_dense_enough(self):
        paths = band_emit(sasha_skeleton(), "front", _band())
        assert_wellformed(paths, "band")
        assert_density(paths, "band")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(band_emit, sasha_skeleton(), _band(), "band")

    def test_it_is_centred_on_its_joint(self):
        s = sasha_skeleton()
        p = band_emit(s, "front", _band(at="waist"))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmin <= s["waist"].pos.z <= vmax

    def test_height_is_the_width_parameter(self):
        p = band_emit(sasha_skeleton(), "front", _band(width=0.09, wrap=0.0))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert (vmax - vmin) == pytest.approx(0.09, abs=1e-6)

    def test_span_matches_the_joint_girth(self):
        s = sasha_skeleton()
        p = band_emit(s, "front", _band(at="waist"))[0]
        umin, umax, _, _ = projected_bounds(p, "front")
        assert (umax - umin) == pytest.approx(
            2 * half_extent(s["waist"].girth, "front"), rel=0.02
        )

    def test_wrap_deepens_the_sag(self):
        def sag(w):
            p = band_emit(sasha_skeleton(), "front", _band(wrap=w, width=0.06))[0]
            b = projected_bounds(p, "front")
            return b[3] - b[2]

        assert sag(0.9) > sag(0.1)

    def test_zero_wrap_is_a_flat_rectangle(self):
        p = band_emit(sasha_skeleton(), "front", _band(wrap=0.0, width=0.06))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert (vmax - vmin) == pytest.approx(0.06, abs=1e-6)

    def test_side_view_span_uses_depth(self):
        s = sasha_skeleton()
        p = band_emit(s, "side", _band(at="waist"))[0]
        b = projected_bounds(p, "side")
        assert (b[1] - b[0]) == pytest.approx(
            2 * half_extent(s["waist"].girth, "side"), rel=0.02
        )

    def test_unknown_joint_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            band_emit(sasha_skeleton(), "front", _band(at="belly"))
        assert "waist" in str(exc.value)

    def test_centred_on_a_sided_joints_own_projected_u(self):
        s = sasha_skeleton()
        p = band_emit(s, "front", _band(at="wrist.L"))[0]
        umin, umax, _, _ = projected_bounds(p, "front")
        expected_u = project(s["wrist.L"].pos, "front")[0]
        assert (umin + umax) / 2 == pytest.approx(expected_u, abs=1e-6)

    def test_sided_joints_report_different_depths_in_quarter_view(self):
        s = sasha_skeleton()
        left = band_emit(s, "quarter", _band(at="wrist.L"))[0]
        right = band_emit(s, "quarter", _band(at="wrist.R"))[0]
        assert left.depth != pytest.approx(right.depth)


def _patch(**over):
    base = dict(anchor="hip.L", role="suit", weight="detail",
                layer_hint="garment", **prim_defaults("patch"))
    base.update(over)
    return PatchParams(**base)


class TestPatch:
    def test_every_kind_emits_something_wellformed(self):
        for kind in PATCH_KINDS:
            paths = patch_emit(sasha_skeleton(), "front", _patch(kind=kind))
            assert_wellformed(paths, "patch")
            assert_no_duplicate_consecutive_points(paths)

    def test_every_kind_emits_in_every_view_it_faces(self):
        for kind in PATCH_KINDS:
            for view in ("front", "quarter"):
                assert patch_emit(sasha_skeleton(), view, _patch(kind=kind)), (kind, view)
            assert patch_emit(sasha_skeleton(), "side",
                              _patch(kind=kind, anchor="chest", du=0.2)), kind

    # A patch sits on its anchor's elliptical cross-section at body offset du,
    # foreshortened by how far its surface faces the camera (side camera at +X).
    def test_a_front_facing_patch_is_edge_on_in_side_view_and_dropped(self):
        assert patch_emit(sasha_skeleton(), "side", _patch(du=0.0)) == []

    def test_a_patch_on_the_far_side_is_dropped_in_side_view(self):
        assert patch_emit(sasha_skeleton(), "side",
                          _patch(anchor="chest", du=-0.15)) == []

    def test_a_near_side_patch_shows_foreshortened_on_the_front_surface(self):
        s = sasha_skeleton()
        p = patch_emit(s, "side", _patch(anchor="chest", du=0.15, w=0.16))[0]
        umin, umax, _, _ = projected_bounds(p, "side")
        chest_u = project(s["chest"].pos, "side")[0]
        assert (umax - umin) < 0.16 * 0.5
        assert (umin + umax) / 2 < chest_u - 0.5 * s["chest"].girth.d

    def test_in_quarter_view_the_near_patch_is_wider_than_the_far_one(self):
        s = sasha_skeleton()

        def width(du):
            b = projected_bounds(patch_emit(s, "quarter", _patch(anchor="chest", du=du))[0],
                                 "quarter")
            return b[1] - b[0]

        assert width(0.15) > width(-0.15)

    def test_welt_is_a_single_closed_shape(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="welt"))
        assert len(paths) == 1 and paths[0].closed

    def test_the_closed_outline_is_dense_enough(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="welt"))
        assert_density(paths, "patch")

    def test_flap_adds_one_open_line(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="flap"))
        assert len(paths) == 2
        assert sum(1 for p in paths if not p.closed) == 1

    def test_cargo_adds_a_centre_pleat(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="cargo"))
        assert len(paths) == 2
        pleat = next(p for p in paths if not p.closed)
        b = projected_bounds(pleat, "front")
        assert (b[3] - b[2]) > (b[1] - b[0])

    def test_zip_adds_four_dashes(self):
        paths = patch_emit(sasha_skeleton(), "front", _patch(kind="zip"))
        assert sum(1 for p in paths if not p.closed) == 4

    def test_size_follows_w_and_h(self):
        p = patch_emit(sasha_skeleton(), "front",
                       _patch(kind="welt", w=0.20, h=0.06))[0]
        umin, umax, vmin, vmax = projected_bounds(p, "front")
        assert (umax - umin) == pytest.approx(0.20, rel=0.02)
        assert (vmax - vmin) == pytest.approx(0.06, rel=0.02)

    def test_offsets_move_it_off_the_anchor(self):
        s = sasha_skeleton()
        base = patch_emit(s, "front", _patch())[0]
        moved = patch_emit(s, "front", _patch(du=0.10, dv=-0.20))[0]
        bb, mb = projected_bounds(base, "front"), projected_bounds(moved, "front")
        assert (mb[0] + mb[1]) / 2 == pytest.approx((bb[0] + bb[1]) / 2 + 0.10, abs=1e-6)
        assert mb[2] == pytest.approx(bb[2] - 0.20, abs=1e-6)

    def test_every_path_shares_one_depth_on_the_front_surface(self):
        s = sasha_skeleton()
        paths = patch_emit(s, "front", _patch(kind="flap"))
        joint = s["hip.L"]
        expected = project(joint.pos, "front")[2] - joint.girth.d
        assert all(p.depth == pytest.approx(expected) for p in paths)

    def test_unknown_kind_raises_naming_the_valid_ones(self):
        with pytest.raises(ValueError) as exc:
            patch_emit(sasha_skeleton(), "front", _patch(kind="gusset"))
        assert "welt" in str(exc.value) and "cargo" in str(exc.value)

    def test_placed_at_the_anchor_joints_own_projected_u(self):
        s = sasha_skeleton()
        p = patch_emit(s, "front", _patch(kind="welt", du=0.0))[0]
        umin, umax, _, _ = projected_bounds(p, "front")
        expected_u = project(s["hip.L"].pos, "front")[0]
        assert (umin + umax) / 2 == pytest.approx(expected_u, abs=1e-6)


def _notch(**over):
    base = dict(anchor="chest", role="suit", weight="edge",
                layer_hint="garment", **prim_defaults("notch"))
    base.update(over)
    return NotchParams(**base)


class TestNotch:
    def test_front_view_emits_a_mirrored_pair(self):
        paths = notch_emit(sasha_skeleton(), "front", _notch())
        assert len(paths) == 2
        assert all(p.closed for p in paths)

    def test_is_wellformed_and_dense_enough(self):
        paths = notch_emit(sasha_skeleton(), "front", _notch())
        assert_wellformed(paths, "notch")
        assert_density(paths, "notch")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(notch_emit, sasha_skeleton(), _notch(), "notch")

    def test_side_view_emits_the_near_lapel_only(self):
        assert len(notch_emit(sasha_skeleton(), "side", _notch())) == 1

    def test_the_pair_is_exactly_symmetric(self):
        left, right = notch_emit(sasha_skeleton(), "front", _notch())
        assert len(left.points) == len(right.points)
        for a, b in zip(left.points, reversed(right.points)):
            assert a.x == pytest.approx(-b.x, abs=1e-12)
            assert a.z == pytest.approx(b.z, abs=1e-12)

    def test_each_lapel_stays_on_its_own_side(self):
        left, right = notch_emit(sasha_skeleton(), "front", _notch())
        assert projected_bounds(left, "front")[1] <= 1e-9
        assert projected_bounds(right, "front")[0] >= -1e-9

    def test_width_controls_the_outer_reach(self):
        def reach(w):
            left, _ = notch_emit(sasha_skeleton(), "front", _notch(width=w))
            return abs(projected_bounds(left, "front")[0])

        assert reach(0.22) > reach(0.10)

    def test_gorge_sits_above_the_anchor(self):
        s = sasha_skeleton()
        left, _ = notch_emit(s, "front", _notch(gorge_z=0.15))
        assert projected_bounds(left, "front")[3] > s["chest"].pos.z

    def test_roll_bows_the_outer_edge(self):
        def area(roll):
            left, _ = notch_emit(sasha_skeleton(), "front", _notch(roll=roll))
            b = projected_bounds(left, "front")
            return (b[1] - b[0]) * (b[3] - b[2])

        assert area(0.30) > area(0.0)

    @pytest.mark.parametrize("view", VIEWS)
    def test_length_one_is_the_default_shape(self, view):
        sk = sasha_skeleton()
        assert notch_emit(sk, view, _notch()) == notch_emit(sk, view, _notch(length=1.0))

    def test_length_two_doubles_the_z_extent_and_keeps_the_u_extent(self):
        sk = sasha_skeleton()
        short = projected_bounds(notch_emit(sk, "front", _notch())[0], "front")
        long_ = projected_bounds(notch_emit(sk, "front", _notch(length=2.0))[0], "front")
        assert (long_[3] - long_[2]) == pytest.approx(2 * (short[3] - short[2]), rel=1e-9)
        assert (long_[0], long_[1]) == pytest.approx((short[0], short[1]), abs=1e-12)

    def test_length_hangs_the_lapel_from_its_gorge(self):
        sk = sasha_skeleton()
        short = projected_bounds(notch_emit(sk, "front", _notch())[0], "front")
        long_ = projected_bounds(notch_emit(sk, "front", _notch(length=2.0))[0], "front")
        assert long_[2] < short[2] - 0.2
        assert long_[3] == pytest.approx(short[3], abs=0.02)

    @pytest.mark.parametrize("view", VIEWS)
    def test_inset_zero_is_the_default_shape(self, view):
        sk = sasha_skeleton()
        assert notch_emit(sk, view, _notch()) == notch_emit(sk, view, _notch(inset=0.0))

    def test_inset_moves_each_front_lapel_out_from_the_centre_line(self):
        sk = sasha_skeleton()
        base = notch_emit(sk, "front", _notch())
        moved = notch_emit(sk, "front", _notch(inset=0.17))
        for b, m, sign in zip(base, moved, (-1.0, 1.0)):
            for p, q in zip(b.points, m.points):
                assert q.x == pytest.approx(p.x + sign * 0.17, abs=1e-12)
                assert (q.y, q.z) == (p.y, p.z)

    def test_inset_is_depth_in_profile(self):
        sk = sasha_skeleton()
        base = notch_emit(sk, "side", _notch())[0]
        moved = notch_emit(sk, "side", _notch(inset=0.17))[0]

        def flat(path):
            return [c for p in path.points for c in project(p, "side")[:2]]

        assert flat(moved) == pytest.approx(flat(base), abs=1e-12)

    @pytest.mark.parametrize("bad", [0.0, -1.0])
    def test_a_non_positive_length_raises(self, bad):
        with pytest.raises(ValueError, match="length"):
            notch_emit(sasha_skeleton(), "front", _notch(length=bad))

    def test_a_negative_inset_raises(self):
        with pytest.raises(ValueError, match="inset"):
            notch_emit(sasha_skeleton(), "front", _notch(inset=-0.05))

    def test_unknown_anchor_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            notch_emit(sasha_skeleton(), "front", _notch(anchor="sternum"))
        assert "chest" in str(exc.value)


def _seam(**over):
    base = dict(role="line", weight="detail",
                layer_hint="garment", **prim_defaults("seam"))
    base.update(over)
    return SeamParams(**base)


class TestSeam:
    def test_a_path_of_seam_follows_the_source_as_seen_in_the_view(self):
        # Depth (y) on the source must not move a front-view seam: it is
        # spaced along the outline as drawn, not along its 3D length.
        from pipeline.draw.types import Path, Vec3
        flat = tuple(Vec3(0.1 * i, 0.0, 0.05 * i * i) for i in range(12))
        deep = tuple(Vec3(v.x, 0.3 * (i % 3), v.z) for i, v in enumerate(flat))

        def src(pts):
            return Path(points=pts, closed=False, role="suit", weight="contour",
                        layer_hint="garment", depth=0.0)

        a = seam_emit(sasha_skeleton(), "front", _seam(path_of="x"), source=src(flat))
        b = seam_emit(sasha_skeleton(), "front", _seam(path_of="x"), source=src(deep))
        assert [(v.x, v.z) for v in a[0].points] == pytest.approx(
            [(v.x, v.z) for v in b[0].points])

    def test_joint_mode_emits_one_open_path(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist"))
        assert len(paths) == 1
        assert paths[0].closed is False

    def test_is_wellformed_and_dense_enough(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist"))
        assert_wellformed(paths, "seam")
        assert all(len(p.points) >= 24 for p in paths)
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(
            seam_emit, sasha_skeleton(),
            _seam(from_joint="neck", to_joint="waist"), "seam",
        )

    def test_it_runs_between_its_two_joints(self):
        s = sasha_skeleton()
        p = seam_emit(s, "front", _seam(from_joint="neck", to_joint="waist"))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmax == pytest.approx(s["neck"].pos.z, abs=1e-6)
        assert vmin == pytest.approx(s["waist"].pos.z, abs=1e-6)

    def test_offset_shifts_it_sideways(self):
        s = sasha_skeleton()
        a = seam_emit(s, "front", _seam(from_joint="neck", to_joint="waist",
                                        offset=0.0))[0]
        b = seam_emit(s, "front", _seam(from_joint="neck", to_joint="waist",
                                        offset=0.08))[0]
        assert projected_bounds(b, "front")[0] == pytest.approx(
            projected_bounds(a, "front")[0] + 0.08, abs=1e-6
        )

    def test_dash_breaks_it_into_several_paths(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist", dash=0.4))
        assert len(paths) > 1
        assert all(not p.closed for p in paths)

    def test_zero_dash_stays_one_path(self):
        paths = seam_emit(sasha_skeleton(), "front",
                          _seam(from_joint="neck", to_joint="waist", dash=0.0))
        assert len(paths) == 1

    def test_path_of_mode_follows_the_source(self):
        s = sasha_skeleton()
        source = tube_emit(s, "front", TubeParams(
            from_joint="shoulder.L", to_joint="elbow.L"))[0]
        p = seam_emit(s, "front", _seam(path_of="upper", offset=0.0), source=source)[0]
        sb, pb = projected_bounds(source, "front"), projected_bounds(p, "front")
        assert pb[2] == pytest.approx(sb[2], abs=0.02)
        assert pb[3] == pytest.approx(sb[3], abs=0.02)

    def test_path_of_mode_without_a_source_raises(self):
        with pytest.raises(ValueError) as exc:
            seam_emit(sasha_skeleton(), "front", _seam(path_of="upper"))
        assert "path_of" in str(exc.value)

    def test_neither_mode_raises(self):
        with pytest.raises(ValueError) as exc:
            seam_emit(sasha_skeleton(), "front", _seam())
        assert "from_joint" in str(exc.value) or "path_of" in str(exc.value)

    def test_both_modes_at_once_raises(self):
        with pytest.raises(ValueError):
            seam_emit(sasha_skeleton(), "front",
                      _seam(from_joint="neck", to_joint="waist", path_of="upper"))

    def test_dash_reaches_the_end_joint_even_when_it_doesnt_divide_evenly(self):
        s = sasha_skeleton()
        paths = seam_emit(s, "front",
                          _seam(from_joint="neck", to_joint="waist", dash=0.3))
        vmin = min(projected_bounds(p, "front")[2] for p in paths)
        assert vmin == pytest.approx(s["waist"].pos.z, abs=1e-6)

    def test_only_one_joint_key_with_path_of_raises_naming_both_keys(self):
        s = sasha_skeleton()
        source = tube_emit(s, "front", TubeParams(
            from_joint="shoulder.L", to_joint="elbow.L"))[0]
        with pytest.raises(ValueError) as exc:
            seam_emit(s, "front", _seam(path_of="upper", from_joint="neck"),
                      source=source)
        assert "from_joint" in str(exc.value) and "to_joint" in str(exc.value)
    @pytest.mark.parametrize("view", VIEWS)
    def test_a_full_span_is_byte_identical(self, view):
        params = _seam(from_joint="neck", to_joint="waist")
        assert seam_emit(sasha_skeleton(), view, params) == seam_emit(
            sasha_skeleton(), view, _seam(from_joint="neck", to_joint="waist", span=(0.0, 1.0)))

    def test_a_span_keeps_only_that_stretch_at_full_density(self):
        sk = sasha_skeleton()
        top, bottom = sk["neck"].pos.z, sk["waist"].pos.z
        half = seam_emit(sk, "front", _seam(from_joint="neck", to_joint="waist",
                                            span=(0.0, 0.5), segments=32))
        zs = [p.z for path in half for p in path.points]
        assert min(zs) == pytest.approx(top + 0.5 * (bottom - top), abs=0.02)
        assert max(zs) == pytest.approx(top, abs=1e-9)
        assert sum(len(p.points) for p in half) >= 32

    def test_a_span_works_on_a_path_of_seam(self):
        from pipeline.draw.types import Path, Vec3
        src = Path(points=tuple(Vec3(0.1 * i, 0.0, 0.0) for i in range(11)), closed=False,
                   role="suit", weight="contour", layer_hint="garment", depth=0.0)
        out = seam_emit(sasha_skeleton(), "front", _seam(path_of="x", offset=0.0, span=(0.5, 1.0)),
                        source=src)
        xs = [p.x for path in out for p in path.points]
        assert min(xs) == pytest.approx(0.5, abs=0.02) and max(xs) == pytest.approx(1.0)

    def test_a_span_by_points_counts_the_source_points_not_its_length(self):
        from pipeline.draw.types import Path, Vec3
        xs_src = (0.0, 0.01, 0.02, 0.03, 0.04, 0.5, 0.6, 0.7, 0.8, 0.9)
        src = Path(points=tuple(Vec3(x, 0.0, 0.0) for x in xs_src), closed=True,
                   role="lip", weight="detail", layer_hint="face", depth=0.0)
        out = seam_emit(sasha_skeleton(), "front",
                        _seam(path_of="x", offset=0.0, span=(0.0, 0.5), span_by="points"),
                        source=src)
        xs = [p.x for path in out for p in path.points]
        assert min(xs) == pytest.approx(0.0) and max(xs) == pytest.approx(0.5)

    def test_a_span_by_points_to_the_end_closes_on_the_first_point(self):
        from pipeline.draw.types import Path, Vec3
        src = Path(points=tuple(Vec3(0.1 * i, 0.0, 0.0) for i in range(10)), closed=True,
                   role="lip", weight="detail", layer_hint="face", depth=0.0)
        out = seam_emit(sasha_skeleton(), "front",
                        _seam(path_of="x", offset=0.0, span=(0.5, 1.0), span_by="points"),
                        source=src)
        assert out[0].points[0].x == pytest.approx(0.5)
        assert out[-1].points[-1].x == pytest.approx(0.0)

    def test_a_span_by_points_to_the_end_of_an_open_source_stops_on_its_last_point(self):
        from pipeline.draw.types import Path, Vec3
        src = Path(points=tuple(Vec3(0.1 * i, 0.0, 0.0) for i in range(10)), closed=False,
                   role="suit", weight="detail", layer_hint="garment", depth=0.0)
        out = seam_emit(sasha_skeleton(), "front",
                        _seam(path_of="x", offset=0.0, span=(0.5, 1.0), span_by="points"),
                        source=src)
        assert out[-1].points[-1].x == pytest.approx(0.9)

    def test_an_unknown_span_by_raises(self):
        with pytest.raises(ValueError, match="span_by"):
            seam_emit(sasha_skeleton(), "front",
                      _seam(from_joint="neck", to_joint="waist", span_by="arc"))

    def test_a_span_by_points_needs_a_path_of_source(self):
        with pytest.raises(ValueError, match="span_by"):
            seam_emit(sasha_skeleton(), "front",
                      _seam(from_joint="neck", to_joint="waist", span=(0.0, 0.5), span_by="points"))

    @pytest.mark.parametrize("span", [(0.5, 0.5), (0.6, 0.2), (-0.1, 0.5), (0.0, 1.1)])
    def test_a_bad_span_raises(self, span):
        with pytest.raises(ValueError, match="span"):
            seam_emit(sasha_skeleton(), "front", _seam(from_joint="neck", to_joint="waist",
                                                       span=span))


_HAND = ((-0.09, 0.02), (0.02, 0.05), (0.10, -0.02),
         (0.07, -0.14), (-0.02, -0.18), (-0.10, -0.10))


def _blob(**over):
    base = dict(anchor="hand.L", pts=_HAND, role="skin", weight="contour",
                layer_hint="body", **prim_defaults("blob"))
    base.update(over)
    return BlobParams(**base)


class TestBlob:
    def test_emits_one_closed_path(self):
        paths = blob_emit(sasha_skeleton(), "front", _blob())
        assert len(paths) == 1 and paths[0].closed

    def test_is_wellformed_and_dense_enough(self):
        paths = blob_emit(sasha_skeleton(), "front", _blob())
        assert_wellformed(paths, "blob")
        assert_density(paths, "blob")
        assert_no_duplicate_consecutive_points(paths)

    def test_emits_in_every_view(self):
        assert_emits_in_every_view(blob_emit, sasha_skeleton(), _blob(), "blob")

    def test_points_are_relative_to_the_anchor(self):
        s = sasha_skeleton()
        p = blob_emit(s, "front", _blob(anchor="hand.L"))[0]
        _, _, vmin, vmax = projected_bounds(p, "front")
        assert vmin < s["hand.L"].pos.z < vmax

    def test_scale_grows_it_about_the_anchor(self):
        def area(sc):
            p = blob_emit(sasha_skeleton(), "front", _blob(scale=sc))[0]
            b = projected_bounds(p, "front")
            return (b[1] - b[0]) * (b[3] - b[2])

        assert area(2.0) > area(1.0) * 3.0

    def test_mirror_reflects_it_in_x(self):
        s = sasha_skeleton()
        a = blob_emit(s, "front", _blob(anchor="hand.L", mirror=False))[0]
        b = blob_emit(s, "front", _blob(anchor="hand.R", mirror=True))[0]
        ab, bb = projected_bounds(a, "front"), projected_bounds(b, "front")
        assert bb[0] == pytest.approx(-ab[1], abs=1e-9)
        assert bb[1] == pytest.approx(-ab[0], abs=1e-9)

    def test_mirrored_blob_stays_anchored_on_its_own_side(self):
        s = sasha_skeleton()
        p = blob_emit(s, "front", _blob(anchor="hand.R", mirror=True))[0]
        umin, umax, _, _ = projected_bounds(p, "front")
        expected_u = project(s["hand.R"].pos, "front")[0]
        assert umin <= expected_u <= umax

    def test_per_view_points_are_honoured(self):
        pts = {
            "front": _HAND,
            "side": ((-0.04, 0.02), (0.04, 0.04), (0.05, -0.16), (-0.04, -0.14)),
            "quarter": _HAND,
        }
        s = sasha_skeleton()
        front = blob_emit(s, "front", _blob(pts=pts))[0]
        side = blob_emit(s, "side", _blob(pts=pts))[0]
        fb, sb = projected_bounds(front, "front"), projected_bounds(side, "side")
        assert (sb[1] - sb[0]) < (fb[1] - fb[0])

    def test_a_missing_view_key_falls_back_to_front(self):
        pts = {"front": _HAND}
        paths = blob_emit(sasha_skeleton(), "side", _blob(pts=pts))
        assert paths and paths[0].closed

    def test_too_few_points_raises(self):
        with pytest.raises(ValueError) as exc:
            blob_emit(sasha_skeleton(), "front", _blob(pts=((0.0, 0.0), (0.1, 0.1))))
        assert "at least 3" in str(exc.value)

    def test_empty_points_raises(self):
        with pytest.raises(ValueError):
            blob_emit(sasha_skeleton(), "front", _blob(pts=()))

    def test_unknown_anchor_raises_naming_the_candidates(self):
        with pytest.raises(KeyError) as exc:
            blob_emit(sasha_skeleton(), "front", _blob(anchor="palm.L"))
        assert "hand.L" in str(exc.value)


class TestShade:
    @pytest.mark.parametrize("view", VIEWS)
    def test_no_shade_is_byte_identical(self, view):
        sk = sasha_skeleton()
        assert panel_emit(sk, view, _blazer()) == panel_emit(sk, view, _blazer(shade=0.0))
        assert tube_emit(sk, view, _upper_arm()) == tube_emit(sk, view, _upper_arm(shade=0.0))

    def test_a_shaded_tube_adds_one_closed_shadow_band(self):
        paths = tube_emit(sasha_skeleton(), "side", _upper_arm(shade=0.3))
        assert [p.role for p in paths] == ["skin", "skin.shadow"]
        assert paths[1].closed and paths[1].weight == "detail"

    def test_the_band_hugs_the_chosen_edge_and_stays_inside_the_outline(self):
        sk = sasha_skeleton()
        for side, pick in (("right", max), ("left", min)):
            fill, band = tube_emit(sk, "side", _upper_arm(shade=0.3, shade_side=side))
            fu = [project(p, "side")[0] for p in fill.points]
            bu = [project(p, "side")[0] for p in band.points]
            assert pick(bu) == pytest.approx(pick(fu), abs=1e-9), side
            assert min(fu) - 1e-9 <= min(bu) and max(bu) <= max(fu) + 1e-9, side
            width = abs(fu[-1] - fu[0])
            assert abs(bu[0] - bu[-1]) == pytest.approx(0.3 * width, rel=0.15), side

    def test_a_shaded_profile_panel_adds_one_band_on_the_back_edge(self):
        sk = sasha_skeleton()
        paths = panel_emit(sk, "side", _blazer(shade=0.3, shade_side="right"))
        assert [p.role for p in paths] == ["suit", "suit.shadow"]
        fu = [project(p, "side")[0] for p in paths[0].points]
        bu = [project(p, "side")[0] for p in paths[1].points]
        assert max(bu) == pytest.approx(max(fu), abs=1e-6)
        assert min(bu) > min(fu)

    def test_front_halves_shade_only_the_half_on_the_chosen_side(self):
        paths = panel_emit(sasha_skeleton(), "front", _blazer(shade=0.3, shade_side="right"))
        bands = [p for p in paths if p.role == "suit.shadow"]
        assert len(paths) == 3 and len(bands) == 1
        bu = [project(p, "front")[0] for p in bands[0].points]
        assert min(bu) > 0.0
        # the row's drawn width is both halves, 2 * its outer u
        assert bu[0] - bu[-1] == pytest.approx(0.3 * 2.0 * bu[0], rel=1e-6)

    def test_shade_views_limits_the_band_to_those_views(self):
        sk = sasha_skeleton()
        params = _blazer(shade=0.3, shade_views=("side",))
        assert len(panel_emit(sk, "front", params)) == 2
        assert len(panel_emit(sk, "side", params)) == 2

    def test_a_shaded_band_is_wellformed(self):
        for view in VIEWS:
            paths = tube_emit(sasha_skeleton(), view, _upper_arm(shade=0.3))
            assert_no_duplicate_consecutive_points(paths)

    def test_shading_a_role_without_a_shadow_raises_and_names_it(self):
        with pytest.raises(ValueError, match="accent.shadow"):
            tube_emit(sasha_skeleton(), "side", _upper_arm(shade=0.3, role="accent"))

    @pytest.mark.parametrize("over,match", [
        ({"shade": 0.6}, "shade must be"),
        ({"shade": 0.3, "shade_side": "up"}, "shade_side"),
        ({"shade": 0.3, "shade_views": ()}, "shade_views"),
        ({"shade": 0.3, "shade_views": "side"}, "shade_views"),
        ({"shade": 0.3, "shade_views": ("side", "back")}, "back"),
    ])
    def test_bad_shade_settings_raise(self, over, match):
        with pytest.raises(ValueError, match=match):
            panel_emit(sasha_skeleton(), "side", _blazer(**over))
        with pytest.raises(ValueError, match=match):
            tube_emit(sasha_skeleton(), "side", _upper_arm(**over))


class TestShadeValidation:
    def test_a_bad_shade_role_raises_even_in_a_view_without_a_band(self):
        sk = sasha_skeleton()
        with pytest.raises(ValueError, match="accent.shadow"):
            tube_emit(sk, "front", _upper_arm(shade=0.3, role="accent", shade_views=("side",)))
        with pytest.raises(ValueError, match="accent.shadow"):
            panel_emit(sk, "front", _blazer(shade=0.3, role="accent", shade_views=("side",)))

    @pytest.mark.parametrize("shade", [0.0, 0.3])
    def test_a_path_of_seam_traces_only_the_fill_of_a_shaded_part(self, shade):
        from pipeline.draw.primitives import emit_part
        sk = sasha_skeleton()
        defaults = {"panel": {"shade_views": ["side"]}}
        emitted = {}
        body = {"prim": "panel", "id": "body", "from": "shoulder", "to": "hip",
                "mat": "suit", "shade": shade}
        emit_part(sk, "side", body, defaults, emitted=emitted)
        seams = emit_part(sk, "side", {"prim": "seam", "path_of": "body", "mat": "suit.shadow"},
                          defaults, emitted=emitted)
        ref = {}
        emit_part(sk, "side", {**body, "shade": 0.0}, defaults, emitted=ref)
        want = emit_part(sk, "side", {"prim": "seam", "path_of": "body", "mat": "suit.shadow"},
                         defaults, emitted=ref)
        assert len(emitted["body"]) == 1
        assert seams == want


class TestTubeStartCap:
    def test_a_round_start_rises_above_the_from_joint(self):
        s = sasha_skeleton()
        flat = tube_emit(s, "front", _upper_arm(cap_a="flat"))[0]
        round_ = tube_emit(s, "front", _upper_arm(cap_a="round"))[0]
        assert projected_bounds(flat, "front")[3] == pytest.approx(s["shoulder.L"].pos.z, abs=0.05)
        assert projected_bounds(round_, "front")[3] > projected_bounds(flat, "front")[3] + 0.03

    def test_a_round_start_is_wellformed_in_every_view(self):
        assert_emits_in_every_view(tube_emit, sasha_skeleton(), _upper_arm(cap_a="round"), "tube")
        for view in VIEWS:
            paths = tube_emit(sasha_skeleton(), view, _upper_arm(cap_a="round"))
            assert_wellformed(paths, "tube")
            assert_no_duplicate_consecutive_points(paths)

    @pytest.mark.parametrize("key", ["cap", "cap_a"])
    def test_an_unknown_cap_raises(self, key):
        with pytest.raises(ValueError, match=key):
            tube_emit(sasha_skeleton(), "front", _upper_arm(**{key: "rounded"}))


class TestSleeveHeadCap:
    def test_a_round_head_rises_above_the_shoulder_joint(self):
        s = sasha_skeleton()
        def top(head_cap):
            paths = sleeve_emit(s, "front", SleeveParams(arm="arm.L", girth_a=0.18, head_cap=head_cap))
            return max(projected_bounds(p, "front")[3] for p in paths if p.closed)
        assert top("round") > top("flat") + 0.02


class TestPanelCollarPoint:
    def test_the_collar_point_stays_at_the_neck_when_the_shoulder_drops(self):
        from pipeline.draw.skeleton import solve_skeleton
        from tests.draw_helpers import sasha_anatomy
        anatomy = sasha_anatomy()
        anatomy = {**anatomy, "segments": {**anatomy["segments"], "shoulder_drop_frac": 0.04}}
        s = solve_skeleton(anatomy)
        left = panel_emit(s, "front", _blazer())[0]
        top = max(project(p, "front")[1] for p in left.points)
        assert top == pytest.approx(s["neck"].pos.z, abs=0.02)
        shoulder_u = half_extent(s["shoulder.L"].girth, "front") * (1.0 - _blazer().shoulder_slope)
        above = [abs(project(p, "front")[0]) for p in left.points
                 if project(p, "front")[1] > s["shoulder.L"].pos.z + 0.02]
        assert above and max(above) < shoulder_u

    def test_a_waist_panel_keeps_its_top_at_the_waist_when_the_shoulder_drops(self):
        from pipeline.draw.skeleton import solve_skeleton
        from tests.draw_helpers import sasha_anatomy
        anatomy = sasha_anatomy()
        params = _blazer(from_joint="waist", open_front=0.0, hem_flare=0.0,
                         waist_suppression=1.0, shoulder_slope=0.0)
        def emit(drop):
            segs = {**anatomy["segments"], "shoulder_drop_frac": drop}
            s = solve_skeleton({**anatomy, "segments": segs})
            return s, panel_emit(s, "front", params)
        s, dropped = emit(0.04)
        collar_v = max(project(p, "front")[1] for p in dropped[0].points)
        assert collar_v < s["shoulder.L"].pos.z - 0.1
        _, flat = emit(0.0)
        assert collar_v == max(project(p, "front")[1] for p in flat[0].points)
        assert [p.points for p in dropped] == [p.points for p in flat]


class TestPanelCollarRise:
    @pytest.mark.parametrize("view", ["front", "quarter"])
    def test_a_half_panel_top_rises_by_exactly_the_collar_rise(self, view):
        sk = sasha_skeleton()
        head = sk["crown"].pos.z - sk["chin"].pos.z
        def top(rise):
            return max(project(p, view)[1] for p in panel_emit(sk, view, _blazer(collar_rise=rise))[0].points)
        assert top(0.2) - top(0.0) == pytest.approx(0.2 * head, abs=1e-9)

    def test_the_profile_top_reaches_the_raised_collar_at_the_centre_line(self):
        sk = sasha_skeleton()
        head = sk["crown"].pos.z - sk["chin"].pos.z
        outline = panel_emit(sk, "side", _blazer(collar_rise=0.2))[0]
        uv = [project(p, "side")[:2] for p in outline.points]
        top_v = max(v for _, v in uv)
        assert top_v == pytest.approx(sk["neck"].pos.z + 0.2 * head, abs=1e-9)
        centre_u = project(sk["neck"].pos, "side")[0]
        tops = [u for u, v in uv if v == pytest.approx(top_v, abs=1e-9)]
        assert min(tops) <= centre_u <= max(tops)

    def test_a_negative_collar_rise_raises(self):
        with pytest.raises(ValueError, match="collar_rise"):
            panel_emit(sasha_skeleton(), "front", _blazer(collar_rise=-0.1))

    def test_a_collar_rise_on_a_waist_panel_raises(self):
        params = dict(from_joint="waist", open_front=0.0, shoulder_slope=0.0)
        with pytest.raises(ValueError, match="collar_rise"):
            panel_emit(sasha_skeleton(), "front", _blazer(collar_rise=0.2, **params))

    def test_a_collar_rise_that_reaches_the_chin_raises(self):
        sk = sasha_skeleton()
        head = sk["crown"].pos.z - sk["chin"].pos.z
        reach = (sk["chin"].pos.z - sk["neck"].pos.z) / head
        with pytest.raises(ValueError, match="collar_rise"):
            panel_emit(sk, "front", _blazer(collar_rise=reach))
        panel_emit(sk, "front", _blazer(collar_rise=reach - 0.01))

    def test_a_dropped_shoulder_profile_still_reaches_the_collar_at_zero_rise(self):
        from pipeline.draw.skeleton import solve_skeleton
        from tests.draw_helpers import sasha_anatomy
        anatomy = sasha_anatomy()
        s = solve_skeleton({**anatomy, "segments": {**anatomy["segments"], "shoulder_drop_frac": 0.04}})
        outline = panel_emit(s, "side", _blazer(collar_rise=0.0))[0]
        top = max(project(p, "side")[1] for p in outline.points)
        assert top == pytest.approx(s["neck"].pos.z, abs=0.02)

    def test_no_drop_and_no_rise_adds_no_profile_collar(self):
        from pipeline.draw.skeleton import solve_skeleton
        from tests.draw_helpers import sasha_anatomy
        anatomy = sasha_anatomy()
        sk = solve_skeleton({**anatomy, "segments": {**anatomy["segments"], "shoulder_drop_frac": 0.0}})
        outline = panel_emit(sk, "side", _blazer(collar_rise=0.0))[0]
        top = max(project(p, "side")[1] for p in outline.points)
        assert top == pytest.approx(sk["shoulder.L"].pos.z, abs=1e-9)


class TestBlobAim:
    def test_no_aim_amount_leaves_the_blob_unchanged(self):
        s = sasha_skeleton()
        plain = blob_emit(s, "front", _blob(anchor="wrist.L"))[0]
        aimed = blob_emit(s, "front", _blob(anchor="wrist.L", aim="elbow.L", aim_amount=0.0))[0]
        assert plain.points == aimed.points

    @pytest.mark.parametrize("view", VIEWS)
    def test_a_blob_aimed_up_points_its_tip_at_the_aim_joint(self, view):
        s = sasha_skeleton()
        anchor = s["wrist.L"].pos
        plain = blob_emit(s, view, _blob(anchor="wrist.L"))[0]
        aimed = blob_emit(s, view, _blob(anchor="wrist.L", aim="elbow.L", aim_amount=1.0))[0]
        # the hand's tip hangs below the wrist unaimed; aimed at the elbow (above), it rises
        assert min(p.z for p in plain.points) < anchor.z
        assert max(p.z for p in aimed.points) > anchor.z + 0.5 * (anchor.z - min(p.z for p in plain.points))

    def test_aim_rotates_about_the_anchor_by_the_fraction_given(self):
        s = sasha_skeleton()
        half = blob_emit(s, "front", _blob(anchor="wrist.L", aim="elbow.L", aim_amount=0.5))[0]
        full = blob_emit(s, "front", _blob(anchor="wrist.L", aim="elbow.L", aim_amount=1.0))[0]
        assert half.points != full.points
