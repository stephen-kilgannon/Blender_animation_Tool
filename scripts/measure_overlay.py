import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.measure.annotation import image_path, load_annotation, load_region_labels  # noqa: E402
from pipeline.qa.measure.manifest import load_manifest, measurement_units  # noqa: E402
from pipeline.qa.measure.overlay import render_overlay  # noqa: E402
from pipeline.qa.measure.vocabulary import load_vocabulary  # noqa: E402


def write_overlay(name: str, stem: str, out: str | None = None, characters_dir: str = "characters",
                  registry_dir: str = "registry") -> str:
    path = os.path.join(characters_dir, name, "annotations", f"{stem}.json")
    ann = load_annotation(path, characters_dir, registry_dir)
    vocab = load_vocabulary(ann["vocabulary"]["name"], registry_dir)
    box = None
    if ann["panel"] is not None:
        units = measurement_units(load_manifest(name, characters_dir, registry_dir))
        box = next(u.box for u in units if u.image == ann["image"] and u.panel == ann["panel"])
    labels = load_region_labels(ann, path, registry_dir) if ann["regions"] else None
    image = render_overlay(image_path(path, ann, characters_dir), ann, vocab, box, labels)
    out = out or os.path.join("renders", "measure", name, f"overlay_{stem}.png")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    image.save(out)
    return out


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Draw an annotation's points and regions over its image.")
    parser.add_argument("name")
    parser.add_argument("stem")
    parser.add_argument("--out")
    parser.add_argument("--characters-dir", default="characters")
    args = parser.parse_args(argv)
    print(write_overlay(args.name, args.stem, args.out, args.characters_dir))


if __name__ == "__main__":
    main()
