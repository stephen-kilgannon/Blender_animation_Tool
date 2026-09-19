import os
import sys
import math
import json
import bpy
from pipeline.gp.infrastructure.gp_utils import (
    make_gp_material, add_polyline_stroke, add_curve_stroke,
    bezier_oval, bezier_oval_side, catmull_rom, catmull_rom_closed,
    new_gp_layer, new_gp_frame, hex_to_rgba, darken,
)
from pipeline.character.domain.body.geometry import compute_landmarks  # noqa: F401 — re-exported for callers

HEAD_H = 1.0
HEAD_W = 0.80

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
LEG_W = 0.38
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
SIDE_FRAME = 10
QUARTER_FRAME = 20
FIELD_FRONT_FRAME = 31
FIELD_SIDE_FRAME = 40
FIELD_QUARTER_FRAME = 50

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


def _fill_suit_shadow_side(frame, lm, mat_idx):
    top = lm["neck_bot"]
    bot = lm["hip_left"][1]
    waist_z = lm["waist_left"][1]
    sh_peak_z = top - 0.18
    armpit_z = lm["armpit_left"][1]
    # Front face nearly vertical; shadow shows on chest bulge only
    _stroke(frame, [
        (0, -0.17, top),
        (0, -0.20, sh_peak_z),
        (0, -0.20, armpit_z),
        (0, -0.17, waist_z),
        (0, -0.16, bot),
        (0, -0.06, bot),
        (0, -0.06, top),
    ], mat_idx, 1)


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

def _fill_hair_side(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Bob side: front sweep stops at ear level so nose/cheek face is visible
    _stroke(frame, [
        (0, -0.42, chin + HEAD_H * 0.84),   # front at temple
        (0, -0.10, chin + HEAD_H * 1.04),   # crown top
        (0,  0.16, chin + HEAD_H * 1.06),   # back crown
        (0,  0.50, chin + HEAD_H * 0.92),   # back upper
        (0,  0.56, chin + HEAD_H * 0.68),   # back max volume
        (0,  0.54, chin + HEAD_H * 0.44),   # back lower
        (0,  0.44, chin + HEAD_H * 0.18),   # back bob hang
        (0,  0.24, chin - 0.08),            # bob tail
        (0,  0.04, chin - 0.12),            # chin bottom
        (0, -0.18, chin - 0.10),            # chin front
        (0, -0.34, chin + HEAD_H * 0.10),   # front — stops at cheekbone level
        (0, -0.46, chin + HEAD_H * 0.52),   # front mid (ear level)
        (0, -0.44, chin + HEAD_H * 0.76),   # front upper (temple merge)
    ], mat_idx, 1)


def _outline_hair_side(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Crown arc: front temple → crown → back
    _stroke(frame, [
        (0, -0.48, chin + HEAD_H * 0.70),
        (0, -0.34, chin + HEAD_H * 0.88),
        (0, -0.10, chin + HEAD_H * 1.04),
        (0,  0.16, chin + HEAD_H * 1.06),
        (0,  0.50, chin + HEAD_H * 0.92),
        (0,  0.56, chin + HEAD_H * 0.68),
    ], mat_idx, 22, cyclic=False)
    # Back hang arc and front sweep — stops at cheekbone to expose nose/cheek
    _stroke(frame, [
        (0,  0.54, chin + HEAD_H * 0.44),
        (0,  0.44, chin + HEAD_H * 0.18),
        (0,  0.24, chin - 0.08),
        (0,  0.04, chin - 0.12),
        (0, -0.18, chin - 0.10),
        (0, -0.34, chin + HEAD_H * 0.10),
        (0, -0.46, chin + HEAD_H * 0.52),
        (0, -0.44, chin + HEAD_H * 0.76),
    ], mat_idx, 22, cyclic=False)


def _face_profile_side(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Face profile — nose protrudes 0.32 units beyond face oval (clearly visible at render scale)
    # Face oval front edge ≈ -0.33 at equator
    _stroke(frame, [
        (0, -0.30, chin + HEAD_H * 0.84),
        (0, -0.40, chin + HEAD_H * 0.64),
        (0, -0.36, chin + HEAD_H * 0.50),
        (0, -0.52, chin + HEAD_H * 0.26),   # nose tip
        (0, -0.38, chin + HEAD_H * 0.16),
        (0, -0.42, chin + HEAD_H * 0.10),   # lips
        (0, -0.32, chin + HEAD_H * 0.02),
    ], mat_idx, 40, cyclic=False)


def _fill_head_side(frame, lm, mat_idx):
    _stroke(frame, bezier_oval_side(0.05, lm["head_cz"], 0.38, HEAD_H / 2, n=200), mat_idx, 1)


def _fill_neck_side(frame, lm, mat_idx):
    _stroke(frame, [
        (0, -0.12, lm["neck_bot"]), (0, 0.12, lm["neck_bot"]),
        (0,  0.12, lm["chin_z"]),   (0, -0.12, lm["chin_z"]),
    ], mat_idx, 1)


def _fill_shirt_collar_side(frame, lm, mat_idx):
    neck_bot = lm["neck_bot"]
    _stroke(frame, [
        (0, -0.12, neck_bot + 0.16),
        (0,  0.06, neck_bot + 0.16),
        (0,  0.06, neck_bot),
        (0, -0.12, neck_bot),
    ], mat_idx, 1)


def _fill_torso_side(frame, lm, mat_idx):
    top = lm["neck_bot"] + 0.20  # extend into collar region to close gap at neck/chest junction
    hip_z = lm["hip_left"][1]
    # Simple convex rectangle — guarantees solid fill in GP v3 for reliable silhouette.
    # The detailed jacket silhouette shape is provided by _outline_side.
    _stroke(frame, [
        (0, -0.30, top),
        (0,  0.35, top),
        (0,  0.35, hip_z),
        (0, -0.30, hip_z),
    ], mat_idx, 1)


def _fill_arm_side(frame, lm, mat_idx):
    pass  # arm hidden behind torso in side view; only sleeve inner-edge outline shown


def _fill_leg_side(frame, lm, mat_idx):
    top = lm["hip_left"][1]
    bot = lm["shoe_top"]
    _stroke(frame, [
        (0, -0.24, top), (0, 0.35, top),
        (0,  0.27, bot), (0, -0.21, bot),
    ], mat_idx, 1)


def _fill_shoe_side(frame, lm, mat_idx):
    floor = lm["floor"]
    top = lm["shoe_top"]
    _stroke(frame, [
        (0, -0.21, top),
        (0,  0.27, top),
        (0,  0.27, floor + 0.14),
        (0,  0.33, floor + 0.12),
        (0,  0.33, floor),
        (0,  0.09, floor),
        (0, -0.42, floor + 0.02),
        (0, -0.45, floor + 0.07),
        (0, -0.27, top - 0.03),
    ], mat_idx, 1)


def _fill_arm_quarter(frame, lm, mat_idx, side):
    _, az = lm["armpit_left" if side == -1 else "armpit_right"]
    ex, ez = lm["elbow_left" if side == -1 else "elbow_right"]
    wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
    sh_peak_z = lm["sh_peak_z"]
    arm_o_b = lm["arm_o"]
    aw      = lm["arm_w_anat"]
    ao = side * arm_o_b
    ai = side * (arm_o_b - aw)
    ei = side * (abs(ex) - 0.10)
    eo = side * (abs(ex) + 0.10)
    wi = side * (abs(wx) - 0.08)
    wo = side * (abs(wx) + 0.08)
    # Extend upward to sh_peak_z to cover the shoulder cap area and eliminate
    # the bracket gap between body outline and arm fill in front silhouette.
    _stroke(frame, [
        (ai, 0, sh_peak_z),
        (ao, 0, sh_peak_z),
        (ao, 0, az),
        (eo, 0, ez),
        (wo, 0, wz + 0.05),
        (wi, 0, wz + 0.05),
        (ei, 0, ez),
        (ai, 0, az),
    ], mat_idx, 1)


def _fill_leg_quarter(frame, lm, mat_idx, side):
    hip_z = lm["hip_left"][1]
    ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
    kx, kz = lm["knee_left" if side == -1 else "knee_right"]
    hi = side * 0.05
    ho = side * (0.05 + LEG_W)
    ki = side * (abs(kx) - 0.08)
    ko = side * (abs(kx) + 0.14)
    ai = side * (abs(ax) - 0.07)
    ao = side * (abs(ax) + 0.12)
    _stroke(frame, [
        (hi, 0, hip_z),
        (ho, 0, hip_z),
        (ko, 0, kz),
        (ao, 0, az),
        (ai, 0, az),
        (ki, 0, kz),
    ], mat_idx, 1)


def _fill_shoe_quarter(frame, lm, mat_idx, side):
    ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
    floor = lm["floor"]
    toe_x  = side * (abs(ax) + 0.13)
    heel_x = side * (abs(ax) - 0.12)
    _stroke(frame, [
        (heel_x, 0, az),
        (toe_x,  0, az),
        (toe_x,  0, floor),
        (heel_x, 0, floor),
    ], mat_idx, 1)


def _outline_side(frame, lm, mat_idx):
    _stroke(frame, bezier_oval_side(0.05, lm["head_cz"], 0.38, HEAD_H / 2, n=200), mat_idx, 25)
    # Neck — widened to match fills
    _stroke(frame, [
        (0, -0.15, lm["neck_bot"]), (0, 0.15, lm["neck_bot"]),
        (0,  0.15, lm["chin_z"]),   (0, -0.15, lm["chin_z"]),
    ], mat_idx, 18)
    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    floor = lm["floor"]
    shoe_top = lm["shoe_top"]
    armpit_z = lm["armpit_left"][1]
    sh_peak_z = top - 0.18
    # Body outline — Y values ~1.5× wider to match fills
    _stroke(frame, [
        (0, -0.26, top),
        (0, -0.30, sh_peak_z),
        (0, -0.30, armpit_z),
        (0, -0.26, waist_z),
        (0, -0.24, hip_z),
        (0,  0.35, hip_z),
        (0,  0.32, waist_z),
        (0,  0.35, armpit_z),
        (0,  0.35, sh_peak_z),
        (0,  0.22, top),
    ], mat_idx, 25)
    # Legs — top values match jacket hip exactly to avoid shelf
    _stroke(frame, [
        (0, -0.24, hip_z), (0, 0.35, hip_z),
        (0,  0.27, shoe_top), (0, -0.21, shoe_top),
    ], mat_idx, 25)
    # Shoe — heeled pump
    _stroke(frame, [
        (0, -0.21, shoe_top),
        (0,  0.27, shoe_top),
        (0,  0.27, floor + 0.14),
        (0,  0.33, floor + 0.12),
        (0,  0.33, floor),
        (0,  0.09, floor),
        (0, -0.42, floor + 0.02),
        (0, -0.45, floor + 0.07),
        (0, -0.27, shoe_top - 0.03),
    ], mat_idx, 25)


# ── Quarter-view helpers (XZ plane, proportions adjusted for 45° camera) ─────

def _hair_quarter_pts(chin: float) -> list:
    # Quarter view (45° camera at azimuth 45°, looking toward origin).
    # screen_x = (world_x + world_y) / sqrt(2).
    # Head oval left edge ≈ screen_x -0.249 at equator.
    # Far-side edge: from (-0.62, 0.10) at chin to (-0.65, 0.16) at crown —
    # projects to screen_x -0.368 to -0.347, clearing the skull left edge at
    # every height so hair shows as a visible dark fringe.
    return [
        ( 0.02, -0.08, chin + HEAD_H * 1.06),
        ( 0.36, -0.04, chin + HEAD_H * 1.04),
        ( 0.52,  0.00, chin + HEAD_H * 1.00),
        ( 0.60,  0.00, chin + HEAD_H * 0.90),
        ( 0.65,  0.02, chin + HEAD_H * 0.78),
        ( 0.62,  0.04, chin + HEAD_H * 0.58),
        ( 0.56,  0.04, chin + HEAD_H * 0.36),
        ( 0.46,  0.03, chin + HEAD_H * 0.14),
        ( 0.32,  0.02, chin + 0.00),
        ( 0.10,  0.02, chin - 0.06),
        (-0.62,  0.10, chin - 0.06),
        (-0.65,  0.16, chin + HEAD_H * 1.00),
        (-0.30,  0.22, chin + HEAD_H * 1.06),
        ( 0.00,  0.14, chin + HEAD_H * 1.08),
    ]


def _fill_hair_quarter(frame, lm, mat_idx):
    _stroke(frame, _hair_quarter_pts(lm["chin_z"]), mat_idx, 1)


def _fill_hair_crown_cap_quarter(frame, lm, mat_idx):
    # Hair cap in the line layer (renders above skin) covering the skull top
    # as seen from the 45° quarter camera.  ht is set 30% down from head apex
    # so the cap covers the full visible crown area, not just the very tip.
    chin = lm["chin_z"]
    ht  = chin + HEAD_H * 0.70   # 70% up head — covers camera-visible crown
    cap = chin + HEAD_H * 1.14   # above head oval apex

    _stroke(frame, [
        ( 0.54, -0.06, cap),
        ( 0.60,  0.00, ht),
        ( 0.00,  0.20, ht),
        (-0.64,  0.10, ht),
        (-0.64,  0.10, cap),
        ( 0.00,  0.18, cap),
    ], mat_idx, 1)

    # Far-side skull panel
    _stroke(frame, [
        (-0.64,  0.10, chin + HEAD_H * 0.35),
        (-0.40,  0.08, chin + HEAD_H * 0.35),
        (-0.10,  0.05, ht),
        (-0.64,  0.10, ht),
    ], mat_idx, 1)


def _outline_hair_quarter(frame, lm, mat_idx):
    _stroke(frame, _hair_quarter_pts(lm["chin_z"]), mat_idx, 25, cyclic=True)


def _fill_head_quarter(frame, lm, mat_idx):
    _stroke(frame, bezier_oval(0.04, lm["head_cz"], HEAD_W / 2 * 0.88, HEAD_H / 2, n=200), mat_idx, 1)


def _fill_torso_quarter(frame, lm, mat_idx):
    top = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    armpit_z = lm["armpit_left"][1]

    arm_o     = lm["arm_o"]
    sh_neck   = lm["sh_neck"]
    sh_peak_z = lm["sh_peak_z"]
    _stroke(frame, [
        (-sh_neck,  0, top),
        (-arm_o,    0, sh_peak_z),
        (-arm_o,    0, armpit_z),
        (-JACKET_WAIST_HW, 0, waist_z + 0.08),
        (-HIP_HW,   0, hip_z),
        ( HIP_HW,   0, hip_z),
        ( JACKET_WAIST_HW, 0, waist_z + 0.08),
        ( arm_o,    0, armpit_z),
        ( arm_o,    0, sh_peak_z),
        ( sh_neck,  0, top),
    ], mat_idx, 1)


def _fill_shirt_quarter(frame, lm, mat_idx):
    top, bot = lm["neck_bot"], lm["torso_bot"]
    _stroke(frame, [
        (-0.08, 0, top), (0.14, 0, top),
        (0.09, 0, bot),  (-0.05, 0, bot),
    ], mat_idx, 1)


def _outline_quarter(frame, lm, mat_idx):
    _stroke(frame, bezier_oval(0.04, lm["head_cz"], HEAD_W / 2 * 0.88, HEAD_H / 2, n=200), mat_idx, 25)
    top = lm["neck_bot"]
    waist_x  = abs(lm["waist_left"][0])
    waist_z  = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    floor = lm["floor"]
    armpit_z = lm["armpit_left"][1]

    arm_o     = lm["arm_o"]
    sh_neck   = lm["sh_neck"]
    sh_peak_z = lm["sh_peak_z"]

    _stroke(frame, [
        (-sh_neck,  0, top),
        (-arm_o,    0, sh_peak_z),
        (-arm_o,    0, armpit_z),
        (-waist_x,  0, waist_z + 0.08),
        (-HIP_HW,   0, hip_z),
        ( HIP_HW,   0, hip_z),
        ( waist_x,  0, waist_z + 0.08),
        ( arm_o,    0, armpit_z),
        ( arm_o,    0, sh_peak_z),
        ( sh_neck,  0, top),
    ], mat_idx, 25)

    for side in (1, -1):
        wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
        wi = side * (abs(wx) - 0.08)
        wo = side * (abs(wx) + 0.08)
        # Arm bracket stroke removed — creates visible bracket shapes in silhouette.
        # Arm fills (_fill_arm_quarter) cover the arm area; wrist cap closes the bottom.
        _taper_stroke(frame, [(wi, 0, wz + 0.05), (wo, 0, wz + 0.05)],
                      mat_idx, 14, cyclic=False, taper=0.5)

        kx, kz = lm["knee_left" if side == -1 else "knee_right"]
        ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
        hi = side * 0.05
        ho = side * (0.05 + LEG_W)
        ki = side * (abs(kx) - 0.08)
        ko = side * (abs(kx) + 0.14)
        ai = side * (abs(ax) - 0.07)
        ao = side * (abs(ax) + 0.12)
        _stroke(frame, [
            (hi, 0, hip_z), (ho, 0, hip_z),
            (ko, 0, kz), (ao, 0, az),
            (ai, 0, az), (ki, 0, kz),
        ], mat_idx, 25)

        toe_x  = side * (abs(ax) + 0.13)
        heel_x = side * (abs(ax) - 0.12)
        heel_bx = heel_x + side * 0.01
        _stroke(frame, [
            (heel_x, 0, az), (heel_x, 0, floor + 0.03),
            (heel_x + side * 0.02, 0, floor),
            (toe_x - side * 0.02, 0, floor),
            (toe_x, 0, floor + 0.04), (toe_x, 0, az - 0.02),
        ], mat_idx, 25)
        _stroke(frame, [
            (heel_bx, 0, az - 0.06),
            (heel_bx + side * 0.03, 0, az - 0.06),
            (heel_bx + side * 0.03, 0, floor),
            (heel_bx, 0, floor),
        ], mat_idx, 22)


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


def _draw_side(layers, mi, lm, frame_num=SIDE_FRAME):
    head_f   = new_gp_frame(layers["head"],   frame_number=frame_num)
    hair_f   = new_gp_frame(layers["hair"],   frame_number=frame_num)
    neck_f   = new_gp_frame(layers["neck"],   frame_number=frame_num)
    torso_f  = new_gp_frame(layers["torso"],  frame_number=frame_num)
    arm_l_f  = new_gp_frame(layers["arm_l"],  frame_number=frame_num)
    leg_l_f  = new_gp_frame(layers["leg_l"],  frame_number=frame_num)
    shoe_l_f = new_gp_frame(layers["shoe_l"], frame_number=frame_num)
    shadow_f = new_gp_frame(layers["shadow"], frame_number=frame_num)
    line_f   = new_gp_frame(layers["line"],   frame_number=frame_num)
    face_f   = new_gp_frame(layers["face"],   frame_number=frame_num)

    _fill_torso_side(torso_f, lm, mi["GP.Suit.Fill"])
    _fill_arm_side(arm_l_f, lm, mi["GP.Suit.Fill"])
    _fill_leg_side(leg_l_f, lm, mi["GP.Suit.Fill"])
    _fill_shoe_side(shoe_l_f, lm, mi["GP.Suit.Fill"])
    _fill_head_side(head_f, lm, mi["GP.Skin"])
    _fill_neck_side(neck_f, lm, mi["GP.Skin"])
    _fill_hair_side(hair_f, lm, mi["GP.Hair"])
    _fill_shirt_collar_side(torso_f, lm, mi["GP.Shirt"])

    _fill_suit_shadow_side(shadow_f, lm, mi["GP.Suit.Shadow"])

    _outline_side(line_f, lm, mi["GP.Outline"])
    _outline_hair_side(line_f, lm, mi["GP.Outline"])

    _face_profile_side(face_f, lm, mi["GP.Outline"])


def _draw_quarter(layers, mi, lm, frame_num=QUARTER_FRAME, anatomy=None):
    head_f   = new_gp_frame(layers["head"],   frame_number=frame_num)
    hair_f   = new_gp_frame(layers["hair"],   frame_number=frame_num)
    neck_f   = new_gp_frame(layers["neck"],   frame_number=frame_num)
    torso_f  = new_gp_frame(layers["torso"],  frame_number=frame_num)
    arm_l_f  = new_gp_frame(layers["arm_l"],  frame_number=frame_num)
    arm_r_f  = new_gp_frame(layers["arm_r"],  frame_number=frame_num)
    leg_l_f  = new_gp_frame(layers["leg_l"],  frame_number=frame_num)
    leg_r_f  = new_gp_frame(layers["leg_r"],  frame_number=frame_num)
    shoe_l_f = new_gp_frame(layers["shoe_l"], frame_number=frame_num)
    shoe_r_f = new_gp_frame(layers["shoe_r"], frame_number=frame_num)
    shadow_f = new_gp_frame(layers["shadow"], frame_number=frame_num)
    line_f   = new_gp_frame(layers["line"],   frame_number=frame_num)
    face_f   = new_gp_frame(layers["face"],   frame_number=frame_num)

    _fill_torso_quarter(torso_f, lm, mi["GP.Suit.Fill"])
    _fill_shirt_quarter(torso_f, lm, mi["GP.Shirt"])
    _fill_hair_quarter(hair_f, lm, mi["GP.Hair"])
    _fill_head_quarter(head_f, lm, mi["GP.Skin"])
    _fill_arm_quarter(arm_l_f, lm, mi["GP.Suit.Fill"], -1)
    _fill_arm_quarter(arm_r_f, lm, mi["GP.Suit.Fill"],  1)
    _fill_leg_quarter(leg_l_f, lm, mi["GP.Suit.Fill"], -1)
    _fill_leg_quarter(leg_r_f, lm, mi["GP.Suit.Fill"],  1)
    _fill_shoe_quarter(shoe_l_f, lm, mi["GP.Suit.Fill"], -1)
    _fill_shoe_quarter(shoe_r_f, lm, mi["GP.Suit.Fill"],  1)
    _fill_neck(neck_f, lm, mi["GP.Skin"])

    _outline_quarter(line_f, lm, mi["GP.Outline"])
    _outline_hair_quarter(line_f, lm, mi["GP.Outline"])
    _fill_hair_crown_cap_quarter(line_f, lm, mi["GP.Hair"])

    _ana = anatomy or {}
    _brow_w = _ana.get("brow_weight", 30)
    _eye_rx = _ana.get("eye_rx")
    _eye_rz = _ana.get("eye_rz")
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
    _draw_side(layers, mi, lm)
    _draw_quarter(layers, mi, lm, anatomy=anatomy)
    _draw_front(layers, mi, lm, frame_num=FIELD_FRONT_FRAME, anatomy=anatomy)
    _draw_side(layers, mi, lm, frame_num=FIELD_SIDE_FRAME)
    _draw_quarter(layers, mi, lm, frame_num=FIELD_QUARTER_FRAME, anatomy=anatomy)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_humanoid_template] Saved: {output_path}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else "library/humanoid_template.blend"
    hc = float(argv[1]) if len(argv) > 1 else 5.0
    build_humanoid_template(out, hc)
