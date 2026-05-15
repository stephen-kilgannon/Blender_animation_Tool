import bpy
import sys

path = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
if not path:
    print("Usage: blender --background --python diag_inspect_materials.py -- <blend_path>")
    sys.exit(1)

bpy.ops.wm.open_mainfile(filepath=path)

for obj in bpy.data.objects:
    if obj.type != "GREASEPENCIL":
        continue
    print(f"\nObject: {obj.name}")
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None:
            print("  [empty slot]")
            continue
        gp = getattr(mat, "grease_pencil", None)
        if gp:
            fc = tuple(round(x, 3) for x in gp.fill_color)
            print(f"  {mat.name}: fill={fc}  show_fill={gp.show_fill}")
        else:
            print(f"  {mat.name}: (no grease_pencil attr)")
