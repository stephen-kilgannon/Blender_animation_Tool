import bpy


def hex_to_rgba(hex_str: str) -> tuple:
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (r, g, b, 1.0)


def make_gp_material(
    name: str,
    fill_color=None,
    stroke_color=(0.0, 0.0, 0.0, 1.0),
) -> object:
    mat = bpy.data.materials.new(name=name)
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    if fill_color is not None:
        gp.show_fill = True
        gp.fill_color = fill_color
    else:
        gp.show_fill = False
    gp.show_stroke = True
    gp.color = stroke_color
    return mat


def add_rect_stroke(frame, x0: float, y0: float, x1: float, y1: float,
                    z: float = 0.0, mat_idx: int = 0, line_width: int = 25) -> None:
    stroke = frame.strokes.new()
    stroke.material_index = mat_idx
    stroke.line_width = line_width
    stroke.use_cyclic = True
    stroke.points.add(count=4)
    # GP 2D canvas is on the XZ plane; world-Y carries the z depth offset
    coords = [(x0, z, y0), (x1, z, y0), (x1, z, y1), (x0, z, y1)]
    for i, co in enumerate(coords):
        stroke.points[i].co = co


def add_polyline_stroke(frame, points: list, mat_idx: int = 0,
                        line_width: int = 10, cyclic: bool = False) -> None:
    stroke = frame.strokes.new()
    stroke.material_index = mat_idx
    stroke.line_width = line_width
    stroke.use_cyclic = cyclic
    stroke.points.add(count=len(points))
    for i, co in enumerate(points):
        stroke.points[i].co = co


def new_gp_layer(gp_data, name: str) -> object:
    layer = gp_data.layers.new(name)
    layer.info = name
    return layer


def new_gp_frame(layer, frame_number: int = 1) -> object:
    return layer.frames.new(frame_number=frame_number)
