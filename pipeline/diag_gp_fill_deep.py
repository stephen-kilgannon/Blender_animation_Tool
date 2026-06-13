"""Deep diagnostic: GP v3 fill mechanism in Blender 5.1."""
import bpy, os, math

bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)

# --- inspect all MaterialGPencilStyle attributes ---
mat = bpy.data.materials.new(name="TestGP")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil

print("=== All MaterialGPencilStyle props ===")
for prop in dir(gp):
    if prop.startswith('_'):
        continue
    try:
        val = getattr(gp, prop)
        if callable(val):
            continue
        print(f"  {prop}: {val!r}")
    except Exception as e:
        print(f"  {prop}: ERROR {e}")

# Now set fill and verify
gp.show_fill = True
gp.fill_color = (1.0, 0.0, 0.0, 1.0)
gp.show_stroke = True
gp.color = (0.0, 0.0, 0.0, 1.0)

print("\n=== After setting fill_color=(1,0,0,1) ===")
print(f"  show_fill: {gp.show_fill}")
print(f"  fill_color: {tuple(gp.fill_color)}")
print(f"  show_stroke: {gp.show_stroke}")
print(f"  color: {tuple(gp.color)}")

# --- render a simple test scene ---
# Create GP object with a cyclic red square
scene = bpy.context.scene
scene.render.resolution_x = 128
scene.render.resolution_y = 128
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"

world = bpy.data.worlds.new("W")
world.use_nodes = False
world.color = (0.5, 0.5, 0.5)
scene.world = world

gp_data = bpy.data.grease_pencils.new("TestGP")
gp_obj = bpy.data.objects.new("TestGP", gp_data)
scene.collection.objects.link(gp_obj)

# Add material
gp_data.materials.append(mat)

# Create layer + frame
layer = gp_data.layers.new("test")
layer.name = "test"
layer.use_lights = False
frame = layer.frames.new(frame_number=1)

# Add cyclic square stroke
drawing = frame.drawing
drawing.add_strokes([4])
stroke = drawing.strokes[0]
stroke.material_index = 0
stroke.cyclic = True
stroke.fill_opacity = 1.0
pts = [(-0.5, 0, -0.5), (0.5, 0, -0.5), (0.5, 0, 0.5), (-0.5, 0, 0.5)]
for i, co in enumerate(pts):
    stroke.points[i].position = co
    stroke.points[i].radius = 0.02
    stroke.points[i].opacity = 1.0

print(f"\n=== Stroke state ===")
print(f"  cyclic: {stroke.cyclic}")
print(f"  fill_opacity: {stroke.fill_opacity}")
print(f"  material_index: {stroke.material_index}")

# Camera
bpy.ops.object.camera_add(rotation=(math.radians(90), 0, 0), location=(0, -5, 0))
cam = bpy.context.active_object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.0
scene.camera = cam

scene.frame_set(1)
out = "C:/Users/Stephen/Documents/DevSecOps_2/renders/sasha/diag_fill_test.png"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print(f"Rendered: {out}")
