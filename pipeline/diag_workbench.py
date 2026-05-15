"""Test Workbench GP fill rendering with fill_color + diffuse_color setup."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke


def test(label, engine, diffuse_set, stroke_on):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    if engine == "BLENDER_WORKBENCH":
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.light = "FLAT"

    mat = bpy.data.materials.new("T")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = (1.0, 0.0, 0.0, 1.0)
    gp.show_stroke = stroke_on
    gp.color = (1.0, 0.0, 0.0, 1.0)
    if diffuse_set:
        mat.diffuse_color = (1.0, 0.0, 0.0, 1.0)

    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp_obj = bpy.context.active_object
    while len(gp_obj.data.materials) > 0:
        gp_obj.data.materials.pop(index=0)
    gp_obj.data.materials.append(mat)

    layer = gp_obj.data.layers.new("fill")
    frame = layer.frames.new(frame_number=1)
    add_rect_stroke(frame, -0.4, -0.4, 0.4, 0.4, mat_idx=0, line_width=1)

    bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    scene.camera = cam

    outfile = os.path.join(tempfile.gettempdir(), f"wb_{label}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(outfile)
    idx = (32 * 64 + 32) * 4
    r, g, b = img.pixels[idx], img.pixels[idx+1], img.pixels[idx+2]
    ri, gi, bi = int(r * 255), int(g * 255), int(b * 255)
    print(f"[{label:30}] R={ri} G={gi} B={bi}")


test("eevee_stroke_on",             "BLENDER_EEVEE",      False, True)
test("workbench_no_diffuse",        "BLENDER_WORKBENCH",  False, True)
test("workbench_with_diffuse",      "BLENDER_WORKBENCH",  True,  True)
test("workbench_diffuse_no_stroke", "BLENDER_WORKBENCH",  True,  False)
