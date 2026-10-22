import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.measure.manifest import MANIFEST_FILE  # noqa: E402

IMAGE_EXTENSIONS = {".jpeg", ".jpg", ".png"}
DECLARED = ("view", "kind", "look", "projection", "facing", "align")


def init_manifest(name: str, characters_dir: str = "characters") -> str:
    folder = os.path.join(characters_dir, name)
    path = os.path.join(folder, MANIFEST_FILE)
    if os.path.exists(path):
        raise FileExistsError(f"{path} exists; edit it instead of regenerating it")
    files = sorted(f for f in os.listdir(folder)
                   if os.path.isfile(os.path.join(folder, f))
                   and os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS)
    doc = {"character": name,
           "images": [{"file": f, **{key: "" for key in DECLARED}} for f in files]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
        f.write("\n")
    return path


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Write a skeleton reference manifest for a character.")
    parser.add_argument("name")
    parser.add_argument("--characters-dir", default="characters")
    args = parser.parse_args(argv)
    print(init_manifest(args.name, args.characters_dir))


if __name__ == "__main__":
    main()
