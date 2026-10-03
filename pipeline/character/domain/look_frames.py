VIEW_FRAMES = {"front": 1, "side": 10, "quarter": 20}
LOOK_FRAME_STRIDE = 30


def look_frame(look_index: int, view: str) -> int:
    if view not in VIEW_FRAMES:
        raise KeyError(f"unknown view {view!r}; valid views are {list(VIEW_FRAMES)}")
    return VIEW_FRAMES[view] + look_index * LOOK_FRAME_STRIDE
