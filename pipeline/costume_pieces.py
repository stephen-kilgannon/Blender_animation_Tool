from __future__ import annotations
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dataclasses import dataclass
from typing import Optional
from pipeline.gp_utils import add_polyline_stroke, hex_to_rgba
from pipeline.stroke_spec import StrokeSpec

def _get_mat_idx(gp_data, mat_name: str) -> int:
    for i, mat in enumerate(gp_data.materials):
        if mat and mat.name == mat_name:
            return i
    return 0


def _get_fill_color(gp_data, mat_name: str):
    for mat in gp_data.materials:
        if mat and mat.name == mat_name:
            gp = getattr(mat, "grease_pencil", None)
            if gp and gp.fill_color[3] > 0:
                return tuple(gp.fill_color)
    return None


def _draw_jacket_body(frame, lm: dict, suit_mat_idx: int, suit_fill=None,
                      torso_hw_s: float = 0.50, arm_w: float = 0.22,
                      jacket_waist_hw: float = 0.46, hip_hw: float = 0.62) -> None:
    _, neck_z   = lm["neck_bottom"]
    _, armpit_z = lm["armpit_left"]
    _, waist_z  = lm["waist_left"]
    _, hl_z     = lm["hip_left"]
    _, hr_z     = lm["hip_right"]

    sh_neck_hw = (torso_hw_s + arm_w) * 0.82
    arm_o      = torso_hw_s + 0.05
    sh_peak_z  = neck_z - 0.20

    add_polyline_stroke(frame, [
        ( 0.0,              0.01, neck_z),
        ( sh_neck_hw,       0.01, neck_z),
        ( arm_o,            0.01, sh_peak_z),
        ( arm_o - 0.01,     0.01, armpit_z),
        ( jacket_waist_hw,  0.01, waist_z + 0.08),
        ( hip_hw,           0.01, hr_z),
        ( 0.0,              0.01, hr_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame, [
        ( 0.0,               0.01, neck_z),
        (-sh_neck_hw,        0.01, neck_z),
        (-arm_o,             0.01, sh_peak_z),
        (-arm_o + 0.01,      0.01, armpit_z),
        (-jacket_waist_hw,   0.01, waist_z + 0.08),
        (-hip_hw,            0.01, hl_z),
        ( 0.0,               0.01, hl_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)


def _draw_shirt_v(frame, lm: dict, shirt_mat_idx: int, shirt_fill=None) -> None:
    _, neck_z  = lm["neck_bottom"]
    _, waist_z = lm["waist_left"]
    button_z   = waist_z + 0.10

    add_polyline_stroke(frame, [
        (-0.08, 0.02, neck_z),
        ( 0.08, 0.02, neck_z),
        ( 0.37, 0.02, button_z + 0.12),
        ( 0.33, 0.02, button_z),
        ( 0.0,  0.02, button_z - 0.10),
        (-0.33, 0.02, button_z),
        (-0.37, 0.02, button_z + 0.12),
    ], mat_idx=shirt_mat_idx, line_width=1, cyclic=True, fill_color=shirt_fill)


def _draw_left_lapel(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                     suit_fill=None) -> None:
    _, neck_z   = lm["neck_bottom"]
    sr_x, _     = lm["shoulder_right"]
    _, waist_z  = lm["waist_left"]
    button_z    = waist_z + 0.10

    add_polyline_stroke(frame, [
        ( 0.08,         0.03, neck_z),
        ( sr_x * 0.60,  0.03, neck_z - 0.04),
        ( sr_x * 0.62,  0.03, neck_z - 0.36),
        ( 0.38,         0.03, button_z + 0.12),
        ( 0.34,         0.03, button_z + 0.02),
    ], mat_idx=suit_mat_idx, line_width=2, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame, [
        ( 0.08, -0.03, neck_z),
        ( 0.34, -0.03, button_z + 0.02),
    ], mat_idx=out_mat_idx, line_width=14, cyclic=False)


def _draw_right_lapel(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                      suit_fill=None) -> None:
    _, neck_z   = lm["neck_bottom"]
    sl_x, _     = lm["shoulder_left"]
    _, waist_z  = lm["waist_left"]
    button_z    = waist_z + 0.10

    add_polyline_stroke(frame, [
        (-0.08,         0.03, neck_z),
        ( sl_x * 0.60,  0.03, neck_z - 0.04),
        ( sl_x * 0.62,  0.03, neck_z - 0.36),
        (-0.38,         0.03, button_z + 0.12),
        (-0.34,         0.03, button_z + 0.02),
    ], mat_idx=suit_mat_idx, line_width=2, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame, [
        (-0.08, -0.03, neck_z),
        (-0.34, -0.03, button_z + 0.02),
    ], mat_idx=out_mat_idx, line_width=14, cyclic=False)


def draw_office_collar_points(frame, lm: dict, shirt_mat_idx: int) -> None:
    _, neck_z = lm["neck_bottom"]
    gap = 0.40
    tip_dz = 0.12
    w = 0.07
    for side in (-1, 1):
        cx = side * (gap - 0.04)
        pts = [
            (cx - side * w, 0, neck_z),
            (cx,            0, neck_z - tip_dz),
            (cx + side * w, 0, neck_z),
        ]
        add_polyline_stroke(frame, pts, mat_idx=shirt_mat_idx, line_width=10, cyclic=True)


def draw_office_hip_pockets(frame, lm: dict, out_mat_idx: int) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    pocket_w = 0.14
    flap_h   = 0.05
    slit_z   = hl_z + 0.10
    for side, hx in ((-1, hl_x), (1, hr_x)):
        px = side * (abs(hx) * 0.65)
        add_polyline_stroke(frame,
            [(px - pocket_w, 0.03, slit_z),
             (px + pocket_w, 0.03, slit_z)],
            mat_idx=out_mat_idx, line_width=10, cyclic=False)
        add_polyline_stroke(frame,
            [(px - pocket_w, 0.03, slit_z + flap_h),
             (px + pocket_w, 0.03, slit_z + flap_h),
             (px + pocket_w, 0.03, slit_z),
             (px - pocket_w, 0.03, slit_z)],
            mat_idx=out_mat_idx, line_width=8, cyclic=True)


def draw_office_shirt_buttons(frame, lm: dict, out_mat_idx: int) -> None:
    _, waist_z = lm["waist_left"]
    for bz in (waist_z + 0.30, waist_z + 0.14, waist_z - 0.02, waist_z - 0.18):
        add_polyline_stroke(frame, [(0.01, -0.01, bz), (0.01, -0.01, bz)],
                            mat_idx=out_mat_idx, line_width=28)


def draw_office_cuffs(frame, lm: dict, shirt_mat_idx: int, shirt_fill=None) -> None:
    wl_x, wl_z = lm["wrist_left"]
    wr_x, wr_z = lm["wrist_right"]
    cuff_h = 0.08

    add_polyline_stroke(frame,
        [(wl_x + 0.02, -0.01, wl_z + cuff_h),
         (wl_x + 0.16, -0.01, wl_z + cuff_h),
         (wl_x + 0.16, -0.01, wl_z),
         (wl_x + 0.02, -0.01, wl_z)],
        mat_idx=shirt_mat_idx, line_width=15, cyclic=True, fill_color=shirt_fill)

    add_polyline_stroke(frame,
        [(wr_x - 0.16, -0.01, wr_z + cuff_h),
         (wr_x - 0.02, -0.01, wr_z + cuff_h),
         (wr_x - 0.02, -0.01, wr_z),
         (wr_x - 0.16, -0.01, wr_z)],
        mat_idx=shirt_mat_idx, line_width=15, cyclic=True, fill_color=shirt_fill)


def draw_office_trousers(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                         suit_fill=None) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]

    add_polyline_stroke(frame,
        [(cl_x,        0.02, cl_z),
         (cl_x + 0.06, 0.02, kl_z),
         (cl_x + 0.04, 0.02, al_z),
         (al_x - 0.11, 0.02, al_z),
         (kl_x - 0.13, 0.02, kl_z),
         (hl_x,        0.02, hl_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame,
        [(cr_x,        0.02, cr_z),
         (cr_x - 0.06, 0.02, kr_z),
         (cr_x - 0.04, 0.02, ar_z),
         (ar_x + 0.11, 0.02, ar_z),
         (kr_x + 0.13, 0.02, kr_z),
         (hr_x,        0.02, hr_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame,
        [(cl_x + 0.03, 0.02, cl_z), (cl_x + 0.04, 0.02, al_z + 0.1)],
        mat_idx=out_mat_idx, line_width=8)
    add_polyline_stroke(frame,
        [(cr_x - 0.03, 0.02, cr_z), (cr_x - 0.04, 0.02, ar_z + 0.1)],
        mat_idx=out_mat_idx, line_width=8)


def draw_office_shoes(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                      suit_fill=None) -> None:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]

    add_polyline_stroke(frame,
        [(al_x - 0.15, 0.02, al_z),
         (al_x - 0.15, 0.02, al_z - 0.18),
         (al_x - 0.10, 0.02, al_z - 0.22),
         (al_x + 0.05, 0.02, al_z - 0.22),
         (al_x + 0.08, 0.02, al_z - 0.18),
         (al_x + 0.08, 0.02, al_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame,
        [(ar_x + 0.15, 0.02, ar_z),
         (ar_x + 0.15, 0.02, ar_z - 0.18),
         (ar_x + 0.10, 0.02, ar_z - 0.22),
         (ar_x - 0.05, 0.02, ar_z - 0.22),
         (ar_x - 0.08, 0.02, ar_z - 0.18),
         (ar_x - 0.08, 0.02, ar_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True, fill_color=suit_fill)


def draw_office_lapel_pin(frame, lm: dict, glow_mat_idx: int) -> None:
    sl_x, sl_z = lm["shoulder_left"]
    _, neck_z   = lm["neck_bottom"]
    pin_x = sl_x * 0.40
    pin_z = neck_z - 0.30
    add_polyline_stroke(frame, [(pin_x, 0.03, pin_z), (pin_x, 0.03, pin_z)],
                        mat_idx=glow_mat_idx, line_width=18)


def draw_office_tablet(frame, lm: dict, glow_mat_idx: int, out_mat_idx: int) -> None:
    wr_x, wr_z = lm["wrist_right"]
    tx, tz = wr_x - 0.05, wr_z + 0.20
    w, h = 0.16, 0.22

    add_polyline_stroke(frame,
        [(tx - w / 2, 0.02, tz - h / 2), (tx + w / 2, 0.02, tz - h / 2),
         (tx + w / 2, 0.02, tz + h / 2), (tx - w / 2, 0.02, tz + h / 2)],
        mat_idx=out_mat_idx, line_width=15, cyclic=True)
    add_polyline_stroke(frame,
        [(tx - w / 2 + 0.01, 0.03, tz - h / 2 + 0.01),
         (tx + w / 2 - 0.01, 0.03, tz + h / 2 - 0.01)],
        mat_idx=glow_mat_idx, line_width=8)


def draw_office_blazer(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                       suit_fill=None) -> None:
    _draw_jacket_body(frame, lm, suit_mat_idx, suit_fill)
    _draw_left_lapel(frame, lm, suit_mat_idx, out_mat_idx, suit_fill)
    _draw_right_lapel(frame, lm, suit_mat_idx, out_mat_idx, suit_fill)


def draw_office_shirt_detail(frame, lm: dict, shirt_mat_idx: int, out_mat_idx: int,
                              shirt_fill=None) -> None:
    _draw_shirt_v(frame, lm, shirt_mat_idx, shirt_fill)
    draw_office_cuffs(frame, lm, shirt_mat_idx, shirt_fill)
    draw_office_shirt_buttons(frame, lm, out_mat_idx)


def draw_office_costume(frame, lm: dict, gp_data) -> None:
    suit_idx   = _get_mat_idx(gp_data, "GP.Suit")
    shirt_idx  = _get_mat_idx(gp_data, "GP.Shirt")
    out_idx    = _get_mat_idx(gp_data, "GP.Outline")
    glow_idx   = _get_mat_idx(gp_data, "GP.Glow")
    suit_fill  = _get_fill_color(gp_data, "GP.Suit")
    shirt_fill = _get_fill_color(gp_data, "GP.Shirt")

    # Layered compositing — draw order within frame: last drawn = on top
    _draw_jacket_body(frame, lm, suit_idx, suit_fill)
    _draw_shirt_v(frame, lm, shirt_idx, shirt_fill)
    _draw_left_lapel(frame, lm, suit_idx, out_idx, suit_fill)
    _draw_right_lapel(frame, lm, suit_idx, out_idx, suit_fill)
    draw_office_collar_points(frame, lm, shirt_mat_idx=shirt_idx)
    draw_office_hip_pockets(frame, lm, out_mat_idx=out_idx)
    draw_office_cuffs(frame, lm, shirt_idx, shirt_fill)
    draw_office_shirt_buttons(frame, lm, out_idx)
    draw_office_trousers(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx,
                         suit_fill=suit_fill)
    draw_office_shoes(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx,
                      suit_fill=suit_fill)
    draw_office_lapel_pin(frame, lm, glow_mat_idx=glow_idx)


def draw_field_vest(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                    glow_mat_idx: int = 0, suit_fill=None) -> None:
    _, neck_z  = lm["neck_bottom"]
    sl_x, sl_z = lm["shoulder_left"]
    sr_x, sr_z = lm["shoulder_right"]
    al_x, al_z = lm["armpit_left"]
    ar_x, ar_z = lm["armpit_right"]
    wl_x, wl_z = lm["waist_left"]
    wr_x, wr_z = lm["waist_right"]
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]

    neck_in = 0.20
    vest_pts = [
        ( neck_in,       0.02, neck_z),
        ( sr_x * 1.25,   0.02, sr_z),
        ( ar_x * 1.25,   0.02, ar_z),
        ( wr_x * 1.10,   0.02, wr_z + 0.20),
        ( hr_x,          0.02, hr_z),
        ( hl_x,          0.02, hl_z),
        ( wl_x * 1.10,   0.02, wl_z + 0.20),
        ( al_x * 1.25,   0.02, al_z),
        ( sl_x * 1.25,   0.02, sl_z),
        (-neck_in,       0.02, neck_z),
    ]
    add_polyline_stroke(frame, vest_pts, mat_idx=suit_mat_idx, line_width=30, cyclic=True,
                        fill_color=suit_fill)

    add_polyline_stroke(frame,
        [(sl_x * 0.5, 0.03, sl_z), (sl_x * 0.5, 0.03, sl_z - 0.60)],
        mat_idx=out_mat_idx, line_width=12)
    add_polyline_stroke(frame,
        [(sr_x * 0.5, 0.03, sr_z), (sr_x * 0.5, 0.03, sr_z - 0.60)],
        mat_idx=out_mat_idx, line_width=12)

    pouch_z1 = neck_z - 0.55
    pouch_z2 = neck_z - 0.90
    for px, pz in [(-0.15, pouch_z1), (-0.15, pouch_z2),
                   ( 0.15, pouch_z1), ( 0.15, pouch_z2)]:
        add_polyline_stroke(frame,
            [(px - 0.08, 0.03, pz), (px + 0.08, 0.03, pz),
             (px + 0.08, 0.03, pz - 0.12), (px - 0.08, 0.03, pz - 0.12)],
            mat_idx=out_mat_idx, line_width=8, cyclic=True)

    add_polyline_stroke(frame,
        [(sr_x * 0.7, 0.03, sl_z - 0.10), (sr_x * 0.9, 0.03, sl_z - 0.15),
         (sr_x * 0.7, 0.03, sl_z - 0.20)],
        mat_idx=out_mat_idx, line_width=7)


def draw_field_shirt(frame, lm: dict, shirt_mat_idx: int, out_mat_idx: int,
                     shirt_fill=None) -> None:
    _, neck_z   = lm["neck_bottom"]
    _, chin_z   = lm["chin"]
    _, hip_z    = lm["hip_right"]
    wl_x, wl_z  = lm["wrist_left"]
    wr_x, wr_z  = lm["wrist_right"]

    shirt_pts = [
        (-0.09, 0.01, chin_z - 0.06),
        ( 0.09, 0.01, chin_z - 0.06),
        ( 0.11, 0.01, hip_z + 0.06),
        (-0.11, 0.01, hip_z + 0.06),
    ]
    add_polyline_stroke(frame, shirt_pts, mat_idx=shirt_mat_idx, line_width=8, cyclic=True,
                        fill_color=shirt_fill)

    add_polyline_stroke(frame,
        [(wl_x + 0.02, 0.01, wl_z + 0.12), (wl_x + 0.14, 0.01, wl_z + 0.12)],
        mat_idx=shirt_mat_idx, line_width=15)
    add_polyline_stroke(frame,
        [(wr_x - 0.14, 0.01, wr_z + 0.12), (wr_x - 0.02, 0.01, wr_z + 0.12)],
        mat_idx=shirt_mat_idx, line_width=15)


def draw_field_trousers(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                        suit_fill=None) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]

    extra = 0.05
    add_polyline_stroke(frame,
        [(cl_x,                   0.02, cl_z),
         (cl_x + 0.06,            0.02, kl_z),
         (cl_x + 0.03,            0.02, al_z),
         (al_x - 0.11 - extra,    0.02, al_z),
         (kl_x - 0.13 - extra,    0.02, kl_z),
         (hl_x - extra,           0.02, hl_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame,
        [(cr_x,                   0.02, cr_z),
         (cr_x - 0.06,            0.02, kr_z),
         (cr_x - 0.03,            0.02, ar_z),
         (ar_x + 0.11 + extra,    0.02, ar_z),
         (kr_x + 0.13 + extra,    0.02, kr_z),
         (hr_x + extra,           0.02, hr_z)],
        mat_idx=suit_mat_idx, line_width=25, cyclic=True, fill_color=suit_fill)

    for side_x, sign in [(hl_x - extra, 1), (hr_x + extra, -1)]:
        for pz in [hl_z - 0.25, hl_z - 0.55]:
            px = side_x + sign * 0.05
            add_polyline_stroke(frame,
                [(px, 0.03, pz), (px + sign * 0.14, 0.03, pz),
                 (px + sign * 0.14, 0.03, pz - 0.15), (px, 0.03, pz - 0.15)],
                mat_idx=out_mat_idx, line_width=7, cyclic=True)


def draw_field_shoes(frame, lm: dict, suit_mat_idx: int, out_mat_idx: int,
                     suit_fill=None) -> None:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]

    add_polyline_stroke(frame,
        [(al_x - 0.15, 0.02, al_z),
         (al_x - 0.15, 0.02, al_z - 0.12),
         (al_x - 0.10, 0.02, al_z - 0.16),
         (al_x + 0.08, 0.02, al_z - 0.16),
         (al_x + 0.08, 0.02, al_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame,
        [(ar_x + 0.15, 0.02, ar_z),
         (ar_x + 0.15, 0.02, ar_z - 0.12),
         (ar_x + 0.10, 0.02, ar_z - 0.16),
         (ar_x - 0.08, 0.02, ar_z - 0.16),
         (ar_x - 0.08, 0.02, ar_z)],
        mat_idx=suit_mat_idx, line_width=20, cyclic=True, fill_color=suit_fill)


def draw_field_belt(frame, lm: dict, suit_mat_idx: int, glow_mat_idx: int,
                    out_mat_idx: int) -> None:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    belt_z = hl_z + 0.08

    add_polyline_stroke(frame,
        [(hl_x, 0.03, belt_z), (hr_x, 0.03, belt_z)],
        mat_idx=suit_mat_idx, line_width=12)
    add_polyline_stroke(frame,
        [(hl_x + 0.05, 0.03, belt_z - 0.05), (hl_x + 0.05, 0.03, belt_z - 0.05)],
        mat_idx=glow_mat_idx, line_width=18)
    add_polyline_stroke(frame,
        [(hr_x - 0.18, 0.03, belt_z), (hr_x - 0.06, 0.03, belt_z),
         (hr_x - 0.06, 0.03, belt_z - 0.20), (hr_x - 0.18, 0.03, belt_z - 0.20)],
        mat_idx=out_mat_idx, line_width=10, cyclic=True)


def draw_field_costume(frame, lm: dict, gp_data) -> None:
    suit_idx   = _get_mat_idx(gp_data, "GP.Suit")
    shirt_idx  = _get_mat_idx(gp_data, "GP.Shirt")
    out_idx    = _get_mat_idx(gp_data, "GP.Outline")
    glow_idx   = _get_mat_idx(gp_data, "GP.Glow")
    suit_fill  = _get_fill_color(gp_data, "GP.Suit")
    shirt_fill = _get_fill_color(gp_data, "GP.Shirt")

    draw_field_shirt(frame, lm, shirt_mat_idx=shirt_idx, out_mat_idx=out_idx,
                     shirt_fill=shirt_fill)
    draw_field_vest(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx,
                    glow_mat_idx=glow_idx, suit_fill=suit_fill)
    draw_field_trousers(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx,
                        suit_fill=suit_fill)
    draw_field_shoes(frame, lm, suit_mat_idx=suit_idx, out_mat_idx=out_idx,
                     suit_fill=suit_fill)
    draw_field_belt(frame, lm, suit_mat_idx=suit_idx, glow_mat_idx=glow_idx,
                    out_mat_idx=out_idx)


# ── StrokeSpec-based pure functions (new API) ─────────────────────────────────

@dataclass(frozen=True)
class BlazerParams:
    fill_color:        tuple = (0.16, 0.20, 0.28, 1.0)
    shadow_color:      tuple = (0.08, 0.10, 0.14, 1.0)
    suit_color:        tuple = (0.102, 0.204, 0.400, 1.0)
    jacket_waist_hw:   float = 0.46
    hip_hw:            float = 0.62
    torso_hw_s:        float = 0.50
    arm_w:             float = 0.22
    shoulder_slope:    float = 0.03
    lapel_width:       float = 0.12
    lapel_style:       str   = "notched"
    button_count:      int   = 2
    waist_suppression: float = 0.92
    sleeve_taper:      float = 0.88
    cuff_visible:      bool  = True
    pocket_flaps:      bool  = False

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BlazerParams":
        known = set(cls.__dataclass_fields__)
        safe_overrides = {k: v for k, v in overrides.items() if k in known}
        return cls(
            fill_color      = hex_to_rgba(colors.get("blazer", "#2A3447")),
            suit_color      = hex_to_rgba(colors.get("blazer", "#1A3366")),
            jacket_waist_hw = anatomy.get("jacket_waist_hw", 0.46),
            hip_hw          = anatomy.get("hip_hw",          0.62),
            torso_hw_s      = anatomy.get("torso_hw_s",      0.50),
            arm_w           = anatomy.get("arm_w",           0.22),
            shoulder_slope  = anatomy.get("shoulder_slope",  0.03),
            **safe_overrides,
        )


def draw_blazer(lm: dict, params: BlazerParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    armpit_z = lm["armpit_left"][1]
    waist_z  = lm["waist_left"][1]
    hip_z    = lm["hip_left"][1]
    sh_neck  = (params.torso_hw_s + params.arm_w) * 0.82
    arm_o    = params.torso_hw_s + 0.05
    sh_peak_z = neck_z - 0.20

    right_pts = [
        ( 0.0,                        0.01, neck_z),
        ( sh_neck,                    0.01, neck_z),
        ( arm_o,                      0.01, sh_peak_z),
        ( arm_o - 0.01,               0.01, armpit_z),
        ( params.jacket_waist_hw,     0.01, waist_z + 0.08),
        ( params.hip_hw,              0.01, hip_z),
        ( 0.0,                        0.01, hip_z),
    ]
    left_pts = [(-x, y, z) for x, y, z in right_pts]
    left_pts[0]  = (0.0, 0.01, neck_z)
    left_pts[-1] = (0.0, 0.01, hip_z)

    return [
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.suit_color),
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.suit_color),
    ]


@dataclass(frozen=True)
class ShirtVParams:
    fill_color:      tuple = (0.64, 0.82, 0.89, 1.0)
    shirt_color:     tuple = (0.635, 0.812, 0.996, 1.0)
    jacket_waist_hw: float = 0.46

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ShirtVParams":
        known = set(cls.__dataclass_fields__)
        safe_overrides = {k: v for k, v in overrides.items() if k in known}
        return cls(
            fill_color      = hex_to_rgba(colors.get("shirt", "#B8D0E4")),
            shirt_color     = hex_to_rgba(colors.get("shirt", "#A0C0E0")),
            jacket_waist_hw = anatomy.get("jacket_waist_hw", 0.46),
            **safe_overrides,
        )


def draw_shirt_v(lm: dict, params: ShirtVParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    waist_z  = lm["waist_left"][1]
    button_z = waist_z + 0.10
    pts = [
        (-0.08, 0.02, neck_z),
        ( 0.08, 0.02, neck_z),
        ( 0.37, 0.02, button_z + 0.12),
        ( 0.33, 0.02, button_z),
        ( 0.0,  0.02, button_z - 0.10),
        (-0.33, 0.02, button_z),
        (-0.37, 0.02, button_z + 0.12),
    ]
    return [StrokeSpec(points=pts, material="GP.Shirt", line_width=1, cyclic=True,
                       fill_color=params.shirt_color)]


@dataclass(frozen=True)
class LapelParams:
    suit_color:  tuple = (0.102, 0.204, 0.400, 1.0)
    torso_hw_s:  float = 0.50

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "LapelParams":
        return cls(
            suit_color=hex_to_rgba(colors.get("blazer", "#1A3366")),
            torso_hw_s=overrides.get("torso_hw_s", anatomy.get("torso_hw_s", 0.50)),
        )


def draw_lapels(lm: dict, params: LapelParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    sr_x     = lm["shoulder_right"][0]
    sl_x     = lm["shoulder_left"][0]
    waist_z  = lm["waist_left"][1]
    button_z = waist_z + 0.10

    right_lapel = [
        ( 0.08,        0.03, neck_z),
        ( sr_x * 0.60, 0.03, neck_z - 0.04),
        ( sr_x * 0.62, 0.03, neck_z - 0.36),
        ( 0.38,        0.03, button_z + 0.12),
        ( 0.34,        0.03, button_z + 0.02),
    ]
    left_lapel = [
        (-0.08,        0.03, neck_z),
        ( sl_x * 0.60, 0.03, neck_z - 0.04),
        ( sl_x * 0.62, 0.03, neck_z - 0.36),
        (-0.38,        0.03, button_z + 0.12),
        (-0.34,        0.03, button_z + 0.02),
    ]
    return [
        StrokeSpec(points=right_lapel, material="GP.Suit", line_width=2, cyclic=True,
                   fill_color=params.suit_color),
        StrokeSpec(points=left_lapel,  material="GP.Suit", line_width=2, cyclic=True,
                   fill_color=params.suit_color),
    ]


@dataclass(frozen=True)
class CollarPointsParams:
    shirt_color: tuple = (0.635, 0.812, 0.996, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "CollarPointsParams":
        return cls(shirt_color=hex_to_rgba(colors.get("shirt", "#A0C0E0")))


def draw_collar_points(lm: dict, params: CollarPointsParams) -> list[StrokeSpec]:
    neck_z = lm["neck_bot"]
    gap, tip_dz, w = 0.40, 0.12, 0.07
    specs = []
    for side in (-1, 1):
        cx = side * (gap - 0.04)
        pts = [(cx - side * w, 0.0, neck_z), (cx, 0.0, neck_z - tip_dz),
               (cx + side * w, 0.0, neck_z)]
        specs.append(StrokeSpec(points=pts, material="GP.Shirt", line_width=10, cyclic=True,
                                fill_color=params.shirt_color))
    return specs


@dataclass(frozen=True)
class TrousersSlimParams:
    fill_color:    tuple = (0.16, 0.20, 0.28, 1.0)
    suit_color:    tuple = (0.102, 0.204, 0.400, 1.0)
    hip_hw:        float = 0.62
    leg_w:         float = 0.34
    leg_taper:     float = 0.90
    centre_crease: bool  = True

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "TrousersSlimParams":
        known = set(cls.__dataclass_fields__)
        safe_overrides = {k: v for k, v in overrides.items() if k in known}
        return cls(
            fill_color = hex_to_rgba(colors.get("trousers", "#2A3447")),
            suit_color = hex_to_rgba(colors.get("trousers", colors.get("blazer", "#1A3366"))),
            hip_hw     = anatomy.get("hip_hw", 0.62),
            leg_w      = anatomy.get("leg_w",  0.34),
            **safe_overrides,
        )


def draw_trousers_slim(lm: dict, params: TrousersSlimParams) -> list[StrokeSpec]:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]

    left_pts = [
        (cl_x,        0.02, cl_z),
        (cl_x + 0.06, 0.02, kl_z),
        (cl_x + 0.04, 0.02, al_z),
        (al_x - 0.11, 0.02, al_z),
        (kl_x - 0.13, 0.02, kl_z),
        (hl_x,        0.02, hl_z),
    ]
    right_pts = [
        (cr_x,        0.02, cr_z),
        (cr_x - 0.06, 0.02, kr_z),
        (cr_x - 0.04, 0.02, ar_z),
        (ar_x + 0.11, 0.02, ar_z),
        (kr_x + 0.13, 0.02, kr_z),
        (hr_x,        0.02, hr_z),
    ]
    return [
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.suit_color),
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.suit_color),
    ]


@dataclass(frozen=True)
class ShoesHeeledParams:
    fill_color:  tuple = (0.12, 0.15, 0.21, 1.0)
    shoe_color:  tuple = (0.05, 0.07, 0.12, 1.0)
    leg_w:       float = 0.34
    heel_height: float = 0.12

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ShoesHeeledParams":
        known = set(cls.__dataclass_fields__)
        safe_overrides = {k: v for k, v in overrides.items() if k in known}
        return cls(
            fill_color = hex_to_rgba(colors.get("shoes", "#1E2535")),
            shoe_color = hex_to_rgba(colors.get("shoes", "#1E2535")),
            leg_w      = anatomy.get("leg_w", 0.34),
            **safe_overrides,
        )


def draw_shoes_heeled(lm: dict, params: ShoesHeeledParams) -> list[StrokeSpec]:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    return [
        StrokeSpec(points=[
            (al_x - 0.15, 0.02, al_z),
            (al_x - 0.15, 0.02, al_z - 0.18),
            (al_x - 0.10, 0.02, al_z - 0.22),
            (al_x + 0.05, 0.02, al_z - 0.22),
            (al_x + 0.08, 0.02, al_z - 0.18),
            (al_x + 0.08, 0.02, al_z),
        ], material="GP.Suit", line_width=20, cyclic=True, fill_color=params.shoe_color),
        StrokeSpec(points=[
            (ar_x + 0.15, 0.02, ar_z),
            (ar_x + 0.15, 0.02, ar_z - 0.18),
            (ar_x + 0.10, 0.02, ar_z - 0.22),
            (ar_x - 0.05, 0.02, ar_z - 0.22),
            (ar_x - 0.08, 0.02, ar_z - 0.18),
            (ar_x - 0.08, 0.02, ar_z),
        ], material="GP.Suit", line_width=20, cyclic=True, fill_color=params.shoe_color),
    ]


@dataclass(frozen=True)
class CuffsParams:
    shirt_color: tuple = (0.635, 0.812, 0.996, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "CuffsParams":
        return cls(shirt_color=hex_to_rgba(colors.get("shirt", "#A0C0E0")))


def draw_cuffs(lm: dict, params: CuffsParams) -> list[StrokeSpec]:
    wl_x, wl_z = lm["wrist_left"]
    wr_x, wr_z = lm["wrist_right"]
    cuff_h = 0.08
    return [
        StrokeSpec(points=[
            (wl_x + 0.02, -0.01, wl_z + cuff_h),
            (wl_x + 0.16, -0.01, wl_z + cuff_h),
            (wl_x + 0.16, -0.01, wl_z),
            (wl_x + 0.02, -0.01, wl_z),
        ], material="GP.Shirt", line_width=15, cyclic=True, fill_color=params.shirt_color),
        StrokeSpec(points=[
            (wr_x - 0.16, -0.01, wr_z + cuff_h),
            (wr_x - 0.02, -0.01, wr_z + cuff_h),
            (wr_x - 0.02, -0.01, wr_z),
            (wr_x - 0.16, -0.01, wr_z),
        ], material="GP.Shirt", line_width=15, cyclic=True, fill_color=params.shirt_color),
    ]


@dataclass(frozen=True)
class ShirtButtonsParams:
    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ShirtButtonsParams":
        return cls()


def draw_shirt_buttons(lm: dict, params: ShirtButtonsParams) -> list[StrokeSpec]:
    waist_z = lm["waist_left"][1]
    return [
        StrokeSpec(points=[(0.01, -0.01, bz), (0.01, -0.01, bz)],
                   material="GP.Outline", line_width=28, cyclic=False)
        for bz in (waist_z + 0.30, waist_z + 0.14, waist_z - 0.02, waist_z - 0.18)
    ]


@dataclass(frozen=True)
class LapelPinParams:
    glow_color: tuple = (0.0, 1.0, 1.0, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "LapelPinParams":
        return cls(glow_color=hex_to_rgba(colors.get("accent", "#00FFFF")))


def draw_lapel_pin(lm: dict, params: LapelPinParams) -> list[StrokeSpec]:
    sl_x, _ = lm["shoulder_left"]
    neck_z  = lm["neck_bot"]
    pin_x   = sl_x * 0.40
    pin_z   = neck_z - 0.30
    return [StrokeSpec(points=[(pin_x, 0.03, pin_z), (pin_x, 0.03, pin_z)],
                       material="GP.Glow", line_width=18, cyclic=False,
                       fill_color=params.glow_color)]


# ── Trevor pieces ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class LeatherJacketParams:
    jacket_color: tuple = (0.01, 0.01, 0.01, 1.0)
    torso_hw_s:   float = 0.50
    arm_w:        float = 0.22
    hip_hw:       float = 0.62

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "LeatherJacketParams":
        return cls(
            jacket_color=hex_to_rgba(colors.get("jacket", "#1A1A1A")),
            torso_hw_s=anatomy.get("torso_hw_s", 0.50),
            arm_w=anatomy.get("arm_w", 0.22),
            hip_hw=anatomy.get("hip_hw", 0.62),
        )


def draw_leather_jacket(lm: dict, params: LeatherJacketParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    armpit_z = lm["armpit_left"][1]
    hip_z    = lm["hip_left"][1]
    arm_o    = params.torso_hw_s + params.arm_w + 0.06
    sh_peak  = neck_z - 0.15

    body_pts = [
        (-arm_o * 0.82, 0.01, neck_z),
        (-arm_o,        0.01, sh_peak),
        (-arm_o,        0.01, armpit_z),
        (-params.hip_hw, 0.01, hip_z),
        ( params.hip_hw, 0.01, hip_z),
        ( arm_o,         0.01, armpit_z),
        ( arm_o,         0.01, sh_peak),
        ( arm_o * 0.82,  0.01, neck_z),
        ( 0.12,          0.01, neck_z - 0.10),
        ( 0.0,           0.01, hip_z + 0.10),
        (-0.12,          0.01, neck_z - 0.10),
    ]
    zipper_pts = [(0.0, 0.02, neck_z - 0.10), (0.0, 0.02, hip_z + 0.10)]
    collar_pts = [
        (-0.12, 0.02, neck_z - 0.10),
        (-0.30, 0.02, neck_z - 0.30),
        ( 0.0,  0.02, neck_z - 0.05),
        ( 0.30, 0.02, neck_z - 0.30),
        ( 0.12, 0.02, neck_z - 0.10),
    ]
    return [
        StrokeSpec(points=body_pts,   material="GP.Suit",    line_width=1,  cyclic=True,
                   fill_color=params.jacket_color),
        StrokeSpec(points=zipper_pts, material="GP.Outline", line_width=10, cyclic=False),
        StrokeSpec(points=collar_pts, material="GP.Suit",    line_width=2,  cyclic=False,
                   fill_color=params.jacket_color),
    ]


@dataclass(frozen=True)
class TshirtParams:
    shirt_color: tuple = (0.4, 0.4, 0.4, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "TshirtParams":
        return cls(shirt_color=hex_to_rgba(colors.get("shirt", "#6A6A6A")))


def draw_tshirt(lm: dict, params: TshirtParams) -> list[StrokeSpec]:
    neck_z = lm["neck_bot"]
    pts = [(-0.14, 0.0, neck_z), (0.14, 0.0, neck_z),
           (0.12, 0.0, neck_z - 0.12), (-0.12, 0.0, neck_z - 0.12)]
    return [StrokeSpec(points=pts, material="GP.Shirt", line_width=1, cyclic=True,
                       fill_color=params.shirt_color)]


@dataclass(frozen=True)
class JeansRippedParams:
    jeans_color: tuple = (0.08, 0.09, 0.18, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "JeansRippedParams":
        return cls(jeans_color=hex_to_rgba(colors.get("jeans", "#1C2040")))


def draw_jeans_ripped(lm: dict, params: JeansRippedParams) -> list[StrokeSpec]:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]
    extra = 0.06

    left_pts = [
        (cl_x,                  0.02, cl_z),
        (cl_x + 0.06,           0.02, kl_z),
        (cl_x + 0.04,           0.02, al_z),
        (al_x - 0.11 - extra,   0.02, al_z),
        (kl_x - 0.13 - extra,   0.02, kl_z),
        (hl_x - extra,          0.02, hl_z),
    ]
    right_pts = [
        (cr_x,                  0.02, cr_z),
        (cr_x - 0.06,           0.02, kr_z),
        (cr_x - 0.04,           0.02, ar_z),
        (ar_x + 0.11 + extra,   0.02, ar_z),
        (kr_x + 0.13 + extra,   0.02, kr_z),
        (hr_x + extra,          0.02, hr_z),
    ]
    rip_l = [(kl_x - 0.08, 0.03, kl_z + 0.04), (kl_x + 0.04, 0.03, kl_z + 0.04)]
    rip_r = [(kr_x - 0.04, 0.03, kr_z + 0.04), (kr_x + 0.08, 0.03, kr_z + 0.04)]
    return [
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.jeans_color),
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.jeans_color),
        StrokeSpec(points=rip_l, material="GP.Outline", line_width=14, cyclic=False),
        StrokeSpec(points=rip_r, material="GP.Outline", line_width=14, cyclic=False),
    ]


@dataclass(frozen=True)
class BootsCombatParams:
    boot_color: tuple = (0.04, 0.03, 0.01, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BootsCombatParams":
        return cls(boot_color=hex_to_rgba(colors.get("boots", "#2A2015")))


def draw_boots_combat(lm: dict, params: BootsCombatParams) -> list[StrokeSpec]:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    boot_h = 0.25
    return [
        StrokeSpec(points=[
            (al_x - 0.15, 0.02, al_z + boot_h),
            (al_x - 0.15, 0.02, al_z - 0.16),
            (al_x - 0.10, 0.02, al_z - 0.20),
            (al_x + 0.08, 0.02, al_z - 0.20),
            (al_x + 0.10, 0.02, al_z - 0.16),
            (al_x + 0.10, 0.02, al_z + boot_h),
        ], material="GP.Suit", line_width=20, cyclic=True, fill_color=params.boot_color),
        StrokeSpec(points=[
            (ar_x + 0.15, 0.02, ar_z + boot_h),
            (ar_x + 0.15, 0.02, ar_z - 0.16),
            (ar_x + 0.10, 0.02, ar_z - 0.20),
            (ar_x - 0.08, 0.02, ar_z - 0.20),
            (ar_x - 0.10, 0.02, ar_z - 0.16),
            (ar_x - 0.10, 0.02, ar_z + boot_h),
        ], material="GP.Suit", line_width=20, cyclic=True, fill_color=params.boot_color),
    ]


@dataclass(frozen=True)
class BeltHolsterParams:
    belt_color: tuple = (0.05, 0.05, 0.04, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BeltHolsterParams":
        return cls(belt_color=hex_to_rgba(colors.get("belt", "#1A1A1A")))


def draw_belt_holster(lm: dict, params: BeltHolsterParams) -> list[StrokeSpec]:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    belt_z  = hl_z + 0.08
    hol_x   = hr_x - 0.06
    return [
        StrokeSpec(points=[(hl_x, 0.03, belt_z), (hr_x, 0.03, belt_z)],
                   material="GP.Suit", line_width=12, cyclic=False,
                   fill_color=params.belt_color),
        StrokeSpec(points=[
            (hol_x - 0.12, 0.03, belt_z),
            (hol_x,        0.03, belt_z),
            (hol_x,        0.03, belt_z - 0.20),
            (hol_x - 0.12, 0.03, belt_z - 0.20),
        ], material="GP.Outline", line_width=10, cyclic=True),
    ]


# ── Neil / Lynx / Auditor pieces ─────────────────────────────────────────────

@dataclass(frozen=True)
class HoodieParams:
    hoodie_color: tuple = (0.18, 0.18, 0.16, 1.0)
    torso_hw_s:   float = 0.50
    arm_w:        float = 0.22
    hip_hw:       float = 0.62

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "HoodieParams":
        return cls(
            hoodie_color=hex_to_rgba(colors.get("hoodie", "#2E2E2A")),
            torso_hw_s=anatomy.get("torso_hw_s", 0.50),
            arm_w=anatomy.get("arm_w", 0.22),
            hip_hw=anatomy.get("hip_hw", 0.62),
        )


def draw_hoodie(lm: dict, params: HoodieParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    armpit_z = lm["armpit_left"][1]
    waist_z  = lm["waist_left"][1]
    hip_z    = lm["hip_left"][1]
    arm_o    = params.torso_hw_s + params.arm_w + 0.04

    body_pts = [
        (-arm_o * 0.82, 0.01, neck_z),
        (-arm_o,        0.01, neck_z - 0.15),
        (-arm_o,        0.01, armpit_z),
        (-params.hip_hw, 0.01, hip_z),
        ( params.hip_hw, 0.01, hip_z),
        ( arm_o,         0.01, armpit_z),
        ( arm_o,         0.01, neck_z - 0.15),
        ( arm_o * 0.82,  0.01, neck_z),
    ]
    pocket_pts = [
        (-0.22, 0.02, waist_z + 0.04),
        ( 0.22, 0.02, waist_z + 0.04),
        ( 0.22, 0.02, waist_z - 0.14),
        (-0.22, 0.02, waist_z - 0.14),
    ]
    cord_l = [(-0.06, 0.02, neck_z - 0.02), (-0.10, 0.02, waist_z + 0.06)]
    cord_r = [( 0.06, 0.02, neck_z - 0.02), ( 0.10, 0.02, waist_z + 0.06)]
    return [
        StrokeSpec(points=body_pts,   material="GP.Suit", line_width=1,  cyclic=True,
                   fill_color=params.hoodie_color),
        StrokeSpec(points=pocket_pts, material="GP.Suit", line_width=10, cyclic=True,
                   fill_color=params.hoodie_color),
        StrokeSpec(points=cord_l, material="GP.Outline", line_width=8, cyclic=False),
        StrokeSpec(points=cord_r, material="GP.Outline", line_width=8, cyclic=False),
    ]


@dataclass(frozen=True)
class JeansSlimParams:
    jeans_color: tuple = (0.05, 0.06, 0.16, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "JeansSlimParams":
        return cls(jeans_color=hex_to_rgba(colors.get("jeans", "#1C2040")))


def draw_jeans_slim(lm: dict, params: JeansSlimParams) -> list[StrokeSpec]:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]
    narrow = -0.03  # narrower than office trousers

    left_pts = [
        (cl_x,                   0.02, cl_z),
        (cl_x + 0.06,            0.02, kl_z),
        (cl_x + 0.04,            0.02, al_z),
        (al_x - 0.11 + narrow,   0.02, al_z),
        (kl_x - 0.13 + narrow,   0.02, kl_z),
        (hl_x + narrow,          0.02, hl_z),
    ]
    right_pts = [
        (cr_x,                   0.02, cr_z),
        (cr_x - 0.06,            0.02, kr_z),
        (cr_x - 0.04,            0.02, ar_z),
        (ar_x + 0.11 - narrow,   0.02, ar_z),
        (kr_x + 0.13 - narrow,   0.02, kr_z),
        (hr_x - narrow,          0.02, hr_z),
    ]
    return [
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.jeans_color),
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.jeans_color),
    ]


@dataclass(frozen=True)
class ShoesCanvasParams:
    shoe_color: tuple = (0.94, 0.93, 0.91, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ShoesCanvasParams":
        return cls(shoe_color=hex_to_rgba(colors.get("shoes", "#F0EDE8")))


def draw_shoes_canvas(lm: dict, params: ShoesCanvasParams) -> list[StrokeSpec]:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    return [
        StrokeSpec(points=[
            (al_x - 0.16, 0.02, al_z + 0.04),
            (al_x - 0.16, 0.02, al_z - 0.10),
            (al_x - 0.10, 0.02, al_z - 0.14),
            (al_x + 0.10, 0.02, al_z - 0.14),
            (al_x + 0.10, 0.02, al_z + 0.04),
        ], material="GP.Suit", line_width=18, cyclic=True, fill_color=params.shoe_color),
        StrokeSpec(points=[
            (ar_x + 0.16, 0.02, ar_z + 0.04),
            (ar_x + 0.16, 0.02, ar_z - 0.10),
            (ar_x + 0.10, 0.02, ar_z - 0.14),
            (ar_x - 0.10, 0.02, ar_z - 0.14),
            (ar_x - 0.10, 0.02, ar_z + 0.04),
        ], material="GP.Suit", line_width=18, cyclic=True, fill_color=params.shoe_color),
    ]


@dataclass(frozen=True)
class GlassesThickParams:
    frame_color: tuple = (0.02, 0.02, 0.02, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "GlassesThickParams":
        return cls(frame_color=hex_to_rgba(colors.get("glasses", "#1A1A1A")))


def draw_glasses_thick(lm: dict, params: GlassesThickParams) -> list[StrokeSpec]:
    ey = lm["eye_z"]
    rw, rh = 0.16, 0.10
    specs = []
    for ex in (-0.195, 0.195):
        pts = [
            (ex - rw, 0.0, ey - rh), (ex + rw, 0.0, ey - rh),
            (ex + rw, 0.0, ey + rh), (ex - rw, 0.0, ey + rh),
        ]
        specs.append(StrokeSpec(points=pts, material="GP.Outline", line_width=20,
                                cyclic=True, fill_color=params.frame_color))
    return specs


@dataclass(frozen=True)
class CargoTrousersParams:
    trouser_color: tuple = (0.06, 0.07, 0.06, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "CargoTrousersParams":
        return cls(trouser_color=hex_to_rgba(colors.get("trousers", "#1A1E1A")))


def draw_cargo_trousers(lm: dict, params: CargoTrousersParams) -> list[StrokeSpec]:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]
    extra = 0.08  # wider for cargo

    left_pts = [
        (cl_x,                  0.02, cl_z),
        (cl_x + 0.06,           0.02, kl_z),
        (cl_x + 0.04,           0.02, al_z),
        (al_x - 0.11 - extra,   0.02, al_z),
        (kl_x - 0.13 - extra,   0.02, kl_z),
        (hl_x - extra,          0.02, hl_z),
    ]
    right_pts = [
        (cr_x,                  0.02, cr_z),
        (cr_x - 0.06,           0.02, kr_z),
        (cr_x - 0.04,           0.02, ar_z),
        (ar_x + 0.11 + extra,   0.02, ar_z),
        (kr_x + 0.13 + extra,   0.02, kr_z),
        (hr_x + extra,          0.02, hr_z),
    ]
    # Cargo pockets at thigh level
    pocket_z = (kl_z + hl_z) / 2
    cargo_l = [
        (hl_x - extra,          0.03, pocket_z + 0.06),
        (hl_x - extra + 0.14,   0.03, pocket_z + 0.06),
        (hl_x - extra + 0.14,   0.03, pocket_z - 0.10),
        (hl_x - extra,          0.03, pocket_z - 0.10),
    ]
    cargo_r = [
        (hr_x + extra - 0.14,   0.03, pocket_z + 0.06),
        (hr_x + extra,          0.03, pocket_z + 0.06),
        (hr_x + extra,          0.03, pocket_z - 0.10),
        (hr_x + extra - 0.14,   0.03, pocket_z - 0.10),
    ]
    return [
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.trouser_color),
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.trouser_color),
        StrokeSpec(points=cargo_l, material="GP.Outline", line_width=8, cyclic=True),
        StrokeSpec(points=cargo_r, material="GP.Outline", line_width=8, cyclic=True),
    ]


@dataclass(frozen=True)
class BootsTacticalParams:
    boot_color: tuple = (0.04, 0.04, 0.04, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BootsTacticalParams":
        return cls(boot_color=hex_to_rgba(colors.get("boots", "#1A1A1A")))


def draw_boots_tactical(lm: dict, params: BootsTacticalParams) -> list[StrokeSpec]:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    boot_h = 0.14  # lower than combat
    return [
        StrokeSpec(points=[
            (al_x - 0.15, 0.02, al_z + boot_h),
            (al_x - 0.15, 0.02, al_z - 0.14),
            (al_x - 0.10, 0.02, al_z - 0.18),
            (al_x + 0.09, 0.02, al_z - 0.18),
            (al_x + 0.09, 0.02, al_z + boot_h),
        ], material="GP.Suit", line_width=20, cyclic=True, fill_color=params.boot_color),
        StrokeSpec(points=[
            (ar_x + 0.15, 0.02, ar_z + boot_h),
            (ar_x + 0.15, 0.02, ar_z - 0.14),
            (ar_x + 0.10, 0.02, ar_z - 0.18),
            (ar_x - 0.09, 0.02, ar_z - 0.18),
            (ar_x - 0.09, 0.02, ar_z + boot_h),
        ], material="GP.Suit", line_width=20, cyclic=True, fill_color=params.boot_color),
    ]


@dataclass(frozen=True)
class GlassesWireParams:
    frame_color: tuple = (0.40, 0.40, 0.40, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "GlassesWireParams":
        return cls(frame_color=hex_to_rgba(colors.get("glasses", "#888888")))


def draw_glasses_wire(lm: dict, params: GlassesWireParams) -> list[StrokeSpec]:
    ey = lm["eye_z"]
    rw, rh = 0.16, 0.10
    specs = []
    for ex in (-0.195, 0.195):
        pts = [
            (ex - rw, 0.0, ey - rh), (ex + rw, 0.0, ey - rh),
            (ex + rw, 0.0, ey + rh), (ex - rw, 0.0, ey + rh),
        ]
        specs.append(StrokeSpec(points=pts, material="GP.Outline", line_width=10,
                                cyclic=True, fill_color=params.frame_color))
    return specs


@dataclass(frozen=True)
class TieParams:
    tie_color: tuple = (0.15, 0.15, 0.15, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "TieParams":
        return cls(tie_color=hex_to_rgba(colors.get("tie", "#222222")))


def draw_tie(lm: dict, params: TieParams) -> list[StrokeSpec]:
    neck_z  = lm["neck_bot"]
    waist_z = lm["waist_left"][1]
    knot  = [(-0.04, 0.02, neck_z - 0.02), (0.04, 0.02, neck_z - 0.02),
              (0.03, 0.02, neck_z - 0.12), (-0.03, 0.02, neck_z - 0.12)]
    blade = [(-0.03, 0.02, neck_z - 0.12), (0.03, 0.02, neck_z - 0.12),
              (0.05, 0.02, waist_z + 0.10), (0.0,  0.02, waist_z - 0.04),
              (-0.05, 0.02, waist_z + 0.10)]
    return [
        StrokeSpec(points=knot,  material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.tie_color),
        StrokeSpec(points=blade, material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.tie_color),
    ]


@dataclass(frozen=True)
class DressShirtParams:
    shirt_color: tuple = (0.40, 0.40, 0.36, 1.0)
    torso_hw_s:  float = 0.50
    arm_w:       float = 0.22
    hip_hw:      float = 0.62

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "DressShirtParams":
        return cls(
            shirt_color=hex_to_rgba(colors.get("shirt", "#8A8A7A")),
            torso_hw_s=anatomy.get("torso_hw_s", 0.50),
            arm_w=anatomy.get("arm_w",      0.22),
            hip_hw=anatomy.get("hip_hw",     0.62),
        )


def draw_dress_shirt(lm: dict, params: DressShirtParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    armpit_z = lm["armpit_left"][1]
    hip_z    = lm["hip_left"][1]
    arm_o    = params.torso_hw_s + 0.04
    sh_neck  = (params.torso_hw_s + params.arm_w) * 0.82

    body_pts = [
        ( 0.0,              0.0, neck_z),
        ( sh_neck,          0.0, neck_z),
        ( arm_o,            0.0, neck_z - 0.18),
        ( arm_o,            0.0, armpit_z),
        ( params.hip_hw,    0.0, hip_z),
        (-params.hip_hw,    0.0, hip_z),
        (-arm_o,            0.0, armpit_z),
        (-arm_o,            0.0, neck_z - 0.18),
        (-sh_neck,          0.0, neck_z),
    ]
    # Chest pocket on left breast
    sl_x = lm["shoulder_left"][0]
    px   = sl_x * 0.42
    pz   = neck_z - 0.32
    pocket = [
        (px - 0.06, 0.01, pz + 0.04), (px + 0.06, 0.01, pz + 0.04),
        (px + 0.06, 0.01, pz - 0.06), (px - 0.06, 0.01, pz - 0.06),
    ]
    return [
        StrokeSpec(points=body_pts, material="GP.Shirt", line_width=1, cyclic=True,
                   fill_color=params.shirt_color),
        StrokeSpec(points=pocket,   material="GP.Outline", line_width=8, cyclic=True),
    ]


@dataclass(frozen=True)
class TrousersWideParams:
    trouser_color: tuple = (0.14, 0.14, 0.14, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "TrousersWideParams":
        return cls(trouser_color=hex_to_rgba(colors.get("trousers", "#3A3A3A")))


def draw_trousers_wide(lm: dict, params: TrousersWideParams) -> list[StrokeSpec]:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    kl_x, kl_z = lm["knee_left"]
    kr_x, kr_z = lm["knee_right"]
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    cl_x, cl_z = lm["crotch_left"]
    cr_x, cr_z = lm["crotch_right"]
    extra = 0.06

    left_pts = [
        (cl_x,                  0.02, cl_z),
        (cl_x + 0.06,           0.02, kl_z),
        (cl_x + 0.05,           0.02, al_z),
        (al_x - 0.11 - extra,   0.02, al_z),
        (kl_x - 0.13 - extra,   0.02, kl_z),
        (hl_x - extra,          0.02, hl_z),
    ]
    right_pts = [
        (cr_x,                  0.02, cr_z),
        (cr_x - 0.06,           0.02, kr_z),
        (cr_x - 0.05,           0.02, ar_z),
        (ar_x + 0.11 + extra,   0.02, ar_z),
        (kr_x + 0.13 + extra,   0.02, kr_z),
        (hr_x + extra,          0.02, hr_z),
    ]
    return [
        StrokeSpec(points=left_pts,  material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.trouser_color),
        StrokeSpec(points=right_pts, material="GP.Suit", line_width=25, cyclic=True,
                   fill_color=params.trouser_color),
    ]


@dataclass(frozen=True)
class ShoesDressParams:
    shoe_color: tuple = (0.04, 0.04, 0.04, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ShoesDressParams":
        return cls(shoe_color=hex_to_rgba(colors.get("shoes", "#1A1A1A")))


def draw_shoes_dress(lm: dict, params: ShoesDressParams) -> list[StrokeSpec]:
    al_x, al_z = lm["ankle_left"]
    ar_x, ar_z = lm["ankle_right"]
    return [
        StrokeSpec(points=[
            (al_x - 0.15, 0.02, al_z),
            (al_x - 0.15, 0.02, al_z - 0.10),
            (al_x - 0.10, 0.02, al_z - 0.14),
            (al_x + 0.08, 0.02, al_z - 0.14),
            (al_x + 0.08, 0.02, al_z),
        ], material="GP.Suit", line_width=18, cyclic=True, fill_color=params.shoe_color),
        StrokeSpec(points=[
            (ar_x + 0.15, 0.02, ar_z),
            (ar_x + 0.15, 0.02, ar_z - 0.10),
            (ar_x + 0.10, 0.02, ar_z - 0.14),
            (ar_x - 0.08, 0.02, ar_z - 0.14),
            (ar_x - 0.08, 0.02, ar_z),
        ], material="GP.Suit", line_width=18, cyclic=True, fill_color=params.shoe_color),
    ]


# ── Corp + Sasha-field pieces ─────────────────────────────────────────────────

@dataclass(frozen=True)
class BodysuitParams:
    suit_color: tuple = (0.5, 0.0, 0.0, 1.0)
    hip_hw:     float = 0.62
    torso_hw_s: float = 0.50
    arm_w:      float = 0.22

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BodysuitParams":
        return cls(
            suit_color=hex_to_rgba(colors.get("bodysuit", "#AA0000")),
            hip_hw=anatomy.get("hip_hw", 0.62),
            torso_hw_s=anatomy.get("torso_hw_s", 0.50),
            arm_w=anatomy.get("arm_w", 0.22),
        )


def draw_bodysuit_seamless(lm: dict, params: BodysuitParams) -> list[StrokeSpec]:
    neck_z  = lm["neck_bot"]
    hip_z   = lm["hip_left"][1]
    ankle_z = lm["ankle_left"][1]
    arm_o   = params.torso_hw_s + params.arm_w
    body_pts = [
        (-arm_o * 0.82, 0.0, neck_z),
        (-arm_o,        0.0, neck_z - 0.18),
        (-params.hip_hw, 0.0, hip_z),
        (-0.34,          0.0, ankle_z),
        ( 0.34,          0.0, ankle_z),
        ( params.hip_hw, 0.0, hip_z),
        ( arm_o,         0.0, neck_z - 0.18),
        ( arm_o * 0.82,  0.0, neck_z),
    ]
    return [StrokeSpec(points=body_pts, material="GP.Suit", line_width=1, cyclic=True,
                       fill_color=params.suit_color)]


@dataclass(frozen=True)
class VisorParams:
    visor_color: tuple = (0.04, 0.04, 0.04, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "VisorParams":
        return cls(visor_color=hex_to_rgba(colors.get("visor", "#1A1A1A")))


def draw_visor_head(lm: dict, params: VisorParams) -> list[StrokeSpec]:
    head_rx = lm["head_rx"]
    mouth_z = lm["mouth_z"]
    brow_z  = lm["brow_z"]
    pts = [
        (-head_rx * 0.88, 0.01, mouth_z + 0.02),
        ( head_rx * 0.88, 0.01, mouth_z + 0.02),
        ( head_rx * 0.88, 0.01, brow_z + 0.06),
        (-head_rx * 0.88, 0.01, brow_z + 0.06),
    ]
    return [StrokeSpec(points=pts, material="GP.Accent", line_width=1, cyclic=True,
                       fill_color=params.visor_color)]


@dataclass(frozen=True)
class FieldVestParams:
    vest_color: tuple = (0.06, 0.08, 0.10, 1.0)
    torso_hw_s: float = 0.50

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "FieldVestParams":
        return cls(
            vest_color=hex_to_rgba(colors.get("vest", "#2A3447")),
            torso_hw_s=anatomy.get("torso_hw_s", 0.50),
        )


def draw_field_vest_sp(lm: dict, params: FieldVestParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    sl_x, sl_z = lm["shoulder_left"]
    sr_x, sr_z = lm["shoulder_right"]
    al_x, al_z = lm["armpit_left"]
    ar_x, ar_z = lm["armpit_right"]
    wl_x, wl_z = lm["waist_left"]
    wr_x, wr_z = lm["waist_right"]
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]

    neck_in  = 0.20
    vest_pts = [
        ( neck_in,       0.02, neck_z),
        ( sr_x * 1.25,   0.02, sr_z),
        ( ar_x * 1.25,   0.02, ar_z),
        ( wr_x * 1.10,   0.02, wr_z + 0.20),
        ( hr_x,          0.02, hr_z),
        ( hl_x,          0.02, hl_z),
        ( wl_x * 1.10,   0.02, wl_z + 0.20),
        ( al_x * 1.25,   0.02, al_z),
        ( sl_x * 1.25,   0.02, sl_z),
        (-neck_in,        0.02, neck_z),
    ]
    # Shoulder straps + chest pouches
    strap_l = [(sl_x * 0.5, 0.03, sl_z), (sl_x * 0.5, 0.03, sl_z - 0.60)]
    strap_r = [(sr_x * 0.5, 0.03, sr_z), (sr_x * 0.5, 0.03, sr_z - 0.60)]
    specs = [
        StrokeSpec(points=vest_pts, material="GP.Suit", line_width=30, cyclic=True,
                   fill_color=params.vest_color),
        StrokeSpec(points=strap_l, material="GP.Outline", line_width=12, cyclic=False),
        StrokeSpec(points=strap_r, material="GP.Outline", line_width=12, cyclic=False),
    ]
    for px, pz in [(-0.15, neck_z - 0.55), (-0.15, neck_z - 0.90),
                   ( 0.15, neck_z - 0.55), ( 0.15, neck_z - 0.90)]:
        specs.append(StrokeSpec(points=[
            (px - 0.08, 0.03, pz), (px + 0.08, 0.03, pz),
            (px + 0.08, 0.03, pz - 0.12), (px - 0.08, 0.03, pz - 0.12),
        ], material="GP.Outline", line_width=8, cyclic=True))
    return specs


@dataclass(frozen=True)
class ShirtCollarParams:
    shirt_color: tuple = (0.635, 0.812, 0.996, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ShirtCollarParams":
        return cls(shirt_color=hex_to_rgba(colors.get("shirt", "#B8D0E4")))


def draw_shirt_collar(lm: dict, params: ShirtCollarParams) -> list[StrokeSpec]:
    chin_z = lm["chin_z"]
    neck_z = lm["neck_bot"]
    pts = [
        (-0.10, 0.0, neck_z + 0.02), (0.10, 0.0, neck_z + 0.02),
        ( 0.12, 0.0, chin_z - 0.06), (-0.12, 0.0, chin_z - 0.06),
    ]
    return [StrokeSpec(points=pts, material="GP.Shirt", line_width=8, cyclic=True,
                       fill_color=params.shirt_color)]


@dataclass(frozen=True)
class BeltGlowParams:
    belt_color: tuple = (0.06, 0.08, 0.10, 1.0)
    glow_color: tuple = (0.0,  1.0,  1.0,  1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BeltGlowParams":
        return cls(
            belt_color=hex_to_rgba(colors.get("vest", "#2A3447")),
            glow_color=hex_to_rgba(colors.get("accent", "#00FFFF")),
        )


def draw_belt_glow(lm: dict, params: BeltGlowParams) -> list[StrokeSpec]:
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    belt_z = hl_z + 0.08
    buckle_x = hl_x + 0.05
    return [
        StrokeSpec(points=[(hl_x, 0.03, belt_z), (hr_x, 0.03, belt_z)],
                   material="GP.Suit", line_width=12, cyclic=False,
                   fill_color=params.belt_color),
        StrokeSpec(points=[(buckle_x, 0.03, belt_z - 0.05),
                           (buckle_x, 0.03, belt_z - 0.05)],
                   material="GP.Glow", line_width=18, cyclic=False,
                   fill_color=params.glow_color),
    ]
