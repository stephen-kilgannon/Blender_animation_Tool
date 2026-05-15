"""Test fill_opacity values > 1.0 and explicit stroke.fill_color in GP v3."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke


def test(label, fill_opacity_val, stroke_fill_rgba=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    print(f"  view_transform after set: {scene.view_settings.view_transform}")

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
        bg.inputs[1].default_value = 1.0
    scene.world = world

    mat = bpy.data.materials.new("T")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = (1.0, 0.0, 0.0, 1.0)
    gp.show_stroke = True
    gp.color = (1.0, 0.0, 0.0, 1.0)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    while len(gp_obj.data.materials) > 0:
        gp_obj.data.materials.pop(index=0)
    gp_obj.data.materials.append(mat)

    layer = gp_obj.data.layers.new("fill")
    frame = layer.frames.new(frame_number=1)
    add_rect_stroke(frame, -0.4, -0.4, 0.4, 0.4, mat_idx=0, line_width=1)

    stroke = list(frame.drawing.strokes)[0]
    stroke.fill_opacity = fill_opacity_val
    if stroke_fill_rgba is not None:
        stroke.fill_color = stroke_fill_rgba
    print(f"  stroke.fill_opacity={stroke.fill_opacity}, stroke.fill_color={tuple(round(x,2) for x in stroke.fill_color)}")

    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"fo2_{label}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(outfile)
    idx = (32 * 64 + 32) * 4
    ri, gi, bi = int(img.pixels[idx]*255), int(img.pixels[idx+1]*255), int(img.pixels[idx+2]*255)
    print(f"fill_opacity={fill_opacity_val:.2f} stroke_fill={stroke_fill_rgba}  → R={ri} G={gi} B={bi}")


# Test fill_opacity above 1.0 to see if it can reach full brightness
test("op1.0",  1.0)
test("op2.0",  2.0)
test("op4.0",  4.0)
test("op8.0",  8.0)

# Test with explicit stroke.fill_color set
test("sfcol",  1.0, stroke_fill_rgba=(1.0, 0.0, 0.0, 1.0))
test("sfcol4", 4.0, stroke_fill_rgba=(1.0, 0.0, 0.0, 1.0))
