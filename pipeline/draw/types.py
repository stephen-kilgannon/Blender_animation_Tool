from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class Girth:
    w: float
    d: float


@dataclass(frozen=True)
class Joint:
    name: str
    pos: Vec3
    girth: Girth
    parent: str | None


@dataclass(frozen=True)
class Skeleton:
    joints: dict
    head_count: float
    head_h: float

    def __getitem__(self, name: str) -> Joint:
        try:
            return self.joints[name]
        except KeyError:
            raise KeyError(
                f"no joint {name!r}; skeleton has {sorted(self.joints)}"
            ) from None

    def height(self) -> float:
        return float(self.head_count)


@dataclass(frozen=True)
class Path:
    points: tuple
    closed: bool
    role: str
    weight: str
    layer_hint: str
    depth: float
    order: int = 0
    sub_layer: str = ""
    source: str = ""
