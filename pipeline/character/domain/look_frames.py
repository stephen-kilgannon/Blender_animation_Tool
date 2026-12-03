VIEW_FRAMES = {"front": 1, "side": 10, "quarter": 20}
SHELL_FRAMES = {"back": 25}
# Neutral's mapped frame is 1, which is also the front view, so a traced Neutral
# head cannot live there. The other five already have frames of their own.
EMOTION_SHELL_FRAMES = {
    "Neutral": 7, "Angry": 2, "Stressed": 3, "Happy": 4, "Focused": 5, "Defeated": 6,
}
LOOK_FRAME_STRIDE = 30


def look_frame(look_index: int, view: str) -> int:
    if view not in VIEW_FRAMES:
        raise KeyError(f"unknown view {view!r}; valid views are {list(VIEW_FRAMES)}")
    return VIEW_FRAMES[view] + look_index * LOOK_FRAME_STRIDE


def shell_frame(look_index: int, view: str) -> int:
    if view not in SHELL_FRAMES:
        raise KeyError(f"unknown shell view {view!r}; valid views are {list(SHELL_FRAMES)}")
    return SHELL_FRAMES[view] + look_index * LOOK_FRAME_STRIDE


def emotion_shell_frame(emotion: str) -> int:
    try:
        return EMOTION_SHELL_FRAMES[emotion]
    except KeyError:
        raise KeyError(
            f"unknown emotion {emotion!r}; valid emotions are {list(EMOTION_SHELL_FRAMES)}"
        ) from None
