from __future__ import annotations

from pipeline.draw.compositor import material_name
from pipeline.draw.constants import LAYER_STACK, ROLES
from pipeline.gp.domain.stroke_spec import GpAdapterBase
from pipeline.gp.infrastructure.gp_utils import (
    add_curve_stroke, hex_to_rgba, new_gp_frame, new_gp_layer, reuse_or_make_gp_material,
)

STROKE_ROLES = ("line", "line.warm")
FILL_ROLES = tuple(sorted(ROLES - set(STROKE_ROLES)))
# Seams are open strokes; a fill-only material draws an open stroke as the sliver its
# polyline encloses, so overlays stroke in their own colour to draw at their weight.
OVERLAY_ROLES = tuple(r for r in FILL_ROLES if r.endswith((".shadow", ".hi")) or r == "glow")
# A base fill outlines itself on the same stroke, so a later fill occludes an
# earlier part's outline; overlays stroke in their own colour, never an outline colour.
OUTLINE_ROLE = {
    "skin": "line.warm",
    "hair": "line.warm",
    "suit": "line",
    "shirt": "line",
    "trousers": "line",
    "accent": "line",
}

_LAYER_OPACITY = {
    "body_shadow": 0.4,
    # at 0.4 the shade band merged into the suit; at 1.0 every garment shadow is
    # opaque, so occlusion has to hide the covered ones
    "garment_shadow": 1.0,
}


class DrawAdapter(GpAdapterBase):
    def build_materials(self, gp_data, palette: dict) -> dict:
        index = {}
        for role in FILL_ROLES + STROKE_ROLES:
            name = material_name(role)
            rgba = hex_to_rgba(palette[role])
            is_line = role in STROKE_ROLES
            outline = OUTLINE_ROLE.get(role)
            if is_line:
                stroke = rgba
            elif role in OVERLAY_ROLES:
                stroke = rgba
            elif outline:
                stroke = hex_to_rgba(palette[outline])
            else:
                stroke = (0.0, 0.0, 0.0, 0.0)
            mat = reuse_or_make_gp_material(
                name,
                fill_color=None if is_line else rgba,
                stroke_color=stroke,
                show_stroke=is_line or outline is not None or role in OVERLAY_ROLES,
                show_fill=not is_line,
            )
            index[name] = len(gp_data.materials)
            gp_data.materials.append(mat)
        return index

    def build_layers(self, gp_data) -> dict:
        out = {}
        for name in LAYER_STACK:
            layer = gp_data.layers.get(name)
            if layer is None:
                layer = new_gp_layer(gp_data, name)
                layer.opacity = _LAYER_OPACITY.get(name, 1.0)
            out[name] = layer
        return out

    def frames_for(self, gp_data, frame_number: int, layers=None) -> dict:
        return {name: new_gp_frame(layer, frame_number)
                for name, layer in self.build_layers(gp_data).items()
                if layers is None or name in layers}

    def material_index(self, gp_data, name: str) -> int:
        for i, mat in enumerate(gp_data.materials):
            if mat is not None and mat.name == name:
                return i
        present = sorted(m.name for m in gp_data.materials if m is not None)
        raise KeyError(f"material {name!r} not found; present materials are {present}")

    def apply(self, layers: dict, specs: list, gp_data) -> None:
        for spec in specs:
            frame = layers.get(spec.layer)
            if frame is None:
                raise KeyError(
                    f"no frame for layer {spec.layer!r}; "
                    f"available layers are {sorted(layers)}"
                )
            add_curve_stroke(
                frame, spec.points,
                mat_idx=self.material_index(gp_data, spec.material),
                line_width=spec.line_width,
                cyclic=spec.cyclic,
                taper=spec.taper,
            )
