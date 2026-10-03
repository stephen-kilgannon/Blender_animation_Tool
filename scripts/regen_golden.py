import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "registry")
GOLDEN_DIR = os.path.join(ROOT, "tests", "golden", "draw")


def draw_characters(registry: str = REGISTRY) -> dict:
    out = {}
    for path in sorted(glob.glob(os.path.join(registry, "characters", "*.json"))):
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        if cfg.get("engine") == "draw":
            out[os.path.splitext(os.path.basename(path))[0]] = cfg
    return out


def golden_cases(registry: str = REGISTRY) -> list:
    return [(name, look) for name, cfg in draw_characters(registry).items()
            for look in cfg["looks"]]


def serialise(paths: list) -> list:
    return [
        {
            "role": p.role,
            "weight": p.weight,
            "layer_hint": p.layer_hint,
            "closed": p.closed,
            "depth": round(p.depth, 6),
            "order": p.order,
            "n": len(p.points),
            "points": [[round(v.x, 6), round(v.y, 6), round(v.z, 6)]
                       for v in p.points],
        }
        for p in paths
    ]


def main() -> None:
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    characters = draw_characters()
    for character, look in golden_cases():
        for view in VIEWS:
            paths = build_paths(characters[character], look, view, REGISTRY)
            out = os.path.join(GOLDEN_DIR, f"{character}_{look}_{view}.json")
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                json.dump(serialise(paths), f, indent=1)
                f.write("\n")
            print(f"[regen_golden] {out} ({len(paths)} paths)")


if __name__ == "__main__":
    main()
