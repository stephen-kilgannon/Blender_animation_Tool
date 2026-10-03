import os
import sys
import math
import json
import bpy
from pipeline.gp.infrastructure.gp_utils import (
    make_gp_material, add_polyline_stroke, add_curve_stroke,
    bezier_oval, catmull_rom, catmull_rom_closed,
    new_gp_layer, new_gp_frame, hex_to_rgba, darken,
)
from pipeline.character.domain.body.geometry import compute_landmarks  # noqa: F401 — re-exported for callers

HEAD_H = 1.0

FACE_INSET   = 0.66    # visible skin width / skull width
EYE_CX       = 0.374   # eye centre offset
EYE_RX       = 0.162   # eye half-width
EYE_RZ       = 0.073   # eye half-height
BROW_CX      = 0.382
BROW_RX      = 0.132
NOSE_RX      = 0.155
MOUTH_RX     = 0.235
TORSO_HW_S = 0.75
TORSO_HW_W = 0.58
ARM_W = 0.28
JACKET_WAIST_HW = 0.54
HIP_HW = 0.82

# Segment fractions of body_h = head_count - HEAD_H
# Calibrated from pixel measurement of front.jpeg reference (5.5-head character).
NECK_FRAC           = 0.066
TORSO_H_FRAC        = 0.310
TORSO_TO_WAIST_FRAC = 0.208
WAIST_TO_HIP_FRAC   = 0.102
HIP_TO_CROTCH_FRAC  = 0.064
THIGH_FRAC          = 0.192
SHIN_FRAC           = 0.192
ARMPIT_DROP_FRAC    = 0.093
SHOE_FRAC           = 0.093

FRONT_FRAME = 1
FIELD_FRONT_FRAME = 31

def _load_materials():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "registry", "materials.json")
    with open(path) as f:
        return json.load(f)

# Hair sits BELOW head so the bob fill frames the face instead of covering it.
# Shadow is a semi-transparent overlay (0.4) so it tints rather than masks.
LAYERS = [
    ("hair",   "REGULAR", 1.0),
    ("head",   "REGULAR", 1.0),
    ("neck",   "REGULAR", 1.0),
    ("torso",  "REGULAR", 1.0),
    ("arm_l",  "REGULAR", 1.0),
    ("arm_r",  "REGULAR", 1.0),
    ("hand_l", "REGULAR", 1.0),
    ("hand_r", "REGULAR", 1.0),
    ("leg_l",  "REGULAR", 1.0),
    ("leg_r",  "REGULAR", 1.0),
    ("shoe_l", "REGULAR", 1.0),
    ("shoe_r", "REGULAR", 1.0),
    ("shadow", "REGULAR", 0.4),
    ("face",   "REGULAR", 1.0),
    ("line",   "REGULAR", 1.0),
    ("fx",     "REGULAR", 1.0),
]

EMOTION_FRAME_MAP = {
    "Neutral":  1,
    "Angry":    2,
    "Stressed": 3,
    "Happy":    4,
    "Focused":  5,
    "Defeated": 6,
}

_EMOTION_SPECS = {
    "Neutral":  {"inner_dz":  0.00, "outer_dz":  0.00, "openness": 1.0, "mouth": "parted"},
    "Angry":    {"inner_dz": -0.22, "outer_dz":  0.14, "openness": 0.6, "mouth": "grimace"},
    "Stressed": {"inner_dz":  0.18, "outer_dz": -0.12, "openness": 1.5, "mouth": "open_o"},
    "Happy":    {"inner_dz":  0.08, "outer_dz":  0.16, "openness": 1.4, "mouth": "smile"},
    "Focused":  {"inner_dz": -0.10, "outer_dz":  0.06, "openness": 1.2, "mouth": "closed"},
    "Defeated": {"inner_dz": -0.06, "outer_dz": -0.18, "openness": 0.8, "mouth": "frown"},
}


def _resolve_emotion_spec(emotion: str, overrides: dict) -> dict:
    base = dict(_EMOTION_SPECS[emotion])
    if overrides and emotion in overrides:
        base.update(overrides[emotion])
    return base


# ── Geometry helpers ──────────────────────────────────────────────────────────

def _stroke(frame, pts, mat_idx, lw, cyclic=True):
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=lw, cyclic=cyclic)


def _taper_stroke(frame, pts, mat_idx, lw, cyclic=False, taper=0.8):
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=lw, cyclic=cyclic, taper=taper)



# ── Front-view fill helpers ───────────────────────────────────────────────────

def _bob_pts(lm) -> list:
    # Chin-length bob scaled to the head. Reference (characters/sasha/front.jpeg)
    # measures the hair only ~10% wider than the face and widest down at jaw
    # level, with crown volume sitting above the skull. Winding is COUNTER-
    # CLOCKWISE in XZ so GP v3 fills the interior; CW inverts the fill.
    cz, rx, rz = lm["head_cz"], lm["head_rx"], lm["head_rz"]
    chin = lm["chin_z"]
    wide = rx * 1.12
    return [
        (-rx * 0.46,  0, cz + rz * 1.02),   # crown left
        (-rx * 0.86,  0, cz + rz * 0.78),   # temple sweep left
        (-rx * 1.05,  0, cz + rz * 0.22),   # side left
        (-wide,       0, cz - rz * 0.36),   # cheek left
        (-wide,       0, cz - rz * 0.74),   # jaw left — MAX WIDTH
        (-rx * 0.94,  0, chin - rz * 0.34), # bob tip left — hangs beside the neck
        (-rx * 0.30,  0, chin + rz * 0.10),
        ( rx * 0.30,  0, chin + rz * 0.10),
        ( rx * 0.94,  0, chin - rz * 0.34), # bob tip right
        ( wide,       0, cz - rz * 0.74),   # jaw right — MAX WIDTH
        ( wide,       0, cz - rz * 0.36),   # cheek right
        ( rx * 1.05,  0, cz + rz * 0.22),   # side right
        ( rx * 0.86,  0, cz + rz * 0.78),   # temple sweep right
        ( rx * 0.46,  0, cz + rz * 1.02),   # crown right
        ( 0.0,        0, cz + rz * 1.12),   # crown peak — hair volume above skull
    ]


def _bob_outline_pts(lm) -> list:
    # Visible hair contour only: left bob tip, up the left side, over the crown,
    # down the right side, to the right bob tip. The under-chin edge passes
    # behind the neck, so inking it draws a loop across the throat.
    c = _bob_pts(lm)
    visible = c[5::-1] + [c[14]] + c[13:7:-1]
    return catmull_rom(visible, subdivisions=10)


def _face_pts(lm):
    cz, rx, rz = lm["head_cz"], lm["head_rx"], lm["head_rz"]
    jaw = lm["jaw_taper"]
    hairline = cz + rz * 0.16
    fx = rx * FACE_INSET
    # One continuous loop: left hairline down the left cheek, round the chin,
    # up the right cheek, then the fringe sweeps right-to-left back to the
    # start. Interleaving the fringe mid-list crosses the polygon.
    ctrl = [
        (-fx * 0.86,         0, hairline - rz * 0.06),
        (-fx * 0.97,         0, cz + rz * 0.30),
        (-fx * 0.90,         0, cz - rz * 0.05),
        (-fx * jaw,          0, cz - rz * 0.48),
        (-fx * jaw * 0.50,   0, cz - rz * 0.86),
        (0.0,                0, cz - rz),
        ( fx * jaw * 0.50,   0, cz - rz * 0.86),
        ( fx * jaw,          0, cz - rz * 0.48),
        ( fx * 0.90,         0, cz - rz * 0.05),
        ( fx * 0.97,         0, cz + rz * 0.30),
        ( fx * 0.86,         0, hairline - rz * 0.02),
        ( fx * 0.34,         0, hairline + rz * 0.13),
        (-fx * 0.40,         0, hairline + rz * 0.10),
    ]
    return catmull_rom_closed(ctrl, subdivisions=14)


def _jaw_contour_pts(lm):
    cz, rx, rz = lm["head_cz"], lm["head_rx"], lm["head_rz"]
    jaw = lm["jaw_taper"]
    fx = rx * FACE_INSET
    ctrl = [
        (-fx * 0.97,       0, cz + rz * 0.34),
        (-fx * 0.90,       0, cz - rz * 0.05),
        (-fx * jaw,        0, cz - rz * 0.48),
        (-fx * jaw * 0.50, 0, cz - rz * 0.86),
        (0.0,              0, cz - rz),
        ( fx * jaw * 0.50, 0, cz - rz * 0.86),
        ( fx * jaw,        0, cz - rz * 0.48),
        ( fx * 0.90,       0, cz - rz * 0.05),
        ( fx * 0.97,       0, cz + rz * 0.34),
    ]
    return catmull_rom(ctrl, subdivisions=14)


def _neck_pts(lm):
    nw, chin, nb = lm["neck_hw"], lm["chin_z"], lm["neck_bot"]
    ctrl = [
        (-nw * 1.30, 0, nb),
        (-nw * 0.93, 0, nb + (chin - nb) * 0.55),
        (-nw * 0.86, 0, chin + 0.06),
        ( nw * 0.86, 0, chin + 0.06),
        ( nw * 0.93, 0, nb + (chin - nb) * 0.55),
        ( nw * 1.30, 0, nb),
    ]
    return catmull_rom_closed(ctrl, subdivisions=10)


def _torso_pts(lm):
    neck_hw, sh_hw = lm["neck_hw"], lm["shoulder_hw"]
    top = lm["neck_bot"]
    armpit_z = lm["armpit_left"][1]
    waist_hw, waist_z = lm["waist_hw"], lm["waist_left"][1]
    hip_hw, hip_z = lm["hip_hw"], lm["hip_left"][1]
    ctrl = [
        (-neck_hw - 0.04,  0, top + 0.06),
        (-sh_hw,           0, top - 0.14),
        (-waist_hw - 0.06, 0, armpit_z),
        (-waist_hw,        0, waist_z),
        (-hip_hw,          0, hip_z + 0.12),
        (-hip_hw * 0.93,   0, hip_z),
        ( hip_hw * 0.93,   0, hip_z),
        ( hip_hw,          0, hip_z + 0.12),
        ( waist_hw,        0, waist_z),
        ( waist_hw + 0.06, 0, armpit_z),
        ( sh_hw,           0, top - 0.14),
        ( neck_hw + 0.04,  0, top + 0.06),
    ]
    return catmull_rom_closed(ctrl, subdivisions=16)


def _arm_profile(lm):
    # (z, centre_x, half_width) keyframes down the sleeve. The outer edge starts
    # exactly at the shoulder tip so the arm continues the torso silhouette
    # instead of hanging off it as a slab.
    sh_z = lm["neck_bot"] - 0.08
    armpit_z = lm["armpit_left"][1]
    wz = lm["wrist_left"][1]
    sh_hw = lm["shoulder_hw"]
    hw_s, hw_w = lm["arm_hw"], lm["arm_hw_wrist"]
    cx_a, cx_w = lm["arm_cx_armpit"], lm["arm_cx_wrist"]
    hw_top = hw_s * 0.75
    return [
        (sh_z,     sh_hw - hw_top, hw_top),
        (armpit_z, cx_a,           hw_s),
        (wz,       cx_w,           hw_w),
    ]


def _arm_edges(lm, side: int):
    keys = _arm_profile(lm)
    outer, inner = [], []
    for i in range(len(keys) - 1):
        z0, c0, h0 = keys[i]
        z1, c1, h1 = keys[i + 1]
        steps = 8
        for j in range(steps + (1 if i == len(keys) - 2 else 0)):
            t = j / steps
            z = z0 + (z1 - z0) * t
            c = c0 + (c1 - c0) * t
            h = h0 + (h1 - h0) * t
            outer.append((side * (c + h), 0, z))
            inner.append((side * (c - h), 0, z))
    return outer, inner


def _arm_cuff(lm, side: int):
    wz = lm["wrist_left"][1]
    cx_w, hw_w = lm["arm_cx_wrist"], lm["arm_hw_wrist"]
    return [
        (side * (cx_w + hw_w * 0.82), 0, wz - 0.05),
        (side * cx_w,                 0, wz - 0.07),
        (side * (cx_w - hw_w * 0.82), 0, wz - 0.05),
    ]


def _arm_pts(lm, side: int):
    outer, inner = _arm_edges(lm, side)
    sh_z, cx_top, hw_top = _arm_profile(lm)[0]
    cap = [(side * cx_top, 0, sh_z + hw_top * 0.55)]
    return outer + _arm_cuff(lm, side) + inner[::-1] + cap


def _arm_outline_pts(lm, side: int):
    # Visible contour only: outer edge, cuff, inner edge back up to the armpit.
    # The shoulder cap is left to the torso so no hard line crosses the chest.
    outer, inner = _arm_edges(lm, side)
    armpit_z = lm["armpit_left"][1]
    inner_below = [pt for pt in inner if pt[2] <= armpit_z]
    return outer + _arm_cuff(lm, side) + inner_below[::-1]


def _shoe_pts(lm, side: int):
    ax, az = abs(lm["ankle_left"][0]), lm["ankle_left"][1]
    floor = lm["floor"]
    toe_x  = side * (ax + 0.27)
    heel_x = side * (ax - 0.05)
    return [
        (heel_x,                0, az),
        (heel_x,                0, floor + 0.04),
        (heel_x + side * 0.03,  0, floor),
        (toe_x - side * 0.05,   0, floor),
        (toe_x,                 0, floor + 0.05),
        (toe_x - side * 0.06,   0, az - 0.04),
    ]


def _leg_pts(lm, side: int):
    cx_c, crotch_z = abs(lm["crotch_left"][0]), lm["crotch_left"][1]
    kx, kz = abs(lm["knee_left"][0]), lm["knee_left"][1]
    ax, az = abs(lm["ankle_left"][0]), lm["ankle_left"][1]
    hw_h, hw_k, hw_a = lm["leg_hw_hip"], lm["leg_hw_knee"], lm["leg_hw_ankle"]
    s = side
    ctrl = [
        (s * (cx_c - hw_h), 0, crotch_z + 0.26),
        (s * (cx_c + hw_h), 0, crotch_z + 0.26),
        (s * (kx + hw_k),   0, kz),
        (s * (ax + hw_a),   0, az),
        (s * (ax - hw_a),   0, az),
        (s * (kx - hw_k),   0, kz),
    ]
    return catmull_rom_closed(ctrl, subdivisions=14)


def _fill_hair_bob(frame, lm, mat_idx):
    pts = catmull_rom_closed(_bob_pts(lm), subdivisions=10)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)


def _fill_head(frame, lm, mat_idx):
    add_curve_stroke(frame, _face_pts(lm), mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)


def _fill_neck(frame, lm, mat_idx):
    add_curve_stroke(frame, _neck_pts(lm), mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)


def _fill_hand(frame, lm, mat_idx, side: int):
    wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
    pts = bezier_oval(wx, wz - 0.06, 0.07, 0.12, n=100)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)


def _fill_suit_shadow(frame, lm, mat_idx):
    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    armpit_z = lm["armpit_left"][1]
    kx, kz = lm["knee_right"]
    ax, az = lm["ankle_right"]
    arm_x = abs(lm["armpit_right"][0]) + 0.12  # covers arm outer on each side

    _stroke(frame, [
        ( 0.0,    0, top),
        ( arm_x,  0, armpit_z),
        ( JACKET_WAIST_HW, 0, waist_z + 0.08),
        ( HIP_HW, 0, hip_z),
        ( abs(kx) + 0.14,  0, kz),
        ( abs(ax) + 0.12,  0, az),
        ( 0.0,    0, az),
    ], mat_idx, 1)

    _stroke(frame, [
        ( 0.0,    0, top),
        (-arm_x,  0, armpit_z),
        (-JACKET_WAIST_HW, 0, waist_z + 0.08),
        (-HIP_HW, 0, hip_z),
        (-(abs(kx) + 0.14), 0, kz),
        (-(abs(ax) + 0.12), 0, az),
        ( 0.0,    0, az),
    ], mat_idx, 1)


def _fill_skin_shadow(frame, lm, mat_idx):
    # Hard-edged shadow under the jaw, as the spec calls for — not a cheek panel.
    rx, chin = lm["head_rx"], lm["chin_z"]
    fx = rx * FACE_INSET
    _stroke(frame, [
        (-fx * 0.62, 0, chin + rx * 0.30),
        ( fx * 0.62, 0, chin + rx * 0.30),
        ( fx * 0.46, 0, chin + rx * 0.04),
        (-fx * 0.46, 0, chin + rx * 0.04),
    ], mat_idx, 1)


def _fill_hair_shadow(frame, lm, mat_idx):
    # Thin band under the fringe where the hair casts onto the forehead.
    cz, rx, rz = lm["head_cz"], lm["head_rx"], lm["head_rz"]
    fx = rx * FACE_INSET
    hairline = cz + rz * 0.16
    _stroke(frame, [
        (-fx * 0.84, 0, hairline - rz * 0.04),
        (-fx * 0.38, 0, hairline + rz * 0.10),
        ( fx * 0.34, 0, hairline + rz * 0.13),
        ( fx * 0.84, 0, hairline - rz * 0.02),
        ( fx * 0.80, 0, hairline - rz * 0.13),
        (-fx * 0.80, 0, hairline - rz * 0.15),
    ], mat_idx, 1)


def _fill_skin_highlight(frame, lm, mat_idx):
    rx = lm["head_rx"]
    fx = rx * FACE_INSET
    cz = lm["eye_z"] - rx * 0.20
    for sx in (-1, 1):
        _stroke(frame, [
            (sx * fx * 0.30, 0, cz + rx * 0.24),
            (sx * fx * 0.72, 0, cz + rx * 0.10),
            (sx * fx * 0.84, 0, cz - rx * 0.18),
            (sx * fx * 0.44, 0, cz - rx * 0.10),
        ], mat_idx, 3)


def _fill_hair_highlight(frame, lm, mat_idx):
    cz, rx, rz = lm["head_cz"], lm["head_rx"], lm["head_rz"]
    # Crescent following the crown arc — reads as volume.
    _stroke(frame, [
        (-rx * 0.72, 0, cz + rz * 0.72),
        (-rx * 0.32, 0, cz + rz * 0.96),
        ( 0.00,      0, cz + rz * 1.03),
        ( rx * 0.44, 0, cz + rz * 0.94),
        ( rx * 0.88, 0, cz + rz * 0.66),
    ], mat_idx, 18, cyclic=True)
    # Narrow accent along the part line — reads as a specular pop.
    _stroke(frame, [
        (-rx * 0.14, 0, cz + rz * 0.92),
        ( rx * 0.18, 0, cz + rz * 0.96),
        ( rx * 0.42, 0, cz + rz * 0.86),
    ], mat_idx, 10, cyclic=True)


def _fill_torso(frame, lm, mat_idx):
    add_curve_stroke(frame, _torso_pts(lm), mat_idx=mat_idx, line_width=3, cyclic=True, taper=0.0)


def _fill_shirt_front(frame, lm, mat_idx):
    neck = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    _stroke(frame, [
        (-0.08, 0, neck),
        ( 0.08, 0, neck),
        ( 0.22, 0, waist_z + 0.08),
        ( 0.0,  0, waist_z - 0.05),
        (-0.22, 0, waist_z + 0.08),
    ], mat_idx, 1)


def _fill_arm(frame, lm, mat_idx, side: int):
    add_polyline_stroke(frame, _arm_pts(lm, side), mat_idx=mat_idx, line_width=2, cyclic=True)


def _fill_leg(frame, lm, mat_idx, side: int):
    add_curve_stroke(frame, _leg_pts(lm, side), mat_idx=mat_idx, line_width=2, cyclic=True, taper=0.0)


def _fill_shoe(frame, lm, mat_idx, side: int):
    _stroke(frame, _shoe_pts(lm, side), mat_idx, 1)


# ── Front-view face features ──────────────────────────────────────────────────

def _almond_pts(cx, cz, rx, rz):
    """Eye opening: pointed inner and outer corners, fuller upper lid."""
    ctrl = [
        (cx - rx,        0, cz + rz * 0.05),
        (cx - rx * 0.50, 0, cz + rz * 0.92),
        (cx + rx * 0.15, 0, cz + rz),
        (cx + rx * 0.70, 0, cz + rz * 0.62),
        (cx + rx,        0, cz - rz * 0.05),
        (cx + rx * 0.55, 0, cz - rz * 0.72),
        (cx - rx * 0.10, 0, cz - rz * 0.88),
        (cx - rx * 0.66, 0, cz - rz * 0.50),
    ]
    return catmull_rom_closed(ctrl, subdivisions=10)


def _eyes(frame, lm, mi, openness=1.0, rx_sclera=None, rz_sclera=None):
    head_rx = lm["head_rx"]
    ey = lm["eye_z"]
    rx = rx_sclera if rx_sclera is not None else head_rx * EYE_RX
    rz = rz_sclera if rz_sclera is not None else head_rx * EYE_RZ
    rz = rz * max(openness, 0.12)
    ex_c = head_rx * EYE_CX

    rx_iris = rz * 1.12
    rz_iris = rz * 1.12
    rx_pupil = rx_iris * 0.46

    mat_white = mi["GP.Eye.White"]
    mat_iris  = mi.get("GP.Eye.Iris", mi["GP.Eye.Pupil"])
    mat_pupil = mi["GP.Eye.Pupil"]
    mat_out   = mi["GP.Outline"]

    for side in (-1, 1):
        ex = side * ex_c
        opening = _almond_pts(ex, ey, rx, rz)
        _stroke(frame, opening, mat_white, 2)
        # Iris sits high in the opening and is clipped by the lid line above it.
        iris_cz = ey + rz * 0.10
        _stroke(frame, bezier_oval(ex, iris_cz, min(rx_iris, rx * 0.86), rz_iris, n=28),
                mat_iris, 2)
        _stroke(frame, bezier_oval(ex, iris_cz, rx_pupil, rx_pupil, n=16), mat_pupil, 2)
        # Thin rim around the whole opening, then a heavy lash line on top.
        add_curve_stroke(frame, opening, mat_idx=mat_out, line_width=7,
                         cyclic=True, taper=0.0)
        add_curve_stroke(frame, [
            (ex - rx * 0.98,  0, ey + rz * 0.10),
            (ex - rx * 0.45,  0, ey + rz * 0.95),
            (ex + rx * 0.25,  0, ey + rz * 0.98),
            (ex + rx * 0.98,  0, ey - rz * 0.02),
        ], mat_idx=mat_out, line_width=14, cyclic=False, taper=0.35)


def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0, line_width=22, arch=0.0):
    bz = lm["brow_z"]
    head_rx = lm["head_rx"]
    cx = head_rx * BROW_CX
    hw = head_rx * BROW_RX
    for side in (-1, 1):
        peak_dz = (inner_dz + outer_dz) * 0.4 + arch
        # Outer tail sits lower than the inner head; arch peaks two thirds out.
        pts = [
            (side * (cx + hw),        0, bz + outer_dz - hw * 0.18),
            (side * (cx + hw * 0.30), 0, bz + peak_dz + hw * 0.16),
            (side * (cx - hw * 0.40), 0, bz + (peak_dz + inner_dz) * 0.5 + hw * 0.08),
            (side * (cx - hw),        0, bz + inner_dz),
        ]
        add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width,
                         cyclic=False, taper=0.55)


def _nose(frame, lm, mat_idx):
    nz = lm["nose_z"]
    hw = lm["head_rx"] * NOSE_RX
    # Bridge shadow down the near side, then the tip and both nostril wings.
    add_curve_stroke(frame, [
        (-hw * 0.30, 0, nz + hw * 1.50),
        (-hw * 0.46, 0, nz + hw * 0.55),
        (-hw * 0.34, 0, nz + hw * 0.08),
    ], mat_idx=mat_idx, line_width=6, cyclic=False, taper=0.8)
    add_curve_stroke(frame, [
        (-hw,        0, nz + hw * 0.34),
        (-hw * 0.72, 0, nz - hw * 0.12),
        ( 0.0,       0, nz - hw * 0.30),
        ( hw * 0.72, 0, nz - hw * 0.12),
        ( hw,        0, nz + hw * 0.34),
    ], mat_idx=mat_idx, line_width=9, cyclic=False, taper=0.45)


def _upper_lip_pts(mz: float, hw: float) -> list:
    return [
        (-hw,       0, mz + 0.020),
        (-hw * 0.6, 0, mz + 0.038),
        (-hw * 0.2, 0, mz + 0.018),
        ( hw * 0.2, 0, mz + 0.018),
        ( hw * 0.6, 0, mz + 0.038),
        ( hw,       0, mz + 0.020),
        ( hw * 0.7, 0, mz + 0.000),
        ( 0.0,      0, mz - 0.005),
        (-hw * 0.7, 0, mz + 0.000),
    ]


def _lower_lip_pts(mz: float, hw: float) -> list:
    return [
        (-hw,       0, mz),
        (-hw * 0.6, 0, mz - 0.018),
        ( 0.0,      0, mz - 0.030),
        ( hw * 0.6, 0, mz - 0.018),
        ( hw,       0, mz),
        ( hw * 0.5, 0, mz - 0.004),
        ( 0.0,      0, mz - 0.002),
        (-hw * 0.5, 0, mz - 0.004),
    ]


def _mouth(frame, lm, mi, shape="parted"):
    mz       = lm["mouth_z"]
    hw       = lm["head_rx"] * MOUTH_RX
    mat_out  = mi["GP.Outline"]
    mat_lip  = mi.get("GP.Lip", mat_out)
    mat_teeth = mi.get("GP.Eye.White", mat_out)

    if shape not in ("open_o", "grimace"):
        _stroke(frame, _upper_lip_pts(mz, hw), mat_lip, 3, cyclic=True)
        _stroke(frame, _lower_lip_pts(mz, hw), mat_lip, 3, cyclic=True)

    if shape in ("open_o", "smile", "grimace"):
        teeth_pts = [
            (-hw * 0.55, 0, mz + 0.006),
            ( hw * 0.55, 0, mz + 0.006),
            ( hw * 0.55, 0, mz - 0.016),
            (-hw * 0.55, 0, mz - 0.016),
        ]
        _stroke(frame, teeth_pts, mat_teeth, 2, cyclic=True)

    if shape == "closed":
        _stroke(frame, [
            (-hw, 0, mz), (0.0, 0, mz - 0.012), (hw, 0, mz),
        ], mat_out, 18, cyclic=False)

    elif shape == "parted":
        _stroke(frame, [
            (-hw * 0.75, 0, mz + 0.010),
            ( 0.0,       0, mz + 0.004),
            ( hw * 0.75, 0, mz + 0.010),
        ], mat_out, 8, cyclic=False)

    elif shape == "open_o":
        _stroke(frame, [
            (-hw * 0.65, 0, mz + 0.010),
            ( 0.0,       0, mz + 0.024),
            ( hw * 0.65, 0, mz + 0.010),
        ], mat_out, 18, cyclic=False)
        _stroke(frame, [
            (-hw * 0.65, 0, mz - 0.010),
            ( 0.0,       0, mz - 0.040),
            ( hw * 0.65, 0, mz - 0.010),
        ], mat_out, 18, cyclic=False)

    elif shape == "grimace":
        _stroke(frame, [
            (-hw,       0, mz - 0.032),
            (-hw * 0.5, 0, mz + 0.008),
            ( 0.0,      0, mz + 0.008),
            ( hw * 0.5, 0, mz + 0.008),
            ( hw,       0, mz - 0.032),
        ], mat_out, 18, cyclic=False)

    elif shape == "smile":
        _stroke(frame, [
            (-hw,       0, mz + 0.040),
            (-hw * 0.4, 0, mz + 0.010),
            ( 0.0,      0, mz),
            ( hw * 0.4, 0, mz + 0.010),
            ( hw,       0, mz + 0.040),
        ], mat_out, 18, cyclic=False)

    elif shape == "frown":
        _stroke(frame, [
            (-hw,       0, mz + 0.012),
            (-hw * 0.4, 0, mz),
            ( 0.0,      0, mz - 0.030),
            ( hw * 0.4, 0, mz),
            ( hw,       0, mz + 0.012),
        ], mat_out, 18, cyclic=False)



# ── Front-view outline ────────────────────────────────────────────────────────

def _outline_hair_bob_front(frame, lm, mat_idx):
    # Hair is the outer contour of the head, so it carries silhouette weight.
    add_curve_stroke(frame, _bob_outline_pts(lm), mat_idx=mat_idx,
                     line_width=26, cyclic=False, taper=0.0)


def _outline_front(frame, lm, mat_idx):
    # Silhouette weight hierarchy: body/limb contours heaviest, neck and
    # internal contact edges lighter, matching the reference ink treatment.
    floor = lm["floor"]
    chin, nb, nw = lm["chin_z"], lm["neck_bot"], lm["neck_hw"]

    _taper_stroke(frame, _jaw_contour_pts(lm), mat_idx, 13, cyclic=False, taper=0.30)

    for side in (-1, 1):
        _taper_stroke(frame, [
            (side * nw * 0.86, 0, chin - 0.02),
            (side * nw * 0.95, 0, (chin + nb) / 2),
            (side * nw * 1.26, 0, nb + 0.03),
        ], mat_idx, 16, cyclic=False, taper=0.45)

    _taper_stroke(frame, _torso_pts(lm), mat_idx, 30, cyclic=True, taper=0.0)

    for side in (1, -1):
        _stroke(frame, _arm_outline_pts(lm, side), mat_idx, 26, cyclic=False)
        _taper_stroke(frame, _leg_pts(lm, side), mat_idx, 28, cyclic=True, taper=0.0)

    for side in (1, -1):
        _stroke(frame, _shoe_pts(lm, side), mat_idx, 28, cyclic=True)


# ── Side-view fill helpers (X=0 plane, side camera at (6,0,z) looks at -X) ───

# ── Quarter-view helpers (XZ plane, proportions adjusted for 45° camera) ─────

# ── Per-view draw calls ───────────────────────────────────────────────────────

def _draw_front(layers, mi, lm, frame_num=FRONT_FRAME, anatomy=None):
    head_f   = new_gp_frame(layers["head"],   frame_number=frame_num)
    hair_f   = new_gp_frame(layers["hair"],   frame_number=frame_num)
    neck_f   = new_gp_frame(layers["neck"],   frame_number=frame_num)
    torso_f  = new_gp_frame(layers["torso"],  frame_number=frame_num)
    arm_l_f  = new_gp_frame(layers["arm_l"],  frame_number=frame_num)
    arm_r_f  = new_gp_frame(layers["arm_r"],  frame_number=frame_num)
    hand_l_f = new_gp_frame(layers["hand_l"], frame_number=frame_num)
    hand_r_f = new_gp_frame(layers["hand_r"], frame_number=frame_num)
    leg_l_f  = new_gp_frame(layers["leg_l"],  frame_number=frame_num)
    leg_r_f  = new_gp_frame(layers["leg_r"],  frame_number=frame_num)
    shoe_l_f = new_gp_frame(layers["shoe_l"], frame_number=frame_num)
    shoe_r_f = new_gp_frame(layers["shoe_r"], frame_number=frame_num)
    shadow_f = new_gp_frame(layers["shadow"], frame_number=frame_num)
    line_f   = new_gp_frame(layers["line"],   frame_number=frame_num)

    # Torso body fill — covers the entire front body area so the silhouette is solid.
    _fill_torso(torso_f, lm, mi["GP.Suit.Fill"])
    _fill_arm(arm_l_f, lm, mi["GP.Suit.Fill"], -1)
    _fill_arm(arm_r_f, lm, mi["GP.Suit.Fill"],  1)
    _fill_leg(leg_l_f, lm, mi["GP.Suit.Fill"], -1)
    _fill_leg(leg_r_f, lm, mi["GP.Suit.Fill"],  1)
    _fill_shoe(shoe_l_f, lm, mi["GP.Suit.Fill"], -1)
    _fill_shoe(shoe_r_f, lm, mi["GP.Suit.Fill"],  1)
    _fill_hair_bob(hair_f, lm, mi["GP.Hair"])
    _fill_head(head_f, lm, mi["GP.Skin"])
    _fill_neck(neck_f, lm, mi["GP.Skin"])
    _fill_hand(hand_l_f, lm, mi["GP.Skin"], -1)
    _fill_hand(hand_r_f, lm, mi["GP.Skin"],  1)

    _fill_skin_shadow(shadow_f, lm, mi["GP.Skin.Shadow"])
    _fill_hair_shadow(shadow_f, lm, mi["GP.Hair.Shadow"])

    # Skin highlight disabled — polygon fills render as visible angular artifacts

    _outline_front(line_f, lm, mi["GP.Outline"])
    _outline_hair_bob_front(line_f, lm, mi["GP.Outline"])

    _ana = anatomy or {}
    _brow_w = _ana.get("brow_weight", 30)
    _eye_rx = _ana.get("eye_rx")
    _eye_rz = _ana.get("eye_rz")

    if frame_num == FRONT_FRAME:
        for emotion, emo_frame in EMOTION_FRAME_MAP.items():
            spec = _EMOTION_SPECS[emotion]
            face_f = new_gp_frame(layers["face"], frame_number=emo_frame)
            _brows(face_f, lm, mi["GP.Outline"],
                   inner_dz=spec["inner_dz"], outer_dz=spec["outer_dz"],
                   line_width=spec.get("brow_weight", _brow_w),
                   arch=spec.get("brow_arch", 0.0))
            _eyes(face_f, lm, mi,
                  openness=spec["openness"], rx_sclera=_eye_rx, rz_sclera=_eye_rz)
            _nose(face_f, lm, mi["GP.Outline"])
            _mouth(face_f, lm, mi, shape=spec["mouth"])
    else:
        face_f = new_gp_frame(layers["face"], frame_number=frame_num)
        _brows(face_f, lm, mi["GP.Outline"], line_width=_brow_w)
        _eyes(face_f, lm, mi, rx_sclera=_eye_rx, rz_sclera=_eye_rz)
        _nose(face_f, lm, mi["GP.Outline"])
        _mouth(face_f, lm, mi)


# ── Entry point ───────────────────────────────────────────────────────────────

def build_humanoid_template(output_path: str, head_count: float = 5.0,
                             anatomy: dict = None) -> None:
    from pipeline.character.application.anatomy_profiles import resolve_anatomy
    if anatomy is None:
        anatomy = resolve_anatomy({"head_count": head_count})

    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP"
    gp_data = gp_obj.data
    gp_data.name = "HUM.GP"

    while len(gp_data.materials) > 0:
        gp_data.materials.pop(index=0)

    mi = {}
    for idx, entry in enumerate(_load_materials()):
        fill = hex_to_rgba(entry["fill"]) if entry["fill"] else None
        stroke = hex_to_rgba(entry["stroke"]) if entry["stroke"] else (0.0, 0.0, 0.0, 1.0)
        mat = make_gp_material(
            entry["name"],
            fill_color=fill,
            stroke_color=stroke,
            show_stroke=entry.get("show_stroke", True),
            show_fill=entry.get("show_fill", False),
        )
        gp_data.materials.append(mat)
        mi[entry["name"]] = idx

    layers = {}
    for layer_name, blend_mode, opacity in LAYERS:
        layer = new_gp_layer(gp_data, layer_name, blend_mode=blend_mode)
        layer.opacity = opacity
        layers[layer_name] = layer
    lm = compute_landmarks(anatomy)

    _draw_front(layers, mi, lm, anatomy=anatomy)
    _draw_front(layers, mi, lm, frame_num=FIELD_FRONT_FRAME, anatomy=anatomy)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_humanoid_template] Saved: {output_path}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else "library/humanoid_template.blend"
    hc = float(argv[1]) if len(argv) > 1 else 5.0
    build_humanoid_template(out, hc)
