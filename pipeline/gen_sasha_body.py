import bpy
import math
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
    hw = HEAD_W / 2

    head_top_z = head_count
    chin_z     = head_top_z - 1.0
    neck_bot_z = chin_z - 0.45

    shoulder_x = hw * 1.5
    shoulder_z = neck_bot_z
    armpit_z   = shoulder_z - 0.40

    waist_x = hw * 0.85
    waist_z = neck_bot_z - 1.45

    hip_x = hw * 1.10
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


def _oval_points(cx: float, cz: float, rx: float, rz: float,
                 n: int = 8, depth: float = 0.0) -> list:
    pts = []
    for i in range(n):
        angle = 2 * math.pi * i / n
        x = cx + rx * math.cos(angle)
        z = cz + rz * math.sin(angle)
        pts.append((x, depth, z))
    return pts


def _add_head_oval(frame, lm: dict, mat_idx: int, line_width: int = 25) -> None:
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    cz = (ht + ch) / 2
    pts = _oval_points(cx=0.0, cz=cz, rx=lm["head_rx"], rz=lm["head_rz"], n=8)
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_neck(frame, lm: dict, mat_idx: int, line_width: int = 25) -> None:
    _, chin_z = lm["chin"]
    _, neck_z = lm["neck_bottom"]
    pts = [
        (-0.12, 0.0, chin_z),
        ( 0.12, 0.0, chin_z),
        ( 0.20, 0.0, neck_z),
        (-0.20, 0.0, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_body_contour(frame, lm: dict, mat_idx: int, line_width: int = 25) -> None:
    _, neck_z   = lm["neck_bottom"]
    sr_x, sr_z = lm["shoulder_right"]
    ar_x, ar_z = lm["armpit_right"]
    wr_x, wr_z = lm["waist_right"]
    hr_x, hr_z = lm["hip_right"]
    cr_x, cr_z = lm["crotch_right"]
    cl_x, cl_z = lm["crotch_left"]
    hl_x, hl_z = lm["hip_left"]
    wl_x, wl_z = lm["waist_left"]
    al_x, al_z = lm["armpit_left"]
    sl_x, sl_z = lm["shoulder_left"]

    neck_in = 0.20
    pts = [
        ( neck_in, 0.0, neck_z),
        ( sr_x,    0.0, sr_z),
        ( ar_x,    0.0, ar_z),
        ( wr_x,    0.0, wr_z),
        ( hr_x,    0.0, hr_z),
        ( cr_x,    0.0, cr_z),
        ( cl_x,    0.0, cl_z),
        ( hl_x,    0.0, hl_z),
        ( wl_x,    0.0, wl_z),
        ( al_x,    0.0, al_z),
        ( sl_x,    0.0, sl_z),
        (-neck_in, 0.0, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_arm(frame, lm: dict, mat_idx: int, line_width: int = 25, side: str = "left") -> None:
    sx, sz = lm[f"shoulder_{side}"]
    ex, ez = lm[f"elbow_{side}"]
    wx, wz = lm[f"wrist_{side}"]
    ax, az = lm[f"armpit_{side}"]
    body_dir = 1 if sx < 0 else -1
    pts = [
        (sx,                    0.0, sz),
        (ex,                    0.0, ez),
        (wx,                    0.0, wz),
        (wx + 0.12 * body_dir,  0.0, wz),
        (ex + 0.12 * body_dir,  0.0, ez),
        (ax + 0.06 * body_dir,  0.0, az),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)


def _add_leg(frame, lm: dict, mat_idx: int, line_width: int = 25, side: str = "left") -> None:
    hx, hz = lm[f"hip_{side}"]
    cx, cz = lm[f"crotch_{side}"]
    kx, kz = lm[f"knee_{side}"]
    ax, az = lm[f"ankle_{side}"]
    body_dir = 1 if hx < 0 else -1
    pts = [
        (cx,                      0.0, cz),
        (cx + 0.06 * body_dir,    0.0, kz),
        (cx + 0.04 * body_dir,    0.0, az),
        (ax - 0.11 * body_dir,    0.0, az),
        (kx - 0.13 * body_dir,    0.0, kz),
        (hx,                      0.0, hz),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True)
