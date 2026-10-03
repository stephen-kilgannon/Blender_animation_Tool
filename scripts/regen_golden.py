import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths
from tests.draw_helpers import sasha_draw_cfg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOLDEN_DIR = os.path.join(ROOT, "tests", "golden", "draw")
CASES = (("sasha", "office"),)

# sasha.json's looks still use the legacy costume vocabulary (ledger R35), so the
# goldens draw from the same derived config the engine tests use.
DRAW_CFGS = {"sasha": sasha_draw_cfg}


def serialise(paths: list) -> list:
    return [
        {
            "role": p.role,
            "weight": p.weight,
            "layer_hint": p.layer_hint,
            "closed": p.closed,
            "depth": round(p.depth, 6),
            "n": len(p.points),
            "points": [[round(v.x, 6), round(v.y, 6), round(v.z, 6)]
                       for v in p.points],
        }
        for p in paths
    ]


def main() -> None:
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    registry = os.path.join(ROOT, "registry")
    for character, look in CASES:
        cfg = DRAW_CFGS[character]()
        for view in VIEWS:
            paths = build_paths(cfg, look, view, registry)
            out = os.path.join(GOLDEN_DIR, f"{character}_{look}_{view}.json")
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                json.dump(serialise(paths), f, indent=1)
                f.write("\n")
            print(f"[regen_golden] {out} ({len(paths)} paths)")


if __name__ == "__main__":
    main()
