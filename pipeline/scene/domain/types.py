from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Shot:
    name: str
    duration_frames: int
    fps: int
    render_profile: dict
    characters: list = field(default_factory=list)


@dataclass
class Layout:
    name: str
    slots: list = field(default_factory=list)


@dataclass
class Scene:
    name: str
    layout: str
    shots: list = field(default_factory=list)
