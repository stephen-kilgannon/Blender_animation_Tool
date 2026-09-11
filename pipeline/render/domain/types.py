from dataclasses import dataclass


@dataclass
class RenderProfile:
    name: str
    resolution: tuple
    engine: str


@dataclass
class RenderJob:
    character: str
    profile: str
    output_dir: str
