"""Verify pixel sampling: render red world background, test GP emission material."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def render_and_sample(label):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"wc_{label}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(outfile)
    idx = (32 * 64 + 32) * 4
    ri, gi, bi = int(img.pixels[idx]*255), int(img.pixels[idx+1]*255), int(img.pixels[idx+2]*255)
    print(f"[{label}]  R={ri} G={gi} B={bi}")
    bpy.data.images.remove(img)


# Test 1: red world background, no GP object
print("=== Test 1: Red world background ===")
bpy.ops.wm.read_factory_settings(use_empty=True)
world = bpy.data.worlds.new("W")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (1.0, 0.0, 0.0, 1.0)
bg.inputs[1].default_value = 1.0
bpy.context.scene.world = world
render_and_sample("red_world")

# Test 2: green world at half strength
print("=== Test 2: Green world strength 0.5 ===")
bpy.ops.wm.read_factory_settings(use_empty=True)
world = bpy.data.worlds.new("W")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.0, 1.0, 0.0, 1.0)
bg.inputs[1].default_value = 0.5
bpy.context.scene.world = world
render_and_sample("green_world_0.5")

# Test 3: mesh plane with emission material (not GP)
print("=== Test 3: Mesh plane with red emission ===")
bpy.ops.wm.read_factory_settings(use_empty=True)
world = bpy.data.worlds.new("W")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
bg.inputs[1].default_value = 1.0
bpy.context.scene.world = world

mat = bpy.data.materials.new("Emit")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.0, 0.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.0

bpy.ops.mesh.primitive_plane_add(size=2)
plane = bpy.context.active_object
plane.data.materials.append(mat)
render_and_sample("mesh_emission")
