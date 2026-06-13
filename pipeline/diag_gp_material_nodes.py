"""Diagnostic: inspect GP material node tree after create_gpencil_data()."""
import bpy

bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)

mat = bpy.data.materials.new(name="TestGP")
bpy.data.materials.create_gpencil_data(mat)

print("=== Material info ===")
print(f"use_nodes: {mat.use_nodes}")
print(f"grease_pencil type: {type(mat.grease_pencil)}")
gp = mat.grease_pencil
print(f"fill_color: {tuple(gp.fill_color)}")
print(f"show_fill: {gp.show_fill}")
print(f"color (stroke): {tuple(gp.color)}")
print(f"show_stroke: {gp.show_stroke}")

if mat.node_tree:
    print(f"\n=== Node tree: {mat.node_tree.name} ===")
    print(f"Nodes ({len(mat.node_tree.nodes)}):")
    for node in mat.node_tree.nodes:
        print(f"  [{node.type}] name={node.name!r} label={node.label!r}")
        for inp in node.inputs:
            try:
                val = tuple(inp.default_value) if hasattr(inp.default_value, '__iter__') else inp.default_value
            except Exception as e:
                val = f"<err: {e}>"
            print(f"    IN  {inp.name!r}: {val}")
        for out in node.outputs:
            print(f"    OUT {out.name!r}")
    print(f"\nLinks ({len(mat.node_tree.links)}):")
    for lnk in mat.node_tree.links:
        print(f"  {lnk.from_node.name!r}.{lnk.from_socket.name!r} → {lnk.to_node.name!r}.{lnk.to_socket.name!r}")
else:
    print("No node_tree!")
