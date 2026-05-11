"""Probe the actual GP v3 API surface in Blender 5.0 and report what exists."""
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)

# Create a GP object
bpy.ops.object.grease_pencil_add(type="EMPTY")
gp_obj = bpy.context.active_object
gp_data = gp_obj.data

# Create a layer and frame with one stroke
layer = gp_data.layers.new("test_layer")
frame = layer.frames.new(frame_number=1)

drawing = frame.drawing
drawing.add_strokes([4])
stroke = drawing.strokes[-1]
for i, co in enumerate([(0,0,0),(1,0,0),(1,0,1),(0,0,1)]):
    stroke.points[i].position = co

print("\n=== GreasePencilDrawing ===")
print("type:", type(drawing))
draw_attrs = [a for a in dir(drawing) if not a.startswith("__")]
for a in draw_attrs:
    print(f"  .{a}")

print("\n=== drawing.strokes (GreasePencilStrokeSlice) ===")
print("type:", type(drawing.strokes))
slice_attrs = [a for a in dir(drawing.strokes) if not a.startswith("__")]
for a in slice_attrs:
    print(f"  .{a}")

print("\n=== GreasePencilLayer ===")
print("type:", type(layer))
layer_attrs = [a for a in dir(layer) if not a.startswith("__")]
for a in layer_attrs:
    print(f"  .{a}")

print("\n=== layer.frames ===")
print("type:", type(layer.frames))
frames_attrs = [a for a in dir(layer.frames) if not a.startswith("__")]
for a in frames_attrs:
    print(f"  .{a}")

print("\n=== GreasePencilFrame ===")
print("type:", type(frame))
frame_attrs = [a for a in dir(frame) if not a.startswith("__")]
for a in frame_attrs:
    print(f"  .{a}")

print("\n=== GreasePencilStroke ===")
print("type:", type(stroke))
stroke_attrs = [a for a in dir(stroke) if not a.startswith("__")]
for a in stroke_attrs:
    print(f"  .{a}")

print("\n=== KEY QUESTIONS ===")
print("drawing.remove exists?", hasattr(drawing, "remove"))
print("drawing.strokes.clear exists?", hasattr(drawing.strokes, "clear"))
print("drawing.remove_strokes exists?", hasattr(drawing, "remove_strokes"))
print("layer.frames.remove exists?", hasattr(layer.frames, "remove"))
print("layer.hide exists?", hasattr(layer, "hide"))
print("layer.lock exists?", hasattr(layer, "lock"))
print("stroke selectable?", hasattr(stroke, "select"))
print("len(drawing.strokes):", len(drawing.strokes))
