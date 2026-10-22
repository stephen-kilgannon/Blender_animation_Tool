import io
import json
import pathlib
import sys
import threading
import urllib.error
import urllib.request

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from measure_annotate import HOST, make_server  # noqa: E402
from pipeline.qa.measure.annotation import load_annotation  # noqa: E402

ROOT = pathlib.Path(__file__).parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "measure" / "tall_rgba.png"
NAME = "sasha"


def _characters(tmp_path):
    folder = tmp_path / "characters" / NAME
    folder.mkdir(parents=True)
    (folder / "front.png").write_bytes(FIXTURE.read_bytes())
    (folder / "sheet.png").write_bytes(FIXTURE.read_bytes())
    manifest = {"character": NAME, "images": [
        {"file": "front.png", "view": "front", "kind": "turnaround", "look": "office",
         "projection": "orthographic", "align": "figure"},
        {"file": "sheet.png", "kind": "expression_sheet", "look": "office", "projection": "posed",
         "panels": [{"id": "p1", "box": [0, 0, 300, 300], "view": "front", "emotion": "Angry",
                     "align": "head"}]},
    ]}
    (folder / "references.json").write_text(json.dumps(manifest))
    return tmp_path / "characters"


@pytest.fixture
def serve(tmp_path):
    servers = []

    def start(who="claude"):
        chars = _characters(tmp_path) if not servers else tmp_path / "characters"
        server = make_server(NAME, 0, who, str(chars), str(ROOT / "registry"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://{HOST}:{server.server_address[1]}", chars

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def _call(url, body=None, raw=None, headers=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    kind = {"Content-Type": "image/png" if raw is not None else "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET",
                                 headers={**kind, **(headers or {})})
    with urllib.request.urlopen(req) as res:
        payload = res.read()
        return json.loads(payload) if res.headers["Content-Type"] == "application/json" else payload


def _status(url, body=None, raw=None, headers=None):
    with pytest.raises(urllib.error.HTTPError) as err:
        _call(url, body, raw, headers)
    return err.value.code


def _png(labels):
    buf = io.BytesIO()
    Image.fromarray(labels).save(buf, "PNG")
    return buf.getvalue()


def test_server_lists_units_by_stem_and_panel(serve):
    base, _ = serve()
    units = _call(base + "/api/units")
    assert units["who"] == "claude"
    by_id = {u["id"]: u for u in units["units"]}
    assert set(by_id) == {"front", "sheet.p1"}
    assert by_id["sheet.p1"]["box"] == [0, 0, 300, 300]
    assert "chin" in by_id["front"]["landmarks"] and "chin" in by_id["sheet.p1"]["landmarks"]
    assert "ground" in by_id["front"]["landmarks"] and "ground" not in by_id["sheet.p1"]["landmarks"]
    assert _call(base + "/api/image/front") == FIXTURE.read_bytes()
    assert _call(base + "/api/vocabulary")["name"] == "humanoid"


def test_server_round_trips_an_annotation(serve):
    base, chars = serve()
    blank = _call(base + "/api/annotation/front")
    assert blank["points"] == {} and blank["size"] == [700, 1300]
    body = {"points": {"crown": {"xy": [350, 40.5], "checked": False},
                       "chin": {"xy": [352, 200], "checked": True}},
            "not_visible": ["ground"], "user_reviewed": False}
    saved = _call(base + "/api/annotation/front", body)
    got = _call(base + "/api/annotation/front")
    assert got == saved
    assert got["points"]["crown"]["xy"] == [350, 40.5] and got["not_visible"] == ["ground"]
    assert load_annotation(str(chars / NAME / "annotations" / "front.json"), str(chars),
                           str(ROOT / "registry"))["points"].keys() == {"crown", "chin"}


def test_server_records_who_placed_and_checked(serve):
    base, _ = serve("claude")
    _call(base + "/api/annotation/front", {"points": {
        "crown": {"xy": [350, 40], "checked": True}, "chin": {"xy": [352, 200], "checked": False}}})
    user, _ = serve("user")
    out = _call(user + "/api/annotation/front", {"points": {
        "crown": {"xy": [350, 40], "checked": True}, "chin": {"xy": [352, 200], "checked": True},
        "collar.centre": {"xy": [351, 230], "checked": False}}, "user_reviewed": True})
    crown, chin, neck = (out["points"][n] for n in ("crown", "chin", "collar.centre"))
    assert (crown["placed_by"], crown["checked_by"]) == ("claude", "claude")
    assert (chin["placed_by"], chin["checked_by"]) == ("claude", "user")
    assert (neck["placed_by"], neck["checked_by"]) == ("user", None)
    assert all(p["placed_at"] for p in (crown, chin, neck)) and chin["checked_at"]
    assert out["user_reviewed"]["by"] == "user"
    moved = _call(user + "/api/annotation/front", {"points": {
        "crown": {"xy": [351, 40], "checked": True}, "chin": {"xy": [352, 200], "checked": True}},
        "user_reviewed": True})
    assert (moved["points"]["crown"]["placed_by"], moved["points"]["crown"]["checked_by"]) == ("user", "user")


def test_a_claude_edit_clears_the_user_review_and_claude_cannot_set_it(serve):
    user, _ = serve("user")
    _call(user + "/api/annotation/front", {"points": {"crown": {"xy": [350, 40], "checked": True}},
                                           "user_reviewed": True})
    claude, _ = serve("claude")
    kept = _call(claude + "/api/annotation/front", {"points": {"crown": {"xy": [350, 40], "checked": True}},
                                                    "user_reviewed": True})
    assert kept["user_reviewed"]["by"] == "user"
    cleared = _call(claude + "/api/annotation/front", {"points": {"crown": {"xy": [349, 40], "checked": True}},
                                                       "user_reviewed": True})
    assert cleared["user_reviewed"] is None
    assert _status(claude + "/api/annotation/front", {"points": {}, "user_reviewed": True}) == 400


def test_a_claude_region_edit_clears_the_user_review(serve):
    user, _ = serve("user")
    _call(user + "/api/annotation/front", {"points": {"crown": {"xy": [350, 40], "checked": True}},
                                           "user_reviewed": True})
    hair = _call(user + "/api/vocabulary")["regions"]["hair"]
    labels = np.zeros((1300, 700), dtype=np.uint8)
    labels[10:40, 10:40] = hair
    _call(user + "/api/regions/front", raw=_png(labels))
    assert _call(user + "/api/annotation/front")["user_reviewed"]["by"] == "user"
    claude, _ = serve("claude")
    _call(claude + "/api/regions/front", raw=_png(labels))
    assert _call(claude + "/api/annotation/front")["user_reviewed"]["by"] == "user"
    labels[50:60, 50:60] = hair
    _call(claude + "/api/regions/front", raw=_png(labels))
    assert _call(claude + "/api/annotation/front")["user_reviewed"] is None


def test_a_user_edit_restamps_the_review(serve, monkeypatch):
    import measure_annotate
    stamps = iter(["2026-10-22T01:00:00Z", "2026-10-22T02:00:00Z", "2026-10-22T03:00:00Z"])
    monkeypatch.setattr(measure_annotate, "_now", lambda: next(stamps))
    user, _ = serve("user")
    body = {"points": {"crown": {"xy": [350, 40], "checked": True}}, "user_reviewed": True}
    assert _call(user + "/api/annotation/front", body)["user_reviewed"]["at"] == "2026-10-22T01:00:00Z"
    assert _call(user + "/api/annotation/front", body)["user_reviewed"]["at"] == "2026-10-22T01:00:00Z"
    body["points"]["crown"]["xy"] = [351, 40]
    assert _call(user + "/api/annotation/front", body)["user_reviewed"]["at"] == "2026-10-22T03:00:00Z"


def test_server_refuses_foreign_requests(serve):
    base, chars = serve()
    body = {"points": {"crown": {"xy": [350, 40], "checked": False}}}
    assert _status(base + "/api/annotation/front", body, headers={"Content-Type": "text/plain"}) == 403
    assert _status(base + "/api/regions/front", raw=b"x", headers={"Content-Type": "application/json"}) == 403
    assert _status(base + "/api/annotation/front", body, headers={"Host": "evil.example:80"}) == 403
    assert _status(base + "/api/units", headers={"Host": "evil.example:80"}) == 403
    port = base.rsplit(":", 1)[1]
    assert _call(base + "/api/annotation/front", body, headers={"Host": f"localhost:{port}"})["points"]
    assert set(json.loads((chars / NAME / "annotations" / "front.json").read_text())["points"]) == {"crown"}


def test_server_maps_missing_files_and_bad_shapes_and_failures(serve):
    base, chars = serve()
    assert _status(base + "/api/annotation/front", {"points": {"chin": {"xy": "here"}}}) == 400
    assert _status(base + "/api/aid/mirror", {"unit": "front", "xy": [1], "params": {}}) == 400
    assert _status(base + "/api/aid/mirror", {"unit": "front", "xy": [1, 1], "params": {"axis_x": "x"}}) == 400
    labels = np.zeros((1300, 700), dtype=np.uint8)
    labels[0, 0] = _call(base + "/api/vocabulary")["regions"]["hair"]
    _call(base + "/api/regions/front", raw=_png(labels))
    Image.new("RGB", (700, 1300)).save(chars / NAME / "annotations" / "front.regions.png")
    assert _status(base + "/api/regions/front") == 500
    (chars / NAME / "sheet.png").unlink()
    assert _status(base + "/api/image/sheet.p1") == 404


def test_server_refuses_a_point_not_in_the_vocabulary(serve):
    base, chars = serve()
    assert _status(base + "/api/annotation/front", {"points": {"tail": {"xy": [1, 1], "checked": False}}}) == 400
    assert _status(base + "/api/annotation/front", {"points": {"chin": {"xy": [9999, 1], "checked": False}}}) == 400
    assert _status(base + "/api/annotation/front", {"points": {"chin": {"xy": [1, 1], "checked": False}},
                                                    "not_visible": ["chin"]}) == 400
    assert _status(base + "/api/annotation/nowhere", {"points": {}}) == 404
    assert not (chars / NAME / "annotations" / "front.json").exists()


def test_server_runs_an_aid(serve):
    base, _ = serve()
    out = _call(base + "/api/aid/mirror", {"unit": "front", "xy": [300, 20], "params": {"axis_x": 350}})
    assert out == {"xy": [400.0, 20.0]}
    assert _status(base + "/api/aid/nope", {"unit": "front", "xy": [1, 1], "params": {}}) == 404


def test_server_saves_region_labels_and_draws_the_overlay(serve):
    base, chars = serve()
    _call(base + "/api/annotation/sheet.p1", {"points": {"chin": {"xy": [150, 250], "checked": True}}})
    vocab = _call(base + "/api/vocabulary")
    hair = vocab["regions"]["hair"]
    labels = np.zeros((1300, 700), dtype=np.uint8)
    labels[10:40, 10:40] = hair
    buf = io.BytesIO()
    Image.fromarray(labels).save(buf, "PNG")
    out = _call(base + "/api/regions/sheet.p1", raw=buf.getvalue())
    assert out["regions"] == {"file": "sheet.p1.regions.png", "labels": {str(hair): "hair"}}
    ann = _call(base + "/api/annotation/sheet.p1")
    assert ann["regions"] == out["regions"] and "chin" in ann["points"]
    with Image.open(io.BytesIO(_call(base + "/api/regions/sheet.p1"))) as back:
        assert np.array_equal(np.array(back), labels)
    with Image.open(io.BytesIO(_call(base + "/api/overlay/sheet.p1"))) as overlay:
        assert overlay.size == (300, 300)
    bad = io.BytesIO()
    Image.fromarray(np.full((1300, 700), 250, dtype=np.uint8)).save(bad, "PNG")
    with pytest.raises(urllib.error.HTTPError) as err:
        _call(base + "/api/regions/sheet.p1", raw=bad.getvalue())
    assert err.value.code == 400


def test_server_binds_to_localhost_only(serve, tmp_path):
    base, chars = serve()
    assert b"<html" in _call(base + "/")
    server = make_server(NAME, 0, "claude", str(chars), str(ROOT / "registry"))
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()
    import measure_annotate
    with pytest.raises(SystemExit):
        measure_annotate.parse_args([NAME, "--host", "0.0.0.0"])
