import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import math
from pipeline.gp_utils import (
    make_gp_material, add_polyline_stroke, new_gp_layer, new_gp_frame,
)
from pipeline.emotion_frames import EMOTION_FRAME_MAP

_EMOTION_FACE = {
    "Angry":    dict(brow_inner_lift=-0.12,  brow_outer_lift=0.05,  mouth="frown"),
    "Stressed": dict(brow_inner_lift=0.12,   brow_outer_lift=0.10,  mouth="open"),
    "Happy":    dict(brow_inner_lift=0.06,   brow_outer_lift=0.09,  mouth="smile"),
    "Focused":  dict(brow_inner_lift=-0.07,  brow_outer_lift=0.01,  mouth="flat"),
    "Defeated": dict(brow_inner_lift=0.10,   brow_outer_lift=-0.05, mouth="frown"),
}

HEAD_W = 0.85

MATERIALS = [
    ("GP.Outline", None,                        (0.0, 0.0, 0.0, 1.0)),
    ("GP.Skin",    (0.96, 0.80, 0.65,  1.0),   (0.0, 0.0, 0.0, 1.0)),
    ("GP.Shirt",   (0.635, 0.812, 0.996, 1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Suit",    (0.0,   0.20,  0.40,  1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Hair",    (0.20,  0.20,  0.20,  1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Accent",  (0.0,   1.0,   1.0,   1.0), (0.0, 0.0, 0.0, 1.0)),
    ("GP.Glow",    (0.0,   1.0,   1.0,   1.0), None),
]

LAYERS = ["body_outline", "body_detail", "face", "hair", "landmarks"]

_MAT_FILLS = {name: fill for name, fill, _ in MATERIALS}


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


def _add_head_oval(frame, lm: dict, mat_idx: int, line_width: int = 25,
                   fill_color=None) -> None:
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    cz = (ht + ch) / 2
    pts = _oval_points(cx=0.0, cz=cz, rx=lm["head_rx"], rz=lm["head_rz"], n=8)
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True,
                        fill_color=fill_color)


def _add_neck(frame, lm: dict, mat_idx: int, line_width: int = 25,
              fill_color=None) -> None:
    _, chin_z = lm["chin"]
    _, neck_z = lm["neck_bottom"]
    pts = [
        (-0.12, 0.0, chin_z),
        ( 0.12, 0.0, chin_z),
        ( 0.20, 0.0, neck_z),
        (-0.20, 0.0, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True,
                        fill_color=fill_color)


def _add_body_contour(frame, lm: dict, mat_idx: int, line_width: int = 25,
                      fill_color=None) -> None:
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
    bow = 0.04

    rm1_x = ar_x + (wr_x - ar_x) * 0.35 - bow
    rm1_z = ar_z + (wr_z - ar_z) * 0.35
    rm2_x = ar_x + (wr_x - ar_x) * 0.70 - bow
    rm2_z = ar_z + (wr_z - ar_z) * 0.70
    rh1_x = (wr_x + hr_x) * 0.50 + 0.02
    rh1_z = (wr_z + hr_z) * 0.50

    lm2_x = al_x + (wl_x - al_x) * 0.70 + bow
    lm2_z = rm2_z
    lm1_x = al_x + (wl_x - al_x) * 0.35 + bow
    lm1_z = rm1_z
    lh1_x = (wl_x + hl_x) * 0.50 - 0.02
    lh1_z = rh1_z

    pts = [
        ( neck_in, 0.0, neck_z),
        ( sr_x,    0.0, sr_z),
        ( ar_x,    0.0, ar_z),
        ( rm1_x,   0.0, rm1_z),
        ( rm2_x,   0.0, rm2_z),
        ( wr_x,    0.0, wr_z),
        ( rh1_x,   0.0, rh1_z),
        ( hr_x,    0.0, hr_z),
        ( cr_x,    0.0, cr_z),
        ( cl_x,    0.0, cl_z),
        ( hl_x,    0.0, hl_z),
        ( lh1_x,   0.0, lh1_z),
        ( wl_x,    0.0, wl_z),
        ( lm2_x,   0.0, lm2_z),
        ( lm1_x,   0.0, lm1_z),
        ( al_x,    0.0, al_z),
        ( sl_x,    0.0, sl_z),
        (-neck_in, 0.0, neck_z),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True,
                        fill_color=fill_color)


def _add_arm(frame, lm: dict, mat_idx: int, line_width: int = 25, side: str = "left",
             fill_color=None) -> None:
    sx, sz = lm[f"shoulder_{side}"]
    ex, ez = lm[f"elbow_{side}"]
    wx, wz = lm[f"wrist_{side}"]
    ax, az = lm[f"armpit_{side}"]
    body_dir = 1 if sx < 0 else -1
    pts = [
        (sx,                    0.0, sz),
        (ex,                    0.0, ez),
        (wx,                    0.0, wz),
        (wx + 0.14 * body_dir,  0.0, wz),
        (ex + 0.14 * body_dir,  0.0, ez),
        (ax,                    0.0, az),
    ]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True,
                        fill_color=fill_color)


def _add_leg(frame, lm: dict, mat_idx: int, line_width: int = 25, side: str = "left",
             fill_color=None) -> None:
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
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width, cyclic=True,
                        fill_color=fill_color)


def _add_face(frame, lm: dict, mat_idx: int, line_width: int = 10,
              brow_inner_lift: float = 0.0, brow_outer_lift: float = 0.0,
              mouth: str = "flat") -> None:
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    hh = ht - ch

    eye_z  = ht - 0.40 * hh
    brow_z = ht - 0.30 * hh
    nose_top_z = ht - 0.55 * hh
    nose_z = ht - 0.60 * hh
    mth_z  = ht - 0.75 * hh

    add_polyline_stroke(frame, [(-0.20, 0, eye_z), (-0.08, 0, eye_z)],
                        mat_idx=mat_idx, line_width=40)
    add_polyline_stroke(frame, [(0.08, 0, eye_z), (0.20, 0, eye_z)],
                        mat_idx=mat_idx, line_width=40)

    bl_inner = brow_z + brow_inner_lift
    bl_outer = brow_z + brow_outer_lift
    add_polyline_stroke(frame, [(-0.22, 0, bl_outer), (-0.08, 0, bl_inner + 0.04)],
                        mat_idx=mat_idx, line_width=line_width)
    add_polyline_stroke(frame, [(0.08, 0, bl_inner + 0.04), (0.22, 0, bl_outer)],
                        mat_idx=mat_idx, line_width=line_width)

    add_polyline_stroke(frame, [(-0.05, 0, nose_z), (0.0, 0, nose_top_z), (0.05, 0, nose_z)],
                        mat_idx=mat_idx, line_width=line_width)

    if mouth == "smile":
        pts = [(-0.12, 0, mth_z), (-0.04, 0, mth_z + 0.04), (0.04, 0, mth_z + 0.04), (0.12, 0, mth_z)]
    elif mouth == "frown":
        pts = [(-0.12, 0, mth_z + 0.05), (-0.04, 0, mth_z), (0.04, 0, mth_z), (0.12, 0, mth_z + 0.05)]
    elif mouth == "open":
        pts = [(-0.10, 0, mth_z + 0.04), (-0.04, 0, mth_z - 0.02), (0.04, 0, mth_z - 0.02), (0.10, 0, mth_z + 0.04)]
    else:
        pts = [(-0.12, 0, mth_z + 0.03), (-0.04, 0, mth_z), (0.04, 0, mth_z), (0.12, 0, mth_z + 0.03)]
    add_polyline_stroke(frame, pts, mat_idx=mat_idx, line_width=line_width)


def _add_power_bob(frame, lm: dict, mat_idx: int, line_width: int = 15) -> None:
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    rx = lm["head_rx"]

    add_polyline_stroke(frame,
        [(-rx * 0.90, 0, ht - 0.05), (-rx * 0.50, 0, ht + 0.02),
         (0.0,        0, ht + 0.04), ( rx * 0.50, 0, ht + 0.02),
         ( rx * 0.90, 0, ht - 0.05)],
        mat_idx=mat_idx, line_width=line_width)

    add_polyline_stroke(frame,
        [(-rx * 0.90, 0, ht - 0.05), (-rx * 1.10, 0, ht - 0.40),
         (-rx * 1.15, 0, ht - 0.75), (-rx * 1.10, 0, ht - 1.00),
         (-rx * 0.85, 0, ch + 0.08)],
        mat_idx=mat_idx, line_width=line_width)

    add_polyline_stroke(frame,
        [( rx * 0.90, 0, ht - 0.05), ( rx * 1.10, 0, ht - 0.40),
         ( rx * 1.15, 0, ht - 0.75), ( rx * 1.10, 0, ht - 1.00),
         ( rx * 0.85, 0, ch + 0.08)],
        mat_idx=mat_idx, line_width=line_width)

    add_polyline_stroke(frame,
        [(-rx * 0.80, 0, ch + 0.08), (-rx * 0.95, 0, ch + 0.02),
         (-rx * 0.78, 0, ch - 0.06)],
        mat_idx=mat_idx, line_width=line_width - 3)

    add_polyline_stroke(frame,
        [( rx * 0.80, 0, ch + 0.08), ( rx * 0.95, 0, ch + 0.02),
         ( rx * 0.78, 0, ch - 0.06)],
        mat_idx=mat_idx, line_width=line_width - 3)

    add_polyline_stroke(frame,
        [(-rx * 0.78, 0, ch - 0.06), (-rx * 0.30, 0, ch - 0.16),
         (0.0,        0, ch - 0.18), ( rx * 0.30, 0, ch - 0.16),
         ( rx * 0.78, 0, ch - 0.06)],
        mat_idx=mat_idx, line_width=line_width - 5)


def _add_debug_landmarks(frame, lm: dict, mat_idx: int, line_width: int = 5) -> None:
    sz = 0.03
    for val in lm.values():
        if not isinstance(val, tuple):
            continue
        x, z = val
        add_polyline_stroke(frame, [(x - sz, 0, z), (x + sz, 0, z)],
                            mat_idx=mat_idx, line_width=line_width)
        add_polyline_stroke(frame, [(x, 0, z - sz), (x, 0, z + sz)],
                            mat_idx=mat_idx, line_width=line_width)


def build_sasha_body(output_path: str, head_count: float = 6.8) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.name = "HUM.GP"
    gp_data = gp_obj.data
    gp_data.name = "HUM.GP"

    while len(gp_data.materials) > 0:
        gp_data.materials.pop(index=0)

    mat_index = {}
    for name, fill, stroke in MATERIALS:
        mat = make_gp_material(name, fill_color=fill,
                               stroke_color=stroke if stroke else (0, 0, 0, 1))
        if fill is None:
            mat.grease_pencil.show_fill = False
        if stroke is None:
            mat.grease_pencil.show_stroke = False
        gp_data.materials.append(mat)
        mat_index[name] = len(gp_data.materials) - 1

    layers = {}
    for name in LAYERS:
        layers[name] = new_gp_layer(gp_data, name)

    lm = compute_landmarks(head_count)
    out_idx   = mat_index["GP.Outline"]
    skin_idx  = mat_index["GP.Skin"]
    shirt_idx = mat_index["GP.Shirt"]
    suit_idx  = mat_index["GP.Suit"]
    hair_idx  = mat_index["GP.Hair"]

    skin_fill  = _MAT_FILLS["GP.Skin"]
    shirt_fill = _MAT_FILLS["GP.Shirt"]
    suit_fill  = _MAT_FILLS["GP.Suit"]

    out_frame = new_gp_frame(layers["body_outline"], 1)
    _add_head_oval(out_frame, lm, mat_idx=skin_idx, line_width=25, fill_color=skin_fill)
    _add_neck(out_frame, lm, mat_idx=skin_idx, line_width=25, fill_color=skin_fill)
    _add_body_contour(out_frame, lm, mat_idx=shirt_idx, line_width=25, fill_color=shirt_fill)
    _add_arm(out_frame, lm, mat_idx=suit_idx, line_width=25, side="left", fill_color=suit_fill)
    _add_arm(out_frame, lm, mat_idx=suit_idx, line_width=25, side="right", fill_color=suit_fill)
    _add_leg(out_frame, lm, mat_idx=suit_idx, line_width=25, side="left", fill_color=suit_fill)
    _add_leg(out_frame, lm, mat_idx=suit_idx, line_width=25, side="right", fill_color=suit_fill)

    field_frame = new_gp_frame(layers["body_outline"], 20)
    _add_head_oval(field_frame, lm, mat_idx=skin_idx, line_width=25, fill_color=skin_fill)
    _add_neck(field_frame, lm, mat_idx=skin_idx, line_width=25, fill_color=skin_fill)
    _add_body_contour(field_frame, lm, mat_idx=shirt_idx, line_width=25, fill_color=shirt_fill)
    _add_arm(field_frame, lm, mat_idx=shirt_idx, line_width=25, side="left", fill_color=shirt_fill)
    _add_arm(field_frame, lm, mat_idx=shirt_idx, line_width=25, side="right", fill_color=shirt_fill)
    _add_leg(field_frame, lm, mat_idx=suit_idx, line_width=25, side="left", fill_color=suit_fill)
    _add_leg(field_frame, lm, mat_idx=suit_idx, line_width=25, side="right", fill_color=suit_fill)

    face_frame = new_gp_frame(layers["face"], 1)
    _add_face(face_frame, lm, mat_idx=out_idx, line_width=10)

    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        if emotion == "Neutral":
            continue
        emo_cfg = _EMOTION_FACE.get(emotion, {})
        emo_face_frame = new_gp_frame(layers["face"], frame_num)
        _add_face(emo_face_frame, lm, mat_idx=out_idx, line_width=10, **emo_cfg)

    field_face_frame = new_gp_frame(layers["face"], 20)
    _add_face(field_face_frame, lm, mat_idx=out_idx, line_width=10)

    hair_frame = new_gp_frame(layers["hair"], 1)
    _add_power_bob(hair_frame, lm, mat_idx=hair_idx, line_width=15)

    lm_frame = new_gp_frame(layers["landmarks"], 1)
    _add_debug_landmarks(lm_frame, lm, mat_idx=out_idx, line_width=5)
    layers["landmarks"].hide = True

    coll = bpy.data.collections.new("HUM_Template")
    bpy.context.scene.collection.children.link(coll)
    for c in list(gp_obj.users_collection):
        c.objects.unlink(gp_obj)
    coll.objects.link(gp_obj)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)


if __name__ == "__main__":
    import sys
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/sasha_body.blend"
    build_sasha_body(output)
    print(f"[gen_sasha_body] Saved: {output}")
