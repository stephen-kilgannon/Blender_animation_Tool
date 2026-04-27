import pytest
from pipeline.emotion_frames import get_emotion_offsets, EMOTION_FRAME_MAP


def test_emotion_frame_map_has_6_entries():
    assert len(EMOTION_FRAME_MAP) == 6


def test_emotion_frame_map_neutral_is_frame_1():
    assert EMOTION_FRAME_MAP["Neutral"] == 1


def test_emotion_frame_map_all_states_present():
    expected = {"Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"}
    assert set(EMOTION_FRAME_MAP.keys()) == expected


def test_get_emotion_offsets_neutral_is_empty():
    offsets = get_emotion_offsets("Neutral")
    assert offsets == []


def test_get_emotion_offsets_angry_has_brow_offset():
    offsets = get_emotion_offsets("Angry")
    labels = [o["label"] for o in offsets]
    assert "brow_inner" in labels


def test_get_emotion_offsets_happy_mouth_corners_positive():
    offsets = get_emotion_offsets("Happy")
    mouth = next(o for o in offsets if o["label"] == "mouth_corner")
    assert mouth["dz"] > 0  # corners lift (z = vertical in our coord system)


def test_get_emotion_offsets_unknown_raises():
    with pytest.raises(ValueError, match="Unknown emotion"):
        get_emotion_offsets("Furious")
