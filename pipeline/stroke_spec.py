from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from pipeline.gp_utils import add_polyline_stroke


@dataclass(frozen=True)
class StrokeSpec:
    points:     list
    material:   str
    line_width: int                  = 25
    cyclic:     bool                 = True
    fill_color: Optional[tuple]      = None


class GpAdapter:
    def apply(self, frame, specs: list[StrokeSpec], gp_data) -> None:
        for spec in specs:
            mat_idx = self._get_mat_idx(gp_data, spec.material)
            fill    = spec.fill_color or self._get_fill_color(gp_data, spec.material)
            add_polyline_stroke(
                frame, spec.points,
                mat_idx=mat_idx,
                line_width=spec.line_width,
                cyclic=spec.cyclic,
                fill_color=fill,
            )

    def _get_mat_idx(self, gp_data, name: str) -> int:
        for i, mat in enumerate(gp_data.materials):
            if mat and mat.name == name:
                return i
        print(f"[GpAdapter] material {name!r} not found, using index 0")
        return 0

    def _get_fill_color(self, gp_data, name: str) -> Optional[tuple]:
        for mat in gp_data.materials:
            if mat and mat.name == name:
                gp = getattr(mat, "grease_pencil", None)
                if gp and gp.fill_color[3] > 0:
                    return tuple(gp.fill_color)
        return None
