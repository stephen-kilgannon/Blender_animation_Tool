from __future__ import annotations
from typing import TypedDict


# Proportions calibrated by pixel-measuring characters/sasha/front.jpeg
# (955px figure, 160px head = 5.97 heads). Segment fractions are of
# body_h = head_count - head_h and sum to 1.0 (chin down to floor).
TORSO_HW_S = 0.665   # shoulder half-width  (ref 213px / 160 / 2)
ARM_W      = 0.32    # sleeve full width    (ref 51px)
NECK_HW    = 0.225   # neck half-width      (ref 72px / 2)
WAIST_HW   = 0.456   # jacket waist half    (ref 146px / 2)
HIP_HW     = 0.606   # jacket hem half      (ref 194px / 2)
LEG_HW     = 0.26    # thigh half-width     (ref 83px / 2)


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
    # Measured silhouette widths. Draw functions read these instead of module
    # globals, so registry anatomy actually reaches the render.
    neck_hw: float
    jaw_taper: float
    shoulder_hw: float
    waist_hw: float
    hip_hw: float
    leg_hw_hip: float
    leg_hw_knee: float
    leg_hw_ankle: float
    arm_hw: float
    arm_hw_wrist: float
    arm_cx_shoulder: float
    arm_cx_armpit: float
    arm_cx_wrist: float


def compute_landmarks(anatomy: dict) -> BodyGeometry:
    head_count          = anatomy.get("head_count",          5.0)
    HEAD_H_             = anatomy.get("head_h",              1.0)
    HEAD_W_             = anatomy.get("face_width", anatomy.get("head_w", 0.80))
    NECK_FRAC_          = anatomy.get("neck_frac",           0.068)
    TORSO_H_FRAC_       = anatomy.get("torso_h_frac",        0.434)
    TORSO_TO_WAIST_FRAC_= anatomy.get("torso_to_waist_frac", 0.211)
    WAIST_TO_HIP_FRAC_  = anatomy.get("waist_to_hip_frac",   0.223)
    HIP_TO_CROTCH_FRAC_ = anatomy.get("hip_to_crotch_frac",  0.020)
    THIGH_FRAC_         = anatomy.get("thigh_frac",          0.177)
    SHIN_FRAC_          = anatomy.get("shin_frac",           0.187)
    ARMPIT_DROP_FRAC_   = anatomy.get("armpit_drop_frac",    0.165)
    SHOE_FRAC_          = anatomy.get("shoe_frac",           0.113)

    hw     = HEAD_W_ / 2
    body_h = head_count - HEAD_H_

    top      = float(head_count)
    chin     = top - HEAD_H_
    neck_bot = chin - body_h * NECK_FRAC_
    torso_bot= neck_bot - body_h * TORSO_H_FRAC_

    torso_hw_s_resolved = anatomy.get("torso_hw_s",      TORSO_HW_S)
    waist_hw_resolved   = anatomy.get("jacket_waist_hw", WAIST_HW)
    hip_hw_resolved     = anatomy.get("hip_hw",          HIP_HW)
    leg_hw_resolved     = anatomy.get("leg_w",           LEG_HW)
    arm_w_resolved      = anatomy.get("arm_w",           ARM_W)
    neck_hw_resolved    = anatomy.get("neck_hw",         NECK_HW)
    jaw_taper_resolved  = anatomy.get("jaw_taper",       0.72)

    shoulder_x = torso_hw_s_resolved
    shoulder_z = neck_bot
    armpit_z   = neck_bot - body_h * ARMPIT_DROP_FRAC_
    waist_x    = waist_hw_resolved
    waist_z    = neck_bot - body_h * TORSO_TO_WAIST_FRAC_
    hip_x      = hip_hw_resolved
    hip_z      = waist_z - body_h * WAIST_TO_HIP_FRAC_
    crotch_z   = hip_z - body_h * HIP_TO_CROTCH_FRAC_
    # Leg centre lines splay outward from crotch to ankle: measured at
    # 0.325 / 0.344 / 0.380 of a head width from figure centre.
    crotch_x   = 0.325
    knee_x     = 0.344
    knee_z     = crotch_z - body_h * THIGH_FRAC_
    ankle_x    = 0.380
    ankle_z    = knee_z - body_h * SHIN_FRAC_
    shoe_top   = body_h * SHOE_FRAC_

    # Arms hang as their own silhouette shapes just outside the torso, with a
    # background gap between sleeve and jacket (measured ~0.045 units).
    arm_hw          = arm_w_resolved / 2
    arm_hw_wrist    = arm_hw * 0.59
    arm_cx_shoulder = shoulder_x * 0.84
    arm_cx_armpit   = waist_x + 0.045 + arm_hw
    arm_cx_wrist    = hip_x + 0.045 + arm_hw_wrist
    wrist_x    = arm_cx_wrist
    wrist_z    = crotch_z + body_h * 0.052
    elbow_x    = arm_cx_armpit
    elbow_z    = (armpit_z + wrist_z) / 2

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
        "eye_z":     chin + HEAD_H_ * 0.44,
        "brow_z":    chin + HEAD_H_ * 0.52,
        "nose_z":    chin + HEAD_H_ * 0.245,
        "mouth_z":   chin + HEAD_H_ * 0.135,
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
        "torso_hw_s":     torso_hw_s_resolved,
        "arm_w_anat":     arm_w_resolved,
        "arm_o":          arm_o_val,
        "sh_neck":        sh_neck_val,
        "sh_peak_z":      neck_bot - 0.20,
        "sh_peak_z_side": neck_bot - 0.18,
        "neck_hw":         neck_hw_resolved,
        "jaw_taper":       jaw_taper_resolved,
        "shoulder_hw":     torso_hw_s_resolved,
        "waist_hw":        waist_hw_resolved,
        "hip_hw":          hip_hw_resolved,
        "leg_hw_hip":      leg_hw_resolved,
        "leg_hw_knee":     leg_hw_resolved * 0.75,
        "leg_hw_ankle":    leg_hw_resolved * 0.67,
        "arm_hw":          arm_hw,
        "arm_hw_wrist":    arm_hw_wrist,
        "arm_cx_shoulder": arm_cx_shoulder,
        "arm_cx_armpit":   arm_cx_armpit,
        "arm_cx_wrist":    arm_cx_wrist,
    }
