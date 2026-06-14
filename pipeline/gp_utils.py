import bpy
import math


def _srgb_to_linear(v: float) -> float:
    if v <= 0.04045:
        return v / 12.92
    return ((v + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_str: str) -> tuple:
    h = hex_str.lstrip("#")
    r = _srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = _srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = _srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, 1.0)


def darken(rgba: tuple, factor: float) -> tuple:
    r, g, b, a = rgba
    return (r * (1.0 - factor), g * (1.0 - factor), b * (1.0 - factor), a)


def lighten(rgba: tuple, factor: float) -> tuple:
    r, g, b, a = rgba
    return (r + (1.0 - r) * factor, g + (1.0 - g) * factor, b + (1.0 - b) * factor, a)


def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    show_stroke: bool = True,
    show_fill: bool = False,
) -> object:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    mat.use_nodes = False  # Principled BSDF node tree overrides GP fill_color if True
    gp = mat.grease_pencil
    gp.show_stroke = show_stroke
    gp.show_fill = show_fill
    if fill_color is not None:
        gp.fill_color = fill_color
    gp.color = stroke_color
    return mat


def bezier_oval(cx: float, cz: float, rx: float, rz: float, n: int = 200, y: float = 0.0) -> list:
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), y, cz + rz * math.sin(a)))
    return pts


def bezier_oval_side(cy: float, cz: float, ry: float, rz: float, n: int = 200, x: float = 0.0) -> list:
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((x, cy + ry * math.cos(a), cz + rz * math.sin(a)))
    return pts


def catmull_rom(control_pts: list, subdivisions: int = 12) -> list:
    n = len(control_pts)
    if n < 2:
        return list(control_pts)

    def _interp(p0, p1, p2, p3, t):
        t2 = t * t
        t3 = t2 * t
        return tuple(
            0.5 * (
                2 * p1[i]
                + (-p0[i] + p2[i]) * t
                + (2*p0[i] - 5*p1[i] + 4*p2[i] - p3[i]) * t2
                + (-p0[i] + 3*p1[i] - 3*p2[i] + p3[i]) * t3
            )
            for i in range(3)
        )

    pts = []
    for seg in range(n - 1):
        p0 = control_pts[max(0, seg - 1)]
        p1 = control_pts[seg]
        p2 = control_pts[min(n - 1, seg + 1)]
        p3 = control_pts[min(n - 1, seg + 2)]
        for j in range(subdivisions):
            t = j / subdivisions
            pts.append(_interp(p0, p1, p2, p3, t))
    return pts


def add_curve_stroke(
    frame,
    points: list,
    mat_idx: int = 0,
    line_width: int = 10,
    cyclic: bool = False,
    taper: float = 0.0,
) -> None:
    drawing = frame.drawing
    drawing.add_strokes([len(points)])
    stroke = drawing.strokes[-1]
    stroke.material_index = mat_idx
    stroke.cyclic = cyclic
    stroke.fill_opacity = 1.0
    base_radius = line_width / 1000.0
    n = len(points)
    for i, co in enumerate(points):
        t = i / max(n - 1, 1)
        envelope = (1.0 - taper) + taper * 4.0 * t * (1.0 - t)
        r = base_radius * max(envelope, 0.001 if taper > 0 else 1.0)
        stroke.points[i].position = co
        stroke.points[i].radius = r
        stroke.points[i].opacity = 1.0


def add_rect_stroke(frame, x0: float, y0: float, x1: float, y1: float,
                    z: float = 0.0, mat_idx: int = 0, line_width: int = 25,
                    fill_color=None) -> None:
    drawing = frame.drawing
    drawing.add_strokes([4])
    stroke = drawing.strokes[-1]
    stroke.material_index = mat_idx
    stroke.cyclic = True
    stroke.fill_opacity = 1.0
    radius = line_width / 1000.0
    coords = [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)]
    for i, co in enumerate(coords):
        stroke.points[i].position = co
        stroke.points[i].radius = radius
        stroke.points[i].opacity = 1.0


def add_polyline_stroke(frame, points: list, mat_idx: int = 0,
                        line_width: int = 10, cyclic: bool = False,
                        fill_color=None) -> None:
    drawing = frame.drawing
    drawing.add_strokes([len(points)])
    stroke = drawing.strokes[-1]
    stroke.material_index = mat_idx
    stroke.cyclic = cyclic
    stroke.fill_opacity = 1.0
    radius = line_width / 1000.0
    for i, co in enumerate(points):
        stroke.points[i].position = co
        stroke.points[i].radius = radius
        stroke.points[i].opacity = 1.0


def new_gp_layer(gp_data, name: str, blend_mode: str = "REGULAR") -> object:
    layer = gp_data.layers.new(name)
    layer.name = name
    layer.blend_mode = blend_mode
    layer.use_lights = False
    return layer


def new_gp_frame(layer, frame_number: int = 1) -> object:
    existing = next((f for f in layer.frames if f.frame_number == frame_number), None)
    return existing if existing is not None else layer.frames.new(frame_number=frame_number)


def refresh_strokes_for_cdt(gp_data) -> None:
    # GP v3 CDT (fill triangulation) only fires for strokes created in the
    # current session. Strokes loaded from a .blend file are "stale" and render
    # with no fill. Delete and recreate every stroke to make them fresh so CDT
    # fires at render time. propagate_fill_colors must be called after this.
    for layer in gp_data.layers:
        for frame in layer.frames:
            drawing = frame.drawing
            n = len(drawing.strokes)
            if n == 0:
                continue
            saved = []
            for s in drawing.strokes:
                saved.append({
                    "mat": s.material_index,
                    "cyclic": s.cyclic,
                    "pts": [(p.position[0], p.position[1], p.position[2]) for p in s.points],
                    "radii": [p.radius for p in s.points],
                })
            drawing.remove_strokes(indices=list(range(n)))
            for d in saved:
                m = len(d["pts"])
                drawing.add_strokes([m])
                s = drawing.strokes[-1]
                s.material_index = d["mat"]
                s.cyclic = d["cyclic"]
                for i, (co, r) in enumerate(zip(d["pts"], d["radii"])):
                    s.points[i].position = co
                    s.points[i].radius = r


def propagate_fill_colors(gp_data) -> None:
    # GP v3: mat.grease_pencil.fill_color is metadata only; actual fill needs
    # stroke.fill_id != 0 (enables CDT triangulation) + stroke.fill_color.
    for layer in gp_data.layers:
        for frame in layer.frames:
            for stroke in frame.drawing.strokes:
                mat_idx = stroke.material_index
                if mat_idx >= len(gp_data.materials):
                    continue
                mat = gp_data.materials[mat_idx]
                if mat is None:
                    continue
                gp_mat = getattr(mat, "grease_pencil", None)
                if gp_mat is None:
                    continue
                fc = gp_mat.fill_color
                if gp_mat.show_fill and fc[3] > 0:
                    stroke.fill_id = 1
                    stroke.fill_color = (fc[0], fc[1], fc[2], fc[3])
                    stroke.fill_opacity = 1.0
