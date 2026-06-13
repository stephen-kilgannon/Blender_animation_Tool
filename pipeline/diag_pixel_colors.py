"""Read actual pixel values from rendered test to identify what color fills use."""
import bpy, os, math, sys

bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)

def render_square(fill_rgba, stroke_rgba, name, node_approach=False):
    # Cleanup previous objects
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for gp in list(bpy.data.grease_pencils):
        bpy.data.grease_pencils.remove(gp)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)

    scene = bpy.context.scene
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("W")
    world.use_nodes = False
    world.color = (0.0, 0.0, 0.0)  # pure black background
    scene.world = world

    mat = bpy.data.materials.new(name="M")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_stroke = True
    gp.color = stroke_rgba
    gp.show_fill = True
    gp.fill_color = fill_rgba

    if node_approach:
        # Set Base Color in Principled BSDF node
        for node in mat.node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                node.inputs['Base Color'].default_value = fill_rgba
                node.inputs['Emission Color'].default_value = fill_rgba
                node.inputs['Emission Strength'].default_value = 1.0

    gp_data = bpy.data.grease_pencils.new("GP")
    gp_obj = bpy.data.objects.new("GP", gp_data)
    scene.collection.objects.link(gp_obj)
    gp_data.materials.append(mat)

    layer = gp_data.layers.new("l")
    layer.name = "l"
    layer.use_lights = False
    frame = layer.frames.new(frame_number=1)

    drawing = frame.drawing
    drawing.add_strokes([4])
    stroke = drawing.strokes[0]
    stroke.material_index = 0
    stroke.cyclic = True
    stroke.fill_opacity = 1.0
    # Large square covering center 50% of image
    for i, co in enumerate([(-0.4, 0, -0.4), (0.4, 0, -0.4), (0.4, 0, 0.4), (-0.4, 0, 0.4)]):
        stroke.points[i].position = co
        stroke.points[i].radius = 0.005
        stroke.points[i].opacity = 1.0

    bpy.ops.object.camera_add(rotation=(math.radians(90), 0, 0), location=(0, -5, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.0
    scene.camera = cam

    scene.frame_set(1)
    out = f"C:/Users/Stephen/Documents/DevSecOps_2/renders/sasha/px_{name}.png"
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)

    # Read center pixel using bpy
    img = bpy.data.images.load(out)
    px = img.pixels[:]
    # Center pixel: (32, 32) in 64x64 → idx = (32 * 64 + 32) * 4
    idx = (32 * 64 + 32) * 4
    center_px = (px[idx], px[idx+1], px[idx+2], px[idx+3])
    # Corner pixel (background): (2, 2)
    cidx = (2 * 64 + 2) * 4
    corner_px = (px[cidx], px[cidx+1], px[cidx+2], px[cidx+3])
    bpy.data.images.remove(img)
    print(f"Test '{name}': center_pixel={tuple(f'{v:.3f}' for v in center_px)} corner(bg)={tuple(f'{v:.3f}' for v in corner_px)}")
    return center_px

print("=== GP Fill Color Test Suite ===")
print("Background: pure black (0,0,0). Fill target: red (1,0,0,1). Stroke: thin (radius=0.005)")

# Test 1: gp.fill_color only
render_square((1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), "gp_fill_only")

# Test 2: gp.fill_color + node Base Color set to red
render_square((1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), "gp_fill_plus_node", node_approach=True)

# Test 3: pure green fill
render_square((0.0, 1.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), "green_fill")

# Test 4: pure blue fill
render_square((0.0, 0.0, 1.0, 1.0), (0.0, 0.0, 0.0, 1.0), "blue_fill")

print("Done.")
