from dataclasses import dataclass


@dataclass
class AnimationClip:
    name: str
    frame_start: int
    frame_end: int
