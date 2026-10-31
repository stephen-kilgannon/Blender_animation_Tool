import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.measure.manifest import MANIFEST_FILE  # noqa: E402
from pipeline.qa.measure.measure import run  # noqa: E402


def measurable(characters_dir: str, registry_dir: str) -> list:
    names = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(registry_dir, "characters"))
                   if f.endswith(".json"))
    return [n for n in names if os.path.isfile(os.path.join(characters_dir, n, MANIFEST_FILE))]


def summary(name: str, doc: dict) -> str:
    counts = collections.Counter(r["metric"] for r in doc["rows"])
    measured = collections.Counter(r["metric"] for r in doc["rows"] if r["value"] is not None)
    lines = [f"{name}: " + ", ".join(f"{m} {measured[m]}/{counts[m]}" for m in sorted(counts))]
    lines += [f"  skipped {s['unit']}: {s['reason']}" for s in doc["skipped"]]
    lines += [f"  metric {s['metric']} not run: needs {s['unmet']}" for s in doc["skipped_metrics"]]
    return "\n".join(lines)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Run every listed metric for a character; write measure.json.")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("name", nargs="?")
    who.add_argument("--all", action="store_true")
    parser.add_argument("--characters-dir", default="characters")
    parser.add_argument("--registry-dir", default="registry")
    parser.add_argument("--out-root", default=os.path.join("renders", "measure"))
    args = parser.parse_args(argv)
    names = measurable(args.characters_dir, args.registry_dir) if args.all else [args.name]
    for name in names:
        print(summary(name, run(name, args.characters_dir, args.registry_dir, args.out_root)), flush=True)


if __name__ == "__main__":
    main()
