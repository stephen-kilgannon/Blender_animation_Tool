from pipeline.iterate_quality import _collect_color_slots
from pipeline.iterate_quality import _compute_color_accuracy
from pipeline.iterate_quality import _compute_render_coverage
from pipeline.iterate_quality import _suggestions
from pipeline.iterate_quality import _weighted_score


def test_collect_color_slots_extracts_only_slot_dicts():
    report = {
        "pass": False,
        "suit": {"pass": True, "delta_e_approx": 2.1},
        "accent": {"pass": False, "delta_e_approx": 15.0},
        "reason": "something",
    }
    slots = _collect_color_slots(report)
    assert len(slots) == 2
    assert slots[0]["pass"] is True
    assert slots[1]["pass"] is False


def test_compute_color_accuracy_handles_empty_slots():
    assert _compute_color_accuracy({"pass": True}) == 1.0


def test_compute_color_accuracy_counts_pass_ratio():
    report = {
        "suit": {"pass": True},
        "accent": {"pass": False},
        "glow": {"pass": True},
    }
    assert _compute_color_accuracy(report) == 2 / 3


def test_compute_render_coverage_reports_missing_files(tmp_path):
    render_dir = tmp_path / "renders"
    render_dir.mkdir()
    (render_dir / "turnaround_front.png").write_text("x", encoding="utf-8")

    coverage, missing = _compute_render_coverage(
        str(render_dir),
        ["turnaround_front.png", "turnaround_side.png"],
    )

    assert coverage == 0.5
    assert missing == ["turnaround_side.png"]


def test_weighted_score_uses_weight_ratios():
    score = _weighted_score(
        {"pipeline_success": 1.0, "render_coverage": 0.5, "color_accuracy": 0.5},
        {"pipeline_success": 0.5, "render_coverage": 0.25, "color_accuracy": 0.25},
    )
    assert score == 0.75


def test_suggestions_cover_failure_modes():
    items = _suggestions(
        pipeline_success=False,
        missing_renders=["turnaround_side.png"],
        color_accuracy=0.8,
        color_threshold=0.95,
    )
    joined = "\n".join(items)
    assert "script failures" in joined
    assert "Missing files" in joined
    assert "palette" in joined


def test_suggestions_return_success_message_on_clean_pass():
    items = _suggestions(
        pipeline_success=True,
        missing_renders=[],
        color_accuracy=1.0,
        color_threshold=0.95,
    )
    assert len(items) == 1
    assert "Automated checks passed" in items[0]
