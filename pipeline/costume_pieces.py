import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_polyline_stroke


def _get_mat_idx(gp_data, mat_name: str) -> int:
    for i, mat in enumerate(gp_data.materials):
        if mat and mat.name == mat_name:
            return i
    return 0


def _get_fill_color(gp_data, mat_name: str):
    for mat in gp_data.materials:
        if mat and mat.name == mat_name:
            gp = getattr(mat, "grease_pencil", None)
            if gp and gp.show_fill:
                return tuple(gp.fill_color)
    return None


def _draw_jacket_body(frame, lm: dict, suit_mat_idx: int, suit_fill=None) -> None:
    _, neck_z  = lm["neck_bottom"]
    sl_x, _   = lm["shoulder_left"]
    sr_x, _   = lm["shoulder_right"]
    _, waist_z = lm["waist_left"]
    hl_x, hl_z = lm["hip_left"]
    hr_x, hr_z = lm["hip_right"]
    armpit_z   = neck_z - (neck_z - waist_z) * 0.18

    # Arm outer edge = TORSO_HW_S(0.55) + ARM_W(0.22) + gap(0.01) = 0.78
    arm_o = 0.78

    # Left panel — covers full shoulder width at top, then slopes to shoulder seam
    add_polyline_stroke(frame, [
        ( 0.0,   0.01, neck_z),
        ( arm_o, 0.01, neck_z),
        ( arm_o, 0.01, neck_z - 0.10),
        ( sr_x + 0.04, 0.01, neck_z - 0.30),
        ( sr_x + 0.03, 0.01, armpit_z),
        ( 0.36,  0.01, waist_z + 0.08),
        ( hr_x,  0.01, hr_z),
        ( 0.0,   0.01, hr_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)

    # Right panel — mirror
    add_polyline_stroke(frame, [
        ( 0.0,    0.01, neck_z),
        (-arm_o,  0.01, neck_z),
        (-arm_o,  0.01, neck_z - 0.10),
        ( sl_x - 0.04, 0.01, neck_z - 0.30),
        ( sl_x - 0.03, 0.01, armpit_z),
        (-0.36,   0.01, waist_z + 0.08),
        ( hl_x,   0.01, hl_z),
        ( 0.0,    0.01, hl_z),
    ], mat_idx=suit_mat_idx, line_width=1, cyclic=True, fill_color=suit_fill)


def _draw_shirt_v(frame, lm: dict, shirt_mat_idx: int, shirt_fill=None) -> None:
    _, neck_z  = lm["neck_bottom"]
    _, waist_z = lm["waist_left"]
    button_z   = waist_z + 0.10

    add_polyline_stroke(frame, [
        (-0.08, 0.02, neck_z),
        ( 0.08, 0.02, neck_z),
        ( 0.29, 0.02, button_z + 0.12),
        ( 0.26, 0.02, button_z),
        ( 0.0,  0.02, button_z - 0.10),
        (-0.26, 0.02, button_z),
        (-0.29, 0.02, button_z + 0.12),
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
        ( 0.30,         0.03, button_z + 0.12),
        ( 0.27,         0.03, button_z + 0.02),
    ], mat_idx=suit_mat_idx, line_width=2, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame, [
        ( 0.08, -0.03, neck_z),
        ( 0.27, -0.03, button_z + 0.02),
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
        (-0.30,         0.03, button_z + 0.12),
        (-0.27,         0.03, button_z + 0.02),
    ], mat_idx=suit_mat_idx, line_width=2, cyclic=True, fill_color=suit_fill)

    add_polyline_stroke(frame, [
        (-0.08, -0.03, neck_z),
        (-0.27, -0.03, button_z + 0.02),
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
    for bz in (waist_z + 0.14, waist_z - 0.02):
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
