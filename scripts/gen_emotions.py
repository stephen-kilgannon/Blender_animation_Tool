import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.draw.face import EMOTIONS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_default(registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, "faces", "default.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)["emotions"]


def emotions_for(cfg: dict, default: dict) -> dict:
    face = cfg.get("face", {})
    arch = float(face.get("brows", {}).get("arch", face.get("brow_arch", 0.06)))
    lid = float(face.get("eyes", {}).get("lid_cover", 0.22))

    out = {}
    for name in EMOTIONS:
        block = json.loads(json.dumps(default[name]))
        if "brow.L" in block and "inner_dz" in block["brow.L"]:
            block["brow.L"]["inner_dz"] = round(
                block["brow.L"]["inner_dz"] + (arch - 0.06), 3
            )
        if "eye.L" in block and "lid_cover" in block["eye.L"]:
            block["eye.L"]["lid_cover"] = round(
                block["eye.L"]["lid_cover"] + (lid - 0.22), 3
            )
        out[name] = block
    return out


def insert_emotions(text: str, emotions: dict) -> str:
    nl = "\r\n" if "\r\n" in text else "\n"
    body = json.dumps(emotions, indent=2, ensure_ascii=False)
    body = body.replace("\n", nl + "  ")
    end = text.rstrip().rfind("}")
    head = text[:end].rstrip()
    return f'{head},{nl}  "emotions": {body}{nl}' + text[end:]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--character")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", default=os.path.join(ROOT, "registry"))
    args = ap.parse_args()

    default = load_default(args.registry)
    pattern = os.path.join(args.registry, "characters",
                           f"{args.character or '*'}.json")
    for path in sorted(glob.glob(pattern)):
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        cfg = json.loads(text)
        name = os.path.basename(path)[:-5]
        if cfg.get("archetype") != "humanoid":
            print(f"[gen_emotions] {name}: skipped, archetype "
                  f"{cfg.get('archetype')!r} has no face")
            continue
        if "emotions" in cfg:
            print(f"[gen_emotions] {name}: already has an emotions block, "
                  f"skipped")
            continue
        emotions = emotions_for(cfg, default)
        if args.dry_run:
            print(f"[gen_emotions] {name}: would write {len(emotions)} emotions")
            continue
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(insert_emotions(text, emotions))
        print(f"[gen_emotions] {name}: wrote {len(emotions)} emotions")


if __name__ == "__main__":
    main()
