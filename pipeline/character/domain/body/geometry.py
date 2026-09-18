from __future__ import annotations
from typing import TypedDict


# Constants copied from gen_humanoid_template.py — compute_landmarks() uses these
TORSO_HW_S = 0.75
ARM_W      = 0.28


class BodyGeometry(TypedDict):
    # Scalar landmarks
    top: float
    chin_z: float
    neck_bot: float
    torso_bot: float
    shoe_top: float
    floor: float
    head_cz: float
    eye_z: float
    brow_z: float
    nose_z: float
    mouth_z: float
    head_rx: float
    head_rz: float
    # Positional tuples (x, z)
    head_top: tuple
    chin: tuple
    neck_bottom: tuple
    shoulder_left: tuple
    shoulder_right: tuple
    armpit_left: tuple
    armpit_right: tuple
    waist_left: tuple
    waist_right: tuple
    hip_left: tuple
    hip_right: tuple
    crotch_left: tuple
    crotch_right: tuple
    knee_left: tuple
    knee_right: tuple
    ankle_left: tuple
    ankle_right: tuple
    elbow_left: tuple
    elbow_right: tuple
    wrist_left: tuple
    wrist_right: tuple
    # Anatomy scalar overrides
    torso_hw_s: float
    arm_w_anat: float
    # Derived shoulder geometry (computed once here)
    arm_o: float
    sh_neck: float
    sh_peak_z: float
    sh_peak_z_side: float


def compute_landmarks(anatomy: dict) -> BodyGeometry:
    head_count          = anatomy.get("head_count",          5.0)
    HEAD_H_             = anatomy.get("head_h",              1.0)
    HEAD_W_             = anatomy.get("face_width", anatomy.get("head_w", 0.80))
    NECK_FRAC_          = anatomy.get("neck_frac",           0.066)
    TORSO_H_FRAC_       = anatomy.get("torso_h_frac",        0.310)
    TORSO_TO_WAIST_FRAC_= anatomy.get("torso_to_waist_frac", 0.208)
    WAIST_TO_HIP_FRAC_  = anatomy.get("waist_to_hip_frac",   0.102)
    HIP_TO_CROTCH_FRAC_ = anatomy.get("hip_to_crotch_frac",  0.064)
    THIGH_FRAC_         = anatomy.get("thigh_frac",          0.192)
    SHIN_FRAC_          = anatomy.get("shin_frac",           0.192)
    ARMPIT_DROP_FRAC_   = anatomy.get("armpit_drop_frac",    0.093)
    SHOE_FRAC_          = anatomy.get("shoe_frac",           0.093)

    hw     = HEAD_W_ / 2
    body_h = head_count - HEAD_H_

    top      = float(head_count)
    chin     = top - HEAD_H_
    neck_bot = chin - body_h * NECK_FRAC_
    torso_bot= neck_bot - body_h * TORSO_H_FRAC_

    torso_hw_s_resolved = anatomy.get("torso_hw_s", TORSO_HW_S)
    shoulder_x = torso_hw_s_resolved
    shoulder_z = neck_bot
    armpit_z   = neck_bot - body_h * ARMPIT_DROP_FRAC_
    waist_x    = hw * 1.07
    waist_z    = neck_bot - body_h * TORSO_TO_WAIST_FRAC_
    hip_x      = hw * 1.40
    hip_z      = waist_z - body_h * WAIST_TO_HIP_FRAC_
    crotch_x   = 0.19
    crotch_z   = hip_z - body_h * HIP_TO_CROTCH_FRAC_
    knee_x     = 0.34
    knee_z     = crotch_z - body_h * THIGH_FRAC_
    ankle_x    = 0.28
    ankle_z    = knee_z - body_h * SHIN_FRAC_
    wrist_x    = shoulder_x * 0.65
    wrist_z    = hip_z
    elbow_x    = shoulder_x * 0.72
    elbow_z    = (armpit_z + wrist_z) / 2
    shoe_top   = body_h * SHOE_FRAC_

    # Derived shoulder geometry — computed once here, used by all draw functions
    arm_o_val  = torso_hw_s_resolved + 0.05
    sh_neck_val = arm_o_val * 0.88

    return {
        "top":       top,
        "chin_z":    chin,
        "neck_bot":  neck_bot,
        "torso_bot": torso_bot,
        "shoe_top":  shoe_top,
        "floor":     0.0,
        "head_cz":   chin + HEAD_H_ * 0.5,
        "eye_z":     chin + HEAD_H_ * 0.39,
        "brow_z":    chin + HEAD_H_ * 0.53,
        "nose_z":    chin + HEAD_H_ * 0.20,
        "mouth_z":   chin + HEAD_H_ * 0.09,
        "head_top":       (0.0,         top),
        "chin":           (0.0,         chin),
        "neck_bottom":    (0.0,         neck_bot),
        "head_rx":        hw,
        "head_rz":        HEAD_H_ / 2,
        "shoulder_left":  (-shoulder_x, shoulder_z),
        "shoulder_right": ( shoulder_x, shoulder_z),
        "armpit_left":    (-shoulder_x, armpit_z),
        "armpit_right":   ( shoulder_x, armpit_z),
        "chest_left":     (-shoulder_x * 0.55, (shoulder_z + armpit_z) / 2),
        "chest_right":    ( shoulder_x * 0.55, (shoulder_z + armpit_z) / 2),
        "chest":          ( 0.0,               (shoulder_z + armpit_z) / 2),
        "torso_front":    ( 0.0,               (neck_bot + torso_bot) / 2),
        "face_centre":    ( 0.0,               chin + HEAD_H_ * 0.5),
        "forearm_left":   (-elbow_x,           (elbow_z + wrist_z) / 2),
        "forearm_right":  ( elbow_x,           (elbow_z + wrist_z) / 2),
        "body_centre":    ( 0.0,               top / 2),
        "waist_left":     (-waist_x,    waist_z),
        "waist_right":    ( waist_x,    waist_z),
        "hip_left":       (-hip_x,      hip_z),
        "hip_right":      ( hip_x,      hip_z),
        "crotch_left":    (-crotch_x,   crotch_z),
        "crotch_right":   ( crotch_x,   crotch_z),
        "knee_left":      (-knee_x,     knee_z),
        "knee_right":     ( knee_x,     knee_z),
        "ankle_left":     (-ankle_x,    ankle_z),
        "ankle_right":    ( ankle_x,    ankle_z),
        "elbow_left":     (-elbow_x,    elbow_z),
        "elbow_right":    ( elbow_x,    elbow_z),
        "wrist_left":     (-wrist_x,    wrist_z),
        "wrist_right":    ( wrist_x,    wrist_z),
        "torso_hw_s":     anatomy.get("torso_hw_s", TORSO_HW_S),
        "arm_w_anat":     anatomy.get("arm_w",      ARM_W),
        "arm_o":          arm_o_val,
        "sh_neck":        sh_neck_val,
        "sh_peak_z":      neck_bot - 0.20,
        "sh_peak_z_side": neck_bot - 0.18,
    }
