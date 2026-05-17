import os
import sys
import math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame

HEAD_H = 1.0
HEAD_W = 0.85
TORSO_HW_S = 0.55
TORSO_HW_W = 0.45
ARM_W = 0.22
JACKET_WAIST_HW = 0.42
LEG_W = 0.28

# Segment fractions of body_h = head_count - HEAD_H
# Derived from Sasha's 6.8-head reference; correct at any head_count.
NECK_FRAC           = 0.078
TORSO_H_FRAC        = 0.310
TORSO_TO_WAIST_FRAC = 0.250
WAIST_TO_HIP_FRAC   = 0.086
HIP_TO_CROTCH_FRAC  = 0.052
THIGH_FRAC          = 0.224
SHIN_FRAC           = 0.241
ARMPIT_DROP_FRAC    = 0.069
SHOE_FRAC           = 0.038

FRONT_FRAME = 1
SIDE_FRAME = 10
QUARTER_FRAME = 20
FIELD_FRONT_FRAME = 31
FIELD_SIDE_FRAME = 40
FIELD_QUARTER_FRAME = 50

MATERIALS = [
    ("GP.Outline", None,                       (0.0, 0.0, 0.0, 1.0)),
    ("GP.Skin",    (0.769, 0.604, 0.424, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Shirt",   (0.635, 0.812, 0.996, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Suit",    (0.102, 0.204, 0.400, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Hair",    (0.239, 0.137, 0.078, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Accent",  (0.0,   1.0,   1.0,   1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Glow",    (0.0,   1.0,   1.0,   1.0), None),
]

LAYERS = [
    "fill.suit", "fill.hair", "fill.skin", "fill.accent",
    "fill.glow", "detail", "outline",
    "face.base", "face.brows", "face.eyes", "face.mouth",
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
    "Angry":    {"inner_dz": -0.18, "outer_dz":  0.10, "openness": 0.5, "mouth": "grimace"},
    "Stressed": {"inner_dz":  0.15, "outer_dz": -0.08, "openness": 1.4, "mouth": "open_o"},
    "Happy":    {"inner_dz":  0.06, "outer_dz":  0.12, "openness": 1.2, "mouth": "smile"},
    "Focused":  {"inner_dz": -0.08, "outer_dz":  0.04, "openness": 0.7, "mouth": "closed"},
    "Defeated": {"inner_dz": -0.04, "outer_dz": -0.14, "openness": 0.6, "mouth": "frown"},
}


# ── Geometry helpers ──────────────────────────────────────────────────────────

def _oval(cx, cz, rx, rz, n=16, y=0.0):
    """XZ-plane oval for front/quarter view. Points: (world_X, world_Y, world_Z)."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), y, cz + rz * math.sin(a)))
    return pts


def _oval_side(cy, cz, ry, rz, n=16, x=0.0):
    """YZ-plane oval for side view. Side camera at (6,0,z) sees Y as horiz, Z as vert."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((x, cy + ry * math.cos(a), cz + rz * math.sin(a)))
    return pts


def _stroke(frame, pts, mat_idx, lw, cyclic=True):
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=lw, cyclic=cyclic)


def compute_landmarks(head_count: float = 5.0) -> dict:
    hw = HEAD_W / 2
    body_h = head_count - HEAD_H

    top       = float(head_count)
    chin      = top - HEAD_H
    neck_bot  = chin - body_h * NECK_FRAC
    torso_bot = neck_bot - body_h * TORSO_H_FRAC

    shoulder_x = hw * 1.5
    shoulder_z = neck_bot
    armpit_z   = neck_bot - body_h * ARMPIT_DROP_FRAC
    waist_x    = hw * 0.85
    waist_z    = neck_bot - body_h * TORSO_TO_WAIST_FRAC
    hip_x      = hw * 1.10
    hip_z      = waist_z - body_h * WAIST_TO_HIP_FRAC
    crotch_x   = 0.15
    crotch_z   = hip_z - body_h * HIP_TO_CROTCH_FRAC
    knee_x     = 0.27
    knee_z     = crotch_z - body_h * THIGH_FRAC
    ankle_x    = 0.22
    ankle_z    = knee_z - body_h * SHIN_FRAC
    wrist_x    = shoulder_x * 0.92
    wrist_z    = hip_z
    elbow_x    = shoulder_x + 0.12
    elbow_z    = (armpit_z + wrist_z) / 2
    shoe_top   = body_h * SHOE_FRAC

    return {
        "top":       top,
        "chin_z":    chin,
        "neck_bot":  neck_bot,
        "torso_bot": torso_bot,
        "shoe_top":  shoe_top,
        "floor":     0.0,
        "head_cz":   chin + HEAD_H * 0.5,
        "eye_z":     chin + HEAD_H * 0.38,
        "brow_z":    chin + HEAD_H * 0.52,
        "nose_z":    chin + HEAD_H * 0.22,
        "mouth_z":   chin + HEAD_H * 0.12,
        "head_top":       (0.0,         top),
        "chin":           (0.0,         chin),
        "neck_bottom":    (0.0,         neck_bot),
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


# ── Front-view fill helpers ───────────────────────────────────────────────────

def _bob_pts(chin: float) -> list:
    return [
        (-0.06, 0, chin + 1.13),
        ( 0.08, 0, chin + 1.15),
        ( 0.24, 0, chin + 1.11),
        ( 0.44, 0, chin + 1.00),
        ( 0.60, 0, chin + 0.88),
        ( 0.64, 0, chin + 0.65),
        ( 0.62, 0, chin + 0.42),
        ( 0.56, 0, chin + 0.20),
        ( 0.40, 0, chin + 0.06),
        ( 0.18, 0, chin + 0.01),
        (-0.18, 0, chin + 0.01),
        (-0.40, 0, chin + 0.06),
        (-0.56, 0, chin + 0.20),
        (-0.62, 0, chin + 0.42),
        (-0.64, 0, chin + 0.65),
        (-0.60, 0, chin + 0.88),
        (-0.44, 0, chin + 1.00),
        (-0.24, 0, chin + 1.09),
    ]


def _fill_hair_bob(frame, lm, mat_idx):
    add_polyline_stroke(frame, _bob_pts(lm["chin_z"]), mat_idx=mat_idx, line_width=1, cyclic=True)


def _fill_head(frame, lm, mat_idx):
    chin = lm["chin_z"]
    # Face fill stops at hairline (84% of head height) — hair bob covers the crown
    face_rz = HEAD_H * 0.42
    face_cz = chin + face_rz          # centre is 42% up from chin
    _stroke(frame, _oval(0, face_cz, HEAD_W / 2, face_rz, n=20), mat_idx, 1)


def _fill_neck(frame, lm, mat_idx):
    nw = 0.09
    _stroke(frame, [
        (-nw, 0, lm["neck_bot"]), (nw, 0, lm["neck_bot"]),
        (nw, 0, lm["chin_z"]),      (-nw, 0, lm["chin_z"]),
    ], mat_idx, 1)


def _fill_hand(frame, lm, mat_idx, side: int):
    wx, wz = lm["wrist_left" if side == -1 else "wrist_right"]
    hw_hand, hh_hand = 0.07, 0.12
    n = 10
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((wx + hw_hand * math.cos(a), 0, wz - 0.06 + hh_hand * math.sin(a)))
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=1, cyclic=True)


def _fill_torso(frame, lm, mat_idx):
    top, bot = lm["neck_bot"], lm["torso_bot"]
    waist_z = lm["waist_left"][1]
    _stroke(frame, [
        (-TORSO_HW_S, 0, top),          (TORSO_HW_S, 0, top),
        ( JACKET_WAIST_HW, 0, waist_z), ( TORSO_HW_W, 0, bot),
        (-TORSO_HW_W, 0, bot),          (-JACKET_WAIST_HW, 0, waist_z),
    ], mat_idx, 1)


def _fill_shirt_front(frame, lm, mat_idx):
    neck = lm["neck_bot"]
    bot = lm["torso_bot"]
    waist_z = lm["waist_left"][1]
    _stroke(frame, [
        (-0.08, 0, neck),
        ( 0.08, 0, neck),
        ( 0.26, 0, waist_z + 0.10),
        ( 0.14, 0, bot),
        (-0.14, 0, bot),
        (-0.26, 0, waist_z + 0.10),
    ], mat_idx, 1)


def _fill_arm(frame, lm, mat_idx, side: int):
    shoulder_z = lm["neck_bot"]
    wrist_z = lm["wrist_left" if side == -1 else "wrist_right"][1]
    ix = side * (TORSO_HW_S + 0.01)
    ox = side * (TORSO_HW_S + ARM_W + 0.01)
    _stroke(frame, [
        (ix, 0, shoulder_z), (ox, 0, shoulder_z),
        (ox * 0.85, 0, wrist_z), (ix * 0.85, 0, wrist_z),
    ], mat_idx, 1)


def _fill_leg(frame, lm, mat_idx, side: int):
    top, bot = lm["torso_bot"], lm["shoe_top"]
    ix, ox = side * 0.04, side * (0.04 + LEG_W)
    _stroke(frame, [
        (ix, 0, top), (ox, 0, top),
        (ox - side * 0.03, 0, bot), (ix + side * 0.03, 0, bot),
    ], mat_idx, 1)


def _fill_shoe(frame, lm, mat_idx, side: int):
    toe  = side * (0.04 + LEG_W + 0.07)
    heel = side * (0.04 - 0.04)
    _stroke(frame, [
        (heel, 0, lm["shoe_top"]), (toe, 0, lm["shoe_top"]),
        (toe + side * 0.01, 0, lm["floor"]), (heel, 0, lm["floor"]),
    ], mat_idx, 1)


# ── Front-view face features ──────────────────────────────────────────────────

def _eyes(frame, lm, mat_idx, openness=1.0):
    ey = lm["eye_z"]
    rx, rz = 0.065, 0.035
    for ex in (-0.185, 0.185):
        _stroke(frame, _oval(ex, ey, rx, rz, n=12), mat_idx, 40)
        lid_z = ey + rz * openness
        _stroke(frame, [
            (ex - rx, 0, lid_z - rz * 0.4),
            (ex,      0, lid_z),
            (ex + rx, 0, lid_z - rz * 0.4),
        ], mat_idx, 20, cyclic=False)


def _brows(frame, lm, mat_idx, inner_dz=0.0, outer_dz=0.0):
    bz = lm["brow_z"]
    for side in (-1, 1):
        ex = side * 0.185
        mid_dz = (inner_dz + outer_dz) * 0.4
        pts = [
            (ex - side * 0.09, 0, bz + outer_dz),
            (ex,               0, bz + mid_dz),
            (ex + side * 0.09, 0, bz + inner_dz),
        ]
        add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=18, cyclic=False)


def _nose(frame, lm, mat_idx):
    nz = lm["nose_z"]
    add_polyline_stroke(frame,
        [(-0.03, 0, nz + 0.06), (0.0, 0, nz), (0.03, 0, nz + 0.06)],
        mat_idx=mat_idx, line_width=10, cyclic=False)


def _mouth(frame, lm, mat_idx, shape="parted"):
    mz = lm["mouth_z"]
    hw = 0.085

    if shape == "closed":
        _stroke(frame, [
            (-hw, 0, mz), (0.0, 0, mz - 0.010), (hw, 0, mz),
        ], mat_idx, 14, cyclic=False)

    elif shape == "parted":
        _stroke(frame, [
            (-hw, 0, mz + 0.012), (0.0, 0, mz + 0.005), (hw, 0, mz + 0.012),
        ], mat_idx, 14, cyclic=False)
        _stroke(frame, [
            (-hw * 0.8, 0, mz - 0.018), (0.0, 0, mz - 0.025), (hw * 0.8, 0, mz - 0.018),
        ], mat_idx, 10, cyclic=False)

    elif shape == "open_o":
        _stroke(frame, _oval(0, mz - 0.015, 0.055, 0.040, n=12), mat_idx, 14)

    elif shape == "grimace":
        _stroke(frame, [
            (-hw,        0, mz - 0.025),
            (-hw * 0.5,  0, mz + 0.005),
            ( 0.0,       0, mz + 0.005),
            ( hw * 0.5,  0, mz + 0.005),
            ( hw,        0, mz - 0.025),
        ], mat_idx, 16, cyclic=False)

    elif shape == "smile":
        _stroke(frame, [
            (-hw,       0, mz + 0.030),
            (-hw * 0.4, 0, mz + 0.008),
            ( 0.0,      0, mz),
            ( hw * 0.4, 0, mz + 0.008),
            ( hw,       0, mz + 0.030),
        ], mat_idx, 14, cyclic=False)
        _stroke(frame, [
            (-hw * 0.6, 0, mz - 0.012),
            ( 0.0,      0, mz - 0.022),
            ( hw * 0.6, 0, mz - 0.012),
        ], mat_idx, 10, cyclic=False)

    elif shape == "frown":
        _stroke(frame, [
            (-hw,       0, mz + 0.010),
            (-hw * 0.4, 0, mz),
            ( 0.0,      0, mz - 0.022),
            ( hw * 0.4, 0, mz),
            ( hw,       0, mz + 0.010),
        ], mat_idx, 14, cyclic=False)



# ── Front-view outline ────────────────────────────────────────────────────────

def _outline_hair_bob_front(frame, lm, mat_idx):
    _stroke(frame, _bob_pts(lm["chin_z"]), mat_idx, 22, cyclic=True)


def _outline_front(frame, lm, mat_idx):
    _stroke(frame, _oval(0, lm["head_cz"], HEAD_W / 2, HEAD_H / 2, n=24), mat_idx, 25)
    top, bot = lm["neck_bot"], lm["torso_bot"]
    waist_z = lm["waist_left"][1]
    _stroke(frame, [
        (-TORSO_HW_S, 0, top),          (TORSO_HW_S, 0, top),
        ( JACKET_WAIST_HW, 0, waist_z), ( TORSO_HW_W, 0, bot),
        (-TORSO_HW_W, 0, bot),          (-JACKET_WAIST_HW, 0, waist_z),
    ], mat_idx, 25)
    for side in (1, -1):
        wrist_z = lm["wrist_left" if side == -1 else "wrist_right"][1]
        ix = side * (TORSO_HW_S + 0.01)
        ox = side * (TORSO_HW_S + ARM_W + 0.01)
        _stroke(frame, [(ix, 0, top), (ox, 0, top),
            (ox * 0.85, 0, wrist_z), (ix * 0.85, 0, wrist_z)], mat_idx, 25)
        ix2, ox2 = side * 0.04, side * (0.04 + LEG_W)
        _stroke(frame, [
            (ix2, 0, bot), (ox2, 0, bot),
            (ox2 - side * 0.03, 0, lm["shoe_top"]),
            (ix2 + side * 0.03, 0, lm["shoe_top"]),
        ], mat_idx, 25)
        toe  = side * (0.04 + LEG_W + 0.07)
        heel = side * 0.0
        _stroke(frame, [
            (heel, 0, lm["shoe_top"]), (toe, 0, lm["shoe_top"]),
            (toe + side * 0.01, 0, lm["floor"]), (heel, 0, lm["floor"]),
        ], mat_idx, 25)
    for side in (1, -1):
        _stroke(frame, [
            (side * 0.08, 0, top),
            (side * 0.26, 0, waist_z + 0.10),
        ], mat_idx, 18, cyclic=False)


# ── Side-view fill helpers (X=0 plane, side camera at (6,0,z) looks at -X) ───

def _fill_hair_side(frame, lm, mat_idx):
    cy = lm["chin_z"] + HEAD_H * 0.72
    _stroke(frame, _oval_side(-0.08, cy, 0.42, HEAD_H * 0.42, n=20), mat_idx, 1)


def _fill_head_side(frame, lm, mat_idx):
    _stroke(frame, _oval_side(0.05, lm["head_cz"], 0.38, HEAD_H / 2, n=16), mat_idx, 1)


def _fill_neck_side(frame, lm, mat_idx):
    _stroke(frame, [
        (0, -0.09, lm["neck_bot"]), (0, 0.09, lm["neck_bot"]),
        (0, 0.09, lm["chin_z"]),    (0, -0.09, lm["chin_z"]),
    ], mat_idx, 1)


def _fill_torso_side(frame, lm, mat_idx):
    top, bot = lm["neck_bot"], lm["torso_bot"]
    # Body depth (Y): front at -0.22, back at +0.32 → 0.54 units wide
    _stroke(frame, [
        (0, -0.22, top), (0,  0.32, top),
        (0,  0.28, bot), (0, -0.18, bot),
    ], mat_idx, 1)


def _fill_arm_side(frame, lm, mat_idx):
    top = lm["neck_bot"] - 0.05
    bot = lm["torso_bot"] + 0.3
    _stroke(frame, [
        (0, -0.28, top), (0, -0.08, top),
        (0, -0.10, bot), (0, -0.30, bot),
    ], mat_idx, 1)


def _fill_leg_side(frame, lm, mat_idx):
    top, bot = lm["torso_bot"], lm["shoe_top"]
    _stroke(frame, [
        (0, -0.16, top), (0, 0.16, top),
        (0, 0.13, bot),  (0, -0.13, bot),
    ], mat_idx, 1)


def _fill_shoe_side(frame, lm, mat_idx):
    _stroke(frame, [
        (0, -0.16, lm["shoe_top"]), (0,  0.35, lm["shoe_top"]),
        (0,  0.35, lm["floor"]),    (0, -0.16, lm["floor"]),
    ], mat_idx, 1)


def _outline_side(frame, lm, mat_idx):
    _stroke(frame, _oval_side(0.05, lm["head_cz"], 0.38, HEAD_H / 2, n=16), mat_idx, 25)
    top, bot = lm["neck_bot"], lm["torso_bot"]
    _stroke(frame, [
        (0, -0.22, top), (0,  0.32, top),
        (0,  0.28, bot), (0, -0.18, bot),
    ], mat_idx, 25)
    _stroke(frame, [
        (0, -0.16, bot), (0, 0.16, bot),
        (0, 0.13, lm["shoe_top"]), (0, -0.13, lm["shoe_top"]),
    ], mat_idx, 25)
    _stroke(frame, [
        (0, -0.16, lm["shoe_top"]), (0, 0.35, lm["shoe_top"]),
        (0, 0.35, lm["floor"]),     (0, -0.16, lm["floor"]),
    ], mat_idx, 25)


# ── Quarter-view helpers (XZ plane, proportions adjusted for 45° camera) ─────

def _fill_hair_quarter(frame, lm, mat_idx):
    cy = lm["chin_z"] + HEAD_H * 0.72
    _stroke(frame, _oval(0.04, cy, HEAD_W / 2 + 0.05, HEAD_H * 0.42, n=20), mat_idx, 1)


def _fill_head_quarter(frame, lm, mat_idx):
    _stroke(frame, _oval(0.04, lm["head_cz"], HEAD_W / 2 * 0.88, HEAD_H / 2, n=16), mat_idx, 1)


def _fill_torso_quarter(frame, lm, mat_idx):
    top, bot = lm["neck_bot"], lm["torso_bot"]
    sw, ww = TORSO_HW_S * 0.9, TORSO_HW_W * 0.9
    _stroke(frame, [
        (-sw, 0, top), (sw, 0, top),
        (ww, 0, bot),  (-ww, 0, bot),
    ], mat_idx, 1)


def _fill_shirt_quarter(frame, lm, mat_idx):
    top, bot = lm["neck_bot"], lm["torso_bot"]
    _stroke(frame, [
        (-0.08, 0, top), (0.14, 0, top),
        (0.09, 0, bot),  (-0.05, 0, bot),
    ], mat_idx, 1)


def _outline_quarter(frame, lm, mat_idx):
    _stroke(frame, _oval(0.04, lm["head_cz"], HEAD_W / 2 * 0.88, HEAD_H / 2, n=16), mat_idx, 25)
    top, bot = lm["neck_bot"], lm["torso_bot"]
    sw, ww = TORSO_HW_S * 0.9, TORSO_HW_W * 0.9
    _stroke(frame, [
        (-sw, 0, top), (sw, 0, top),
        (ww, 0, bot),  (-ww, 0, bot),
    ], mat_idx, 25)
    for side in (1, -1):
        ix = side * (sw + 0.01)
        ox = side * (sw + ARM_W + 0.01)
        arm_bot = bot + 0.3
        _stroke(frame, [
            (ix, 0, top), (ox, 0, top),
            (ox * 0.97, 0, arm_bot), (ix * 0.97, 0, arm_bot),
        ], mat_idx, 25)
        ix2, ox2 = side * 0.04, side * (0.04 + LEG_W)
        _stroke(frame, [
            (ix2, 0, bot), (ox2, 0, bot),
            (ox2 - side * 0.03, 0, lm["shoe_top"]),
            (ix2 + side * 0.03, 0, lm["shoe_top"]),
        ], mat_idx, 25)


# ── Per-view draw calls ───────────────────────────────────────────────────────

def _draw_front(layers, mi, lm, frame_num=FRONT_FRAME):
    suit_f = new_gp_frame(layers["fill.suit"], frame_number=frame_num)
    _fill_torso(suit_f, lm, mi["GP.Suit"])
    _fill_shirt_front(suit_f, lm, mi["GP.Shirt"])
    for s in (1, -1):
        _fill_arm(suit_f, lm, mi["GP.Suit"], s)
        _fill_leg(suit_f, lm, mi["GP.Suit"], s)
        _fill_shoe(suit_f, lm, mi["GP.Suit"], s)

    skin_f = new_gp_frame(layers["fill.skin"], frame_number=frame_num)
    _fill_head(skin_f, lm, mi["GP.Skin"])
    _fill_neck(skin_f, lm, mi["GP.Skin"])
    for s in (1, -1):
        _fill_hand(skin_f, lm, mi["GP.Skin"], s)

    hair_f = new_gp_frame(layers["fill.hair"], frame_number=frame_num)
    _fill_hair_bob(hair_f, lm, mi["GP.Hair"])

    new_gp_frame(layers["fill.accent"], frame_number=frame_num)
    new_gp_frame(layers["fill.glow"], frame_number=frame_num)
    new_gp_frame(layers["detail"], frame_number=frame_num)

    out_f = new_gp_frame(layers["outline"], frame_number=frame_num)
    _outline_front(out_f, lm, mi["GP.Outline"])
    _outline_hair_bob_front(out_f, lm, mi["GP.Outline"])

    if frame_num == FRONT_FRAME:
        for emotion, emo_frame in EMOTION_FRAME_MAP.items():
            spec = _EMOTION_SPECS[emotion]
            _brows(new_gp_frame(layers["face.brows"], frame_number=emo_frame), lm, mi["GP.Outline"],
                   inner_dz=spec["inner_dz"], outer_dz=spec["outer_dz"])
            _eyes(new_gp_frame(layers["face.eyes"], frame_number=emo_frame), lm, mi["GP.Outline"],
                  openness=spec["openness"])
            _nose(new_gp_frame(layers["face.base"], frame_number=emo_frame), lm, mi["GP.Outline"])
            _mouth(new_gp_frame(layers["face.mouth"], frame_number=emo_frame), lm, mi["GP.Outline"],
                   shape=spec["mouth"])
    else:
        _brows(new_gp_frame(layers["face.brows"], frame_number=frame_num), lm, mi["GP.Outline"])
        _eyes(new_gp_frame(layers["face.eyes"], frame_number=frame_num), lm, mi["GP.Outline"])
        _nose(new_gp_frame(layers["face.base"], frame_number=frame_num), lm, mi["GP.Outline"])
        _mouth(new_gp_frame(layers["face.mouth"], frame_number=frame_num), lm, mi["GP.Outline"])


def _draw_side(layers, mi, lm, frame_num=SIDE_FRAME):
    suit_f = new_gp_frame(layers["fill.suit"], frame_number=frame_num)
    _fill_torso_side(suit_f, lm, mi["GP.Suit"])
    _fill_arm_side(suit_f, lm, mi["GP.Suit"])
    _fill_leg_side(suit_f, lm, mi["GP.Suit"])
    _fill_shoe_side(suit_f, lm, mi["GP.Suit"])

    skin_f = new_gp_frame(layers["fill.skin"], frame_number=frame_num)
    _fill_head_side(skin_f, lm, mi["GP.Skin"])
    _fill_neck_side(skin_f, lm, mi["GP.Skin"])

    hair_f = new_gp_frame(layers["fill.hair"], frame_number=frame_num)
    _fill_hair_side(hair_f, lm, mi["GP.Hair"])

    for lname in ("fill.accent", "fill.glow", "detail"):
        new_gp_frame(layers[lname], frame_number=frame_num)

    out_f = new_gp_frame(layers["outline"], frame_number=frame_num)
    _outline_side(out_f, lm, mi["GP.Outline"])

    for lname in ("face.base", "face.brows", "face.eyes", "face.mouth"):
        new_gp_frame(layers[lname], frame_number=frame_num)


def _draw_quarter(layers, mi, lm, frame_num=QUARTER_FRAME):
    suit_f = new_gp_frame(layers["fill.suit"], frame_number=frame_num)
    _fill_torso_quarter(suit_f, lm, mi["GP.Suit"])
    _fill_shirt_quarter(suit_f, lm, mi["GP.Shirt"])
    for s in (1, -1):
        _fill_arm(suit_f, lm, mi["GP.Suit"], s)
        _fill_leg(suit_f, lm, mi["GP.Suit"], s)
        _fill_shoe(suit_f, lm, mi["GP.Suit"], s)

    skin_f = new_gp_frame(layers["fill.skin"], frame_number=frame_num)
    _fill_head_quarter(skin_f, lm, mi["GP.Skin"])
    _fill_neck(skin_f, lm, mi["GP.Skin"])

    hair_f = new_gp_frame(layers["fill.hair"], frame_number=frame_num)
    _fill_hair_quarter(hair_f, lm, mi["GP.Hair"])

    for lname in ("fill.accent", "fill.glow", "detail"):
        new_gp_frame(layers[lname], frame_number=frame_num)

    out_f = new_gp_frame(layers["outline"], frame_number=frame_num)
    _outline_quarter(out_f, lm, mi["GP.Outline"])

    for lname in ("face.base", "face.brows", "face.eyes", "face.mouth"):
        new_gp_frame(layers[lname], frame_number=frame_num)


# ── Entry point ───────────────────────────────────────────────────────────────

def build_humanoid_template(output_path: str, head_count: float = 5.0) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP"
    gp_data = gp_obj.data
    gp_data.name = "HUM.GP"

    while len(gp_data.materials) > 0:
        gp_data.materials.pop(index=0)

    mi = {}
    for idx, (name, fill, stroke_col) in enumerate(MATERIALS):
        sc = stroke_col if stroke_col else (0.0, 0.0, 0.0, 1.0)
        mat = make_gp_material(name, fill_color=fill, stroke_color=sc)
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke_col is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mi[name] = idx

    layers = {name: new_gp_layer(gp_data, name) for name in LAYERS}
    lm = compute_landmarks(head_count)

    _draw_front(layers, mi, lm)
    _draw_side(layers, mi, lm)
    _draw_quarter(layers, mi, lm)
    _draw_front(layers, mi, lm, frame_num=FIELD_FRONT_FRAME)
    _draw_side(layers, mi, lm, frame_num=FIELD_SIDE_FRAME)
    _draw_quarter(layers, mi, lm, frame_num=FIELD_QUARTER_FRAME)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_humanoid_template] Saved: {output_path}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else "library/humanoid_template.blend"
    hc = float(argv[1]) if len(argv) > 1 else 5.0
    build_humanoid_template(out, hc)
