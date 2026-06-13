"""Targeted GP v3 fill mechanism test. Proper camera, no operator, reads pixels."""
import bpy, math, struct, zlib, os

bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)

def read_png_pixel(path, px, py):
    """Read a single pixel from a PNG file without bpy (avoids color space issues)."""
    with open(path, 'rb') as f:
        f.read(8)  # PNG sig
        chunks = {}
        while True:
            length = struct.unpack('>I', f.read(4))[0]
            chunk_type = f.read(4).decode('ascii')
            data = f.read(length)
            f.read(4)  # CRC
            chunks[chunk_type] = data
            if chunk_type == 'IEND':
                break
        w, h = struct.unpack('>II', chunks['IHDR'][:8])
        bit_depth = chunks['IHDR'][8]
        color_type = chunks['IHDR'][9]
        raw = zlib.decompress(chunks['IDAT'])
        stride = w * 3 + 1
        row = raw[py * stride : (py + 1) * stride]
        r = row[1 + px * 3] / 255.0
        g = row[2 + px * 3] / 255.0
        b = row[3 + px * 3] / 255.0
    return (r, g, b)

def make_camera(scene, ortho_scale=1.0):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    cam_obj.location = (0.0, -5.0, 0.0)
    cam_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj

def test_fill(label, fill_rgba, node_setup=None):
    # Clean slate
    for c in list(bpy.data.objects): bpy.data.objects.remove(c, do_unlink=True)
    for c in list(bpy.data.grease_pencils): bpy.data.grease_pencils.remove(c)
    for c in list(bpy.data.materials): bpy.data.materials.remove(c)
    for c in list(bpy.data.cameras): bpy.data.cameras.remove(c)
    for c in list(bpy.data.worlds): bpy.data.worlds.remove(c)

    scene = bpy.context.scene
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.frame_set(1)

    # Bright world so we can see if EEVEE ignores use_nodes
    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs['Strength'].default_value = 0.0

    # GP material
    mat = bpy.data.materials.new("M")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = fill_rgba
    gp.show_stroke = False
    gp.color = (0.0, 1.0, 0.0, 1.0)  # green stroke (not relevant if show_stroke=False)

    if node_setup == "emission":
        nt2 = mat.node_tree
        for n in list(nt2.nodes): nt2.nodes.remove(n)
        emit = nt2.nodes.new('ShaderNodeEmission')
        emit.inputs['Color'].default_value = fill_rgba
        emit.inputs['Strength'].default_value = 1.0
        out = nt2.nodes.new('ShaderNodeOutputMaterial')
        nt2.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    elif node_setup == "principled_color":
        nt2 = mat.node_tree
        for n in nt2.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Base Color'].default_value = fill_rgba
                n.inputs['Emission Color'].default_value = fill_rgba
                n.inputs['Emission Strength'].default_value = 100.0

    # GP object with large fill square (occupies center ~75% of image)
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
    # Large square covering 75% of ortho view (ortho_scale=1.0 → view x=[-0.5,0.5])
    # Square at ±0.35 gives ~70% coverage
    for i, co in enumerate([(-0.35, 0, -0.35), (0.35, 0, -0.35), (0.35, 0, 0.35), (-0.35, 0, 0.35)]):
        stroke.points[i].position = co
        stroke.points[i].radius = 0.001  # invisible stroke (show_stroke=False anyway)
        stroke.points[i].opacity = 1.0

    make_camera(scene, ortho_scale=1.0)

    out_path = "C:/Users/Stephen/Documents/DevSecOps_2/renders/sasha/fill_mech.png"
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    # Read raw PNG pixel values (not bpy which may gamma-convert)
    try:
        cx, cy = 32, 32  # center of 64x64
        r, g, b = read_png_pixel(out_path, cx, cy)
        br, bg2, bb = read_png_pixel(out_path, 2, 2)
        print(f"[{label}] center=({r:.3f},{g:.3f},{b:.3f}) bg=({br:.3f},{bg2:.3f},{bb:.3f})")
    except Exception as e:
        print(f"[{label}] PNG read error: {e}")

print("=== GP Fill Mechanism Tests (world=black, show_stroke=False) ===")
print("  Target: fill=(1,0,0,1) = RED. Background should be BLACK (0,0,0).")
print("  If center != bg → fill rendering; color tells us which method works.")
print()

test_fill("gp.fill_color only       ", (1.0, 0.0, 0.0, 1.0), node_setup=None)
test_fill("EMISSION node             ", (1.0, 0.0, 0.0, 1.0), node_setup="emission")
test_fill("Principled+Emission 100x  ", (1.0, 0.0, 0.0, 1.0), node_setup="principled_color")
test_fill("gp.fill_color GREEN       ", (0.0, 1.0, 0.0, 1.0), node_setup=None)
test_fill("gp.fill_color BLUE        ", (0.0, 0.0, 1.0, 1.0), node_setup=None)
print("Done.")
