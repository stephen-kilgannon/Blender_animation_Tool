import sys
from pathlib import Path

import numpy as np
from PIL import Image


def _pngs(root, skip_underscore):
    found = set()
    for p in Path(root).rglob("*.png"):
        rel = p.relative_to(root)
        if skip_underscore and any(part.startswith("_") for part in rel.parts[:-1]):
            continue
        found.add(rel.as_posix())
    return found


def _diff_pixels(a_path, b_path):
    a = np.asarray(Image.open(a_path).convert("RGBA"))
    b = np.asarray(Image.open(b_path).convert("RGBA"))
    if a.shape != b.shape:
        return int(max(a.shape[0] * a.shape[1], b.shape[0] * b.shape[1]))
    return int(np.any(a != b, axis=-1).sum())


def compare_trees(baseline_dir, current_dir):
    base = _pngs(baseline_dir, False)
    cur = _pngs(current_dir, True)
    result = {}
    for rel in sorted(base | cur):
        if rel not in base or rel not in cur:
            result[rel] = -1
        else:
            result[rel] = _diff_pixels(Path(baseline_dir) / rel, Path(current_dir) / rel)
    return result


def main(argv):
    if len(argv) != 2:
        print("usage: compare_renders.py <baseline_dir> <current_dir>")
        return 2
    result = compare_trees(argv[0], argv[1])
    bad = {k: v for k, v in result.items() if v != 0}
    for k, v in bad.items():
        print(f"{k}: {v}")
    print(f"{len(result)} files compared, {len(bad)} differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
