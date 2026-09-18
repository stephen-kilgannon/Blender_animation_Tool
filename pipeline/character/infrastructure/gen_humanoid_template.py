import os
import sys
import math
import json
import bpy
from pipeline.gp.infrastructure.gp_utils import (
    make_gp_material, add_polyline_stroke, add_curve_stroke,
    bezier_oval, bezier_oval_side, catmull_rom,
    new_gp_layer, new_gp_frame, hex_to_rgba, darken,
)
from pipeline.character.domain.body.geometry import compute_landmarks  # noqa: F401 — re-exported for callers

HEAD_H = 1.0
HEAD_W = 0.80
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

def _bob_pts(chin: float) -> list:
    # Chin-length bob that frames the face. The fill renders BEHIND the head
    # (hair layer below head), so the face oval masks the interior — only the
    # curtain framing the face and the crown above the forehead show. Curtain
    # sits well outside the face oval so hair reads clearly on both sides.
    # Points wind COUNTER-CLOCKWISE (CCW) in the XZ plane so GP v3 fills the
    # interior of the polygon; CW winding fills the exterior and creates a
    # massive inverted-fill artifact above the head.
    return [
        (-0.22, 0, chin + 0.98),   # crown left
        (-0.42, 0, chin + 0.90),   # arch drop left
        (-0.52, 0, chin + 0.72),   # temple left — MAX WIDTH
        (-0.52, 0, chin + 0.50),   # cheek left
        (-0.48, 0, chin + 0.28),   # cheek-jaw left
        (-0.42, 0, chin + 0.06),   # jaw left
        (-0.30, 0, chin),          # bob tip left (chin length)
        (-0.12, 0, chin),          # under chin left
        ( 0.12, 0, chin),          # under chin right
        ( 0.30, 0, chin),          # bob tip right
        ( 0.42, 0, chin + 0.06),   # jaw right
        ( 0.48, 0, chin + 0.28),   # cheek-jaw right
        ( 0.52, 0, chin + 0.50),   # cheek right
        ( 0.52, 0, chin + 0.72),   # temple right — MAX WIDTH
        ( 0.42, 0, chin + 0.90),   # arch drop right
        ( 0.22, 0, chin + 0.98),   # crown right
        ( 0.08, 0, chin + 1.00),   # crown right cap (flat top)
        (-0.08, 0, chin + 1.00),   # crown left cap (flat top — avoids miter spike at cyclic join)
    ]


def _fill_hair_bob(frame, lm, mat_idx):
    ctrl = _bob_pts(lm["chin_z"])
    pts = catmull_rom(ctrl + [ctrl[0]], subdivisions=8)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)


def _fill_head(frame, lm, mat_idx):
    chin = lm["chin_z"]
    face_rz = HEAD_H * 0.42
    face_cz = chin + face_rz
    pts = bezier_oval(0, face_cz, HEAD_W / 2 * 0.88, face_rz, n=200)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)


def _fill_neck(frame, lm, mat_idx):
    nw = 0.09
    ctrl = [
        (-nw * 1.1, 0, lm["chin_z"] + 0.02),
        (-nw,       0, lm["chin_z"]),
        (-nw * 0.9, 0, lm["neck_bot"] + 0.02),
        (-nw * 0.9, 0, lm["neck_bot"]),
        ( nw * 0.9, 0, lm["neck_bot"]),
        ( nw * 0.9, 0, lm["neck_bot"] + 0.02),
        ( nw,       0, lm["chin_z"]),
        ( nw * 1.1, 0, lm["chin_z"] + 0.02),
    ]
    pts = catmull_rom(ctrl + [ctrl[0]], subdivisions=12)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True, taper=0.0)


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
    # Thin cheekbone accent on the right side only — must never mask the face.
    brow_z = lm["brow_z"]
    _stroke(frame, [
        ( 0.30, 0, brow_z - 0.16),
        ( 0.40, 0, brow_z - 0.24),
        ( 0.37, 0, brow_z - 0.46),
        ( 0.30, 0, brow_z - 0.40),
    ], mat_idx, 1)


def _fill_hair_shadow(frame, lm, mat_idx):
    # Narrow hairline accent at the temples only — the previous slab filled the
    # whole forehead and masked the face.
    chin = lm["chin_z"]
    for side in (-1, 1):
        x0 = side * 0.34
        x1 = side * 0.46
        _stroke(frame, [
            (x0, 0, chin + 0.84),
            (x1, 0, chin + 0.82),
            (x1, 0, chin + 0.52),
            (x0, 0, chin + 0.56),
        ], mat_idx, 1)


def _fill_skin_highlight(frame, lm, mat_idx):
    cz = lm["eye_z"] - 0.10
    for sx in (-1, 1):
        pts = [
            (sx * 0.16, 0, cz + 0.10),
            (sx * 0.29, 0, cz + 0.04),
            (sx * 0.34, 0, cz - 0.08),
            (sx * 0.20, 0, cz - 0.04),
        ]
        add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=3, cyclic=True)


def _fill_hair_highlight(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Primary crescent: follows crown arc from left temple to right — reads as volume
    _stroke(frame, [
        (-0.32, 0, chin + 0.92),  # left temple start
        (-0.14, 0, chin + 0.99),  # left crown
        ( 0.00, 0, chin + 1.01),  # crown peak
        ( 0.20, 0, chin + 0.99),  # right crown
        ( 0.40, 0, chin + 0.94),  # right arch drop
    ], mat_idx, 18, cyclic=True)
    # Secondary: narrow accent near the part line — reads as specular pop
    _stroke(frame, [
        (-0.06, 0, chin + 0.97),
        ( 0.08, 0, chin + 0.98),
        ( 0.18, 0, chin + 0.96),
    ], mat_idx, 10, cyclic=True)


def _fill_torso(frame, lm, mat_idx):
    top       = lm["neck_bot"]
    armpit_z  = lm["armpit_left"][1]
    waist_z   = lm["waist_left"][1]
    hip_z     = lm["hip_left"][1]
    sh_neck   = lm["sh_neck"]
    arm_o     = lm["arm_o"]
    sh_peak_z = lm["sh_peak_z"]
    waist_hw  = JACKET_WAIST_HW - 0.02
    ctrl = [
        (-sh_neck, 0, top),
        (-arm_o,   0, sh_peak_z),
        (-arm_o,   0, armpit_z),
        (-waist_hw, 0, waist_z + 0.08),
        (-HIP_HW,  0, hip_z),
        ( HIP_HW,  0, hip_z),
        ( waist_hw, 0, waist_z + 0.08),
        ( arm_o,   0, armpit_z),
        ( arm_o,   0, sh_peak_z),
        ( sh_neck, 0, top),
    ]
    pts = catmull_rom(ctrl + [ctrl[0]], subdivisions=20)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=3, cyclic=True, taper=0.0)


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
    _, az = lm["armpit_left" if side == -1 else "armpit_right"]
    wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
    arm_o_b = lm["arm_o"]                    # torso_hw_s + 0.05
    aw      = lm["arm_w_anat"]               # anatomy arm_w
    ao = side * arm_o_b
    ai = side * (arm_o_b - aw)
    wo = side * (abs(wx) + 0.08)
    wi = side * (abs(wx) - 0.08)
    pts = [
        (ai, 0, az),
        (ao, 0, az),
        (wo, 0, wz + 0.05),
        (wi, 0, wz + 0.05),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=2, cyclic=True)


def _fill_leg(frame, lm, mat_idx, side: int):
    hip_z = lm["hip_left"][1]
    kx, kz = lm["knee_left" if side == -1 else "knee_right"]
    ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
    hi = side * 0.05
    ho = side * (0.05 + LEG_W)
    ki = side * (abs(kx) - 0.08)
    ko = side * (abs(kx) + 0.14)
    ai = side * (abs(ax) - 0.07)
    ao = side * (abs(ax) + 0.12)
    ctrl = [
        (hi, 0, hip_z),
        (ho, 0, hip_z),
        (ko, 0, kz),
        (ao, 0, az),
        (ai, 0, az),
        (ki, 0, kz),
    ]
    pts = catmull_rom(ctrl + [ctrl[0]], subdivisions=16)
    add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=2, cyclic=True, taper=0.0)


def _fill_shoe(frame, lm, mat_idx, side: int):
    ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
    floor = lm["floor"]

    toe_x  = side * (abs(ax) + 0.13)
    heel_x = side * (abs(ax) - 0.12)

    _stroke(frame, [
        (heel_x, 0, az),
        (heel_x, 0, floor + 0.03),
        (heel_x + side * 0.02, 0, floor),
        (toe_x - side * 0.02, 0, floor),
        (toe_x,  0, floor + 0.04),
        (toe_x,  0, az - 0.02),
    ], mat_idx, 1)

    heel_block_x = heel_x + side * 0.01
    _stroke(frame, [
        (heel_block_x,               0, az - 0.06),
        (heel_block_x + side * 0.03, 0, az - 0.06),
        (heel_block_x + side * 0.03, 0, floor),
        (heel_block_x,               0, floor),
    ], mat_idx, 1)


# ── Front-view face features ──────────────────────────────────────────────────

def _almond_pts(cx, cz, rx, rz):
    """Almond/eye shape with pointed corners — reads clearer than oval at small sizes."""
    return [
        (cx - rx,        0, cz),               # left corner
        (cx - rx * 0.55, 0, cz + rz * 0.80),  # upper left
        (cx,             0, cz + rz),           # top
        (cx + rx * 0.55, 0, cz + rz * 0.80),  # upper right
        (cx + rx,        0, cz),               # right corner
        (cx + rx * 0.45, 0, cz - rz * 0.55),  # lower right
        (cx,             0, cz - rz * 0.65),   # bottom
        (cx - rx * 0.45, 0, cz - rz * 0.55),  # lower left
    ]


def _eyes(frame, lm, mi, openness=1.0, rx_sclera=0.155, rz_sclera=0.090):
    ey = lm["eye_z"]
    rx_iris,  rz_iris  = rx_sclera * 0.72, rz_sclera * 0.78
    rx_pupil, rz_pupil = rx_sclera * 0.34, rz_sclera * 0.38
    mat_white = mi["GP.Eye.White"]
    mat_iris  = mi.get("GP.Eye.Iris", mi["GP.Eye.Pupil"])
    mat_pupil = mi["GP.Eye.Pupil"]
    mat_out   = mi["GP.Outline"]
    for ex in (-0.195, 0.195):
        _stroke(frame, _almond_pts(ex, ey, rx_sclera, rz_sclera), mat_white, 8)
        _stroke(frame, _almond_pts(ex, ey, rx_iris, rz_iris), mat_iris, 4)
        _stroke(frame, bezier_oval(ex, ey, rx_pupil, rz_pupil, n=24), mat_pupil, 3)
        cl_x = ex + rx_sclera * 0.28
        cl_z = ey + rz_sclera * 0.52
        add_polyline_stroke(frame, bezier_oval(cl_x, cl_z, rx_sclera * 0.18, rz_sclera * 0.22, n=12),
                            mat_idx=mat_white, line_width=2, cyclic=True)
        h = rz_sclera * openness
        _stroke(frame, [
            (ex - rx_sclera,        0, ey),
            (ex - rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex,                    0, ey + h),
            (ex + rx_sclera * 0.30, 0, ey + h * 0.95),
            (ex + rx_sclera,        0, ey),
        ], mat_out, 16, cyclic=False)
        _stroke(frame, [
            (ex - rx_sclera,        0, ey),
            (ex - rx_sclera * 0.30, 0, ey - rz_sclera * 0.28),
            (ex,                    0, ey - rz_sclera * 0.38),
            (ex + rx_sclera * 0.30, 0, ey - rz_sclera * 0.28),
            (ex + rx_sclera,        0, ey),
        ], mat_out, 7, cyclic=False)


def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0, line_width=22, arch=0.0):
    bz = lm["brow_z"]
    for side in (-1, 1):
        ex = side * 0.185
        peak_dz = (inner_dz + outer_dz) * 0.4 + arch
        pts = [
            (ex - side * 0.12, 0, bz + outer_dz),
            (ex - side * 0.04, 0, bz + (outer_dz + peak_dz) * 0.5),
            (ex,               0, bz + peak_dz),
            (ex + side * 0.07, 0, bz + (peak_dz + inner_dz) * 0.5),
            (ex + side * 0.11, 0, bz + inner_dz),
        ]
        add_curve_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width,
                         cyclic=False, taper=0.8)


def _nose(frame, lm, mat_idx):
    nz = lm["nose_z"]
    add_polyline_stroke(frame,
        [(0.0, 0, nz + 0.12), (0.0, 0, nz + 0.02)],
        mat_idx=mat_idx, line_width=15, cyclic=False)
    add_polyline_stroke(frame,
        [(-0.07, 0, nz + 0.05), (-0.03, 0, nz), (0.03, 0, nz), (0.07, 0, nz + 0.05)],
        mat_idx=mat_idx, line_width=10, cyclic=False)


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
    hw       = 0.145
    mat_out  = mi["GP.Outline"]
    mat_lip  = mi.get("GP.Lip", mat_out)
    mat_teeth = mi.get("GP.Eye.White", mat_out)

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
        _stroke(frame, _upper_lip_pts(mz, hw), mat_out, 10, cyclic=True)
        _stroke(frame, _lower_lip_pts(mz, hw), mat_out, 10, cyclic=True)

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
    pts = _bob_pts(lm["chin_z"])
    # Trace the full outer hair silhouette (crown → temple → chin → temple → crown).
    _stroke(frame, pts, mat_idx, 8, cyclic=True)


def _outline_front(frame, lm, mat_idx):
    _taper_stroke(frame, bezier_oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=200), mat_idx, 25, cyclic=True, taper=0.0)

    top = lm["neck_bot"]
    waist_x  = abs(lm["waist_left"][0])
    waist_z  = lm["waist_left"][1]
    hip_z = lm["hip_left"][1]
    floor = lm["floor"]
    armpit_z = lm["armpit_left"][1]

    arm_o     = lm["arm_o"]
    sh_neck   = lm["sh_neck"]
    sh_peak_z = lm["sh_peak_z"]

    body_pts = catmull_rom([
        (-sh_neck,         0, top),
        (-arm_o,           0, sh_peak_z),
        (-arm_o,           0, armpit_z),
        (-waist_x,         0, waist_z + 0.08),
        (-HIP_HW,          0, hip_z),
        ( HIP_HW,          0, hip_z),
        ( waist_x,         0, waist_z + 0.08),
        ( arm_o,           0, armpit_z),
        ( arm_o,           0, sh_peak_z),
        ( sh_neck,         0, top),
    ], subdivisions=12)
    _taper_stroke(frame, body_pts, mat_idx, 30, cyclic=False, taper=0.6)

    arm_o_b = arm_o
    for side in (1, -1):
        _, az = lm["armpit_left" if side == -1 else "armpit_right"]
        ex, ez = lm["elbow_left" if side == -1 else "elbow_right"]
        wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
        ao = side * arm_o_b
        ai = side * (arm_o_b - 0.18)
        ei = side * (abs(ex) - 0.10)
        eo = side * (abs(ex) + 0.10)
        wi = side * (abs(wx) - 0.08)
        wo = side * (abs(wx) + 0.08)
        # Wrist cap only. Outer edge covered by body_pts; inner edge covered by arm fills.
        # Removing the inner stroke eliminates the concave notch visible in silhouettes.
        _taper_stroke(frame, [(wi, 0, wz + 0.05), (wo, 0, wz + 0.05)],
                      mat_idx, 14, cyclic=False, taper=0.5)

    # Legs
    for side in (1, -1):
        kx, kz = lm["knee_left" if side == -1 else "knee_right"]
        ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
        hi = side * 0.05
        ho = side * (0.05 + LEG_W)
        ki = side * (abs(kx) - 0.08)
        ko = side * (abs(kx) + 0.14)
        ai = side * (abs(ax) - 0.07)
        ao = side * (abs(ax) + 0.12)
        leg_pts = catmull_rom([
            (hi, 0, hip_z), (ho, 0, hip_z),
            (ko, 0, kz), (ao, 0, az),
            (ai, 0, az), (ki, 0, kz),
        ], subdivisions=12)
        _taper_stroke(frame, leg_pts, mat_idx, 28, cyclic=False, taper=0.6)

    # Shoes — pump with heel block
    for side in (1, -1):
        ax, az = lm["ankle_left" if side == -1 else "ankle_right"]
        toe_x  = side * (abs(ax) + 0.13)
        heel_x = side * (abs(ax) - 0.12)
        heel_block_x = heel_x + side * 0.01
        _taper_stroke(frame, [
            (heel_x, 0, az), (heel_x, 0, floor + 0.03),
            (heel_x + side * 0.02, 0, floor),
            (toe_x - side * 0.02, 0, floor),
            (toe_x, 0, floor + 0.04), (toe_x, 0, az - 0.02),
        ], mat_idx, 28, cyclic=False, taper=0.5)
        _taper_stroke(frame, [
            (heel_block_x, 0, az - 0.06),
            (heel_block_x + side * 0.03, 0, az - 0.06),
            (heel_block_x + side * 0.03, 0, floor),
            (heel_block_x, 0, floor),
        ], mat_idx, 22, cyclic=False, taper=0.4)

    for side in (1, -1):
        _stroke(frame, [
            (side * 0.08, 0, top),
            (side * 0.26, 0, waist_z + 0.10),
        ], mat_idx, 18, cyclic=False)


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

    if "GP.Skin.Highlight" in mi:
        _fill_skin_highlight(shadow_f, lm, mi["GP.Skin.Highlight"])

    _outline_front(line_f, lm, mi["GP.Outline"])
    _outline_hair_bob_front(line_f, lm, mi["GP.Outline"])

    _ana = anatomy or {}
    _brow_w = _ana.get("brow_weight", 30)
    _eye_rx = _ana.get("eye_rx", 0.155)
    _eye_rz = _ana.get("eye_rz", 0.090)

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
    _eye_rx = _ana.get("eye_rx", 0.155)
    _eye_rz = _ana.get("eye_rz", 0.090)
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
