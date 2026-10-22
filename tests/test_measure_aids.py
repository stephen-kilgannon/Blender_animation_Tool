import base64
import io

import numpy as np
from PIL import Image

from pipeline.qa.measure.aids import edge_snap, mirror, region_fill
from pipeline.qa.measure.plugins import load_aids


def _step_edge(at=40, size=(80, 40)):
    a = np.zeros((size[1], size[0]), dtype=np.uint8)
    a[:, at:] = 255
    return Image.fromarray(a).convert("RGB")


def test_edge_snap_moves_to_the_edge_within_radius():
    out = edge_snap.apply(_step_edge(), (35, 20), {"radius": 8})
    assert out["xy"] == [40.0, 20.0]


def test_edge_snap_moves_from_either_side():
    assert edge_snap.apply(_step_edge(), (45, 12), {"radius": 8})["xy"] == [40.0, 12.0]


def test_edge_snap_leaves_the_point_when_no_edge_is_near():
    assert edge_snap.apply(_step_edge(), (10, 20), {"radius": 8})["xy"] == [10.0, 20.0]
    flat = Image.new("RGB", (40, 40), (200, 200, 200))
    assert edge_snap.apply(flat, (20, 20), {"radius": 8})["xy"] == [20.0, 20.0]


def _mask(out):
    with Image.open(io.BytesIO(base64.b64decode(out["mask_png"]))) as raw:
        return np.array(raw) > 0


def test_region_fill_stops_at_ink():
    a = np.full((60, 60), 255, dtype=np.uint8)
    a[10, 10:50] = a[49, 10:50] = 0
    a[10:50, 10] = a[10:50, 49] = 0
    mask = _mask(region_fill.apply(Image.fromarray(a), (30, 30), {"ink": 128}))
    assert mask.shape == (60, 60)
    assert mask[11:49, 11:49].all()
    assert mask.sum() == 38 * 38
    assert not mask[10, 30] and not mask[5, 5]


def test_region_fill_seeded_on_ink_fills_nothing():
    a = np.full((20, 20), 255, dtype=np.uint8)
    a[:, 10] = 0
    assert not _mask(region_fill.apply(Image.fromarray(a), (10, 5), {"ink": 128})).any()


def test_mirror_reflects_across_the_axis():
    assert mirror.apply(Image.new("RGB", (10, 10)), (30, 17), {"axis_x": 50})["xy"] == [70.0, 17.0]


def test_the_registry_lists_the_three_aids():
    aids = load_aids()
    assert set(aids) == {"edge_snap", "region_fill", "mirror"}
    assert all(aid.VERSION for aid in aids.values())
