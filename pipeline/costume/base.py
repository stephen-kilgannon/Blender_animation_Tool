from __future__ import annotations
from abc import ABC, abstractmethod


class CostumePiece(ABC):

    @abstractmethod
    def draw(self, frame, geometry: dict) -> None:
        ...
