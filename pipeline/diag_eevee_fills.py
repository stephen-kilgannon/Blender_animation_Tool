"""Test EEVEE GP fill rendering using bpy.data.images pixel sampling."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def render_flat_colour(fill_rgba: tuple, label: str) -> tuple:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.5, 0.5, 0.5, 1.0)
        bg.inputs[1].default_value = 1.0
    scene.world = world

    mat = bpy.data.materials.new("TestFill")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = fill_rgba
    gp.show_stroke = True
    gp.color = fill_rgba

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    while len(gp_obj.data.materials) > 0:
        gp_obj.data.materials.pop(index=0)
    gp_obj.data.materials.append(mat)

    layer = gp_obj.data.layers.new("fill")
    frame = layer.frames.new(frame_number=1)
    from pipeline.gp_utils import add_rect_stroke
    add_rect_stroke(frame, -0.4, -0.4, 0.4, 0.4, mat_idx=0, line_width=1)

    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"eevee_fill_{label}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(outfile)
    # Blender images: pixels are stored bottom-to-top, RGBA floats
    # Centre pixel: row=32, col=32 from bottom
    idx = (32 * 64 + 32) * 4
    r, g, b = img.pixels[idx], img.pixels[idx+1], img.pixels[idx+2]
    ri, gi, bi = int(r * 255), int(g * 255), int(b * 255)
    stored = tuple(round(x, 3) for x in fill_rgba[:3])
    print(f"fill_color={stored}  →  rendered R={ri} G={gi} B={bi}")
    return (ri, gi, bi)


render_flat_colour((1.0, 0.0, 0.0, 1.0), "red")
render_flat_colour((0.0, 1.0, 1.0, 1.0), "cyan")
render_flat_colour((0.784, 0.722, 0.604, 1.0), "beige")
