"""Minimal headless test: does GP v3 CDT fill render in background mode?"""
import bpy, math, sys, os

def run():
    # Clear default scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    bpy.ops.object.grease_pencil_add(type='EMPTY')
    gp_obj = bpy.context.active_object
    gp_obj.name = "TestGP"
    gp_data = gp_obj.data

    mat = bpy.data.materials.new("TestFill")
    bpy.data.materials.create_gpencil_data(mat)
    gp_mat = mat.grease_pencil
    gp_mat.show_fill = True
    gp_mat.fill_color = (0.8, 0.2, 0.1, 1.0)  # Red-ish (linear)
    gp_mat.show_stroke = True
    gp_mat.color = (0.0, 0.0, 0.0, 1.0)
    gp_data.materials.append(mat)

    layer = gp_data.layers.new("test")
    frame = layer.frames.new(1)
    drawing = frame.drawing

    # Test circles at different point counts to find CDT threshold
    counts = [100, 128, 150, 175, 200]
    colors = [(0.8,0.2,0.1,1), (0.1,0.6,0.1,1), (0.1,0.2,0.8,1), (0.6,0.6,0.1,1), (0.6,0.1,0.6,1)]
    for idx, (n, col) in enumerate(zip(counts, colors)):
        r = 0.18
        cx = -1.2 + idx * 0.6
        drawing.add_strokes([n])
        s = drawing.strokes[-1]
        s.material_index = 0
        s.cyclic = True
        s.fill_opacity = 1.0
        s.fill_id = 1
        s.fill_color = col
        for i in range(n):
            a = 2 * math.pi * i / n
            s.points[i].position = (cx + r * math.cos(a), 0, r * math.sin(a))
            s.points[i].radius = 0.01

    # Camera
    bpy.ops.object.camera_add(rotation=(1.5708, 0, 0), location=(0, -5, 0))
    cam = bpy.context.active_object
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 3.0
    bpy.context.scene.camera = cam

    # World
    world = bpy.data.worlds.new("W")
    world.use_nodes = False
    world.color = (0.2, 0.2, 0.2)
    bpy.context.scene.world = world

    # Render
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_set(1)
    out = os.path.abspath("renders/sasha/debug_headless_fill_test.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[headless_fill_test] Saved: {out}")

run()
