import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths
from pipeline.draw.face import EMOTIONS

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


def emotion_golden_cases(registry: str = REGISTRY) -> list:
    return [(name, next(iter(cfg["looks"])))
            for name, cfg in draw_characters(registry).items() if cfg.get("emotions")]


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
            # only hair carries one; its layer_hint alone cannot show back from front
            **({"sub_layer": p.sub_layer} if p.sub_layer else {}),
        }
        for p in paths
    ]


def _write(out: str, paths: list) -> None:
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(serialise(paths), f, indent=1)
        f.write("\n")
    print(f"[regen_golden] {out} ({len(paths)} paths)")


def main() -> None:
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    characters = draw_characters()
    for character, look in golden_cases():
        for view in VIEWS:
            paths = build_paths(characters[character], look, view, REGISTRY)
            _write(os.path.join(GOLDEN_DIR, f"{character}_{look}_{view}.json"), paths)
    for character, look in emotion_golden_cases():
        for emotion in EMOTIONS:
            paths = build_paths(characters[character], look, "front", REGISTRY,
                                emotion=emotion)
            _write(os.path.join(GOLDEN_DIR, f"{character}_emotion_{emotion.lower()}.json"),
                   paths)


if __name__ == "__main__":
    main()
