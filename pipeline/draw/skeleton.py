from __future__ import annotations

from pipeline.draw.types import Girth, Joint, Skeleton, Vec3

JOINT_NAMES = (
    "crown", "head", "chin", "neck", "chest", "waist", "hip.C",
    "shoulder.L", "shoulder.R",
    "armpit.L", "armpit.R",
    "elbow.L", "elbow.R",
    "wrist.L", "wrist.R",
    "hand.L", "hand.R",
    "hip.L", "hip.R",
    "knee.L", "knee.R",
    "ankle.L", "ankle.R",
    "toe.L", "toe.R",
)

_PARENTS = {
    "hip.C": None,
    "waist": "hip.C",
    "chest": "waist",
    "neck": "chest",
    "chin": "neck",
    "head": "chin",
    "crown": "head",
    "shoulder.L": "chest", "shoulder.R": "chest",
    "armpit.L": "shoulder.L", "armpit.R": "shoulder.R",
    "elbow.L": "shoulder.L", "elbow.R": "shoulder.R",
    "wrist.L": "elbow.L", "wrist.R": "elbow.R",
    "hand.L": "wrist.L", "hand.R": "wrist.R",
    "hip.L": "hip.C", "hip.R": "hip.C",
    "knee.L": "hip.L", "knee.R": "hip.R",
    "ankle.L": "knee.L", "ankle.R": "knee.R",
    "toe.L": "ankle.L", "toe.R": "ankle.R",
}

_GIRTH_OF = {
    "crown": "crown", "head": "head", "chin": "chin", "neck": "neck",
    "chest": "chest", "waist": "waist", "hip.C": "hip",
    "shoulder.L": "shoulder", "shoulder.R": "shoulder",
    "armpit.L": "armpit", "armpit.R": "armpit",
    "elbow.L": "elbow", "elbow.R": "elbow",
    "wrist.L": "wrist", "wrist.R": "wrist",
    "hand.L": "hand", "hand.R": "hand",
    "hip.L": "hip", "hip.R": "hip",
    "knee.L": "knee", "knee.R": "knee",
    "ankle.L": "ankle", "ankle.R": "ankle",
    "toe.L": "toe", "toe.R": "toe",
}


def _apply_offsets(positions: dict, offsets: dict) -> None:
    valid = set(_GIRTH_OF.values())
    unknown = sorted(set(offsets) - valid)
    if unknown:
        raise KeyError(
            f"unknown offset joints {unknown}; valid keys are {sorted(valid)}"
        )
    for name, (x, y, z) in positions.items():
        dx, dy, dz = offsets.get(_GIRTH_OF[name], (0.0, 0.0, 0.0))
        if name.endswith(".L"):
            dx = -dx
        positions[name] = (x + dx, y + dy, z + dz)


def solve_skeleton(anatomy: dict) -> Skeleton:
    seg = anatomy["segments"]
    wid = anatomy["widths"]
    girths = anatomy["girths"]

    head_count = float(anatomy["head_count"])
    head_h = float(anatomy["head_h"])
    body_h = head_count - head_h

    crown_z = head_count
    chin_z = crown_z - head_h
    head_z = chin_z + head_h * 0.5
    neck_z = chin_z - body_h * seg["neck_frac"]
    armpit_z = neck_z - body_h * seg["armpit_drop_frac"]
    chest_z = (neck_z + armpit_z) * 0.5
    shoulder_z = neck_z - body_h * seg["shoulder_drop_frac"]
    if shoulder_z <= chest_z:
        raise ValueError(
            f"shoulder_drop_frac {seg['shoulder_drop_frac']!r} puts the shoulder at or below the chest "
            f"(shoulder z {shoulder_z:.3f}, chest z {chest_z:.3f})"
        )
    waist_z = neck_z - body_h * seg["torso_to_waist_frac"]
    hip_z = waist_z - body_h * seg["waist_to_hip_frac"]
    crotch_z = hip_z - body_h * seg["hip_to_crotch_frac"]
    knee_z = crotch_z - body_h * seg["thigh_frac"]
    ankle_z = knee_z - body_h * seg["shin_frac"]
    toe_z = 0.0

    shoulder_x = wid["torso_hw_s"]
    armpit_x = shoulder_x * 0.84
    arm_hw = wid["arm_w"] * 0.5
    elbow_x = wid["jacket_waist_hw"] + 0.045 + arm_hw
    wrist_x = wid["hip_hw"] + 0.045 + arm_hw * 0.59
    elbow_z = (armpit_z + (crotch_z + body_h * 0.052)) * 0.5
    wrist_z = crotch_z + body_h * 0.052
    hand_z = wrist_z - body_h * 0.055

    positions = {
        "crown": (0.0, 0.0, crown_z),
        "head": (0.0, 0.0, head_z),
        "chin": (0.0, 0.0, chin_z),
        "neck": (0.0, 0.0, neck_z),
        "chest": (0.0, 0.0, chest_z),
        "waist": (0.0, 0.0, waist_z),
        "hip.C": (0.0, 0.0, hip_z),
        "shoulder.R": (shoulder_x, 0.0, shoulder_z),
        "armpit.R": (armpit_x, 0.0, armpit_z),
        "elbow.R": (elbow_x, 0.0, elbow_z),
        "wrist.R": (wrist_x, 0.0, wrist_z),
        "hand.R": (wrist_x, 0.0, hand_z),
        "hip.R": (wid["crotch_x"], 0.0, crotch_z),
        "knee.R": (wid["knee_x"], 0.0, knee_z),
        "ankle.R": (wid["ankle_x"], 0.0, ankle_z),
        "toe.R": (wid["ankle_x"], -girths["toe"][1] * 0.6, toe_z),
    }
    for name, (x, y, z) in list(positions.items()):
        if name.endswith(".R"):
            positions[name[:-2] + ".L"] = (-x, y, z)
    _apply_offsets(positions, anatomy.get("offsets", {}))

    joints = {}
    for name in JOINT_NAMES:
        x, y, z = positions[name]
        w, d = girths[_GIRTH_OF[name]]
        joints[name] = Joint(
            name=name,
            pos=Vec3(x, y, z),
            girth=Girth(float(w), float(d)),
            parent=_PARENTS[name],
        )

    targets = (anatomy.get("pose") or {}).get("targets") or {}
    for name, target in targets.items():
        if name not in joints:
            raise KeyError(
                f"pose target names unknown joint {name!r}; "
                f"valid joints are {sorted(joints)}"
            )
        anchor_name = target["anchor"]
        if anchor_name not in joints:
            raise KeyError(
                f"pose target {name!r} names unknown anchor {anchor_name!r}; "
                f"valid joints are {sorted(joints)}"
            )
        anchor = joints[anchor_name]
        joints[name] = Joint(
            name=name,
            pos=Vec3(anchor.pos.x + float(target.get("du", 0.0)),
                     anchor.pos.y + float(target.get("dy", 0.0)),
                     anchor.pos.z + float(target.get("dv", 0.0))),
            girth=joints[name].girth,
            parent=joints[name].parent,
        )

    return Skeleton(joints=joints, head_count=head_count, head_h=head_h)
