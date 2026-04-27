import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from pipeline.gp_utils import make_gp_material, hex_to_rgba

SHARED_MATERIALS = [
    ("crew_suit",    "#2C2C2C", "#000000"),
    ("crew_glow",    "#00FFFF", None),
    ("corp_suit",    "#1A1A1A", "#000000"),
    ("corp_glow",    "#FF0080", None),
    ("skin_base",    "#F5CBA7", "#000000"),
    ("metal_worn",   "#A0A0A0", "#000000"),
    ("plastic_worn", "#C8B8A2", "#000000"),
]


def build_library(output_path: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, fill_hex, stroke_hex in SHARED_MATERIALS:
        fill = hex_to_rgba(fill_hex)
        stroke = hex_to_rgba(stroke_hex) if stroke_hex else None
        mat = make_gp_material(name, fill_color=fill, stroke_color=stroke or (0, 0, 0, 1))
        if stroke is None:
            mat.grease_pencil.show_stroke = False
    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print(f"[gen_library] Saved: {output_path}")


if __name__ == "__main__":
    output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "library/devsecops_library.blend"
    build_library(output)
