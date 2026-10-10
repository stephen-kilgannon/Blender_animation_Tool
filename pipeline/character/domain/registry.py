import json
import pathlib


def load_registry(registry_path):
    p = pathlib.Path(registry_path)
    if p.is_dir():
        return {
            f.stem: json.loads(f.read_text(encoding="utf-8"))
            for f in sorted(p.glob("*.json"))
        }
    with open(registry_path, "r", encoding="utf-8") as f:
        return json.load(f)
