"""Test different world strengths and an emission node approach to find correct GP fill brightness."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke, new_gp_layer, new_gp_frame


def test(label, world_strength, setup_emission=False):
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
    if bg:
        bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs[1].default_value = world_strength
    scene.world = world

    mat = bpy.data.materials.new("T")
    bpy.data.materials.create_gpencil_data(mat)
    gp = mat.grease_pencil
    gp.show_fill = True
    gp.fill_color = (1.0, 0.0, 0.0, 1.0)
    gp.show_stroke = False

    if setup_emission and mat.use_nodes and mat.node_tree:
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Emission Color"].default_value = (1.0, 0.0, 0.0, 1.0)
                node.inputs["Emission Strength"].default_value = 1.0
                break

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

    outfile = os.path.join(tempfile.gettempdir(), f"ws_{label}.png")
    scene.render.filepath = outfile
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(outfile)
    idx = (32 * 64 + 32) * 4
    ri = int(img.pixels[idx] * 255)
    print(f"[{label:20}] world_str={world_strength:.0f}  R={ri}")
    return ri


test("world_1",       1.0)
test("world_4",       4.0)
test("world_21",      21.0)
test("world_100",     100.0)
test("emission",      1.0,  setup_emission=True)
