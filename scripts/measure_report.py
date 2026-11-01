import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.measure.report import write_report  # noqa: E402
from scripts.measure_run import measurable  # noqa: E402


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Write report.png and report.json: reference, render and "
                                                 "difference per unit, the largest errors and the keys that move them.")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("name", nargs="?")
    who.add_argument("--all", action="store_true")
    parser.add_argument("--characters-dir", default="characters")
    parser.add_argument("--registry-dir", default="registry")
    parser.add_argument("--renders-dir", default="renders")
    parser.add_argument("--out-root", default=os.path.join("renders", "measure"))
    args = parser.parse_args(argv)
    names = measurable(args.characters_dir, args.registry_dir) if args.all else [args.name]
    for name in names:
        png, js = write_report(name, args.characters_dir, args.registry_dir, args.out_root, args.renders_dir)
        print(f"{name}: {png}, {js}", flush=True)


if __name__ == "__main__":
    main()
