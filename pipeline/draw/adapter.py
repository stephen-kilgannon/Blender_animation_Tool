from __future__ import annotations

from pipeline.draw.compositor import material_name
from pipeline.draw.constants import LAYER_STACK
from pipeline.draw.materials import (  # noqa: F401
    FILL_ROLES, OUTLINE_ROLE, OVERLAY_ROLES, STROKE_ROLES, shows_fill, shows_stroke,
)
from pipeline.gp.domain.stroke_spec import GpAdapterBase
from pipeline.gp.infrastructure.gp_utils import (
    add_curve_stroke, hex_to_rgba, new_gp_frame, new_gp_layer, reuse_or_make_gp_material,
)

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
                show_stroke=shows_stroke(role),
                show_fill=shows_fill(role),
            )
            index[name] = len(gp_data.materials)
            gp_data.materials.append(mat)
        return index

    def key_role_colour(self, gp_data, role: str, frame: int, hex_str: str) -> None:
        import bpy
        style = bpy.data.materials[material_name(role)].grease_pencil
        rgba = hex_to_rgba(hex_str)
        style.color = rgba
        style.fill_color = rgba
        style.keyframe_insert("color", frame=frame)
        style.keyframe_insert("fill_color", frame=frame)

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
