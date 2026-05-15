"""Renders a single GP stroke with known fill_color under both EEVEE and Workbench,
then prints the centre pixel so we can see what the renderer actually uses."""
import bpy
import sys
import os
import tempfile

def make_test_scene(engine: str) -> str:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    # World: neutral grey so background is distinct from fills
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.5, 0.5, 0.5, 1.0)
        bg.inputs[1].default_value = 1.0
    scene.world = world

    if engine == "BLENDER_WORKBENCH":
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.light = "FLAT"

    # Bright red GP fill material
    mat = bpy.data.materials.new("TestFill")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = (1.0, 0.0, 0.0, 1.0)   # pure red
    gp.show_stroke = False
    mat.diffuse_color = (1.0, 0.0, 0.0, 1.0)  # also set diffuse for Workbench

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    gp_obj.data.materials.append(mat)

    layer = gp_obj.data.layers.new("fill")
    frame = layer.frames.new(frame_number=1)
    drawing = frame.drawing
    drawing.add_strokes([4])
    stroke = drawing.strokes[-1]
    stroke.cyclic = True
    stroke.material_index = 0
    for i, (x, z) in enumerate([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]):
        stroke.points[i].position = (x, 0.0, z)
        stroke.points[i].radius = 0.01

    # Ortho camera centred on origin
    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"colour_test_{engine.lower()}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    import struct, zlib
    with open(outfile, "rb") as f:
        data = f.read()
    # Parse PNG IDAT chunk to get centre pixel (crude but works for 64x64 RGB)
    idx = data.index(b"IDAT")
    compressed = data[idx + 4 : data.index(b"IEND") - 4]
    raw = zlib.decompress(compressed)
    # Each row starts with filter byte; row = 1 + 64*3 bytes
    row = 32  # centre row
    col = 32  # centre col
    offset = row * (1 + 64 * 3) + 1 + col * 3
    r, g, b = raw[offset], raw[offset+1], raw[offset+2]
    return f"{engine}: centre pixel R={r} G={g} B={b}  (expected ~255,0,0 for red)"


print(make_test_scene("BLENDER_EEVEE"))
print(make_test_scene("BLENDER_WORKBENCH"))
