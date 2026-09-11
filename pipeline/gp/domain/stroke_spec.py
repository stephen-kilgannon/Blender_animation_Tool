from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StrokeSpec:
    points:     list
    material:   str
    line_width: int   = 25
    cyclic:     bool  = True
    layer:      str   = "color"
    taper:      float = 0.0


class GpAdapterBase(ABC):
    @abstractmethod
    def apply(self, layers: dict, specs: list[StrokeSpec], gp_data) -> None: ...
