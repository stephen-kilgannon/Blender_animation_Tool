import subprocess
import sys
import pathlib

import pytest

from pipeline.draw.types import Vec3, Girth, Joint, Skeleton, Path
from pipeline.draw.constants import (
    LAYER_STACK, WEIGHT_CLASSES, ROLES, LAYER_HINTS, VIEWS, MIN_POINTS,
)

ROOT = pathlib.Path(__file__).parent.parent


def test_vec3_is_frozen():
    v = Vec3(1.0, 2.0, 3.0)
    with pytest.raises(Exception):
        v.x = 9.0


def test_girth_carries_width_and_depth():
    g = Girth(0.5, 0.3)
    assert (g.w, g.d) == (0.5, 0.3)


def test_skeleton_lookup_by_name():
    j = Joint("elbow.L", Vec3(-0.5, 0.0, 3.0), Girth(0.1, 0.1), "shoulder.L")
    s = Skeleton({"elbow.L": j}, head_count=6.0, head_h=1.0)
    assert s["elbow.L"] is j


def test_skeleton_missing_joint_error_names_the_candidates():
    s = Skeleton({"elbow.L": Joint("elbow.L", Vec3(0, 0, 0), Girth(1, 1), None)},
                 head_count=6.0, head_h=1.0)
    with pytest.raises(KeyError) as exc:
        s["elbow.R"]
    assert "elbow.L" in str(exc.value)


def test_skeleton_height_is_head_count():
    s = Skeleton({}, head_count=6.0, head_h=1.0)
    assert s.height() == 6.0


def test_path_points_are_a_tuple():
    p = Path(points=(Vec3(0, 0, 0), Vec3(1, 0, 0)), closed=True,
             role="suit", weight="contour", layer_hint="garment", depth=0.0)
    assert isinstance(p.points, tuple)


def test_layer_stack_is_the_eleven_canonical_names_in_order():
    assert LAYER_STACK == (
        "back_hair", "body_base", "body_shadow", "garment_base", "garment_shadow",
        "garment_detail", "face_base", "face_features", "front_hair", "line", "fx",
    )


def test_weight_classes_are_ordered_heaviest_first():
    assert WEIGHT_CLASSES == ("silhouette", "contour", "edge", "detail")


def test_roles_cover_the_spec_vocabulary():
    assert ROLES == frozenset({
        "skin", "skin.shadow", "skin.hi",
        "hair", "hair.shadow", "hair.hi",
        "suit", "suit.shadow", "shirt", "shirt.shadow", "trousers", "trousers.shadow",
        "accent", "glow", "line", "line.warm", "iris", "lip", "sclera",
    })


def test_layer_hints_and_views():
    assert LAYER_HINTS == ("body", "exposed", "garment", "face", "hair", "fx")
    assert VIEWS == ("front", "side", "quarter")


def test_min_points_covers_every_primitive():
    assert set(MIN_POINTS) == {
        "tube", "panel", "sleeve", "band", "patch", "notch", "seam", "blob",
    }
    assert all(v >= 24 for v in MIN_POINTS.values())


def test_draw_package_imports_without_bpy():
    code = (
        "import sys;"
        "assert 'bpy' not in sys.modules;"
        "import pipeline.draw.types, pipeline.draw.constants;"
        "assert 'bpy' not in sys.modules, sorted(m for m in sys.modules if 'bpy' in m)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=str(ROOT),
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


def test_the_emotion_frame_map_lives_in_constants():
    from pipeline.draw.constants import EMOTION_FRAME_MAP
    assert EMOTION_FRAME_MAP == {
        "Neutral": 1, "Angry": 2, "Stressed": 3,
        "Happy": 4, "Focused": 5, "Defeated": 6,
    }


def test_the_frame_map_has_one_definition():
    from pipeline.draw.constants import EMOTION_FRAME_MAP
    from pipeline.draw.face import EMOTION_FRAMES
    assert EMOTION_FRAMES is EMOTION_FRAME_MAP, (
        "face.py must re-export the constant, not define a second copy"
    )


def test_the_emotion_names_are_in_frame_order():
    from pipeline.draw.constants import EMOTION_FRAME_MAP, EMOTIONS
    assert list(EMOTIONS) == sorted(EMOTION_FRAME_MAP,
                                    key=EMOTION_FRAME_MAP.get)


def test_the_frame_numbers_are_one_through_six():
    from pipeline.draw.constants import EMOTION_FRAME_MAP
    assert sorted(EMOTION_FRAME_MAP.values()) == [1, 2, 3, 4, 5, 6]
