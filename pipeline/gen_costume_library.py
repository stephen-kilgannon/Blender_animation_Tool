import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import make_gp_material, new_gp_layer, new_gp_frame
from pipeline.gen_humanoid_template import compute_landmarks, MATERIALS
from pipeline.costume_pieces import draw_office_costume, draw_field_costume

ALL_PIECES = {
    "office": draw_office_costume,
    "field":  draw_field_costume,
}


def build_costume_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lm = compute_landmarks({"head_count": 6.8})

    for variant_name, drawer in ALL_PIECES.items():
        coll = bpy.data.collections.new(f"costume.{variant_name}")
        bpy.context.scene.collection.children.link(coll)

        bpy.ops.object.grease_pencil_add(type="EMPTY")
        gp_obj = bpy.context.active_object
        gp_obj.name = f"costume.{variant_name}"
        for c in list(gp_obj.users_collection):
            c.objects.unlink(gp_obj)
        coll.objects.link(gp_obj)

        for i, (name, fill, stroke) in enumerate(MATERIALS):
            mat = make_gp_material(name, fill_color=fill,
                                   stroke_color=stroke if stroke else (0, 0, 0, 1))
            if fill is None:
                mat.grease_pencil.show_fill = False
            if stroke is None:
                mat.grease_pencil.show_stroke = False
            gp_obj.data.materials.append(mat)

        layer = new_gp_layer(gp_obj.data, "costume")
        frame = new_gp_frame(layer, 1)
        drawer(frame, lm, gp_obj.data)

    bpy.ops.wm.save_as_mainfile(filepath=output_path)


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/costume_library.blend"
    build_costume_library(output)
    print(f"[gen_costume_library] Saved: {output}")
