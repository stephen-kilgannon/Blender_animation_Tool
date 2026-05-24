import bpy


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


def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
    show_stroke: bool = True,
) -> object:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    if fill_color is not None:
        gp.show_fill = True
        gp.fill_color = fill_color
    else:
        gp.show_fill = False
    gp.show_stroke = show_stroke
    gp.color = stroke_color
    return mat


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
    # GP 2D canvas is on the XZ plane; world-Y carries the z depth offset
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


def new_gp_layer(gp_data, name: str) -> object:
    layer = gp_data.layers.new(name)
    layer.name = name  # GP v3 uses .name; GP v2 used .info
    layer.use_lights = False
    return layer


def new_gp_frame(layer, frame_number: int = 1) -> object:
    return layer.frames.new(frame_number=frame_number)
