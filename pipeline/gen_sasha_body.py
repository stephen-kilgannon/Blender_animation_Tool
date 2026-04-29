import os
import sys
import math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import (
    make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame,
)

HEAD_W = 0.85

MATERIALS = [
    ("GP.Outline", None,                     (0.0, 0.0, 0.0, 1.0)),
    ("GP.Skin",    (0.96, 0.80, 0.65, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Suit",    (0.17, 0.17, 0.17, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Hair",    (0.20, 0.20, 0.20, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Accent",  (0.0,  1.0,  1.0,  1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Glow",    (0.0,  1.0,  1.0,  1.0), None),
]

LAYERS = ["body_outline", "body_detail", "face", "hair", "landmarks"]


def compute_landmarks(head_count: float = 6.8) -> dict:
    hw = HEAD_W / 2  # 0.425

    head_top_z = head_count
    chin_z     = head_top_z - 1.0
    neck_bot_z = chin_z - 0.45

    shoulder_x = hw * 1.5       # 0.6375
    shoulder_z = neck_bot_z
    armpit_z   = shoulder_z - 0.40

    waist_x = hw * 0.85         # 0.36125
    waist_z = neck_bot_z - 1.45

    hip_x = hw * 1.10           # 0.4675
    hip_z = waist_z - 0.50

    crotch_z = hip_z - 0.30
    crotch_x = 0.15

    knee_z = crotch_z - 1.30
    knee_x = 0.27

    ankle_z = knee_z - 1.40
    ankle_x = 0.22

    wrist_z = hip_z
    wrist_x = shoulder_x * 0.92

    elbow_z = (armpit_z + wrist_z) / 2
    elbow_x = shoulder_x + 0.12

    return {
        "head_top":       (0.0,        head_top_z),
        "chin":           (0.0,        chin_z),
        "neck_bottom":    (0.0,        neck_bot_z),
        "head_rx":        hw,
        "head_rz":        0.5,
        "shoulder_left":  (-shoulder_x, shoulder_z),
        "shoulder_right": ( shoulder_x, shoulder_z),
        "armpit_left":    (-shoulder_x, armpit_z),
        "armpit_right":   ( shoulder_x, armpit_z),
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
    }
