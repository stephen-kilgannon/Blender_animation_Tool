import json

import numpy as np
import pytest

from pipeline.draw.engine import build_paths
from pipeline.draw.shell import emit_shell
from pipeline.draw.shell_trace import classify, outer_contour, trace_bust, trace_shell


def _square(size=9):
    mask = np.zeros((size, size), dtype=bool)
    mask[2:7, 2:7] = True
    return mask


def test_a_filled_square_traces_its_outer_edge():
    contour = outer_contour(_square())
    assert contour[0] == (2, 2)
    assert (2, 6) in contour and (6, 2) in contour and (6, 6) in contour
    assert len(contour) >= 12


def test_background_and_ink_are_not_left_as_their_own_fills():
    rgb = np.full((12, 12, 3), 120, dtype=np.uint8)
    rgb[3:9, 4:8] = (56, 56, 72)
    rgb[3:9, 4] = (0, 0, 0)
    labels = classify(rgb)
    assert set(np.unique(labels)).issubset({0, 5})


def test_emit_shell_keeps_authored_order_and_rejects_a_short_contour():
    points = [[i * 0.01, 0.0] for i in range(24)]
    doc = {"paths": [{
        "role": "suit", "layer_hint": "garment", "weight": "silhouette",
        "closed": True, "order": 3, "points": points,
    }]}
    path = emit_shell(doc, "shells/example/front.json")[0]
    assert path.role == "suit" and path.order == 3
    assert path.source == "shells/example/front.json#0"
    doc["paths"][0]["points"] = points[:4]
    with pytest.raises(ValueError):
        emit_shell(doc, "shells/example/front.json")


def test_a_shell_is_the_front_view_and_emotions_ignore_it(tmp_path):
    points = [[i * 0.01, float(i % 5) * 0.01] for i in range(24)]
    rel = "shells/example/front.json"
    path = tmp_path / "shells" / "example"
    path.mkdir(parents=True)
    (path / "front.json").write_text(json.dumps({"paths": [{
        "role": "shirt", "layer_hint": "garment", "weight": "contour",
        "closed": True, "points": points,
    }]}), encoding="utf-8")
    cfg = {"shells": {"office": {"front": rel}}, "looks": {"office": {"pieces": ["shirt_v"]}}}
    built = build_paths(cfg, "office", "front", str(tmp_path))
    assert [p.role for p in built] == ["shirt"]
    with pytest.raises(FileNotFoundError):
        build_paths(cfg, "office", "side", str(tmp_path))


def test_a_side_shell_stands_in_the_side_plane():
    from pipeline.draw.projection import project
    points = [[i * 0.02, float(i % 4) * 0.01] for i in range(24)]
    doc = {"plane": "side", "paths": [{
        "role": "suit", "layer_hint": "garment", "weight": "silhouette",
        "closed": True, "points": points,
    }]}
    path = emit_shell(doc, "shells/example/side.json")[0]
    assert path.points[0].x == 0.0
    assert project(path.points[3], "side")[0] != 0.0
    doc["plane"] = "back"
    with pytest.raises(ValueError):
        emit_shell(doc, "shells/example/side.json")


def test_a_shell_path_takes_its_region_from_its_role():
    from pipeline.qa.measure.vocabulary import vocabulary_for
    import json
    from pathlib import Path
    cfg = json.loads(Path("registry/characters/sasha.json").read_text(encoding="utf-8"))
    vocab = vocabulary_for(cfg)
    assert vocab.region_for("shells/sasha/office/front.json#0", "suit") == "jacket"
    assert vocab.region_for("shells/sasha/office/front.json#4", "skin") == "skin"


def test_a_bust_trace_keeps_the_eye_and_sits_on_the_given_origin():
    rgb = np.full((80, 70, 3), 120, dtype=np.uint8)
    rgb[8:62, 12:58] = (48, 30, 18)
    rgb[22:55, 22:48] = (190, 150, 118)
    rgb[30:38, 28:40] = (230, 228, 222)
    rgb[32:36, 32:37] = (90, 120, 108)
    rgb[56:74, 16:54] = (36, 44, 62)
    doc = trace_bust(rgb, height=1.4, origin=4.5)
    roles = {item["role"] for item in doc["paths"]}
    assert {"hair", "skin", "sclera", "iris"} <= roles
    zs = [z for item in doc["paths"] for _, z in item["points"]]
    assert min(zs) == pytest.approx(4.5, abs=0.08)


def test_trace_shell_scales_the_figure_to_the_given_height():
    rgb = np.full((90, 40, 3), 122, dtype=np.uint8)
    rgb[4:86, 12:28] = (56, 56, 72)
    doc = trace_shell(rgb, height=6.0, floor=24)
    zs = [z for item in doc["paths"] for _, z in item["points"]]
    assert max(zs) - min(zs) == pytest.approx(6.0, abs=0.15)
    assert any(item["weight"] == "silhouette" for item in doc["paths"])
