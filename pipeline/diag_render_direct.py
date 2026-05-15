"""Sample render result pixels directly to bypass PNG colour management."""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 64
scene.render.resolution_y = 64

# Use Raw view transform to get true linear values
scene.view_settings.view_transform = "Raw"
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

# Render and read the RenderResult image directly
bpy.ops.render.render()

# Get the render result image from bpy.data.images
render_img = bpy.data.images.get("Render Result")
if render_img:
    print(f"Render Result size: {render_img.size[0]}x{render_img.size[1]}, channels={render_img.channels}")
    total = len(render_img.pixels)
    print(f"  pixels len: {total}")
    if total > 0:
        # Sample centre pixel
        w, h = render_img.size[0], render_img.size[1]
        cx, cy = w // 2, h // 2
        idx = (cy * w + cx) * 4
        r, g, b, a = render_img.pixels[idx], render_img.pixels[idx+1], render_img.pixels[idx+2], render_img.pixels[idx+3]
        print(f"  Centre pixel linear: R={r:.4f} G={g:.4f} B={b:.4f} A={a:.4f}")
else:
    print("No Render Result image found")
    print("Available images:", [i.name for i in bpy.data.images])

# Also print current view transform
print(f"view_transform={scene.view_settings.view_transform}")
print(f"look={scene.view_settings.look}")
