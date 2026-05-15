"""Print all grease_pencil material properties and test HDR fill_color."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke

bpy.ops.wm.read_factory_settings(use_empty=True)

mat = bpy.data.materials.new("T")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil

print("=== grease_pencil material properties ===")
for prop in dir(gp):
    if prop.startswith("_"):
        continue
    try:
        val = getattr(gp, prop)
        if not callable(val):
            print(f"  {prop} = {val}")
    except Exception as e:
        print(f"  {prop} = <error: {e}>")
