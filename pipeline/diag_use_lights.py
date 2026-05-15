"""Test layer.use_lights=False to get full GP fill brightness."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke


def test(label, use_lights):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs[1].default_value = 1.0
    scene.world = world

    mat = bpy.data.materials.new("T")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = (1.0, 0.0, 0.0, 1.0)
    gp.show_stroke = False

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    while len(gp_obj.data.materials) > 0:
        gp_obj.data.materials.pop(index=0)
    gp_obj.data.materials.append(mat)

    layer = gp_obj.data.layers.new("fill")
    layer.use_lights = use_lights
    frame = layer.frames.new(frame_number=1)
    add_rect_stroke(frame, -0.4, -0.4, 0.4, 0.4, mat_idx=0, line_width=1)
    stroke = list(frame.drawing.strokes)[0]
    stroke.fill_opacity = 1.0

    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"ul_{label}.exr")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(outfile)
    idx = (32 * 64 + 32) * 4
    r = img.pixels[idx]
    print(f"use_lights={use_lights}  →  linear R={r:.4f}  (sRGB ~{int(r**0.4545*255)})")
    bpy.data.images.remove(img)


test("lights_on",  True)
test("lights_off", False)
