from __future__ import annotations
from dataclasses import dataclass
from pipeline.gp_utils import add_curve_stroke


@dataclass(frozen=True)
class StrokeSpec:
    points:     list
    material:   str
    line_width: int   = 25
    cyclic:     bool  = True
    layer:      str   = "color"
    taper:      float = 0.0


class GpAdapter:
    def apply(self, layers: dict, specs: list[StrokeSpec], gp_data) -> None:
        for spec in specs:
            mat_idx = self._get_mat_idx(gp_data, spec.material)
            layer_key = spec.layer if spec.layer in layers else "color"
            frame = layers.get(layer_key)
            if frame is None:
                print(f"[GpAdapter] no frame for layer {spec.layer!r}, spec skipped")
                continue
            add_curve_stroke(
                frame, spec.points,
                mat_idx=mat_idx,
                line_width=spec.line_width,
                cyclic=spec.cyclic,
                taper=spec.taper,
            )

    def _get_mat_idx(self, gp_data, name: str) -> int:
        for i, mat in enumerate(gp_data.materials):
            if mat and mat.name == name:
                return i
        print(f"[GpAdapter] material {name!r} not found, using index 0")
        return 0
