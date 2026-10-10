import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_emotions import emotions_for, load_default
from measure_character import measure_palette, measure_proportions

from pipeline.draw.anatomy import load_anatomy
from pipeline.qa.reference_metrics import reference_path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_STYLE = {
    "base_radius_frac": 0.0035,
    "weights": {"silhouette": 1.00, "contour": 0.62, "edge": 0.40,
                "detail": 0.24},
    "shadow_shift": -0.34,
    "highlight_shift": 0.22,
}


_SUIT = ("jacket", "blazer", "hoodie", "bodysuit")
_SHIRT = ("shirt", "tshirt", "undershirt")
_TROUSERS = ("trousers", "jeans")


def _authored(colours: dict, keys: tuple) -> str | None:
    return next((colours[k] for k in keys if k in colours), None)


def _pick(colours: list, i: int, sasha: dict, role: str) -> str:
    return colours[i] if len(colours) > i else sasha["palette"][role]


def _load(registry_dir: str, name: str) -> dict:
    path = os.path.join(registry_dir, "characters", f"{name}.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def scaffold(name: str, registry_dir: str = "registry",
             characters_dir: str = "characters", cfg: dict | None = None) -> dict:
    cfg = _load(registry_dir, name) if cfg is None else json.loads(json.dumps(cfg))
    sasha = _load(registry_dir, "sasha")

    anatomy = dict(cfg.get("anatomy", {}))
    neutral = load_anatomy(cfg.get("archetype", "humanoid"), registry_dir)
    flat = {k: anatomy.pop(k) for k in list(anatomy) if k in neutral["widths"]}
    anatomy["widths"] = {**neutral["widths"], **anatomy.get("widths", {}), **flat}
    anatomy["girths"] = {**neutral["girths"], **anatomy.get("girths", {})}
    colours = []
    try:
        front = reference_path(name, characters_dir)
        measured = measure_proportions(front)
    except ValueError:
        measured = None
    if measured:
        colours = measure_palette(front)
        # measure_proportions counts heads to the neck row; sasha's render reproduces
        # her reference's count, so her registry/measured pair converts the units
        factor = (float(sasha["anatomy"]["head_count"])
                  / measure_proportions(reference_path("sasha", characters_dir))["head_count"])
        anatomy["head_count"] = round(measured["head_count"] * factor, 2)
        widths = dict(anatomy["widths"])
        for key, target in (("shoulder_hw", "torso_hw_s"),
                            ("waist_hw", "jacket_waist_hw"),
                            ("hip_hw", "hip_hw")):
            if key in measured:
                widths[target] = round(measured[key] * factor, 3)
        anatomy["widths"] = widths

    looks = {n: {k: v for k, v in look.items() if k != "colors"}
             for n, look in cfg["looks"].items()}
    authored = next(iter(cfg["looks"].values())).get("colors", {})
    legacy_face = cfg.get("face", {})
    old_palette = cfg.get("palette") if isinstance(cfg.get("palette"), dict) else {}
    cfg["engine"] = "draw"
    cfg["anatomy"] = anatomy
    cfg["style"] = dict(_STYLE)
    cfg["looks"] = looks
    cfg["palette"] = {
        "skin": cfg.get("skin", {}).get("tone") or _pick(colours, 0, sasha, "skin"),
        "hair": cfg.get("hair", {}).get("color") or _pick(colours, 1, sasha, "hair"),
        "suit": _authored(authored, _SUIT) or _pick(colours, 2, sasha, "suit"),
        "shirt": _authored(authored, _SHIRT) or _pick(colours, 3, sasha, "shirt"),
        "accent": "#00FFFF" if cfg.get("faction") == "crew" else "#FF0080",
        "glow": "#00FFFF" if cfg.get("faction") == "crew" else "#FF0080",
        "line": "#1A1410",
        "line.warm": "#4A3528",
        "iris": legacy_face.get("eyes", {}).get("iris_color") or sasha["palette"]["iris"],
        "lip": legacy_face.get("mouth", {}).get("lip_color") or sasha["palette"]["lip"],
        **({"trousers": _authored(authored, _TROUSERS)} if _authored(authored, _TROUSERS) else {}),
        **{k: v for k, v in old_palette.items()
           if isinstance(v, str) and v.startswith("#")},
    }
    if cfg.get("archetype") == "humanoid":
        for block in ("face", "hair", "hands"):
            cfg[block] = json.loads(json.dumps(sasha[block]))
        cfg["emotions"] = emotions_for(cfg, load_default(registry_dir))
    return cfg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--character", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", default=os.path.join(ROOT, "registry"))
    args = ap.parse_args()

    cfg = scaffold(args.character, args.registry,
                   os.path.join(ROOT, "characters"))
    if args.dry_run:
        print(json.dumps(cfg, indent=2))
        return
    path = os.path.join(args.registry, "characters", f"{args.character}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")
    print(f"[migrate_character] {args.character}: scaffolded")


if __name__ == "__main__":
    main()
