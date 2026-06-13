"""Verify GP stroke vs fill rendering with correct PNG reading."""
import bpy, math, struct, zlib

bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)

def read_png_pixel(path, px, py):
    with open(path, 'rb') as f:
        f.read(8)
        chunks = {}
        while True:
            length = struct.unpack('>I', f.read(4))[0]
            ctype = f.read(4).decode('ascii')
            data = f.read(length)
            f.read(4)
            chunks[ctype] = data
            if ctype == 'IEND':
                break
        w, h = struct.unpack('>II', chunks['IHDR'][:8])
        bit_depth = chunks['IHDR'][8]
        color_type = chunks['IHDR'][9]
        # channels: 2=RGB(3), 6=RGBA(4), 0=Gray(1)
        channels = {0: 1, 2: 3, 6: 4}.get(color_type, 3)
        stride = w * channels + 1  # +1 for filter byte
        raw = zlib.decompress(chunks['IDAT'])
        row = raw[py * stride : (py + 1) * stride]
        # filter byte at row[0], then channels per pixel
        r = row[1 + px * channels + 0] / 255.0
        g = row[1 + px * channels + 1] / 255.0
        b = row[1 + px * channels + 2] / 255.0
        print(f"    PNG: w={w} h={h} depth={bit_depth} color_type={color_type} channels={channels} stride={stride}")
    return (r, g, b)

def run(label, show_stroke, stroke_rgba, show_fill, fill_rgba, stroke_radius=0.05):
    for c in list(bpy.data.objects): bpy.data.objects.remove(c, do_unlink=True)
    for c in list(bpy.data.grease_pencils): bpy.data.grease_pencils.remove(c)
    for c in list(bpy.data.materials): bpy.data.materials.remove(c)
    for c in list(bpy.data.cameras): bpy.data.cameras.remove(c)
    for c in list(bpy.data.worlds): bpy.data.worlds.remove(c)

    scene = bpy.context.scene
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"  # force RGB not RGBA
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.frame_set(1)

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs['Strength'].default_value = 0.0

    mat = bpy.data.materials.new("M")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_stroke = show_stroke
    gp.color = stroke_rgba
    gp.show_fill = show_fill
    gp.fill_color = fill_rgba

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
    for i, co in enumerate([(-0.3, 0, -0.3), (0.3, 0, -0.3), (0.3, 0, 0.3), (-0.3, 0, 0.3)]):
        stroke.points[i].position = co
        stroke.points[i].radius = stroke_radius
        stroke.points[i].opacity = 1.0

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 1.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    cam_obj.location = (0.0, -5.0, 0.0)
    cam_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    out = "C:/Users/Stephen/Documents/DevSecOps_2/renders/sasha/svf_test.png"
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)

    # center = inside fill area; stroke edge at ~col 13 from left (x=-0.3 world)
    cx, cy = 32, 32   # center
    ex, ey = 13, 32   # on left stroke edge
    bx, by = 2, 2     # background corner
    r, g, b = read_png_pixel(out, cx, cy)
    er, eg, eb = read_png_pixel(out, ex, ey)
    br, bg2, bb = read_png_pixel(out, bx, by)
    print(f"[{label:35s}] center=({r:.2f},{g:.2f},{b:.2f}) stroke_edge=({er:.2f},{eg:.2f},{eb:.2f}) bg=({br:.2f},{bg2:.2f},{bb:.2f})")

print("=== Stroke vs Fill — corrected PNG reading ===")
run("stroke WHITE, fill off      ", True,  (1,1,1,1), False, (1,0,0,1), stroke_radius=0.05)
run("stroke off, fill RED        ", False, (0,0,0,1), True,  (1,0,0,1), stroke_radius=0.001)
run("stroke WHITE + fill RED     ", True,  (1,1,1,1), True,  (1,0,0,1), stroke_radius=0.05)
run("stroke off, fill BLUE       ", False, (0,0,0,1), True,  (0,0,1,1), stroke_radius=0.001)
print("Done.")
