import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.contact_sheet import write_sheet  # noqa: E402


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="One image per character: reference, turnaround, "
                                                 "silhouette and emotion rows.")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("name", nargs="?")
    who.add_argument("--all", action="store_true")
    parser.add_argument("--registry-dir", default="registry")
    parser.add_argument("--characters-dir", default="characters")
    parser.add_argument("--renders-dir", default="renders")
    parser.add_argument("--out-dir", default=os.path.join("renders", "contact"))
    args = parser.parse_args(argv)

    names = ([os.path.splitext(os.path.basename(p))[0] for p in
              sorted(glob.glob(os.path.join(args.registry_dir, "characters", "*.json")))]
             if args.all else [args.name])
    for name in names:
        print(write_sheet(name, args.out_dir, args.registry_dir, args.characters_dir,
                          args.renders_dir))


if __name__ == "__main__":
    main()
