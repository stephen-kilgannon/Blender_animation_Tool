import json
from pipeline.analyze_iteration import analyze_iteration_report


def test_analyze_reports_pipeline_failure_as_critical(tmp_path):
    report = {
        "iteration": 1,
        "character": "sasha",
        "automated_pass": False,
        "score": 0.5,
        "threshold": 0.9,
        "metrics": {"pipeline_success": False},
    }
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    analysis = analyze_iteration_report(str(report_path))

    assert analysis["passed"] is False
    assert len(analysis["actions"]) >= 1
    assert analysis["actions"][0]["priority"] == "critical"
    assert analysis["actions"][0]["category"] == "pipeline"


def test_analyze_reports_missing_renders(tmp_path):
    report = {
        "iteration": 1,
        "character": "sasha",
        "automated_pass": False,
        "score": 0.8,
        "threshold": 0.9,
        "metrics": {"pipeline_success": True, "render_coverage": 0.5},
        "missing_renders": ["turnaround_side.png", "emotion_happy.png"],
    }
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    analysis = analyze_iteration_report(str(report_path))

    actions = [a for a in analysis["actions"] if a["category"] == "rendering"]
    assert len(actions) == 1
    assert actions[0]["priority"] == "high"
    assert "Missing 2 required renders" in actions[0]["message"]


def test_analyze_reports_color_accuracy_issues(tmp_path):
    report = {
        "iteration": 1,
        "character": "sasha",
        "automated_pass": False,
        "score": 0.85,
        "threshold": 0.9,
        "metrics": {"pipeline_success": True, "render_coverage": 1.0, "color_accuracy": 0.8},
        "color_report_path": "validation_blend/sasha_report.json",
    }
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    analysis = analyze_iteration_report(str(report_path))

    actions = [a for a in analysis["actions"] if a["category"] == "colors"]
    assert len(actions) == 1
    assert actions[0]["priority"] == "medium"
    assert "adjust hex values" in actions[0]["fix"].lower()


def test_analyze_reports_visual_qa_failure(tmp_path):
    report = {
        "iteration": 1,
        "character": "sasha",
        "automated_pass": False,
        "score": 0.95,
        "threshold": 0.9,
        "metrics": {"pipeline_success": True, "render_coverage": 1.0, "color_accuracy": 1.0},
        "visual_review": "fail",
    }
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    analysis = analyze_iteration_report(str(report_path))

    actions = [a for a in analysis["actions"] if a["category"] == "visual_quality"]
    assert len(actions) == 1
    assert actions[0]["priority"] == "high"
    assert "head_count" in actions[0]["fix"]


def test_analyze_reports_success_case(tmp_path):
    report = {
        "iteration": 2,
        "character": "sasha",
        "automated_pass": True,
        "score": 0.95,
        "threshold": 0.9,
        "metrics": {"pipeline_success": True, "render_coverage": 1.0, "color_accuracy": 1.0},
        "visual_review": "pass",
    }
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    analysis = analyze_iteration_report(str(report_path))

    assert analysis["passed"] is True
    assert len(analysis["actions"]) == 1
    assert analysis["actions"][0]["category"] == "success"
