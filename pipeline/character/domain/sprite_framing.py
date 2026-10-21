import struct
from dataclasses import dataclass

from pipeline.gp.domain.stroke_envelope import envelope

RENDER_RESOLUTION = (1024, 1024)

_FRAME_FILL = 0.97
_DISTANCE = 6.0
_QUARTER_OFFSET = 4.243
_TILT = 1.5708
_EMOTION_TOP_MARGIN = 0.12
_EMOTION_SPAN = 0.22


@dataclass(frozen=True)
class CameraFraming:
    name: str
    view: str
    location: tuple
    rotation: tuple
    ortho_scale: float
    center_v: float


def sprite_cameras(z_min: float, z_max: float) -> dict:
    height = z_max - z_min
    center = (z_max + z_min) / 2.0
    scale = height / _FRAME_FILL
    emotion_center = (center + height / 2.0) - height * _EMOTION_TOP_MARGIN
    placements = (
        ("front", "front", (0.0, -_DISTANCE), 0.0, center, scale),
        ("side", "side", (_DISTANCE, 0.0), 1.5708, center, scale),
        ("quarter", "quarter", (_QUARTER_OFFSET, -_QUARTER_OFFSET), 0.7854, center, scale),
        ("emotion", "front", (0.0, -_DISTANCE), 0.0, emotion_center,
         height * _EMOTION_SPAN / _FRAME_FILL),
    )
    return {
        name: CameraFraming(name=name, view=view, location=(x, y, v),
                            rotation=(_TILT, 0.0, yaw), ortho_scale=ortho, center_v=v)
        for name, view, (x, y), yaw, v, ortho in placements
    }


def _f32(x: float) -> float:
    return struct.unpack("f", struct.pack("f", x))[0]


def frame_bounds(stroke_specs: list) -> tuple:
    # Blender's bound_box covers the current frame's points widened by their radius, in
    # float32; a sub-ulp difference in the camera moved up to 260 pixels of a render.
    low, high = float("inf"), float("-inf")
    for spec in stroke_specs:
        n = len(spec.points)
        base = spec.line_width / 1000.0
        for i, point in enumerate(spec.points):
            z = _f32(point[2])
            radius = _f32(base * envelope(i, n, spec.cyclic, spec.taper))
            low = min(low, _f32(z - radius))
            high = max(high, _f32(z + radius))
    if low > high:
        raise ValueError("frame_bounds needs at least one stroke point")
    return low, high


def to_pixel(u: float, v: float, cam: CameraFraming,
             resolution=RENDER_RESOLUTION) -> tuple:
    width, height = resolution
    per_unit = max(width, height) / cam.ortho_scale
    return (width / 2.0 + u * per_unit, height / 2.0 - (v - cam.center_v) * per_unit)
