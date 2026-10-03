import json
import pathlib

import pytest

from pipeline.draw.constants import LAYER_HINTS, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths, load_bodypart, load_wardrobe, resolve_look
from pipeline.draw.primitives import emit_part
from tests.draw_helpers import (
    PHASE1_OFFICE_PIECES, REG, ROOT, assert_wellformed, prim_defaults, sasha_draw_cfg,
    sasha_skeleton,
)

WARDROBE = pathlib.Path(REG) / "wardrobe"
PIECES = PHASE1_OFFICE_PIECES


def test_the_four_wardrobe_files_exist():
    for piece in PIECES:
        assert (WARDROBE / f"{piece}.json").exists(), piece


@pytest.mark.parametrize("piece", PIECES)
def test_wardrobe_file_has_the_expected_shape(piece):
    doc = load_wardrobe(piece, REG)
    assert doc["piece"] == piece
    assert doc["parts"]


@pytest.mark.parametrize("piece", PIECES)
def test_wardrobe_uses_only_valid_roles_weights_and_hints(piece):
    for part in load_wardrobe(piece, REG)["parts"]:
        assert part["mat"] in ROLES, (piece, part.get("mat"))
        assert part["weight"] in WEIGHT_CLASSES, (piece, part.get("weight"))
        assert part["layer_hint"] in LAYER_HINTS, (piece, part.get("layer_hint"))


@pytest.mark.parametrize("piece", PIECES)
def test_no_wardrobe_file_writes_a_raw_line_width(piece):
    raw = (WARDROBE / f"{piece}.json").read_text(encoding="utf-8")
    assert "line_width" not in raw and "base_radius" not in raw


@pytest.mark.parametrize("piece", PIECES)
@pytest.mark.parametrize("view", VIEWS)
def test_every_wardrobe_part_meets_its_density_floor(piece, view):
    skeleton = sasha_skeleton()
    defaults = {k: prim_defaults(k) for k in MIN_POINTS}
    emitted = {}
    for part in load_wardrobe(piece, REG)["parts"]:
        spec = {k: v for k, v in part.items() if k != "mirror"}
        for side in (("L", "R") if part.get("mirror") else (None,)):
            if side:
                spec["side"] = side
            paths = emit_part(skeleton, view, spec, defaults, emitted=emitted)
            if part.get("dash", 0.0):
                for p in paths:
                    assert len(p.points) >= 4, (piece, view, side, part["prim"], len(p.points))
            else:
                floor = MIN_POINTS[part["prim"]]
                for p in paths:
                    assert len(p.points) >= floor, (piece, view, side, part["prim"], len(p.points))


def test_unknown_wardrobe_piece_raises_and_names_the_path():
    with pytest.raises(FileNotFoundError) as exc:
        load_wardrobe("cape", REG)
    assert "cape" in str(exc.value)


def test_load_bodypart_reads_the_registry_file():
    assert load_bodypart("arm", REG)["part"] == "arm"


def test_unknown_bodypart_raises_and_names_the_path():
    with pytest.raises(FileNotFoundError) as exc:
        load_bodypart("tail", REG)
    assert "tail" in str(exc.value)


def test_resolve_look_expands_every_named_piece():
    look = resolve_look(sasha_draw_cfg(), "office", REG)
    assert look["parts"]
    assert look["colors"]["blazer"] == "#2A3447"


def test_resolve_look_skips_pieces_with_no_wardrobe_file_and_says_which():
    cfg = {"looks": {"x": {"pieces": ["blazer", "cape"], "colors": {}}}}
    with pytest.raises(FileNotFoundError) as exc:
        resolve_look(cfg, "x", REG)
    assert "cape" in str(exc.value)


def test_the_literal_sasha_office_look_is_not_yet_in_the_wardrobe_vocabulary():
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )
    with pytest.raises(ValueError) as exc:
        resolve_look(cfg, "office", REG)
    assert "lapel_width" in str(exc.value)
    pieces_only = {"looks": {"office": {
        "pieces": [p if isinstance(p, str) else p["type"]
                   for p in cfg["looks"]["office"]["pieces"]],
    }}}
    with pytest.raises(FileNotFoundError) as exc:
        resolve_look(pieces_only, "office", REG)
    assert "lapels" in str(exc.value)


def test_resolve_look_accepts_both_string_and_dict_piece_entries():
    cfg = {"looks": {"x": {"pieces": [
        "shirt_v", {"type": "blazer", "params": {}},
    ], "colors": {}}}}
    look = resolve_look(cfg, "x", REG)
    prims = {p["prim"] for p in look["parts"]}
    assert "panel" in prims


def test_resolve_look_applies_piece_params_over_the_wardrobe_default():
    cfg = {"looks": {"x": {"pieces": [
        {"type": "blazer", "params": {"open_front": 0.55}},
    ], "colors": {}}}}
    look = resolve_look(cfg, "x", REG)
    panel = next(p for p in look["parts"] if p["prim"] == "panel")
    assert panel["open_front"] == pytest.approx(0.55)


def test_piece_params_reach_only_the_parts_that_accept_them():
    cfg = {"looks": {"x": {"pieces": [
        {"type": "blazer", "params": {"waist_suppression": 0.70}},
    ], "colors": {}}}}
    look = resolve_look(cfg, "x", REG)
    for part in look["parts"]:
        if part["prim"] == "panel":
            assert part["waist_suppression"] == pytest.approx(0.70)
        else:
            assert "waist_suppression" not in part, part["prim"]
    build_paths({**sasha_draw_cfg(), **cfg}, "x", "front", REG)


def test_a_piece_param_no_part_accepts_raises_and_names_it():
    cfg = {"looks": {"x": {"pieces": [
        {"type": "blazer", "params": {"lapel_width": 0.14}},
    ], "colors": {}}}}
    with pytest.raises(ValueError) as exc:
        resolve_look(cfg, "x", REG)
    assert "blazer" in str(exc.value) and "lapel_width" in str(exc.value)


def test_resolve_look_expands_mirrored_parts_into_two_sides():
    look = resolve_look(sasha_draw_cfg(), "office", REG)
    sleeves = [p for p in look["parts"] if p["prim"] == "sleeve"]
    assert {p["side"] for p in sleeves} == {"L", "R"}
    assert all("mirror" not in p for p in sleeves)


def test_unknown_look_raises_and_names_the_available_ones():
    with pytest.raises(KeyError) as exc:
        resolve_look(sasha_draw_cfg(), "beach", REG)
    assert "office" in str(exc.value) and "field" in str(exc.value)


@pytest.mark.parametrize("view", VIEWS)
def test_build_paths_emits_in_every_view(view):
    paths = build_paths(sasha_draw_cfg(), "office", view, REG)
    assert paths, view
    assert_wellformed(paths, "engine")


@pytest.mark.parametrize("view", VIEWS)
def test_build_paths_emits_both_body_and_garment(view):
    hints = {p.layer_hint for p in build_paths(sasha_draw_cfg(), "office", view, REG)}
    assert "body" in hints, view
    assert "garment" in hints, view


def test_costume_geometry_is_emitted_for_every_view_not_just_front():
    counts = {}
    for view in VIEWS:
        paths = build_paths(sasha_draw_cfg(), "office", view, REG)
        counts[view] = sum(1 for p in paths if p.layer_hint == "garment")
    assert all(c > 0 for c in counts.values()), counts


def test_the_character_head_count_reaches_the_geometry():
    cfg = sasha_draw_cfg()
    short = build_paths(cfg, "office", "front", REG)
    tall = dict(cfg)
    tall["anatomy"] = {**cfg["anatomy"], "head_count": 7.5}
    taller = build_paths(tall, "office", "front", REG)

    def top(paths):
        return max(v.z for p in paths for v in p.points)

    assert top(taller) > top(short)


@pytest.mark.parametrize("head_count", (6.0, 7.5))
@pytest.mark.parametrize("view", VIEWS)
def test_the_figure_stands_on_the_floor_at_any_head_count(head_count, view):
    cfg = sasha_draw_cfg()
    cfg["anatomy"] = {**cfg["anatomy"], "head_count": head_count}
    lowest = min(v.z for p in build_paths(cfg, "office", view, REG) for v in p.points)
    assert lowest == pytest.approx(0.0, abs=1e-6), (head_count, view)


def test_every_weight_class_appears_in_a_full_figure():
    weights = {p.weight for p in build_paths(sasha_draw_cfg(), "office", "front", REG)}
    assert weights == set(WEIGHT_CLASSES)


def test_output_is_deterministic():
    a = build_paths(sasha_draw_cfg(), "office", "front", REG)
    b = build_paths(sasha_draw_cfg(), "office", "front", REG)
    assert len(a) == len(b)
    for pa, pb in zip(a, b):
        assert pa == pb


def test_bodyparts_are_emitted_before_garments():
    cfg = sasha_draw_cfg()
    bare = {**cfg, "looks": {"bare": {"pieces": [], "colors": {}}}}
    body = build_paths(bare, "bare", "front", REG)
    full = build_paths(cfg, "office", "front", REG)
    assert full[:len(body)] == body
    assert len(full) > len(body)
    assert all(p.layer_hint == "garment" for p in full[len(body):])


def test_the_field_look_also_resolves_once_its_pieces_exist():
    with pytest.raises(FileNotFoundError) as exc:
        resolve_look(sasha_draw_cfg(), "field", REG)
    assert "field_vest" in str(exc.value)
