"""Inspect the GP material's node tree and object color after create_gpencil_data."""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

bpy.ops.wm.read_factory_settings(use_empty=True)

mat = bpy.data.materials.new("Test")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil
gp.show_fill = True
gp.fill_color = (1.0, 0.0, 0.0, 1.0)
gp.show_stroke = False

print(f"mat.use_nodes = {mat.use_nodes}")
if mat.use_nodes and mat.node_tree:
    for node in mat.node_tree.nodes:
        print(f"  node: {node.type} / {node.name}")
        for inp in node.inputs:
            try:
                print(f"    input '{inp.name}' = {inp.default_value}")
            except Exception:
                pass

bpy.ops.object.grease_pencil_add(type="EMPTY")
gp_obj = bpy.context.active_object
print(f"\ngp_obj.color = {tuple(gp_obj.color)}")
print(f"gp_obj.hide_render = {gp_obj.hide_render}")

scene = bpy.context.scene
print(f"scene.view_settings.view_transform = {scene.view_settings.view_transform}")
print(f"scene.view_settings.look = {scene.view_settings.look}")
print(f"scene.view_settings.exposure = {scene.view_settings.exposure}")
print(f"scene.view_settings.gamma = {scene.view_settings.gamma}")
