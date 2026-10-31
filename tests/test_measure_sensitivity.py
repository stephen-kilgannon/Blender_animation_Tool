import json
import pathlib
import shutil

from pipeline.qa.measure import reach, sensitivity

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARS = str(ROOT / "characters")
KEY = "characters/sasha.json:/anatomy/widths/torso_hw_s"


def _cfg(name, reg=REG):
    return json.loads((pathlib.Path(reg) / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _copy_registry(tmp_path):
    dest = tmp_path / "registry"
    shutil.copytree(REG, dest)
    return str(dest)


def test_step_for_ints_and_floats():
    assert sensitivity.step_for(3) == 1
    assert isinstance(sensitivity.step_for(3), int)
    assert sensitivity.step_for(2.0) == 0.1
    assert sensitivity.step_for(-0.4) == 0.4 * 0.05
    assert sensitivity.step_for(0.0) == 0.01


def test_a_key_that_changes_geometry_changes_the_signature(tmp_path):
    reg = _copy_registry(tmp_path)
    before = sensitivity.build_signature(_cfg("sasha", reg), "sasha", reg)
    reach.set_key(reg, KEY, reach.get_key(reg, KEY) * 1.05)
    assert sensitivity.build_signature(_cfg("sasha", reg), "sasha", reg) != before


def test_perturb_leaves_the_real_registry_unchanged(tmp_path):
    cfg = _cfg("sasha")
    before = reach.registry_hash(cfg, "sasha", REG)
    result = sensitivity.perturb("sasha", KEY, REG, str(tmp_path), CHARS, metrics=False)
    assert result["status"] == "ok" and result["signature_changed"]
    assert reach.registry_hash(cfg, "sasha", REG) == before
    copy = str(tmp_path / "registry")
    assert reach.registry_hash(cfg, "sasha", copy) == before


def _rejecting(original, both_ways):
    def validate(copy, rel):
        if rel == KEY.partition(":")[0] and (both_ways or reach.get_key(copy.registry, KEY) > original):
            raise ValueError("out of range")
    return validate


def test_an_invalid_step_tries_the_other_direction(tmp_path, monkeypatch):
    original = reach.get_key(REG, KEY)
    monkeypatch.setattr(sensitivity, "_validate", _rejecting(original, both_ways=False))
    result = sensitivity.perturb("sasha", KEY, REG, str(tmp_path), CHARS, metrics=False)
    assert result["status"] == "ok"
    assert result["step"] == -sensitivity.step_for(original)


def test_a_key_invalid_both_ways_is_recorded_not_raised(tmp_path, monkeypatch):
    original = reach.get_key(REG, KEY)
    monkeypatch.setattr(sensitivity, "_validate", _rejecting(original, both_ways=True))
    result = sensitivity.perturb("sasha", KEY, REG, str(tmp_path), CHARS, metrics=False)
    assert result["status"] == "invalid_step"
    assert not result["signature_changed"] and result["deltas"] == {}
    assert len(result["errors"]) == 2
    assert reach.get_key(str(tmp_path / "registry"), KEY) == original


def test_a_key_no_build_reads_is_dead(tmp_path):
    result = sensitivity.perturb("sasha", "characters/sasha.json:/face/proportions/jaw_width", REG,
                                 str(tmp_path), CHARS, metrics=False)
    assert result["status"] == "dead" and not result["signature_changed"]


def test_the_diff_keeps_missing_rows_out_of_the_deltas():
    deltas, states = sensitivity._diff({"a": 1.0, "b": None, "c": 2.0, "d": None, "e": 1.0},
                                       {"a": 1.5, "b": 3.0, "c": None, "d": None, "e": 1.0})
    assert deltas == {"a": 0.5}
    assert states == {"b": "measured", "c": "missing"}


def test_row_ids_are_stable_and_distinct_per_group():
    row = {"metric": "region_agreement", "unit": "u", "view": "front", "emotion": None, "key": "hair",
           "group": "boundary.mean"}
    assert sensitivity.row_id(row) == sensitivity.row_id(dict(row))
    assert sensitivity.row_id(row) != sensitivity.row_id({**row, "group": "boundary.p95"})


def test_keys_moving_ranks_by_delta_per_step():
    doc = {"keys": [{"key": "a", "step": 0.5, "deltas": {"r": 1.0}},
                    {"key": "b", "step": 1, "deltas": {"r": -3.0}},
                    {"key": "c", "step": 1, "deltas": {"other": 9.0}}]}
    assert sensitivity.keys_moving(doc, "r") == [("b", -3.0), ("a", 2.0)]
    assert sensitivity.keys_moving(doc, "r", top=1) == [("b", -3.0)]


def test_shared_keys_list_every_character_they_reach():
    report = sensitivity.shared_key_report(REG)
    assert not [k for k in report if k.startswith("characters/") or k.startswith("measurement/")]
    names = sorted(p.stem for p in (ROOT / "registry" / "characters").glob("*.json"))
    for rel in ("anatomy/humanoid.json", "bodyparts/neck.json"):
        reaching = [n for n in names if rel in reach.reached_files(_cfg(n), n, REG)]
        assert len(reaching) > 1
        keys = [k for k in report if k.startswith(rel + ":")]
        assert keys
        assert all(report[k] == reaching for k in keys)


def test_the_map_is_reused_while_the_registry_is_unchanged(tmp_path, monkeypatch):
    reg = _copy_registry(tmp_path)
    calls = []

    def fake(jobs, *args, **kwargs):
        calls.append(len(jobs))
        return [{"name": n, "key": k, "step": 1, "status": "dead", "signature_changed": False,
                 "deltas": {}, "state_changes": {}} for n, k in jobs]

    monkeypatch.setattr(sensitivity, "perturb_all", fake)
    out = str(tmp_path / "out")
    first = sensitivity.sensitivity_map("cryptolocker", reg, 1, CHARS, out)
    assert sensitivity.sensitivity_map("cryptolocker", reg, 1, CHARS, out) == first
    assert len(calls) == 1 and calls[0] == len(first["keys"])
    reach.set_key(reg, "characters/cryptolocker.json:/anatomy/head_count",
                  reach.get_key(reg, "characters/cryptolocker.json:/anatomy/head_count") + 0.1)
    sensitivity.sensitivity_map("cryptolocker", reg, 1, CHARS, out)
    assert len(calls) == 2


def test_the_map_skips_the_measuring_vocabulary():
    files = sensitivity.parameter_files(_cfg("sasha"), "sasha", REG)
    assert "characters/sasha.json" in files and "anatomy/humanoid.json" in files
    assert not [f for f in files if f.startswith("measurement/")]


def test_a_real_perturbation_records_metric_deltas(tmp_path):
    result = sensitivity.perturb("cryptolocker", "characters/cryptolocker.json:/anatomy/head_count", REG,
                                 str(tmp_path), CHARS)
    assert result["status"] == "ok"
    assert result["deltas"]
    assert all(isinstance(v, float) for v in result["deltas"].values())


CROWN_Y = "characters/auditor.json:/anatomy/offsets/crown/1"


def test_a_key_that_moves_only_a_landmark_joint_changes_the_signature(tmp_path):
    reg = _copy_registry(tmp_path)
    before = sensitivity.build_signature(_cfg("auditor", reg), "auditor", reg)
    reach.set_key(reg, CROWN_Y, reach.get_key(reg, CROWN_Y) + 0.05)
    assert sensitivity.build_signature(_cfg("auditor", reg), "auditor", reg) != before
    result = sensitivity.perturb("auditor", CROWN_Y, REG, str(tmp_path / "work"), CHARS, metrics=False)
    assert result["status"] == "ok"


def test_an_integer_zero_in_a_narrow_float_field_falls_back_to_the_float_step(tmp_path):
    key = "characters/auditor.json:/anatomy/offsets/crown/0"
    assert reach.get_key(REG, key) == 0 and isinstance(reach.get_key(REG, key), int)
    result = sensitivity.perturb("auditor", key, REG, str(tmp_path), CHARS, metrics=False)
    assert result["status"] != "invalid_step"
    assert result["step"] == 0.01


def test_a_rounded_output_is_retried_at_a_larger_step(tmp_path):
    key = "characters/sasha.json:/style/weights/detail"
    result = sensitivity.perturb("sasha", key, REG, str(tmp_path), CHARS, metrics=False)
    assert result["status"] == "quantised" and result["signature_changed"]
    assert abs(result["step"]) == max(abs(reach.get_key(REG, key)) * 0.5, 0.05)


def test_the_step_rule_is_in_the_cache_header():
    header = sensitivity._header(_cfg("cryptolocker"), "cryptolocker", REG, CHARS)
    assert header["plugins"]["sensitivity.step_rule"] == sensitivity.STEP_RULE


def test_perturb_all_drops_its_registry_copies(tmp_path):
    before = set(sensitivity._COPIES)
    sensitivity.perturb_all([("sasha", KEY)], REG, 1, CHARS, metrics=False)
    assert set(sensitivity._COPIES) == before


def test_memoised_builds_agree_with_full_builds(tmp_path):
    reg = _copy_registry(tmp_path)
    for key in ("characters/sasha.json:/face/eyes/width", "characters/sasha.json:/hands/curl",
                "characters/sasha.json:/face/brows/arch", "anatomy/humanoid.json:/girths/neck/0"):
        base = sensitivity._baseline(sensitivity._Copy(reg), "sasha", CHARS, metrics=False)
        before = sensitivity.build_signature(_cfg("sasha", reg), "sasha", reg)
        original = reach.get_key(reg, key)
        reach.set_key(reg, key, original + sensitivity.step_for(original))
        cfg = _cfg("sasha", reg)
        full = sensitivity.build_signature(cfg, "sasha", reg) != before
        memo = sensitivity._signature_changed(cfg, reg, base["parts"], key, base["body_files"])
        assert memo == full, key
        reach.set_key(reg, key, original)
