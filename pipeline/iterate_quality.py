import argparse
import json
import os
import subprocess
import sys
import time

BLENDER = os.environ.get("BLENDER_BIN", "blender")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_BACKGROUND_PREFIX = [
    BLENDER, "--factory-startup", "--background",
    "--python-expr", f"import sys; sys.path.insert(0, r'{ROOT}')",
]


def _run(cmd: list[str], label: str) -> int:
    print(f"[iterate_quality] {label}")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"[iterate_quality] FAILED ({result.returncode}): {label}")
    return result.returncode


def _load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def _collect_color_slots(report: dict) -> list[dict]:
    slots = []
    for value in report.values():
        if isinstance(value, dict) and "pass" in value:
            slots.append(value)
    return slots


def _compute_color_accuracy(report: dict) -> float:
    slots = _collect_color_slots(report)
    if not slots:
        return 1.0
    passed = sum(1 for slot in slots if slot.get("pass"))
    return passed / len(slots)


def _compute_render_coverage(render_dir: str, required_renders: list[str]) -> tuple[float, list[str]]:
    if not required_renders:
        return 1.0, []
    missing = [name for name in required_renders if not os.path.exists(os.path.join(render_dir, name))]
    return (len(required_renders) - len(missing)) / len(required_renders), missing


def _weighted_score(metrics: dict, weights: dict) -> float:
    weight_sum = sum(weights.values())
    if weight_sum <= 0:
        return 0.0
    raw = 0.0
    for key, weight in weights.items():
        raw += float(metrics.get(key, 0.0)) * float(weight)
    return raw / weight_sum


def _suggestions(pipeline_success: bool, missing_renders: list[str], color_accuracy: float, color_threshold: float) -> list[str]:
    items = []
    if not pipeline_success:
        items.append("Inspect Blender script failures in assemble/render/validate steps before changing quality parameters.")
    if missing_renders:
        items.append(f"Fix camera/render coverage. Missing files: {', '.join(missing_renders)}")
    if color_accuracy < color_threshold:
        items.append("Investigate palette/material mapping drift between registry colors and generated Grease Pencil fills.")
    if not items:
        items.append("Automated checks passed. Proceed with Blender GUI zoom-out/zoom-in visual review.")
    return items


def _launch_gui(blend_path: str) -> int:
    return _run([BLENDER, blend_path], f"Open Blender GUI: {blend_path}")


def _prompt_yes_no(question: str) -> bool:
    while True:
        value = input(f"{question} [y/n]: ").strip().lower()
        if value in {"y", "yes"}:
            return True
        if value in {"n", "no"}:
            return False


def _build_assemble_cmd(registry: str, library_dir: str, characters_dir: str, character: str) -> list[str]:
    return [
        *_BACKGROUND_PREFIX,
        "--python",
        "pipeline/character/infrastructure/assemble_characters.py",
        "--",
        registry,
        library_dir,
        characters_dir,
        "--character",
        character,
    ]


def _build_render_cmd(registry: str, characters_dir: str, character: str) -> list[str]:
    return [
        *_BACKGROUND_PREFIX,
        "--python",
        "pipeline/render/infrastructure/render_batch.py",
        "--",
        "--character",
        character,
        "--registry",
        registry,
        "--characters-dir",
        characters_dir,
    ]


def _build_validate_cmd(registry: str, characters_dir: str, validation_dir: str, character: str) -> list[str]:
    return [
        *_BACKGROUND_PREFIX,
        "--python",
        "pipeline/asset/infrastructure/validate_blend_colors.py",
        "--",
        registry,
        characters_dir,
        validation_dir,
        "--character",
        character,
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--character", required=True)
    parser.add_argument("--max-iterations", type=int, default=3)
    parser.add_argument("--registry", default="characters/characters_registry.json")
    parser.add_argument("--library-dir", default="library")
    parser.add_argument("--characters-dir", default="characters")
    parser.add_argument("--renders-dir", default="renders")
    parser.add_argument("--validation-dir", default="validation_blend")
    parser.add_argument("--contract", default="pipeline/quality_contract.json")
    parser.add_argument("--skip-gui", action="store_true")
    parser.add_argument("--non-interactive", action="store_true")
    parser.add_argument("--pause-for-edits", action="store_true")
    args = parser.parse_args()

    contract = _load_json(args.contract)
    threshold = float(contract.get("automated_threshold", 0.9))
    weights = contract.get("weights", {})
    required_renders = contract.get("required_renders", [])
    color_threshold = float(contract.get("color_accuracy_threshold", 0.95))
    visual_gate = contract.get("visual_gate", {})

    history = []
    success = False
    final_reason = "max iterations reached"

    for iteration in range(1, args.max_iterations + 1):
        started = time.time()
        print(f"\n[iterate_quality] Iteration {iteration}/{args.max_iterations} for {args.character}")

        assemble_rc = _run(
            _build_assemble_cmd(args.registry, args.library_dir, args.characters_dir, args.character),
            "Assemble character",
        )
        render_rc = _run(
            _build_render_cmd(args.registry, args.characters_dir, args.character),
            "Render evidence set",
        )
        validate_rc = _run(
            _build_validate_cmd(args.registry, args.characters_dir, args.validation_dir, args.character),
            "Validate colors",
        )

        pipeline_success = all(rc == 0 for rc in (assemble_rc, render_rc, validate_rc))

        report_path = os.path.join(args.validation_dir, f"{args.character}_report.json")
        color_report = _load_json(report_path) if os.path.exists(report_path) else {"pass": False, "reason": "missing report"}
        color_accuracy = _compute_color_accuracy(color_report)

        render_dir = os.path.join(args.renders_dir, args.character)
        render_coverage, missing_renders = _compute_render_coverage(render_dir, required_renders)

        metrics = {
            "pipeline_success": 1.0 if pipeline_success else 0.0,
            "render_coverage": render_coverage,
            "color_accuracy": color_accuracy,
        }
        score = _weighted_score(metrics, weights)
        automated_pass = pipeline_success and score >= threshold

        iteration_payload = {
            "iteration": iteration,
            "character": args.character,
            "timestamp": int(time.time()),
            "duration_sec": round(time.time() - started, 2),
            "automated_pass": automated_pass,
            "score": round(score, 4),
            "threshold": threshold,
            "metrics": {
                "pipeline_success": pipeline_success,
                "render_coverage": round(render_coverage, 4),
                "color_accuracy": round(color_accuracy, 4),
            },
            "missing_renders": missing_renders,
            "suggestions": _suggestions(pipeline_success, missing_renders, color_accuracy, color_threshold),
            "color_report_path": report_path,
            "render_dir": render_dir,
        }

        if automated_pass and not args.skip_gui and visual_gate.get("required", True):
            blend_path = os.path.join(args.characters_dir, args.character, f"{args.character}.blend")
            gui_rc = _launch_gui(blend_path)
            iteration_payload["gui_launch_rc"] = gui_rc
            iteration_payload["visual_checklist"] = visual_gate.get("checklist", [])
            if args.non_interactive:
                iteration_payload["visual_review"] = "pending"
                automated_pass = False
                final_reason = "visual review pending"
            else:
                visual_pass = _prompt_yes_no("Did Blender visual QA pass for zoom-out and zoom-in checks?")
                iteration_payload["visual_review"] = "pass" if visual_pass else "fail"
                automated_pass = automated_pass and visual_pass

        report_file = os.path.join(args.validation_dir, f"{args.character}_iteration_{iteration}.json")
        _write_json(report_file, iteration_payload)
        history.append(iteration_payload)

        print(f"[iterate_quality] Iteration score: {iteration_payload['score']} (pass={automated_pass})")

        if automated_pass:
            success = True
            final_reason = "quality gate passed"
            break

        if iteration < args.max_iterations and args.pause_for_edits and not args.non_interactive:
            input("[iterate_quality] Iteration failed. Apply changes, then press Enter to rerun.")

    summary = {
        "character": args.character,
        "success": success,
        "reason": final_reason,
        "iterations": len(history),
        "history": history,
    }
    summary_path = os.path.join(args.validation_dir, f"{args.character}_quality_loop_summary.json")
    _write_json(summary_path, summary)
    print(f"[iterate_quality] Summary: {summary_path}")

    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
