import argparse
import collections
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.measure.manifest import MANIFEST_FILE  # noqa: E402
from pipeline.qa.measure.sensitivity import metric_insensitive, sensitivity_map  # noqa: E402


def measurable(characters_dir: str, registry_dir: str) -> list:
    names = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(registry_dir, "characters"))
                   if f.endswith(".json"))
    return [n for n in names if os.path.isfile(os.path.join(characters_dir, n, MANIFEST_FILE))]


def summary(name: str, doc: dict, seconds: float) -> str:
    counts = collections.Counter(e["status"] for e in doc["keys"])
    insensitive = metric_insensitive(doc)
    lines = [f"{name}: {len(doc['keys'])} keys in {seconds:.0f} s; "
             + ", ".join(f"{s} {counts[s]}" for s in sorted(counts))
             + f"; metric-insensitive {len(insensitive)}"]
    lines += [f"  dead {e['key']}" for e in doc["keys"] if e["status"] == "dead"]
    lines += [f"  invalid_step {e['key']}" for e in doc["keys"] if e["status"] == "invalid_step"]
    lines += [f"  quantised {e['key']}" for e in doc["keys"] if e["status"] == "quantised"]
    lines += [f"  metric-insensitive {key}" for key in insensitive]
    return "\n".join(lines)


def _progress(name: str):
    start = time.time()

    def report(done: int, total: int) -> None:
        if done % 50 == 0 or done == total:
            print(f"  {name}: {done}/{total} keys, {time.time() - start:.0f} s", flush=True)
    return report


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Perturb every numeric key a character reaches; write "
                                                 "sensitivity.json.")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("name", nargs="?")
    who.add_argument("--all", action="store_true")
    parser.add_argument("--characters-dir", default="characters")
    parser.add_argument("--registry-dir", default="registry")
    parser.add_argument("--out-root", default=os.path.join("renders", "measure"))
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args(argv)
    names = measurable(args.characters_dir, args.registry_dir) if args.all else [args.name]
    for name in names:
        start = time.time()
        doc = sensitivity_map(name, args.registry_dir, args.workers, args.characters_dir, args.out_root,
                              progress=_progress(name))
        print(summary(name, doc, time.time() - start), flush=True)


if __name__ == "__main__":
    main()
