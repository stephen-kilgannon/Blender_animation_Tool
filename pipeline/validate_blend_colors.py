import os
import sys
import json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy
from pipeline.gp_utils import hex_to_rgba


SLOT_MAP = {
    "suit":       "GP.Suit",
    "jacket":     "GP.Suit",
    "jumpsuit":   "GP.Suit",
    "hoodie":     "GP.Suit",
    "chassis":    "GP.Suit",
    "undershirt": "GP.Skin",
    "glow":       "GP.Glow",
    "display":    "GP.Glow",
    "accent":     "GP.Accent",
    "visor":      "GP.Accent",
    "cage":       "GP.Accent",
    "terminal":   "GP.Glow",
    "diagnostic": "GP.Glow",
    "sneakers":   "GP.Accent",
    "gloves":     "GP.Accent",
    "boots":      "GP.Suit",
}


def delta_e_linear(c1: tuple, c2: tuple) -> float:
    import math
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(c1[:3], c2[:3]))) * 255


def validate_character_blend(name: str, colors: dict, characters_dir: str) -> dict:
    blend_path = os.path.join(characters_dir, name, f"{name}.blend")
    if not os.path.exists(blend_path):
        return {"pass": False, "reason": "blend missing"}

    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend_path))

    gp_obj = bpy.data.objects.get("HUM.GP") or bpy.data.objects.get("BOT.GP")
    if gp_obj is None:
        return {"pass": False, "reason": "GP object not found"}

    materials = list(getattr(gp_obj.data, "materials", []))
    mat_by_name = {m.name: m for m in materials if m}

    result: dict[str, object] = {"pass": True}
    for color_key, registry_hex in colors.items():
        mat_name = SLOT_MAP.get(color_key)
        if mat_name is None:
            continue
        mat = mat_by_name.get(mat_name)
        if mat is None or not mat.grease_pencil.show_fill:
            result[color_key] = {"pass": True, "note": "no fill material"}
            continue

        actual_rgba = tuple(mat.grease_pencil.fill_color)
        expected_rgba = hex_to_rgba(registry_hex)
        de = delta_e_linear(actual_rgba, expected_rgba)
        passed = de < 10.0
        result[color_key] = {
            "registry_hex": registry_hex,
            "actual_rgba": [round(x, 4) for x in actual_rgba[:3]],
            "delta_e_approx": round(de, 2),
            "pass": passed,
        }
        if not passed:
            result["pass"] = False

    return result


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    registry_path = argv[0] if len(argv) > 0 else "characters/characters_registry.json"
    characters_dir = argv[1] if len(argv) > 1 else "characters"
    output_dir = argv[2] if len(argv) > 2 else "validation_blend"
    character_filter = None

    if "--character" in argv:
        idx = argv.index("--character")
        if idx + 1 < len(argv):
            character_filter = argv[idx + 1]

    with open(registry_path) as f:
        registry = json.load(f)

    if character_filter and character_filter not in registry:
        print(f"[validate_blend] Character not found: {character_filter}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    summary = {}
    all_pass = True

    for name, cfg in registry.items():
        if character_filter and name != character_filter:
            continue
        colors = cfg.get("colors", {})
        if not colors:
            summary[name] = {"pass": True, "note": "no colors to validate"}
            print(f"[validate_blend] {name}: SKIP (no colors)")
            continue

        result = validate_character_blend(name, colors, characters_dir)
        summary[name] = {"pass": result["pass"]}
        if not result["pass"]:
            all_pass = False

        report_path = os.path.join(output_dir, f"{name}_report.json")
        with open(report_path, "w") as f:
            json.dump(result, f, indent=2)
        print(f"[validate_blend] {name}: {'PASS' if result['pass'] else 'FAIL'}")

    summary_path = os.path.join(output_dir, "summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    if not all_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
