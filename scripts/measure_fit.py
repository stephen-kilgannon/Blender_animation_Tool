import argparse
import collections
import json
import os
import shutil
import sys
import tempfile
import time
from dataclasses import asdict

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.measure import fit  # noqa: E402
from pipeline.qa.measure.measure import load_inputs  # noqa: E402
from pipeline.qa.measure.stages import header  # noqa: E402

BOTH, REFERENCE_ONLY, RENDER_ONLY = (150, 150, 150), (220, 60, 60), (60, 110, 220)


def _panel(ref: np.ndarray, render: np.ndarray) -> np.ndarray:
    out = np.full(ref.shape + (3,), 255, dtype=np.uint8)
    out[ref & render] = BOTH
    out[ref & ~render] = REFERENCE_ONLY
    out[render & ~ref] = RENDER_ONLY
    return out


def write_overlays(name: str, registry_dir: str, proposal_dir: str, characters_dir: str, out_dir: str) -> list:
    before = fit.silhouettes(name, registry_dir, characters_dir)
    after = fit.silhouettes(name, proposal_dir, characters_dir)
    paths = []
    for view, (ref, render) in before.items():
        image = np.concatenate([_panel(ref, render), _panel(*after[view])], axis=1)
        path = os.path.join(out_dir, f"proposal_{view}.png")
        Image.fromarray(image).save(path)
        paths.append(path)
    return paths


def run_proposal(name: str, keys, registry_dir: str, characters_dir: str, out_root: str, workers: int) -> dict:
    out_dir = os.path.join(out_root, name)
    os.makedirs(out_dir, exist_ok=True)
    scratch = tempfile.mkdtemp(prefix="fit-proposal-")
    try:
        proposal_dir = os.path.join(scratch, "registry")
        proposal = fit.propose(name, registry_dir, keys, characters_dir, workers, out_registry=proposal_dir)
        proposal.overlays = write_overlays(name, registry_dir, proposal_dir, characters_dir, out_dir)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    cfg = fit._load(registry_dir, f"{fit.CHARACTERS}{name}.json")
    hashes = load_inputs(name, characters_dir, registry_dir)[4]
    doc = {"header": header("fit", cfg, name, registry_dir, hashes, {"fit.lambda": str(fit.LAMBDA)}),
           **asdict(proposal)}
    with open(os.path.join(out_dir, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, sort_keys=True)
        f.write("\n")
    return doc


def proposal_summary(name: str, doc: dict) -> str:
    lines = [f"{name}: accepted {doc['accepted']}; gates " + ", ".join(f"{k} {v}" for k, v in doc["gates"].items())
             + f"; objective gain {doc['metric_deltas']['objective']['relative_gain']:.1%}"]
    lines += [f"  at bound: {key}" for key in doc["at_bound"]]
    lines += [f"  {key}: {before:.4f} -> {after:.4f}" for key, (before, after) in doc["diff"].items()]
    lines += [f"  {group}: {d['before']:.4f} -> {d['after']:.4f}"
              for group, d in doc["metric_deltas"].items() if isinstance(d, dict)]
    lines.append(f"  {doc['metric_deltas']['solver']}")
    return "\n".join(lines)


def run_identifiability(registry_dir: str, characters_dir: str, out_root: str, workers: int,
                        entries_file: str | None = None) -> list:
    start = time.time()

    def report(result, done, total):
        state = ("error" if "error" in result else "recovered" if result["recovered"]
                 else "untestable" if result.get("untestable") else "FAILED")
        print(f"  {done}/{total} {time.time() - start:.0f} s {result['character']} {result['key']}: {state} "
              f"{json.dumps(result, sort_keys=True)}", flush=True)

    entries = None
    if entries_file:
        with open(entries_file, encoding="utf-8") as f:
            entries = json.load(f)["entries"]
    results = fit.identifiability_all(registry_dir, characters_dir, workers, report, entries)
    os.makedirs(out_root, exist_ok=True)
    with open(os.path.join(out_root, "identifiability.json"), "w", encoding="utf-8") as f:
        json.dump({"seconds": time.time() - start, "results": results}, f, indent=2, sort_keys=True)
        f.write("\n")
    counts = collections.Counter(
        (r["character"], "recovered" if r["recovered"] else "untestable" if r.get("untestable") else "failed")
        for r in results)
    for name in sorted({r["character"] for r in results}):
        print(f"{name}: recovered {counts[(name, 'recovered')]}, failed {counts[(name, 'failed')]}, "
              f"untestable {counts[(name, 'untestable')]}")
    print(f"wall clock {time.time() - start:.0f} s")
    return results


def run_candidates(registry_dir: str, characters_dir: str, out_root: str, workers: int) -> dict:
    entries, excluded = fit.candidates(registry_dir, characters_dir, workers)
    doc = {"entries": entries, "excluded": excluded}
    os.makedirs(out_root, exist_ok=True)
    with open(os.path.join(out_root, "fit_candidates.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"{len(entries)} candidate keys; {len(excluded)} excluded for at least one character")
    return doc


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Propose registry values that reduce a character's measured "
                                                 "error; writes renders/measure/<name>/proposal.json, never registry/.")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("name", nargs="?")
    who.add_argument("--identifiability", action="store_true",
                     help="fit every allow-listed key back from a 10%% perturbation on every character it reaches")
    who.add_argument("--candidates", action="store_true",
                     help="list the keys M8 shows moving a landmark or region row, with their bounds")
    parser.add_argument("--entries", help="with --identifiability: a fit_candidates.json to test instead of "
                                          "the allow-list")
    parser.add_argument("--keys", help="comma-separated allow-listed keys to fit (default: all for the character)")
    parser.add_argument("--characters-dir", default="characters")
    parser.add_argument("--registry-dir", default="registry")
    parser.add_argument("--out-root", default=os.path.join("renders", "measure"))
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args(argv)
    if args.identifiability:
        run_identifiability(args.registry_dir, args.characters_dir, args.out_root, args.workers, args.entries)
    elif args.candidates:
        run_candidates(args.registry_dir, args.characters_dir, args.out_root, args.workers)
    else:
        keys = args.keys.split(",") if args.keys else None
        doc = run_proposal(args.name, keys, args.registry_dir, args.characters_dir, args.out_root, args.workers)
        print(proposal_summary(args.name, doc))


if __name__ == "__main__":
    main()
