"""Render to EXR to get raw linear float values, bypassing all display transforms."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke


def render_exr(label, setup_fn):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.exr_codec = "NONE"
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs[1].default_value = 1.0
    scene.world = world

    setup_fn(scene)

    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"exr_{label}.exr")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(outfile)
    print(f"  EXR size: {img.size[0]}x{img.size[1]}, channels={img.channels}")
    total = len(img.pixels)
    if total > 0:
        w, h = img.size[0], img.size[1]
        cx, cy = w // 2, h // 2
        idx = (cy * w + cx) * 4
        r, g, b, a = img.pixels[idx], img.pixels[idx+1], img.pixels[idx+2], img.pixels[idx+3]
        print(f"[{label}]  R={r:.4f} G={g:.4f} B={b:.4f} A={a:.4f}")
    bpy.data.images.remove(img)


# A: Red world background baseline
def setup_a(scene):
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (1.0, 0.0, 0.0, 1.0)
print("=== A: Red world (should be 1.0) ===")
render_exr("world_red", setup_a)

# B: Green world at 0.5 strength
def setup_b(scene):
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.0, 1.0, 0.0, 1.0)
    bg.inputs[1].default_value = 0.5
print("=== B: Green world at 0.5 strength ===")
render_exr("world_green05", setup_b)

# C: GP fill red, fill_opacity=1.0
def setup_c(scene):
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
    frame = layer.frames.new(frame_number=1)
    add_rect_stroke(frame, -0.4, -0.4, 0.4, 0.4, mat_idx=0, line_width=1)
    stroke = list(frame.drawing.strokes)[0]
    stroke.fill_opacity = 1.0
print("=== C: GP fill red, fill_opacity=1.0 ===")
render_exr("gp_fill_red", setup_c)

# D: GP fill white, fill_opacity=1.0
def setup_d(scene):
    mat = bpy.data.materials.new("T")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = (1.0, 1.0, 1.0, 1.0)
    gp.show_stroke = False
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
print("=== D: GP fill white, fill_opacity=1.0 ===")
render_exr("gp_fill_white", setup_d)
