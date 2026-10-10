import pathlib

import numpy as np
import pytest
from PIL import Image

from pipeline.qa.reference_metrics import (
    BACKGROUND_HEX, REFERENCE_FILES, load_mask, load_reference_mask, load_render_mask,
    normalise_height,
    palette_distance, proportion_ratios, reference_path, silhouette_iou,
)

ROOT = pathlib.Path(__file__).parent.parent
GREY = tuple(int(BACKGROUND_HEX[i:i + 2], 16) for i in (1, 3, 5))


def _write(path, blocks, size=(256, 256), background=GREY):
    img = Image.new("RGB", size, background)
    px = img.load()
    for (x0, y0, x1, y1, colour) in blocks:
        for x in range(x0, x1):
            for y in range(y0, y1):
                px[x, y] = colour
    img.save(path)
    return str(path)


def test_the_reference_table_covers_all_nine_characters():
    assert set(REFERENCE_FILES) == {
        "sasha", "trevor", "neil", "lynx", "steve",
        "auditor", "cryptolocker", "enforcer", "syndicate",
    }


def test_every_registered_reference_file_exists():
    for character in REFERENCE_FILES:
        assert pathlib.Path(reference_path(character, str(ROOT / "characters"))).exists()


def test_an_unregistered_character_raises_and_names_the_registered_ones():
    with pytest.raises(KeyError) as exc:
        reference_path("hacker", str(ROOT / "characters"))
    assert "sasha" in str(exc.value)


def test_the_side_reference_table_lists_exactly_the_characters_with_a_side_jpeg():
    from pipeline.qa.reference_metrics import SIDE_REFERENCE_FILES
    have = {p.parent.name for p in (ROOT / "characters").glob("*/side.jpeg")}
    assert set(SIDE_REFERENCE_FILES) == have


def test_side_reference_path_resolves_every_registered_character():
    from pipeline.qa.reference_metrics import SIDE_REFERENCE_FILES, side_reference_path
    for character in SIDE_REFERENCE_FILES:
        assert pathlib.Path(side_reference_path(character, str(ROOT / "characters"))).exists()


def test_a_character_without_a_side_reference_raises_and_names_those_with_one():
    from pipeline.qa.reference_metrics import side_reference_path
    with pytest.raises(KeyError) as exc:
        side_reference_path("auditor", str(ROOT / "characters"))
    assert "sasha" in str(exc.value)


def test_load_mask_keys_out_the_flat_grey_background(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    mask = load_mask(p)
    assert mask.any()
    assert not mask[10, 10]
    assert mask[100, 120]


def test_load_mask_detects_a_background_that_is_not_the_nominal_grey(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (200, 180, 150))],
               background=(63, 63, 63))
    mask = load_mask(p)
    assert not mask[10, 10]
    assert mask[100, 120]
    assert mask.sum() == 50 * 150


def test_an_explicit_background_overrides_detection(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    assert load_mask(p, background="#141414").sum() == 256 * 256 - 50 * 150


def test_a_detached_speck_such_as_a_watermark_is_not_part_of_the_figure(tmp_path):
    clean = _write(tmp_path / "c.png", [(100, 50, 150, 200, (20, 20, 20))])
    marked = _write(tmp_path / "m.png", [(100, 50, 150, 200, (20, 20, 20)),
                                         (230, 230, 236, 236, (250, 250, 250))])
    assert load_mask(marked).sum() == load_mask(clean).sum()
    assert silhouette_iou(marked, clean) == pytest.approx(1.0)


def test_a_flat_render_keeps_a_role_four_units_off_the_background(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 120, (20, 20, 20)),
                                    (100, 120, 150, 200, (GREY[0] + 4,) * 3)])
    assert load_render_mask(p)[160, 120]


def test_a_palette_colour_within_28_of_the_render_background_survives_the_mask(tmp_path):
    from pipeline.qa.reference_metrics import role_colour_distances
    trousers = (0x7A, 0x7A, 0x7A)
    p = _write(tmp_path / "a.png", [(100, 50, 150, 120, (20, 20, 20)),
                                    (60, 120, 190, 220, trousers)], background=(0x7C,) * 3)
    assert load_render_mask(p)[170, 125]
    ref = _write(tmp_path / "ref.png", [(100, 50, 150, 120, (20, 20, 20)),
                                        (60, 120, 190, 220, trousers)], background=(178,) * 3)
    palette = {"line": "#141414", "trousers": "#7A7A7A"}
    assert role_colour_distances(p, ref, palette)["trousers"] == pytest.approx(0.0)


def test_a_flat_renders_anti_aliased_ring_is_excluded_like_the_references(tmp_path):
    p = _write(tmp_path / "a.png", [(99, 50, 100, 200, (100, 100, 100)),
                                    (100, 50, 150, 200, (20, 20, 20)),
                                    (150, 50, 151, 200, (100, 100, 100))])
    mask = load_render_mask(p)
    assert not mask[100, 99] and not mask[100, 150]
    assert mask[100, 100] and mask[100, 149]
    assert load_render_mask(p).sum() == load_reference_mask(p).sum()


def test_a_noisy_border_keeps_the_wide_key_band(tmp_path):
    rng = np.random.RandomState(0)
    arr = np.full((256, 256, 3), GREY, dtype=np.int16)
    arr[:, :, :] += rng.randint(-6, 7, size=(256, 256, 1))
    arr[50:200, 100:150] = (20, 20, 20)
    arr[60:80, 160:180] = (GREY[0] + 15,) * 3
    p = tmp_path / "noisy.png"
    Image.fromarray(np.clip(arr, 0, 255).astype("uint8")).save(p)
    mask = load_render_mask(str(p))
    assert mask[100, 120]
    assert not mask[70, 170]
    assert not mask[5:20, 5:20].any()


def test_a_jpeg_keeps_the_wide_band_even_with_a_clean_border(tmp_path):
    p = tmp_path / "ref.jpg"
    img = Image.new("RGB", (256, 256), GREY)
    px = img.load()
    for x in range(100, 150):
        for y in range(50, 200):
            px[x, y] = (20, 20, 20)
    for x in range(160, 180):
        for y in range(60, 80):
            px[x, y] = (GREY[0] + 15,) * 3
    img.save(p, quality=95)
    assert not load_render_mask(str(p))[70, 170]


def test_a_flat_png_passed_as_the_reference_is_keyed_at_28(tmp_path):
    figure = [(100, 50, 150, 200, (20, 20, 20))]
    render = _write(tmp_path / "render.png", figure)
    ref = _write(tmp_path / "ref.png", figure + [(160, 60, 180, 80, (GREY[0] + 15,) * 3)])
    assert not load_reference_mask(ref)[70, 170]
    assert load_render_mask(ref)[70, 170]
    assert silhouette_iou(render, ref) == pytest.approx(1.0)
    assert proportion_ratios(ref, reference=True) == proportion_ratios(render, reference=True)


def test_load_mask_of_a_blank_image_is_empty(tmp_path):
    p = _write(tmp_path / "blank.png", [])
    assert not load_mask(p).any()


def test_normalise_height_produces_a_square_of_the_requested_size(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    assert normalise_height(load_mask(p), size=512).shape == (512, 512)


def test_normalise_height_makes_two_scales_of_one_shape_identical(tmp_path):
    small = _write(tmp_path / "s.png", [(60, 40, 90, 160, (20, 20, 20))])
    big = _write(tmp_path / "b.png", [(40, 10, 100, 250, (20, 20, 20))])
    a = normalise_height(load_mask(small))
    b = normalise_height(load_mask(big))
    iou = np.logical_and(a, b).sum() / np.logical_or(a, b).sum()
    assert iou > 0.85, iou


def test_normalise_height_raises_on_an_empty_mask(tmp_path):
    p = _write(tmp_path / "blank.png", [])
    with pytest.raises(ValueError) as exc:
        normalise_height(load_mask(p))
    assert "empty" in str(exc.value)


def test_iou_of_an_image_against_itself_is_one(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    assert silhouette_iou(p, p) == pytest.approx(1.0)


def test_iou_of_differently_shaped_figures_is_low(tmp_path):
    a = _write(tmp_path / "a.png", [(120, 20, 136, 236, (20, 20, 20))])
    b = _write(tmp_path / "b.png", [(20, 20, 236, 236, (20, 20, 20))])
    assert silhouette_iou(a, b) < 0.3


def test_iou_is_symmetric(tmp_path):
    a = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 20, 20))])
    b = _write(tmp_path / "b.png", [(110, 50, 140, 200, (20, 20, 20))])
    assert silhouette_iou(a, b) == pytest.approx(silhouette_iou(b, a), abs=0.02)


def test_iou_is_height_normalised_so_scale_does_not_matter(tmp_path):
    a = _write(tmp_path / "a.png", [(100, 40, 150, 210, (20, 20, 20))])
    b = _write(tmp_path / "b.png", [(112, 80, 137, 165, (20, 20, 20))])
    assert silhouette_iou(a, b) > 0.85


def test_proportion_ratios_returns_the_four_named_ratios(tmp_path):
    p = _write(tmp_path / "a.png", [
        (110, 20, 145, 60, (20, 20, 20)),
        (85, 60, 170, 130, (20, 20, 20)),
        (100, 130, 155, 230, (20, 20, 20)),
    ])
    got = proportion_ratios(p)
    assert set(got) == {"head_count", "shoulder_over_head",
                        "waist_over_shoulder", "height_over_width"}
    assert all(v > 0 for v in got.values())


def test_a_wider_shouldered_figure_scores_a_higher_shoulder_ratio(tmp_path):
    narrow = _write(tmp_path / "n.png", [
        (115, 20, 140, 60, (20, 20, 20)),
        (105, 60, 150, 230, (20, 20, 20)),
    ])
    broad = _write(tmp_path / "b.png", [
        (115, 20, 140, 60, (20, 20, 20)),
        (70, 60, 185, 230, (20, 20, 20)),
    ])
    assert (proportion_ratios(broad)["shoulder_over_head"]
            > proportion_ratios(narrow)["shoulder_over_head"])


SILHOUETTE_IOU_MIN = 0.85
PALETTE_DISTANCE_MAX = 54.21
PROPORTION_TOLERANCE = 0.12
SASHA_FRONT = ROOT / "renders" / "sasha" / "turnaround_office_front.png"
_NO_RENDER = pytest.mark.skipif(not SASHA_FRONT.exists(),
                                reason="no render present; run render_batch first")


@_NO_RENDER
def test_sasha_front_meets_the_silhouette_threshold():
    ref = reference_path("sasha", str(ROOT / "characters"))
    assert silhouette_iou(str(SASHA_FRONT), ref) >= SILHOUETTE_IOU_MIN


SIDE_IOU_MIN = 0.84
SASHA_SIDE = ROOT / "renders" / "sasha" / "turnaround_office_side.png"


@_NO_RENDER
def test_sasha_side_meets_the_silhouette_threshold():
    from pipeline.qa.reference_metrics import side_reference_path
    ref = side_reference_path("sasha", str(ROOT / "characters"))
    assert silhouette_iou(str(SASHA_SIDE), ref) >= SIDE_IOU_MIN


@_NO_RENDER
def test_sasha_front_meets_the_palette_threshold():
    ref = reference_path("sasha", str(ROOT / "characters"))
    assert palette_distance(str(SASHA_FRONT), ref) <= PALETTE_DISTANCE_MAX


@_NO_RENDER
def test_sasha_front_proportions_are_within_tolerance():
    got = proportion_ratios(str(SASHA_FRONT))
    want = proportion_ratios(reference_path("sasha", str(ROOT / "characters")), reference=True)
    for key in ("shoulder_over_head", "waist_over_shoulder", "height_over_width"):
        assert abs(got[key] - want[key]) / want[key] <= PROPORTION_TOLERANCE, (
            key, got[key], want[key]
        )


@_NO_RENDER
def test_sasha_side_meets_the_palette_threshold():
    from pipeline.qa.reference_metrics import side_reference_path
    ref = side_reference_path("sasha", str(ROOT / "characters"))
    assert palette_distance(str(SASHA_SIDE), ref) <= PALETTE_DISTANCE_MAX


# In profile a row's width is the figure's depth. The two band ratios compare depths
# within the body (head and bob against chest, hip against chest); the bounding width
# that height_over_width uses is set by the chest front and the hem back on different
# rows, so it measures lean rather than a body width, and side IoU already covers it.
SIDE_PROPORTION_KEYS = ("shoulder_over_head", "waist_over_shoulder")


@_NO_RENDER
def test_sasha_side_proportions_are_within_tolerance():
    from pipeline.qa.reference_metrics import side_reference_path
    got = proportion_ratios(str(SASHA_SIDE))
    want = proportion_ratios(side_reference_path("sasha", str(ROOT / "characters")), reference=True)
    for key in SIDE_PROPORTION_KEYS:
        assert abs(got[key] - want[key]) / want[key] <= PROPORTION_TOLERANCE, (
            key, got[key], want[key]
        )


def test_palette_distance_of_an_image_against_itself_is_zero(tmp_path):
    p = _write(tmp_path / "a.png", [(100, 50, 150, 120, (20, 40, 90)),
                                    (100, 120, 150, 200, (200, 180, 150))])
    assert palette_distance(p, p, k=2) == pytest.approx(0.0, abs=1e-6)


def test_palette_distance_grows_with_colour_difference(tmp_path):
    a = _write(tmp_path / "a.png", [(100, 50, 150, 200, (20, 40, 90))])
    near = _write(tmp_path / "n.png", [(100, 50, 150, 200, (30, 50, 100))])
    far = _write(tmp_path / "f.png", [(100, 50, 150, 200, (220, 40, 30))])
    assert palette_distance(a, near, k=1) < palette_distance(a, far, k=1)


def _two_colour_png(path, left, right, split):
    cut = 60 + int(round(136 * split))
    return _write(path, [(60, 40, cut, 220, left), (cut, 40, 196, 220, right)])


def test_palette_distance_ignores_which_colour_covers_more_area(tmp_path):
    a = _two_colour_png(tmp_path / "a.png", (200, 40, 40), (40, 40, 200), split=0.7)
    b = _two_colour_png(tmp_path / "b.png", (200, 40, 40), (40, 40, 200), split=0.3)
    assert palette_distance(a, b, k=2) == pytest.approx(0.0, abs=2.0)


def test_palette_distance_is_stable_when_two_cluster_sizes_cross(tmp_path):
    a = _two_colour_png(tmp_path / "a.png", (200, 40, 40), (40, 40, 200), split=0.49)
    b = _two_colour_png(tmp_path / "b.png", (200, 40, 40), (40, 40, 200), split=0.51)
    assert palette_distance(a, b, k=2) == pytest.approx(0.0, abs=2.0)


_ROLE_PALETTE = {"suit": "#283C64", "shirt": "#C8B48C"}


def _two_role_figure(path, suit, shirt):
    return _write(path, [(64, 32, 192, 128, suit), (64, 128, 192, 224, shirt)])


def test_role_colour_distance_is_zero_where_the_reference_matches_the_palette(tmp_path):
    from pipeline.qa.reference_metrics import role_colour_distances
    suit, shirt = (40, 60, 100), (200, 180, 140)
    render = _two_role_figure(tmp_path / "r.png", suit, shirt)
    ref = _two_role_figure(tmp_path / "ref.png", suit, shirt)
    out = role_colour_distances(render, ref, _ROLE_PALETTE)
    assert out == {"suit": pytest.approx(0.0), "shirt": pytest.approx(0.0)}


def test_a_role_shifted_by_30_per_channel_in_the_reference_is_about_52_away(tmp_path):
    from pipeline.qa.reference_metrics import role_colour_distances
    suit, shirt = (40, 60, 100), (200, 180, 140)
    render = _two_role_figure(tmp_path / "r.png", suit, shirt)
    ref = _two_role_figure(tmp_path / "ref.png", tuple(c + 30 for c in suit), shirt)
    out = role_colour_distances(render, ref, _ROLE_PALETTE)
    assert out["suit"] == pytest.approx(30 * 3 ** 0.5, abs=1.0)
    assert out["shirt"] == pytest.approx(0.0, abs=1.0)


def test_a_role_under_the_minimum_fraction_of_the_figure_is_absent(tmp_path):
    from pipeline.qa.reference_metrics import role_colour_distances
    suit, shirt = (40, 60, 100), (200, 180, 140)
    blocks = [(64, 32, 192, 222, suit), (64, 222, 192, 224, shirt)]
    render = _write(tmp_path / "r.png", blocks)
    ref = _write(tmp_path / "ref.png", blocks)
    assert set(role_colour_distances(render, ref, _ROLE_PALETTE)) == {"suit"}


def test_mirroring_the_reference_compares_a_profile_drawn_facing_the_other_way(tmp_path):
    left = _write(tmp_path / "l.png", [(100, 40, 150, 210, (20, 20, 20)),
                                       (60, 190, 100, 210, (20, 20, 20))])
    right = _write(tmp_path / "r.png", [(100, 40, 150, 210, (20, 20, 20)),
                                        (150, 190, 190, 210, (20, 20, 20))])
    assert silhouette_iou(left, right) < 0.9
    assert silhouette_iou(left, right, mirror_reference=True) == pytest.approx(1.0)


def _toes_point_right(path) -> bool:
    mask = load_mask(path)
    rows = np.where(mask.any(axis=1))[0]
    h = rows[-1] - rows[0]

    def centre(a, b):
        return np.where(mask[rows[0] + int(h * a):rows[0] + int(h * b)])[1].mean()
    return centre(0.97, 1.0) > centre(0.85, 0.90)


# the engine draws every profile facing screen-left, as sasha's side.jpeg does
@pytest.mark.parametrize("name", ["sasha", "trevor", "neil", "lynx"])
def test_side_faces_right_lists_the_humanoid_side_references_facing_right(name):
    from pipeline.qa.reference_metrics import SIDE_FACES_RIGHT, side_reference_path
    path = side_reference_path(name, str(ROOT / "characters"))
    assert (name in SIDE_FACES_RIGHT) == _toes_point_right(path)


def _screen_faces_right(path) -> bool:
    mask = load_mask(path)
    rows = np.where(mask.any(axis=1))[0]
    head = mask[rows[0]:rows[0] + (rows[-1] - rows[0]) // 4]
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(int)[rows[0]:rows[0] + len(head)]
    cyan = head & (rgb[..., 1] > 180) & (rgb[..., 2] > 180) & (rgb[..., 0] < 160)
    return np.where(cyan)[1].mean() > np.where(head)[1].mean()


# a wheel has no toes, so a bot's facing is read from where its screen is
def test_side_faces_right_lists_steve_because_his_screen_is_on_the_right():
    from pipeline.qa.reference_metrics import SIDE_FACES_RIGHT, side_reference_path
    assert _screen_faces_right(side_reference_path("steve", str(ROOT / "characters")))
    assert "steve" in SIDE_FACES_RIGHT


def test_the_corp_characters_reference_their_cropped_or_matted_figure():
    assert REFERENCE_FILES["syndicate"] == "front.png"
    for character in ("cryptolocker", "enforcer"):
        assert REFERENCE_FILES[character] == "front_matte.png"


def test_the_crop_script_keeps_the_figure_and_drops_labels_and_leader_lines():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from crop_model_sheet import figure_mask
    panel = (200, 215, 220)
    rgb = np.empty((120, 120, 3), dtype=np.uint8)
    rgb[:] = panel
    rgb[20:100, 40:70] = (30, 30, 30)
    rgb[10:12, 5:30] = (20, 20, 20)
    rgb[10:20, 8:10] = (20, 20, 20)
    rgb[60, 0:40] = (250, 250, 250)
    mask = figure_mask(rgb)
    assert mask[50, 55] and not mask[12, 10] and not mask[60, 5]


def test_the_matte_snaps_a_traced_line_to_the_ink_and_keeps_an_inkless_edge():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from matte_reference import figure_mask
    rgb = np.empty((100, 100, 3), dtype=np.uint8)
    rgb[:] = (40, 50, 52)
    rgb[20:81, 30:71] = (60, 60, 60)
    rgb[20, 30:71] = rgb[80, 30:71] = rgb[20:81, 30] = (5, 5, 5)
    rgb[20:81, 70] = (200, 230, 230)
    mask = figure_mask(rgb, [(24, 14), (76, 14), (76, 86), (24, 86)])
    assert mask[50, 50] and mask[50, 31]
    assert not mask[50, 26] and not mask[16, 50]
    assert mask[50, 73]


def test_cropped_and_matted_references_are_flat_and_keyed_at_the_reference_tolerance():
    for character in ("cryptolocker", "enforcer", "syndicate"):
        path = reference_path(character, str(ROOT / "characters"))
        img = np.asarray(Image.open(path).convert("RGB"))
        border = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]])
        assert (border == border[0]).all()
        mask = load_reference_mask(path)
        assert not (mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any())
