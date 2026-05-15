"""Find what actually controls GP fill colour in Blender 5.0."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke


def test(label, setup_fn):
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
    bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs[1].default_value = 1.0
    scene.world = world

    mat = bpy.data.materials.new("T")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = (1.0, 0.0, 0.0, 1.0)
    gp.show_stroke = False
    setup_fn(gp, mat)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    while len(gp_obj.data.materials) > 0:
        gp_obj.data.materials.pop(index=0)
    gp_obj.data.materials.append(mat)

    layer = gp_obj.data.layers.new("fill")
    frame = layer.frames.new(frame_number=1)
    add_rect_stroke(frame, -0.4, -0.4, 0.4, 0.4, mat_idx=0, line_width=1)
    stroke = list(frame.drawing.strokes)[0]
    stroke.fill_opacity = 1.0

    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"gcs_{label}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(outfile)
    idx = (32 * 64 + 32) * 4
    ri, gi, bi = int(img.pixels[idx]*255), int(img.pixels[idx+1]*255), int(img.pixels[idx+2]*255)
    print(f"[{label}]  R={ri} G={gi} B={bi}")
    bpy.data.images.remove(img)


# A: green fill_color (not red) — does colour change?
test("green_fill", lambda gp, m: setattr(gp, 'fill_color', (0.0, 1.0, 0.0, 1.0)))

# B: blue fill_color
test("blue_fill", lambda gp, m: setattr(gp, 'fill_color', (0.0, 0.0, 1.0, 1.0)))

# C: white fill_color
test("white_fill", lambda gp, m: setattr(gp, 'fill_color', (1.0, 1.0, 1.0, 1.0)))

# D: mix_factor=0.0
def d_setup(gp, m):
    gp.mix_factor = 0.0
test("mix0", d_setup)

# E: mix_factor=1.0
def e_setup(gp, m):
    gp.mix_factor = 1.0
test("mix1", e_setup)

# F: mix_color=white, mix_factor=1.0
def f_setup(gp, m):
    gp.mix_color = (1.0, 1.0, 1.0, 1.0)
    gp.mix_factor = 1.0
test("mixwhite1", f_setup)

# G: mix_color=red, mix_factor=1.0
def g_setup(gp, m):
    gp.mix_color = (1.0, 0.0, 0.0, 1.0)
    gp.mix_factor = 1.0
test("mixred1", g_setup)

# H: fill_color=black, see if anything changes
test("black_fill", lambda gp, m: setattr(gp, 'fill_color', (0.0, 0.0, 0.0, 1.0)))

# I: fill_color=red with alpha 0
test("red_alpha0", lambda gp, m: setattr(gp, 'fill_color', (1.0, 0.0, 0.0, 0.0)))
