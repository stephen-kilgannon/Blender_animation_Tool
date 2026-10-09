import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.skeleton import JOINT_NAMES, solve_skeleton
from pipeline.draw.types import Skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _anatomy(**overrides):
    return resolve_anatomy(load_anatomy("humanoid", REG), overrides)


def _sasha():
    cfg = json.loads((ROOT / "registry" / "characters" / "sasha.json").read_text())
    return resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])


def test_joint_names_are_twenty_five():
    assert len(JOINT_NAMES) == 25
    assert len(set(JOINT_NAMES)) == 25


def test_solver_returns_every_named_joint_and_nothing_else():
    s = solve_skeleton(_anatomy())
    assert set(s.joints) == set(JOINT_NAMES)


def test_result_is_a_skeleton_carrying_head_count():
    s = solve_skeleton(_anatomy(head_count=7.5))
    assert isinstance(s, Skeleton)
    assert s.head_count == pytest.approx(7.5)
    assert s.height() == pytest.approx(7.5)


def test_crown_sits_at_head_count_and_the_floor_is_zero():
    s = solve_skeleton(_anatomy(head_count=6.0))
    assert s["crown"].pos.z == pytest.approx(6.0)
    assert min(j.pos.z for j in s.joints.values()) == pytest.approx(0.0)


def test_chin_is_one_head_below_the_crown():
    s = solve_skeleton(_anatomy(head_count=6.0, head_h=1.0))
    assert s["crown"].pos.z - s["chin"].pos.z == pytest.approx(1.0)


def test_every_joint_has_a_parent_except_the_root():
    s = solve_skeleton(_anatomy())
    rootless = [n for n, j in s.joints.items() if j.parent is None]
    assert rootless == ["hip.C"]


def test_every_parent_reference_resolves():
    s = solve_skeleton(_anatomy())
    for joint in s.joints.values():
        if joint.parent is not None:
            assert joint.parent in s.joints, f"{joint.name} -> {joint.parent}"


def test_the_parent_chain_has_no_cycles():
    s = solve_skeleton(_anatomy())
    for start in s.joints:
        seen, cur = set(), start
        while cur is not None:
            assert cur not in seen, f"cycle through {cur}"
            seen.add(cur)
            cur = s[cur].parent


def test_paired_joints_are_mirrored_in_x_and_equal_in_y_and_z():
    s = solve_skeleton(_anatomy())
    for base in ("shoulder", "armpit", "elbow", "wrist", "hand",
                 "hip", "knee", "ankle", "toe"):
        left, right = s[f"{base}.L"], s[f"{base}.R"]
        assert left.pos.x == pytest.approx(-right.pos.x), base
        assert left.pos.y == pytest.approx(right.pos.y), base
        assert left.pos.z == pytest.approx(right.pos.z), base


def test_left_side_is_negative_x():
    s = solve_skeleton(_anatomy())
    assert s["shoulder.L"].pos.x < 0 < s["shoulder.R"].pos.x


def test_centre_joints_sit_on_the_midline():
    s = solve_skeleton(_anatomy())
    for name in ("crown", "head", "chin", "neck", "chest", "waist", "hip.C"):
        assert s[name].pos.x == pytest.approx(0.0), name


def test_vertical_order_from_crown_to_toe():
    s = solve_skeleton(_anatomy())
    order = ["crown", "head", "chin", "neck", "shoulder.L", "chest",
             "armpit.L", "waist", "hip.L", "knee.L", "ankle.L"]
    zs = [s[n].pos.z for n in order]
    assert zs == sorted(zs, reverse=True), list(zip(order, zs))


def test_elbow_lies_between_shoulder_and_wrist():
    s = solve_skeleton(_anatomy())
    assert s["wrist.L"].pos.z < s["elbow.L"].pos.z < s["shoulder.L"].pos.z


def test_every_joint_has_a_positive_girth():
    s = solve_skeleton(_anatomy())
    for joint in s.joints.values():
        assert joint.girth.w > 0, joint.name
        assert joint.girth.d > 0, joint.name


def test_head_count_scales_every_segment_proportionally():
    a = solve_skeleton(_anatomy(head_count=6.0))
    b = solve_skeleton(_anatomy(head_count=7.5))
    ref_a = a["shoulder.L"].pos.z - a["waist"].pos.z
    ref_b = b["shoulder.L"].pos.z - b["waist"].pos.z
    scale = (7.5 - 1.0) / (6.0 - 1.0)
    assert ref_b / ref_a == pytest.approx(scale, rel=1e-6)


def test_head_count_does_not_stretch_the_head():
    a = solve_skeleton(_anatomy(head_count=6.0))
    b = solve_skeleton(_anatomy(head_count=7.5))
    assert (a["crown"].pos.z - a["chin"].pos.z) == pytest.approx(
        b["crown"].pos.z - b["chin"].pos.z
    )


def test_a_taller_figure_has_longer_legs_not_just_a_longer_torso():
    a = solve_skeleton(_anatomy(head_count=6.0))
    b = solve_skeleton(_anatomy(head_count=7.5))
    assert (b["hip.L"].pos.z - b["ankle.L"].pos.z) > (
        a["hip.L"].pos.z - a["ankle.L"].pos.z
    )


def test_girth_override_reaches_the_joint():
    s = solve_skeleton(_anatomy(girths={"waist": [0.52, 0.21]}))
    assert s["waist"].girth.w == pytest.approx(0.52)
    assert s["waist"].girth.d == pytest.approx(0.21)


def test_width_override_reaches_the_shoulder():
    s = solve_skeleton(_anatomy(widths={"torso_hw_s": 0.80}))
    assert s["shoulder.R"].pos.x == pytest.approx(0.80)


def test_sasha_golden_positions():
    s = solve_skeleton(_sasha())
    assert s["crown"].pos.z == pytest.approx(6.0)
    assert s["chin"].pos.z == pytest.approx(5.0)
    assert s["neck"].pos.z == pytest.approx(5.0 - 5.0 * 0.068)
    assert s["shoulder.R"].pos.x == pytest.approx(0.58)
    assert s["ankle.R"].pos.x == pytest.approx(0.380)


def test_solver_is_deterministic():
    a = solve_skeleton(_sasha())
    b = solve_skeleton(_sasha())
    for name in JOINT_NAMES:
        assert a[name] == b[name], name


def test_agrees_with_the_legacy_landmark_solver_on_shared_landmarks():
    from pipeline.character.domain.body.geometry import compute_landmarks
    anatomy = _sasha()
    lm = compute_landmarks({
        "head_count": anatomy["head_count"],
        "head_h": anatomy["head_h"],
        **anatomy["segments"],
        **anatomy["widths"],
    })
    s = solve_skeleton(anatomy)
    assert s["chin"].pos.z == pytest.approx(lm["chin_z"])
    assert s["neck"].pos.z == pytest.approx(lm["neck_bot"])
    assert s["waist"].pos.z == pytest.approx(lm["waist_left"][1])
    assert s["knee.L"].pos.z == pytest.approx(lm["knee_left"][1])
    assert s["ankle.L"].pos.z == pytest.approx(lm["ankle_left"][1])
    assert s["shoulder.R"].pos.x == pytest.approx(lm["shoulder_right"][0])
    assert s["chest"].pos.z == pytest.approx(lm["chest"][1])


class TestOffsets:
    # Posture is a per-joint offset in head units, keyed like girths (so it
    # applies to both sides of a pair); a y offset moves a joint in depth only.
    def test_no_offsets_block_leaves_the_skeleton_unchanged(self):
        a = _anatomy()
        a.pop("offsets", None)
        assert solve_skeleton(a).joints == solve_skeleton(_anatomy()).joints

    def test_a_y_offset_moves_both_joints_of_a_pair_in_depth_only(self):
        base = solve_skeleton(_anatomy())
        moved = solve_skeleton(_anatomy(offsets={"knee": [0.0, 0.08, 0.0]}))
        for name in ("knee.L", "knee.R"):
            b, m = base[name].pos, moved[name].pos
            assert (m.x, m.y, m.z) == pytest.approx((b.x, b.y + 0.08, b.z))

    def test_an_x_offset_mirrors_to_the_left_side(self):
        moved = solve_skeleton(_anatomy(offsets={"elbow": [0.05, 0.0, 0.0]}))
        base = solve_skeleton(_anatomy())
        assert moved["elbow.R"].pos.x == pytest.approx(base["elbow.R"].pos.x + 0.05)
        assert moved["elbow.L"].pos.x == pytest.approx(base["elbow.L"].pos.x - 0.05)

    def test_offsets_leave_unnamed_joints_alone(self):
        base = solve_skeleton(_anatomy())
        moved = solve_skeleton(_anatomy(offsets={"chest": [0.0, -0.08, 0.0]}))
        assert moved["waist"].pos == base["waist"].pos

    def test_an_unknown_offset_key_raises_and_names_the_valid_ones(self):
        with pytest.raises(KeyError) as exc:
            solve_skeleton(_anatomy(offsets={"tail": [0.0, 0.1, 0.0]}))
        assert "knee" in str(exc.value)

    def test_a_character_offset_merges_key_by_key_over_the_archetype(self):
        a = resolve_anatomy({**load_anatomy("humanoid", REG), "offsets": {"knee": [0, 1, 0]}},
                            {"offsets": {"ankle": [0, 2, 0]}})
        assert a["offsets"] == {"knee": [0, 1, 0], "ankle": [0, 2, 0]}


def _with_drop(drop):
    anatomy = _anatomy()
    return {**anatomy, "segments": {**anatomy["segments"], "shoulder_drop_frac": drop}}


def test_shoulder_drop_lowers_only_the_shoulder_joints():
    flat = solve_skeleton(_with_drop(0.0))
    dropped = solve_skeleton(_with_drop(0.04))
    body_h = flat.head_count - flat.head_h
    for side in ("L", "R"):
        assert dropped[f"shoulder.{side}"].pos.z == pytest.approx(
            flat[f"shoulder.{side}"].pos.z - body_h * 0.04)
        assert dropped[f"shoulder.{side}"].pos.x == pytest.approx(flat[f"shoulder.{side}"].pos.x)
    for name in ("neck", "chest", "armpit.L", "elbow.L", "waist"):
        assert dropped[name].pos == flat[name].pos, name


def test_zero_drop_keeps_the_shoulders_at_the_neck():
    s = solve_skeleton(_with_drop(0.0))
    assert s["shoulder.L"].pos.z == pytest.approx(s["neck"].pos.z)


def test_a_drop_below_the_chest_raises():
    with pytest.raises(ValueError, match="shoulder_drop_frac"):
        solve_skeleton(_with_drop(0.20))


class TestPoseTargets:
    def test_a_target_moves_its_joint_to_the_anchor_plus_offset(self):
        anatomy = _anatomy()
        base = solve_skeleton(anatomy)
        posed = solve_skeleton({**anatomy, "pose": {"targets": {
            "wrist.L": {"anchor": "hip.L", "du": -0.04, "dv": 0.02},
        }}})
        assert posed["wrist.L"].pos.x == pytest.approx(
            base["hip.L"].pos.x - 0.04
        )
        assert posed["wrist.L"].pos.z == pytest.approx(
            base["hip.L"].pos.z + 0.02
        )

    def test_an_untargeted_joint_is_unmoved(self):
        anatomy = _anatomy()
        base = solve_skeleton(anatomy)
        posed = solve_skeleton({**anatomy, "pose": {"targets": {
            "wrist.L": {"anchor": "hip.L"},
        }}})
        assert posed["wrist.R"] == base["wrist.R"]
        assert posed["knee.L"] == base["knee.L"]

    def test_a_target_naming_an_unknown_joint_raises(self):
        with pytest.raises(KeyError) as exc:
            solve_skeleton({**_anatomy(), "pose": {"targets": {
                "paw.L": {"anchor": "hip.L"},
            }}})
        assert "paw.L" in str(exc.value)

    def test_a_target_naming_an_unknown_anchor_raises(self):
        with pytest.raises(KeyError) as exc:
            solve_skeleton({**_anatomy(), "pose": {"targets": {
                "wrist.L": {"anchor": "tail"},
            }}})
        assert "tail" in str(exc.value)

    def test_no_pose_block_is_equivalent_to_no_targets(self):
        anatomy = _anatomy()
        assert solve_skeleton(anatomy).joints == solve_skeleton(
            {**anatomy, "pose": {}}
        ).joints

    def test_targets_are_applied_after_the_base_solve_so_offsets_compose(self):
        anatomy = _anatomy()
        posed = solve_skeleton({**anatomy, "pose": {"targets": {
            "elbow.L": {"anchor": "waist", "du": -0.42, "dv": 0.10},
            "wrist.L": {"anchor": "hip.L", "du": -0.04},
        }}})
        assert posed["elbow.L"].pos.x == pytest.approx(
            solve_skeleton(anatomy)["waist"].pos.x - 0.42
        )

    def test_a_posed_arm_still_emits_a_valid_tube(self):
        from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
        posed = solve_skeleton({**_anatomy(), "pose": {"targets": {
            "wrist.L": {"anchor": "hip.L", "du": -0.04, "dv": 0.02},
        }}})
        paths = tube_emit(posed, "front", TubeParams(
            from_joint="elbow.L", to_joint="wrist.L"))
        assert paths and paths[0].closed
