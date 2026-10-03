import bpy
import math

from pipeline.draw.curves import catmull_rom, catmull_rom_closed  # noqa: F401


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
    _configure_gp_material(mat, fill_color, stroke_color, show_stroke, show_fill)
    return mat


def reuse_or_make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    show_stroke: bool = True,
    show_fill: bool = False,
) -> object:
    # Materials are file-global datablocks: new() on a taken name returns "<name>.001",
    # which breaks exact-name lookup, so an existing material is reconfigured instead.
    mat = bpy.data.materials.get(name)
    if mat is None:
        return make_gp_material(name, fill_color, stroke_color, show_stroke, show_fill)
    if mat.grease_pencil is None:
        bpy.data.materials.create_gpencil_data(mat)
    _configure_gp_material(mat, fill_color, stroke_color, show_stroke, show_fill)
    return mat


def _configure_gp_material(mat, fill_color, stroke_color, show_stroke, show_fill) -> None:
    gp = mat.grease_pencil
    gp.show_stroke = show_stroke
    gp.show_fill = show_fill
    if fill_color is not None:
        gp.fill_color = fill_color
    else:
        gp.fill_color = (0.0, 0.0, 0.0, 0.0)
    gp.color = stroke_color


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


def _own_fill_id(drawing) -> int:
    # Strokes sharing a fill_id are filled as one even-odd shape (verified in 5.1:
    # a shared -1 dropped every overlapped fill, a shared 0 dropped all of them),
    # so each stroke gets an id of its own.
    return len(drawing.strokes)


_LEAD_IN = 0.15
_LEAD_IN_START = 0.5


def _envelope(i: int, n: int, cyclic: bool, taper: float) -> float:
    if cyclic or taper <= 0.0 or n < 2:
        return 1.0
    t = i / (n - 1)
    lead = _LEAD_IN_START + (1.0 - _LEAD_IN_START) * min(t / _LEAD_IN, 1.0)
    falloff = 1.0 - taper * t
    return max(min(lead, falloff), 0.05)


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
    stroke.fill_id = _own_fill_id(drawing)
    base_radius = line_width / 1000.0
    n = len(points)
    for i, co in enumerate(points):
        r = base_radius * _envelope(i, n, cyclic, taper)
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
    stroke.fill_id = _own_fill_id(drawing)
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
    stroke.fill_id = _own_fill_id(drawing)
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


from pipeline.gp.domain.stroke_spec import GpAdapterBase, StrokeSpec


class GpAdapter(GpAdapterBase):
    def apply(self, layers: dict, specs: list[StrokeSpec], gp_data) -> None:
        for spec in specs:
            mat_idx = self._get_mat_idx(gp_data, spec.material)
            layer_key = spec.layer if spec.layer in layers else "color"
            frame = layers.get(layer_key)
            if frame is None:
                print(f"[GpAdapter] no frame for layer {spec.layer!r}, spec skipped")
                continue
            add_curve_stroke(
                frame, spec.points,
                mat_idx=mat_idx,
                line_width=spec.line_width,
                cyclic=spec.cyclic,
                taper=spec.taper,
            )

    def _get_mat_idx(self, gp_data, name: str) -> int:
        for i, mat in enumerate(gp_data.materials):
            if mat and mat.name == name:
                return i
        print(f"[GpAdapter] material {name!r} not found, using index 0")
        return 0
