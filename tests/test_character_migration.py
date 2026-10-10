import json
import pathlib
import sys

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite
from pipeline.draw.constants import LAYER_STACK, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths
from pipeline.draw.face import EMOTIONS
from pipeline.draw.palette import build_palette
from pipeline.draw.schema import validate
from pipeline.qa.reference_metrics import (
    HAS_EXPRESSION_REFERENCE, HAS_SIDE_REFERENCE, HAS_SILHOUETTE_REFERENCE,
    REFERENCE_FILES, palette_distance, proportion_ratios, reference_path,
    role_colour_distances, side_reference_path, silhouette_iou,
)

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARACTERS = ROOT / "registry" / "characters"
ALL_NINE = ("sasha", "trevor", "neil", "lynx", "steve",
            "auditor", "cryptolocker", "enforcer", "syndicate")

sys.path.insert(0, str(ROOT / "scripts"))


def _cfg(name):
    return json.loads((CHARACTERS / f"{name}.json").read_text(encoding="utf-8"))


# frozen at a018a83 so the scaffold tests outlive the migrations that rewrite these files
LEGACY = ROOT / "tests" / "fixtures" / "legacy"
LEGACY_HUMANOIDS = ("trevor", "neil", "lynx", "auditor", "enforcer", "syndicate")
# humanoids whose face is covered (cryptolocker's mask, enforcer's visor): no face features, no emotions
FACELESS = ("cryptolocker", "enforcer")


def _legacy(name):
    return json.loads((LEGACY / f"{name}.json").read_text(encoding="utf-8"))


def _scaffold(name, characters_dir=None):
    from migrate_character import scaffold
    return scaffold(name, REG, characters_dir or str(ROOT / "characters"), cfg=_legacy(name))


# enforcer's reference is replaced by noise, which keys out to every border and so measures as no figure
@pytest.fixture
def sheet_only_characters(tmp_path):
    import shutil
    import numpy as np
    from PIL import Image
    (tmp_path / "sasha").mkdir()
    shutil.copy(ROOT / "characters" / "sasha" / "front.jpeg", tmp_path / "sasha" / "front.jpeg")
    (tmp_path / "enforcer").mkdir()
    noise = np.random.default_rng(0).integers(0, 256, (200, 120, 3), dtype=np.uint8)
    Image.fromarray(noise).save(tmp_path / "enforcer" / "front.png")
    return str(tmp_path)


def _migrated():
    return [n for n in ALL_NINE if _cfg(n).get("engine") == "draw"]


def _specs(name, look, view, emotion=None):
    cfg = _cfg(name)
    palette = build_palette(cfg["palette"], cfg["style"])
    paths = build_paths(cfg, look, view, REG, emotion=emotion)
    return composite(paths, view, cfg["style"], palette,
                     float(cfg["anatomy"]["head_count"]))


# the reference art shows the first look; later looks are not tuned against it
def _first_look_render(name, view):
    look = next(iter(_cfg(name)["looks"]))
    return ROOT / "renders" / name / f"turnaround_{look}_{view}.png"


def test_the_nine_registry_files_are_exactly_the_nine_characters():
    assert sorted(p.stem for p in CHARACTERS.glob("*.json")) == sorted(ALL_NINE)


def test_the_reference_table_covers_all_nine():
    assert set(REFERENCE_FILES) == set(ALL_NINE)


def test_the_reference_availability_sets_still_match_the_repo():
    for name in ALL_NINE:
        side = (ROOT / "characters" / name / "side.jpeg").exists()
        assert side == (name in HAS_SIDE_REFERENCE), name
        expr = (ROOT / "characters" / name / "expressions.jpeg").exists()
        assert expr == (name in HAS_EXPRESSION_REFERENCE), name
        sil = (ROOT / "characters" / name / "silhouette.jpeg").exists()
        assert sil == (name in HAS_SILHOUETTE_REFERENCE), name


def test_at_least_one_character_is_migrated():
    assert _migrated()


@pytest.mark.parametrize("name", ALL_NINE)
def test_every_file_validates_against_its_schema(name):
    cfg = _cfg(name)
    if cfg.get("engine") == "draw":
        validate("character", cfg, name, REG)
    else:
        from pipeline.character.domain.character_schema import validate_character
        validate_character(name, cfg)


def test_measure_proportions_agrees_with_the_tier_b_head_count():
    from measure_character import measure_proportions
    front = reference_path("sasha", str(ROOT / "characters"))
    measured = measure_proportions(front)["head_count"]
    assert measured == pytest.approx(proportion_ratios(front, reference=True)["head_count"], abs=0.1)


def test_measure_proportions_reports_a_half_width_per_joint_band():
    from measure_character import BANDS, measure_proportions
    out = measure_proportions(reference_path("sasha", str(ROOT / "characters")))
    assert {f"{j}_hw" for j in BANDS} <= set(out)
    assert out["shoulder_hw"] > out["neck_hw"]


def test_measure_palette_orders_colours_by_area(tmp_path):
    from PIL import Image
    from measure_character import measure_palette
    from pipeline.qa.reference_metrics import BACKGROUND_HEX
    grey = tuple(int(BACKGROUND_HEX[i:i + 2], 16) for i in (1, 3, 5))
    img = Image.new("RGB", (200, 200), grey)
    img.paste((200, 40, 40), (40, 20, 160, 140))
    img.paste((40, 40, 200), (40, 140, 160, 180))
    path = tmp_path / "two.png"
    img.save(path)
    colours = measure_palette(str(path), k=2)
    assert colours == ["#C82828", "#2828C8"]


@pytest.mark.parametrize("name", LEGACY_HUMANOIDS)
def test_a_scaffolded_humanoid_validates_as_a_draw_character(name):
    cfg = _scaffold(name)
    assert cfg["engine"] == "draw"
    validate("character", cfg, name, REG)


# the measured ratio is height over the neck row, not anatomy.head_count; sasha's
# render reproduces her reference's ratio, so her pair converts one into the other
@pytest.mark.parametrize("name", [n for n in LEGACY_HUMANOIDS
                                  if REFERENCE_FILES[n].startswith("front.")])
def test_a_scaffolded_humanoid_takes_its_measured_head_count_in_sashas_units(name):
    from measure_character import measure_proportions
    cfg = _scaffold(name)
    chars = str(ROOT / "characters")
    factor = (float(_cfg("sasha")["anatomy"]["head_count"])
              / measure_proportions(reference_path("sasha", chars))["head_count"])
    measured = measure_proportions(reference_path(name, chars))["head_count"]
    assert cfg["anatomy"]["head_count"] == pytest.approx(measured * factor, abs=0.01)


def test_scaffolded_widths_take_the_same_unit_conversion():
    from measure_character import measure_proportions
    chars = str(ROOT / "characters")
    factor = (float(_cfg("sasha")["anatomy"]["head_count"])
              / measure_proportions(reference_path("sasha", chars))["head_count"])
    measured = measure_proportions(reference_path("neil", chars))
    widths = _scaffold("neil")["anatomy"]["widths"]
    assert widths["torso_hw_s"] == pytest.approx(measured["shoulder_hw"] * factor, abs=0.001)
    assert widths["hip_hw"] == pytest.approx(measured["hip_hw"] * factor, abs=0.001)


@pytest.mark.parametrize("name", LEGACY_HUMANOIDS)
def test_scaffold_emits_iris_and_lip_roles(name):
    assert {"iris", "lip"} <= set(_scaffold(name)["palette"])


@pytest.mark.parametrize("name", ["cryptolocker", "enforcer", "syndicate"])
def test_the_cropped_figure_is_registered_and_measures_as_a_standing_figure(name):
    from measure_character import measure_proportions
    path = reference_path(name, str(ROOT / "characters"))
    assert path.endswith("front.png")
    assert measure_proportions(path)["head_count"] > 1.0


def test_scaffold_keeps_the_legacy_proportions_without_a_measurable_reference(sheet_only_characters):
    legacy = _legacy("enforcer")["anatomy"]
    anatomy = _scaffold("enforcer", sheet_only_characters)["anatomy"]
    assert anatomy["head_count"] == legacy["head_count"]
    neutral = load_anatomy("humanoid", REG)["widths"]
    flat = {k: v for k, v in legacy.items() if k in neutral}
    assert anatomy["widths"] == {**neutral, **legacy.get("widths", {}), **flat}


def test_a_scaffold_keeps_legacy_flat_widths_and_leaves_none_at_the_top_level(sheet_only_characters):
    archetype = load_anatomy("humanoid", REG)
    legacy = _legacy("enforcer")["anatomy"]
    anatomy = _scaffold("enforcer", sheet_only_characters)["anatomy"]
    assert not [k for k in anatomy if k in archetype["widths"]]
    resolved = resolve_anatomy(archetype, anatomy)
    assert resolved["widths"]["arm_w"] == legacy["arm_w"] == 0.36
    assert resolved["widths"]["torso_hw_s"] == legacy["torso_hw_s"]


@pytest.mark.parametrize("name", ["neil", "enforcer"])
def test_a_scaffold_declares_every_width_and_girth_of_the_archetype(name):
    archetype = load_anatomy("humanoid", REG)
    anatomy = _scaffold(name)["anatomy"]
    assert set(anatomy["widths"]) >= set(archetype["widths"])
    assert set(anatomy["girths"]) >= set(archetype["girths"])


# trevor's legacy jacket, shirt and jeans are three different colours, so a swapped key fails
def test_scaffold_takes_suit_shirt_and_trousers_from_the_first_looks_authored_colours():
    palette = _scaffold("trevor")["palette"]
    assert (palette["suit"], palette["shirt"], palette["trousers"]) == (
        "#181C14", "#747A6A", "#4A5575")


def test_scaffold_takes_trousers_from_authored_jeans_or_trousers():
    assert _scaffold("neil")["palette"]["trousers"] == "#1C2040"
    assert _scaffold("auditor")["palette"]["trousers"] == "#7A7A7A"


def test_scaffolding_sasha_keeps_her_head_count():
    from migrate_character import scaffold
    cfg = scaffold("sasha", REG, str(ROOT / "characters"))
    assert cfg["anatomy"]["head_count"] == pytest.approx(
        float(_cfg("sasha")["anatomy"]["head_count"]), abs=0.01)


def test_scaffold_keeps_a_legacy_skin_tone_and_hair_colour():
    legacy = _legacy("neil")
    cfg = _scaffold("neil")
    assert cfg["palette"]["skin"] == legacy["skin"]["tone"]
    assert cfg["palette"]["hair"] == legacy["hair"]["color"]


def test_scaffold_takes_a_passed_config_in_place_of_the_registry_file():
    from migrate_character import scaffold
    cfg = _legacy("neil")
    cfg["skin"]["tone"] = "#123456"
    before = json.dumps(cfg, sort_keys=True)
    out = scaffold("neil", REG, str(ROOT / "characters"), cfg=cfg)
    assert out["palette"]["skin"] == "#123456"
    assert json.dumps(cfg, sort_keys=True) == before


# a bot is not a scaled human: its scaffold starts from the bot archetype's dimensions
def test_scaffolding_a_bot_starts_from_the_bot_archetype():
    from migrate_character import scaffold
    bot = load_anatomy("bot", REG)
    cfg = scaffold("steve", REG, str(ROOT / "characters"), cfg=_legacy("steve"))
    assert cfg["anatomy"]["girths"] == {**bot["girths"], **cfg["anatomy"]["girths"]}
    assert set(cfg["anatomy"]["girths"]) == set(bot["girths"])
    assert cfg["anatomy"]["girths"]["ankle"] == bot["girths"]["ankle"]
    assert cfg["anatomy"]["widths"]["ankle_x"] == bot["widths"]["ankle_x"]
    assert "face" not in cfg and "emotions" not in cfg


def test_scaffold_does_not_write_the_registry_file():
    before = (CHARACTERS / "neil.json").read_bytes()
    _scaffold("neil")
    assert (CHARACTERS / "neil.json").read_bytes() == before


class TestMigrated:
    @pytest.fixture(params=_migrated())
    def name(self, request):
        return request.param

    def test_it_declares_every_palette_role(self, name):
        assert set(build_palette(_cfg(name)["palette"],
                                 _cfg(name)["style"])) == ROLES

    def test_its_line_colour_is_a_warm_near_black(self, name):
        line = _cfg(name)["palette"]["line"].lower()
        r, g, b = (int(line[i:i + 2], 16) for i in (1, 3, 5))
        assert line != "#000000"
        assert r > b and max(r, g, b) < 64, name

    def test_it_emits_in_every_view(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                assert _specs(name, look, view), (name, look, view)

    def test_every_view_carries_garment_geometry(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                garments = [s for s in _specs(name, look, view)
                            if s.layer.startswith("garment")]
                assert garments, (name, look, view)

    def test_every_stroke_lands_in_the_canonical_stack(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                layers = {s.layer for s in _specs(name, look, view)}
                assert layers <= set(LAYER_STACK), (name, sorted(layers))

    def test_no_cyclic_stroke_carries_a_taper(self, name):
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                for spec in _specs(name, look, view):
                    if spec.cyclic:
                        assert spec.taper == 0.0, (name, spec.material)

    def test_every_weight_class_is_used(self, name):
        look = next(iter(_cfg(name)["looks"]))
        widths = {s.line_width for s in _specs(name, look, "front")}
        assert len(widths) == len(WEIGHT_CLASSES), (name, sorted(widths))

    def test_the_figure_matches_its_declared_head_count(self, name):
        declared = float(_cfg(name)["anatomy"]["head_count"])
        for look in _cfg(name)["looks"]:
            for view in VIEWS:
                top = max(p[2] for s in _specs(name, look, view)
                          for p in s.points)
                assert top == pytest.approx(declared, abs=0.25), (name, view)

    def test_the_figure_stands_on_the_floor(self, name):
        look = next(iter(_cfg(name)["looks"]))
        low = min(p[2] for s in _specs(name, look, "front") for p in s.points)
        assert low == pytest.approx(0.0, abs=0.15), name

    def test_it_has_a_distinct_head_count(self, name):
        counts = {n: float(_cfg(n)["anatomy"]["head_count"])
                  for n in _migrated()}
        if len(counts) < 2:
            pytest.skip("only one character migrated")
        assert len(set(counts.values())) > 1, (
            f"every migrated character has head_count {list(counts.values())[0]}; "
            f"they would share one build, which is the problem this project "
            f"exists to fix"
        )

    def test_humanoids_declare_all_six_emotions(self, name):
        cfg = _cfg(name)
        if "emotions" not in cfg:
            pytest.skip("no face features: a bot, or a masked humanoid")
        assert set(cfg["emotions"]) == set(EMOTIONS), name

    def test_every_emotion_emits_face_paths_only(self, name):
        cfg = _cfg(name)
        if "emotions" not in cfg:
            pytest.skip("no face features: a bot, or a masked humanoid")
        look = next(iter(cfg["looks"]))
        for emotion in EMOTIONS:
            specs = _specs(name, look, "front", emotion=emotion)
            assert specs, (name, emotion)
            assert all(s.layer.startswith("face") for s in specs), (name, emotion)

    def test_the_six_emotions_are_geometrically_distinct(self, name):
        cfg = _cfg(name)
        if "emotions" not in cfg:
            pytest.skip("no face features: a bot, or a masked humanoid")
        look = next(iter(cfg["looks"]))
        shapes = {
            e: tuple(tuple(round(c, 5) for c in p)
                     for s in _specs(name, look, "front", emotion=e)
                     for p in s.points)
            for e in EMOTIONS
        }
        assert len(set(shapes.values())) == 6, name

    def test_its_emotions_block_is_not_a_copy_of_anothers(self, name):
        cfg = _cfg(name)
        if "emotions" not in cfg:
            pytest.skip("no face features: a bot, or a masked humanoid")
        mine = json.dumps(cfg["emotions"], sort_keys=True)
        others = [
            json.dumps(_cfg(n)["emotions"], sort_keys=True)
            for n in _migrated()
            if n != name and _cfg(n)["archetype"] == "humanoid"
        ]
        if not others:
            pytest.skip("no other migrated humanoid to compare against")
        assert mine not in others, (
            f"{name}'s emotions block is identical to another character's; "
            f"their expressions would be interchangeable"
        )

    def test_its_face_block_is_not_a_copy_of_sashas(self, name):
        cfg = _cfg(name)
        if name == "sasha" or cfg["archetype"] != "humanoid":
            pytest.skip("not applicable")
        sasha = json.dumps(_cfg("sasha")["face"], sort_keys=True)
        assert json.dumps(cfg["face"], sort_keys=True) != sasha, (
            f"{name} still carries the scaffolded copy of sasha's face block; "
            f"measure this character's own proportions"
        )

    def test_it_produces_output_deterministically(self, name):
        look = next(iter(_cfg(name)["looks"]))
        a = _specs(name, look, "front")
        b = _specs(name, look, "front")
        assert [s.points for s in a] == [s.points for s in b]


@pytest.mark.parametrize("name", ALL_NINE)
@pytest.mark.skipif(not (ROOT / "renders").exists(),
                    reason="no renders present; run render_batch first")
def test_front_silhouette_meets_its_threshold(name):
    from tests.test_reference_metrics import SILHOUETTE_IOU_MIN
    if _cfg(name).get("engine") != "draw":
        pytest.skip(f"{name} is not migrated yet")
    png = _first_look_render(name, "front")
    if not png.exists():
        pytest.skip(f"no front render for {name}")
    ref = reference_path(name, str(ROOT / "characters"))
    assert silhouette_iou(str(png), ref) >= SILHOUETTE_IOU_MIN, name


@pytest.mark.parametrize("name", sorted(HAS_SIDE_REFERENCE))
@pytest.mark.skipif(not (ROOT / "renders").exists(),
                    reason="no renders present; run render_batch first")
def test_side_silhouette_meets_its_threshold(name):
    from tests.test_reference_metrics import SIDE_IOU_MIN
    if _cfg(name).get("engine") != "draw":
        pytest.skip(f"{name} is not migrated yet")
    png = _first_look_render(name, "side")
    if not png.exists():
        pytest.skip(f"no side render for {name}")
    from pipeline.qa.reference_metrics import SIDE_FACES_RIGHT
    ref = side_reference_path(name, str(ROOT / "characters"))
    assert silhouette_iou(str(png), ref, mirror_reference=name in SIDE_FACES_RIGHT) >= SIDE_IOU_MIN, name


# midpoint of sasha's worst role against her own reference and against the
# closest unrelated one; derivation in docs/qa/tier-b-baseline.md
ROLE_COLOUR_MAX = 96.8


@pytest.mark.parametrize("name", [n for n in ALL_NINE if REFERENCE_FILES[n].startswith("front.")])
@pytest.mark.skipif(not (ROOT / "renders").exists(),
                    reason="no renders present; run render_batch first")
def test_every_large_role_matches_the_reference_colour_under_it(name):
    cfg = _cfg(name)
    if cfg.get("engine") != "draw":
        pytest.skip(f"{name} is not migrated yet")
    png = _first_look_render(name, "front")
    if not png.exists():
        pytest.skip(f"no front render for {name}")
    palette = build_palette(cfg["palette"], cfg["style"])
    distances = role_colour_distances(
        str(png), reference_path(name, str(ROOT / "characters")), palette)
    assert distances, name
    over = {k: round(v, 1) for k, v in distances.items() if v > ROLE_COLOUR_MAX}
    assert not over, (name, over)


def _migrated_render(name, view):
    if _cfg(name).get("engine") != "draw":
        pytest.skip(f"{name} is not migrated yet")
    png = _first_look_render(name, view)
    if not png.exists():
        pytest.skip(f"no {view} render for {name}")
    return str(png)


FRONT_REFERENCED = [n for n in ALL_NINE if REFERENCE_FILES[n].startswith("front.")]
_NO_RENDERS = pytest.mark.skipif(not (ROOT / "renders").exists(),
                                 reason="no renders present; run render_batch first")


@pytest.mark.parametrize("name", FRONT_REFERENCED)
@_NO_RENDERS
def test_front_palette_is_under_the_gross_error_ceiling(name):
    from tests.test_reference_metrics import PALETTE_DISTANCE_MAX
    png = _migrated_render(name, "front")
    ref = reference_path(name, str(ROOT / "characters"))
    assert palette_distance(png, ref) <= PALETTE_DISTANCE_MAX, name


@pytest.mark.parametrize("name", sorted(HAS_SIDE_REFERENCE))
@_NO_RENDERS
def test_side_palette_is_under_the_gross_error_ceiling(name):
    from tests.test_reference_metrics import PALETTE_DISTANCE_MAX
    png = _migrated_render(name, "side")
    ref = side_reference_path(name, str(ROOT / "characters"))
    assert palette_distance(png, ref) <= PALETTE_DISTANCE_MAX, name


@pytest.mark.parametrize("name", FRONT_REFERENCED)
@_NO_RENDERS
def test_front_proportions_are_within_tolerance(name):
    from tests.test_reference_metrics import PROPORTION_TOLERANCE
    got = proportion_ratios(_migrated_render(name, "front"))
    want = proportion_ratios(reference_path(name, str(ROOT / "characters")), reference=True)
    for key in ("shoulder_over_head", "waist_over_shoulder", "height_over_width"):
        assert abs(got[key] - want[key]) / want[key] <= PROPORTION_TOLERANCE, (
            name, key, got[key], want[key])


@pytest.mark.parametrize("name", sorted(HAS_SIDE_REFERENCE))
@_NO_RENDERS
def test_side_proportions_are_within_tolerance(name):
    from tests.test_reference_metrics import PROPORTION_TOLERANCE, SIDE_PROPORTION_KEYS
    got = proportion_ratios(_migrated_render(name, "side"))
    want = proportion_ratios(side_reference_path(name, str(ROOT / "characters")), reference=True)
    for key in SIDE_PROPORTION_KEYS:
        assert abs(got[key] - want[key]) / want[key] <= PROPORTION_TOLERANCE, (
            name, key, got[key], want[key])


@pytest.mark.parametrize("name", ALL_NINE)
def test_only_bots_and_declared_faceless_humanoids_lack_emotions(name):
    cfg = _cfg(name)
    if cfg.get("engine") != "draw" or cfg["archetype"] == "bot":
        pytest.skip("legacy, or a bot")
    assert ("emotions" in cfg) == (name not in FACELESS), name
    assert ("face" in cfg) == ("emotions" in cfg), name
