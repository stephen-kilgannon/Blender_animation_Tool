"""Print all accessible stroke and point attributes in GP v3."""
import bpy, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.gp_utils import add_rect_stroke

bpy.ops.wm.read_factory_settings(use_empty=True)

mat = bpy.data.materials.new("T")
bpy.data.materials.create_gpencil_data(mat)
gp = mat.grease_pencil
gp.show_fill = True
gp.fill_color = (1.0, 0.0, 0.0, 1.0)
gp.show_stroke = True
gp.color = (1.0, 0.0, 0.0, 1.0)

bpy.ops.object.grease_pencil_add(type="EMPTY")
gp_obj = bpy.context.active_object
while len(gp_obj.data.materials) > 0:
    gp_obj.data.materials.pop(index=0)
gp_obj.data.materials.append(mat)

layer = gp_obj.data.layers.new("fill")
frame = layer.frames.new(frame_number=1)
add_rect_stroke(frame, -0.4, -0.4, 0.4, 0.4, mat_idx=0, line_width=1)

stroke = list(frame.drawing.strokes)[0]

print("=== Stroke properties ===")
for prop in sorted(dir(stroke)):
    if prop.startswith("_"):
        continue
    try:
        val = getattr(stroke, prop)
        if not callable(val):
            print(f"  stroke.{prop} = {val}")
    except Exception as e:
        pass

print("\n=== Point[0] properties ===")
pt = stroke.points[0]
for prop in sorted(dir(pt)):
    if prop.startswith("_"):
        continue
    try:
        val = getattr(pt, prop)
        if not callable(val):
            print(f"  point.{prop} = {val}")
    except Exception as e:
        pass

print("\n=== Layer properties ===")
for prop in sorted(dir(layer)):
    if prop.startswith("_"):
        continue
    try:
        val = getattr(layer, prop)
        if not callable(val) and not hasattr(val, '__iter__'):
            print(f"  layer.{prop} = {val}")
    except Exception as e:
        pass
