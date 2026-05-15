"""Test if setting Principled BSDF emission in node tree fixes GP fill brightness."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke


def make_scene():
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
    return scene


def setup_gp(mat):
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
    return gp_obj


def render_sample(label, scene):
    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam
    outfile = os.path.join(tempfile.gettempdir(), f"gpe_{label}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(outfile)
    idx = (32 * 64 + 32) * 4
    ri = int(img.pixels[idx]*255)
    gi = int(img.pixels[idx+1]*255)
    bi = int(img.pixels[idx+2]*255)
    print(f"[{label}]  R={ri} G={gi} B={bi}")
    bpy.data.images.remove(img)


# Test A: baseline (legacy fill_color only, no node changes)
print("=== A: legacy fill_color only (fill_opacity=1.0) ===")
scene = make_scene()
mat = bpy.data.materials.new("T")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil
gp.show_fill = True
gp.fill_color = (1.0, 0.0, 0.0, 1.0)
gp.show_stroke = False
setup_gp(mat)
render_sample("A_baseline", scene)

# Test B: node tree emission set to red, strength=1.0
print("=== B: node emission strength=1.0 ===")
scene = make_scene()
mat = bpy.data.materials.new("T")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil
gp.show_fill = True
gp.fill_color = (1.0, 0.0, 0.0, 1.0)
gp.show_stroke = False
if mat.use_nodes and mat.node_tree:
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.0, 0.0, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.0
        print(f"  set emission: color=(1,0,0,1) strength=1.0")
setup_gp(mat)
render_sample("B_node_emit1", scene)

# Test C: use_nodes=False (legacy GP path)
print("=== C: use_nodes=False ===")
scene = make_scene()
mat = bpy.data.materials.new("T")
bpy.data.materials.create_gpencil_data(mat)
mat.use_nodes = False
gp = mat.grease_pencil
gp.show_fill = True
gp.fill_color = (1.0, 0.0, 0.0, 1.0)
gp.show_stroke = False
setup_gp(mat)
render_sample("C_nonodes", scene)

# Test D: fill_color very bright HDR value
print("=== D: fill_color=(16.0, 0.0, 0.0) HDR ===")
scene = make_scene()
mat = bpy.data.materials.new("T")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil
gp.show_fill = True
gp.fill_color = (16.0, 0.0, 0.0, 1.0)
gp.show_stroke = False
setup_gp(mat)
render_sample("D_hdr16", scene)

# Test E: node emission strength=4.0 (to compensate 4x dimness)
print("=== E: node emission strength=4.0 ===")
scene = make_scene()
mat = bpy.data.materials.new("T")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil
gp.show_fill = True
gp.fill_color = (1.0, 0.0, 0.0, 1.0)
gp.show_stroke = False
if mat.use_nodes and mat.node_tree:
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.0, 0.0, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 4.0
setup_gp(mat)
render_sample("E_emit4", scene)
