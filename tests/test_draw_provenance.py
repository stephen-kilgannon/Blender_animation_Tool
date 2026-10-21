import re

import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths
from pipeline.draw.occlusion import occlude
from tests.draw_helpers import REG
from tests.test_draw_golden import CASES, draw_characters

SOURCE_RE = re.compile(r"(bodyparts|wardrobe|features)/[\w/]+\.json#[\w\[\]\-]+(\.(L|R))?")


def _paths(character, look, view, emotion=None):
    return build_paths(draw_characters()[character], look, view, REG, emotion=emotion)


@pytest.mark.parametrize("character,look,view", CASES)
def test_every_path_names_its_source(character, look, view):
    paths = _paths(character, look, view)
    assert paths
    assert all(SOURCE_RE.fullmatch(p.source) for p in paths), [
        p.source for p in paths if not SOURCE_RE.fullmatch(p.source)
    ]


def test_emotion_paths_name_their_feature_file():
    paths = _paths("sasha", "office", "front", emotion="Angry")
    assert paths
    assert all(p.source.startswith("features/") for p in paths)


def test_a_mirrored_wardrobe_part_carries_its_side():
    sources = {p.source for p in _paths("sasha", "office", "front")}
    blazer = {s for s in sources if s.startswith("wardrobe/blazer.json#")}
    assert any(s.endswith(".L") and s[:-2] + ".R" in blazer for s in blazer)


def test_styled_head_names_the_style_file():
    chars = draw_characters()
    styled = [n for n, c in chars.items() if c.get("head", {}).get("style") not in (None, "none")]
    assert styled
    for name in styled:
        style = chars[name]["head"]["style"]
        look = next(iter(chars[name]["looks"]))
        sources = {p.source for p in build_paths(chars[name], look, "front", REG)}
        assert any(s.startswith(f"bodyparts/head/{style}.json#") for s in sources)


@pytest.mark.parametrize("view", VIEWS)
def test_occlusion_preserves_source(view):
    paths = _paths("sasha", "office", view)
    assert {p.source for p in occlude(paths, view)} <= {p.source for p in paths}
