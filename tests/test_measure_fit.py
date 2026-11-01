import hashlib
import json
import pathlib

import numpy as np
import pytest

from pipeline.qa.measure import fit
from pipeline.qa.measure.measure import compute, load_inputs
from pipeline.qa.measure.metrics.landmark_error import RECONSTRUCTION_UNIT
from pipeline.qa.measure.reach import get_key

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARS = str(ROOT / "characters")
# sasha's neck_hw is dead (M8), so the brief's key is replaced by the neck girth that draws her neck
NECK = "characters/{character}.json:/anatomy/girths/neck/0"
CATCHLIGHT = "characters/{character}.json:/face/eyes/catchlight"


def _allow(monkeypatch, *entries):
    monkeypatch.setattr(fit, "load_fit_keys", lambda registry_dir="registry": list(entries))


def _entry(key, lower, upper, *names):
    return {"key": key, "min": lower, "max": upper, "characters": list(names)}


def _registry_hash():
    digest = hashlib.sha256()
    for path in sorted(pathlib.Path(REG).rglob("*")):
        if path.is_file():
            digest.update(str(path.relative_to(REG)).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def test_fit_recovers_a_perturbed_key_from_synthetic_targets(monkeypatch):
    _allow(monkeypatch, _entry(NECK, 0.1, 0.5, "sasha"))
    result = fit.identifiability("sasha", NECK, REG, CHARS)
    starts = [d["start"] for d in result["directions"]]
    assert starts == pytest.approx(fit._starts(result["original"], 0.1, 0.5, result["tolerance"]))
    assert not result["untestable"]
    assert all(d["recovered"] for d in result["directions"]) and result["recovered"], result


def test_a_large_key_starts_ten_percent_away():
    assert fit._starts(0.8, 0.1, 1.25, 0.023) == pytest.approx([0.88, 0.72])


def test_a_small_key_starts_clear_of_its_tolerance():
    # 10% of 0.1 is inside the 2%-of-range tolerance, so the start moves to 2.5 tolerances
    assert fit._starts(0.1, 0.0, 0.574, 0.01148) == pytest.approx([0.1287, 0.0713])


def test_a_start_is_clipped_to_the_bounds():
    assert fit._starts(0.49, 0.1, 0.5, 0.008) == pytest.approx([0.5, 0.441])


def test_the_verdict_needs_every_testable_direction_and_at_least_one():
    ok, bad, skip = {"recovered": True}, {"recovered": False}, {"untestable": True, "recovered": False}
    assert fit._verdict([ok, ok]) == (True, False)
    assert fit._verdict([ok, bad]) == (False, False)
    assert fit._verdict([skip, ok]) == (True, False)
    assert fit._verdict([skip, bad]) == (False, False)
    assert fit._verdict([skip, skip]) == (False, True)


def test_fit_uses_every_view_and_emotion(tmp_path):
    ctx = fit.context("sasha", [_entry(NECK, 0.1, 0.5, "sasha")], REG, CHARS, str(tmp_path))
    cfg = json.loads((pathlib.Path(REG) / "characters" / "sasha.json").read_text(encoding="utf-8"))
    rows = compute("sasha", cfg, load_inputs("sasha", CHARS, REG), REG)["rows"]
    used = [r for r in rows if fit.in_objective(r, ctx.posed) and fit.components(r) is not None]
    per_unit = {}
    for r in used:
        per_unit[r["unit"]] = per_unit.get(r["unit"], 0) + len(fit.components(r))
    assert len(fit.objective(ctx.x0, ctx)) == sum(per_unit.values()) + len(ctx.keys)
    measured = {r["unit"] for r in rows if r["metric"] in fit.OBJECTIVE_METRICS and r["value"] is not None}
    assert {rid.split("|")[1] for rid, _ in ctx.layout} == set(per_unit) == measured
    assert {r["emotion"] for r in used} == {r["emotion"] for r in rows}
    assert {r["view"] for r in used} == {r["view"] for r in rows}


def test_a_row_missing_at_a_later_x_keeps_the_residual_length():
    def row(metric, key, group, value, **extra):
        return {"metric": metric, "unit": "u", "view": "front", "emotion": None, "key": key, "group": group,
                "value": value, **extra}

    at_x0 = [row("landmark_error", "elbow.L", "body", 0.5, dx=0.3, dy=0.4, weight=0.5),
             row("landmark_error", "ground", "figure", 0.2, dy=0.2),
             row("landmark_error", "knee.L", "body", None, missing="render"),
             row("region_agreement", "hair", "iou", 0.75),
             row("region_agreement", "hair", "boundary.p95", 0.1)]
    by_id = {fit.row_id(r): r for r in at_x0}
    layout = fit.layout_of(by_id)
    assert [n for _, n in layout] == [2, 1, 1, 1]
    assert fit.residual_rows(by_id, layout).tolist() == pytest.approx([7.5, 10.0, 10.0, 5.0, 12.5])
    later = {fit.row_id(r): r for r in at_x0[1:]}
    later[fit.row_id(at_x0[1])] = {**at_x0[1], "value": None, "missing": "render"}
    # a row that vanishes costs what a region with no overlap at all costs, never less than drawing it badly
    assert fit.residual_rows(later, layout).tolist() == pytest.approx([50.0, 50.0, 50.0, 5.0, 12.5])


def test_posed_landmarks_leave_the_objective_with_their_predictions():
    cfg = json.loads((pathlib.Path(REG) / "characters" / "trevor.json").read_text(encoding="utf-8"))
    posed = fit.posed_for("trevor", REG, CHARS)
    look = next(iter(cfg["looks"]))
    assert "elbow.L" in posed["front.jpeg"] and "elbow.L" in posed[RECONSTRUCTION_UNIT.format(look=look)]
    elbow = {"metric": "landmark_error", "unit": "front.jpeg", "key": "elbow.L", "group": "body"}
    assert not fit.in_objective(elbow, posed)
    assert fit.in_objective({**elbow, "unit": "side.jpeg"}, posed)
    assert fit.in_objective({**elbow, "key": "shoulder.L"}, posed)


def test_a_proposal_that_breaks_a_gate_is_rejected(monkeypatch):
    _allow(monkeypatch, _entry(NECK, 2.9, 3.0, "sasha"))
    monkeypatch.setattr(fit, "solve", lambda ctx: (ctx.x0, "held at the lower bound"))
    proposal = fit.propose("sasha", REG, workers=1, characters_dir=CHARS)
    original = get_key(REG, fit.resolve(NECK, "sasha"))
    assert proposal.diff == {fit.resolve(NECK, "sasha"): (original, 2.9)}
    assert proposal.gates["front_iou"] is False
    assert proposal.accepted is False
    assert proposal.at_bound == [fit.resolve(NECK, "sasha")]


def test_a_proposal_with_a_negligible_gain_is_not_accepted(monkeypatch):
    key = "characters/{character}.json:/anatomy/girths/hip/0"
    value = get_key(REG, fit.resolve(key, "steve"))
    _allow(monkeypatch, _entry(key, value * 0.5, value * 1.5, "steve"))
    monkeypatch.setattr(fit, "solve", lambda ctx: (ctx.x0, "held"))
    monkeypatch.setattr(fit, "check_gates", lambda *a, **k: {"front_iou": True, "invariants": True})
    proposal = fit.propose("steve", REG, workers=1, characters_dir=CHARS)
    assert proposal.metric_deltas["objective"]["relative_gain"] == 0.0
    assert proposal.accepted is False and proposal.at_bound == []


def test_a_stalled_fit_falls_back_to_powell(monkeypatch):
    ctx = fit.FitContext("x", ["k"], np.array([0.5]), np.array([0.0]), np.array([1.0]), [], "", "", "", {})
    # a staircase with its lowest step at 0.2: flat at the start, so trf sees no gradient
    monkeypatch.setattr(fit, "objective", lambda x, ctx: np.array([np.floor(abs(x[0] - 0.2) * 20.0)]))
    monkeypatch.setattr(fit, "jacobian", lambda x, ctx: np.zeros((1, 1)))
    x, message = fit.solve(ctx)
    assert "Powell" in message
    assert abs(x[0] - 0.2) < 0.05


def test_the_step_stays_inside_both_bounds():
    assert fit._step(0.5, 0.0, 1.0) == pytest.approx(0.025)
    assert fit._step(0.99, 0.0, 1.0) == pytest.approx(-0.0495)
    assert -0.02 <= fit._step(0.2, 0.19, 0.21) <= 0.01
    assert 0.19 <= 0.2 + fit._step(0.2, 0.19, 0.21) <= 0.21


def _solver_stubs(monkeypatch, fit_x, status, grad):
    from types import SimpleNamespace
    calls = []
    monkeypatch.setattr(fit.optimize, "least_squares", lambda *a, **k: SimpleNamespace(
        x=np.array(fit_x), status=status, message="trf", grad=np.array(grad)))
    monkeypatch.setattr(fit.optimize, "minimize", lambda *a, **k: calls.append(1) or SimpleNamespace(
        x=np.array([0.3]), message="powell"))
    return calls


def _ctx():
    return fit.FitContext("x", ["k"], np.array([0.5]), np.array([0.0]), np.array([1.0]), [], "", "", "", {})


def test_a_fit_that_does_not_converge_falls_back_to_powell(monkeypatch):
    calls = _solver_stubs(monkeypatch, [0.4], 0, [1.0])
    x, message = fit.solve(_ctx())
    assert calls and "did not converge" in message and x.tolist() == [0.3]


def test_a_fit_that_never_leaves_its_start_falls_back_to_powell(monkeypatch):
    calls = _solver_stubs(monkeypatch, [0.5], 1, [1.0])
    x, message = fit.solve(_ctx())
    assert calls and "stalled at its start" in message


def test_a_fit_that_moves_and_converges_keeps_its_result(monkeypatch):
    calls = _solver_stubs(monkeypatch, [0.4], 1, [1.0])
    x, message = fit.solve(_ctx())
    assert not calls and x.tolist() == [0.4]


def test_the_regulariser_pulls_toward_the_anchor_not_the_start():
    ctx = _ctx()
    ctx.anchor, ctx.lam = np.array([0.2]), 0.1
    assert fit._residual({}, np.array([0.5]), ctx).tolist() == pytest.approx([0.1 * 0.3])


def test_identifiability_fits_on_the_data_alone(monkeypatch):
    _allow(monkeypatch, _entry(NECK, 0.1, 0.5, "sasha"))
    lams = []
    monkeypatch.setattr(fit, "evaluate", lambda *a, **k: {})
    monkeypatch.setattr(fit, "posed_for", lambda *a, **k: {})
    monkeypatch.setattr(fit, "context", lambda *a, **k: lams.append(k["lam"]) or fit.FitContext(
        "x", ["k"], np.array(k["x0"]), np.array([0.1]), np.array([0.5]), [], "", "", "", {}))
    original = get_key(REG, fit.resolve(NECK, "sasha"))
    monkeypatch.setattr(fit, "solve", lambda ctx: (np.array([original]), "stub"))
    result = fit.identifiability("sasha", NECK, REG, CHARS)
    assert lams and set(lams) == {0.0} and result["recovered"]


def test_acceptance_needs_the_gates_and_a_five_percent_gain():
    passing = {"front_iou": True, "invariants": True}
    assert fit._acceptance(passing, {"before": 1.0, "after": 0.94}) == (pytest.approx(0.06), True)
    assert fit._acceptance(passing, {"before": 1.0, "after": 0.96})[1] is False
    assert fit._acceptance({**passing, "invariants": False}, {"before": 1.0, "after": 0.5})[1] is False
    assert fit._acceptance(passing, {"before": 0.0, "after": 0.0}) == (0.0, False)


def test_a_key_the_solver_stops_short_of_its_bound_is_still_at_bound():
    lower, upper = np.array([0.0, 0.0]), np.array([1.0, 1.0])
    # trf stops on xtol 1e-3, so a clamped key can finish a fraction of that short of the bound
    assert fit._at_bound(["a", "b"], np.array([0.9995, 0.5]), lower, upper) == ["a"]


def test_a_start_clipped_closer_than_the_minimum_offset_is_untestable():
    assert fit._testable(0.5 + 2.5 * 0.01, 0.5, 0.01)
    assert not fit._testable(0.5 + 1.2 * 0.01, 0.5, 0.01)


def test_an_allow_list_range_must_be_positive(tmp_path):
    (tmp_path / "measurement").mkdir()
    (tmp_path / "schemas").mkdir()
    for name in ("fit_keys.schema.json",):
        (tmp_path / "schemas" / name).write_bytes((ROOT / "registry" / "schemas" / name).read_bytes())
    (tmp_path / "measurement" / "fit_keys.json").write_text(json.dumps([_entry(NECK, 0.5, 0.5, "sasha")]),
                                                             encoding="utf-8")
    with pytest.raises(ValueError, match="min"):
        fit.load_fit_keys(str(tmp_path))


def test_posed_on_a_panelled_image_is_rejected():
    from pipeline.qa.measure.manifest import load_manifest, validate_manifest
    doc = load_manifest("sasha", CHARS, REG)
    image = next(i for i in doc["images"] if "panels" in i)
    image["posed"] = ["chin"]
    with pytest.raises(ValueError, match="panel"):
        validate_manifest(doc, "sasha", REG)


def test_an_unknown_posed_landmark_fails_at_manifest_load():
    from pipeline.qa.measure.manifest import load_manifest, validate_manifest
    doc = load_manifest("trevor", CHARS, REG)
    doc["images"][1]["posed"] = ["elbow.X"]
    with pytest.raises(ValueError, match="elbow.X"):
        validate_manifest(doc, "trevor", REG)


def test_fit_never_writes_the_registry(monkeypatch, tmp_path):
    key = "characters/{character}.json:/anatomy/girths/chest/0"
    value = get_key(REG, fit.resolve(key, "steve"))
    _allow(monkeypatch, _entry(key, value * 0.5, value * 1.5, "steve"))
    monkeypatch.setattr(fit, "MAX_NFEV", 2)
    monkeypatch.setattr(fit, "POWELL_MAXFEV", 3)
    before = _registry_hash()
    proposal = fit.propose("steve", REG, workers=1, characters_dir=CHARS, out_registry=str(tmp_path / "proposal"))
    assert _registry_hash() == before
    assert set(proposal.gates) == {"front_iou", "side_iou", "invariants"}
    with pytest.raises(ValueError):
        fit.propose("steve", REG, workers=1, characters_dir=CHARS, out_registry=REG)


def test_non_identifiable_keys_are_reported(monkeypatch):
    _allow(monkeypatch, _entry(CATCHLIGHT, 0.1, 0.4, "sasha"))
    result = fit.identifiability("sasha", CATCHLIGHT, REG, CHARS)
    assert result["key"] == CATCHLIGHT and result["character"] == "sasha"
    assert not result["untestable"]
    assert result["recovered"] is False


def test_the_allow_list_names_live_own_keys_inside_their_bounds():
    entries = fit.load_fit_keys(REG)
    from pipeline.qa.measure.schema import validate
    validate("fit_keys", entries, "fit_keys.json", REG)
    with pytest.raises(Exception):
        validate("fit_keys", [{"key": "anatomy/humanoid.json:/girths/neck/0", "min": 0, "max": 1,
                               "characters": ["sasha"]}], "bad", REG)
    dead = {e["key"] for e in json.loads((ROOT / "registry" / "measurement" / "dead_keys.json").read_text())}
    assert entries
    for e in entries:
        assert e["key"].startswith(fit.TEMPLATE + ":") and e["key"] not in dead
        assert e["key"].partition(":")[2].startswith(fit.FAMILIES)
        assert e["min"] < e["max"] and e["characters"]
        for name in e["characters"]:
            assert e["min"] <= get_key(REG, fit.resolve(e["key"], name)) <= e["max"], (e["key"], name)


def test_the_band_keeps_every_value_and_the_schema_limit():
    assert fit.band([0.2, 0.4]) == pytest.approx((0.1, 0.6))
    assert fit.band([0.2, 0.4], 0.15, 0.5) == pytest.approx((0.15, 0.5))
    assert fit.band([-0.03, 0.05]) == pytest.approx((-0.055, 0.075))
    assert np.isclose(fit.band([0.0, 0.02])[0], -0.01)
