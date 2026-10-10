import argparse
import json
import sys


def analyze_iteration_report(report_path: str) -> dict:
    with open(report_path, "r", encoding="utf-8") as f:
        report = json.load(f)

    analysis = {
        "iteration": report.get("iteration"),
        "character": report.get("character"),
        "passed": report.get("automated_pass", False),
        "score": report.get("score", 0.0),
        "threshold": report.get("threshold", 0.9),
        "actions": [],
    }

    metrics = report.get("metrics", {})
    
    if not metrics.get("pipeline_success"):
        analysis["actions"].append({
            "priority": "critical",
            "category": "pipeline",
            "message": "Fix script failures before adjusting visual parameters.",
            "details": "Check terminal output for Python exceptions or Blender errors.",
        })
    
    missing_renders = report.get("missing_renders", [])
    if missing_renders:
        analysis["actions"].append({
            "priority": "high",
            "category": "rendering",
            "message": f"Missing {len(missing_renders)} required renders.",
            "details": f"Files: {', '.join(missing_renders[:3])}{'...' if len(missing_renders) > 3 else ''}",
            "fix": "Check camera setup in assemble_characters.py _add_sprite_cameras().",
        })
    
    color_accuracy = metrics.get("color_accuracy", 1.0)
    if color_accuracy < 0.95:
        analysis["actions"].append({
            "priority": "medium",
            "category": "colors",
            "message": f"Color accuracy {color_accuracy:.2%} below threshold.",
            "details": f"Check {report.get('color_report_path')} for per-slot deltas.",
            "fix": "Adjust hex values in the palette block of registry/characters/<name>.json.",
        })
    
    visual_review = report.get("visual_review")
    if visual_review == "fail":
        analysis["actions"].append({
            "priority": "high",
            "category": "visual_quality",
            "message": "Visual QA failed in Blender review.",
            "details": "Check zoom-out (silhouette/composition) and zoom-in (strokes/artifacts).",
            "fix": "Adjust anatomy widths, girths or head_count, or the look's wardrobe pieces, in registry/characters/<name>.json.",
        })
    
    if not analysis["actions"]:
        analysis["actions"].append({
            "priority": "info",
            "category": "success",
            "message": "All quality gates passed.",
            "details": "Character ready for production use.",
        })
    
    return analysis


def print_analysis(analysis: dict) -> None:
    print(f"\nIteration {analysis['iteration']} Analysis for {analysis['character']}")
    print(f"{'='*60}")
    print(f"Status: {'PASS' if analysis['passed'] else 'FAIL'}")
    print(f"Score: {analysis['score']:.4f} (threshold: {analysis['threshold']:.2f})")
    print(f"\nActionable Feedback ({len(analysis['actions'])} items):")
    print(f"{'-'*60}")
    
    for idx, action in enumerate(analysis["actions"], 1):
        priority = action["priority"].upper()
        category = action["category"]
        print(f"\n{idx}. [{priority}] {category}")
        print(f"   {action['message']}")
        if "details" in action:
            print(f"   Details: {action['details']}")
        if "fix" in action:
            print(f"   Fix: {action['fix']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("report_path", help="Path to iteration report JSON")
    parser.add_argument("--json", action="store_true", help="Output as JSON instead of human-readable")
    args = parser.parse_args()

    analysis = analyze_iteration_report(args.report_path)
    
    if args.json:
        print(json.dumps(analysis, indent=2))
    else:
        print_analysis(analysis)
    
    sys.exit(0 if analysis["passed"] else 1)


if __name__ == "__main__":
    main()
