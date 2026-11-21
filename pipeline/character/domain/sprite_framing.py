import struct
from dataclasses import dataclass

from pipeline.character.domain.look_frames import VIEW_FRAMES, look_frame
from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite
from pipeline.draw.engine import build_paths, emotion_cfg
from pipeline.draw.landmarks import RESTING_EMOTION
from pipeline.draw.palette import build_palette
from pipeline.draw.skeleton import solve_skeleton
from pipeline.gp.domain.stroke_envelope import envelope

RENDER_RESOLUTION = (1024, 1024)

_FRAME_FILL = 0.97
_DISTANCE = 6.0
_QUARTER_OFFSET = 4.243
_TILT = 1.5708
# the close-up is a bust, shoulder line to hair top (sasha's expressions.jpeg), padded by
# this share of that span on each side, so an emotion's pose shows
_EMOTION_PAD = 0.10
_BUST_JOINTS = ("shoulder.L", "shoulder.R")
# emotion frames draw the first look's front body with each emotion's face
EMOTION_VIEW = "front"
# bound_box reads the scene's current frame at assembly, which is the first look's front
_FRAMED_FRAME = look_frame(0, "front")


@dataclass(frozen=True)
class CameraFraming:
    name: str
    view: str
    location: tuple
    rotation: tuple
    ortho_scale: float
    center_v: float


def sprite_cameras(z_min: float, z_max: float, floor: float) -> dict:
    height = z_max - z_min
    center = (z_max + z_min) / 2.0
    scale = height / _FRAME_FILL
    emotion_center = (z_max + floor) / 2.0
    emotion_scale = (z_max - floor) * (1.0 + 2.0 * _EMOTION_PAD)
    placements = (
        ("front", "front", (0.0, -_DISTANCE), 0.0, center, scale),
        ("side", "side", (_DISTANCE, 0.0), 1.5708, center, scale),
        ("quarter", "quarter", (_QUARTER_OFFSET, -_QUARTER_OFFSET), 0.7854, center, scale),
        ("emotion", EMOTION_VIEW, (0.0, -_DISTANCE), 0.0, emotion_center, emotion_scale),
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


def _skeleton(cfg: dict, registry_dir: str):
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], registry_dir), cfg.get("anatomy", {}))
    return solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})


def figure_height(cfg: dict, registry_dir: str = "registry") -> float:
    return _skeleton(cfg, registry_dir).height()


def chin_z(cfg: dict, registry_dir: str = "registry") -> float:
    return _skeleton(cfg, registry_dir).joints["chin"].pos.z


def emotion_floor(cfg: dict, registry_dir: str = "registry") -> float:
    joints = _skeleton(cfg, registry_dir).joints
    bust = cfg.get("framing", {}).get("bust")
    if bust is not None:
        return min(joints["chin"].pos.z, joints[bust].pos.z)
    return min([joints["chin"].pos.z] + [joints[j].pos.z for j in _BUST_JOINTS if j in joints])


def character_cameras(cfg: dict, registry_dir: str = "registry") -> dict:
    return sprite_cameras(*frame_bounds(framing_specs(cfg, registry_dir)), emotion_floor(cfg, registry_dir))


# body and face composite apart, body first; a bot's expression is drawn with its look
def frame_passes(cfg: dict, look: str, view: str, registry_dir: str = "registry",
                 emotion: str | None = None) -> list:
    if "emotions" not in cfg:
        if emotion is not None:
            raise ValueError(f"emotion {emotion!r} asked of a character with no 'emotions' block")
        return [build_paths(cfg, look, view, registry_dir)]
    body = build_paths(cfg if emotion is None else emotion_cfg(cfg, emotion), look, view, registry_dir)
    face = build_paths(cfg, look, view, registry_dir,
                       emotion=RESTING_EMOTION if emotion is None else emotion)
    return [body, face]


def frame_specs(cfg: dict, look: str, view: str, registry_dir: str = "registry",
                emotion: str | None = None) -> list:
    palette = build_palette(cfg["palette"], cfg["style"])
    height = figure_height(cfg, registry_dir)
    return [spec for paths in frame_passes(cfg, look, view, registry_dir, emotion)
            for spec in composite(paths, view, cfg["style"], palette, height)]


def look_view_at(cfg: dict, frame: int) -> tuple:
    for index, look in enumerate(cfg["looks"]):
        for view in VIEW_FRAMES:
            if look_frame(index, view) == frame:
                return look, view
    raise KeyError(f"frame {frame} holds no look view of looks {list(cfg['looks'])}")


def framing_specs(cfg: dict, registry_dir: str = "registry") -> list:
    look, view = look_view_at(cfg, _FRAMED_FRAME)
    return frame_specs(cfg, look, view, registry_dir)
