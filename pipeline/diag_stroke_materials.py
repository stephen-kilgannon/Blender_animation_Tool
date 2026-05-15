"""Inspect every GP object in a .blend: print material slot list and
per-layer stroke material indices so we can confirm which material
each fill area actually uses."""
import bpy
import sys

path = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
if not path:
    print("Usage: blender --background --python diag_stroke_materials.py -- <blend_path>")
    sys.exit(1)

bpy.ops.wm.open_mainfile(filepath=path)

for obj in bpy.data.objects:
    if obj.type != "GREASEPENCIL":
        continue
    print(f"\n=== {obj.name} ===")
    print("Material slots:")
    for i, slot in enumerate(obj.material_slots):
        mat = slot.material
        if mat is None:
            print(f"  [{i}] <empty>")
            continue
        gp = getattr(mat, "grease_pencil", None)
        if gp:
            fc = tuple(round(x, 3) for x in gp.fill_color)
            sc = tuple(round(x, 3) for x in gp.color)
            print(f"  [{i}] {mat.name}: fill={fc} show_fill={gp.show_fill}  stroke={sc}")
        else:
            print(f"  [{i}] {mat.name}: (no grease_pencil attr)")

    print("Layers / strokes (first frame only, up to 5 strokes per layer):")
    for layer in obj.data.layers:
        if not layer.frames:
            continue
        frame = layer.frames[0]
        strokes = list(frame.drawing.strokes)[:5]
        idxs = [s.material_index for s in strokes]
        if not idxs:
            continue
        print(f"  {layer.name}: mat_indices={idxs}")
