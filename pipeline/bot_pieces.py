from __future__ import annotations
import math
from dataclasses import dataclass
from pipeline.stroke_spec import StrokeSpec
from pipeline.gp_utils import hex_to_rgba


def _oval_pts(cx: float, cz: float, rx: float, rz: float, n: int = 16) -> list[tuple]:
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), 0.0, cz + rz * math.sin(a)))
    return pts


# ── CRT head (Steve) ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CrtHeadParams:
    chassis_color: tuple = (0.55, 0.55, 0.48, 1.0)
    display_color: tuple = (0.0,  1.0,  1.0,  1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "CrtHeadParams":
        return cls(
            chassis_color=hex_to_rgba(colors.get("chassis", "#8B8B7A")),
            display_color=hex_to_rgba(colors.get("display", "#00FFFF")),
        )


def draw_crt_head(lm: dict, params: CrtHeadParams) -> list[StrokeSpec]:
    chin_z = lm["chin_z"]
    top_z  = lm["top"]
    cz     = (chin_z + top_z) / 2
    hw, hh = 0.46, 0.52
    sw, sh = 0.34, 0.36
    casing = [
        (-hw, 0.0, cz - hh), ( hw, 0.0, cz - hh),
        ( hw, 0.0, cz + hh), (-hw, 0.0, cz + hh),
    ]
    screen = [
        (-sw, 0.01, cz - sh), ( sw, 0.01, cz - sh),
        ( sw, 0.01, cz + sh), (-sw, 0.01, cz + sh),
    ]
    return [
        StrokeSpec(points=casing, material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.chassis_color),
        StrokeSpec(points=screen, material="GP.Glow", line_width=1, cyclic=True,
                   fill_color=params.display_color),
    ]


# ── Box torso ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class BoxTorsoParams:
    chassis_color: tuple = (0.55, 0.55, 0.48, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "BoxTorsoParams":
        return cls(chassis_color=hex_to_rgba(colors.get("chassis", "#8B8B7A")))


def draw_box_torso(lm: dict, params: BoxTorsoParams) -> list[StrokeSpec]:
    neck_z = lm["neck_bot"]
    hip_z  = lm["hip_left"][1]
    hw     = 0.52
    body_pts = [
        (-hw, 0.0, neck_z), ( hw, 0.0, neck_z),
        ( hw, 0.0, hip_z),  (-hw, 0.0, hip_z),
    ]
    panel_l = [(-hw, 0.01, neck_z - 0.20), (-hw + 0.06, 0.01, neck_z - 0.20),
               (-hw + 0.06, 0.01, hip_z + 0.15), (-hw, 0.01, hip_z + 0.15)]
    panel_r = [( hw, 0.01, neck_z - 0.20), ( hw - 0.06, 0.01, neck_z - 0.20),
               ( hw - 0.06, 0.01, hip_z + 0.15), ( hw, 0.01, hip_z + 0.15)]
    return [
        StrokeSpec(points=body_pts, material="GP.Suit", line_width=1, cyclic=True,
                   fill_color=params.chassis_color),
        StrokeSpec(points=panel_l,  material="GP.Outline", line_width=8, cyclic=True),
        StrokeSpec(points=panel_r,  material="GP.Outline", line_width=8, cyclic=True),
    ]


# ── Claw arms ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ClawArmsParams:
    arm_color: tuple = (0.55, 0.55, 0.48, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ClawArmsParams":
        return cls(arm_color=hex_to_rgba(colors.get("chassis", "#8B8B7A")))


def draw_claw_arms(lm: dict, params: ClawArmsParams) -> list[StrokeSpec]:
    neck_z   = lm["neck_bot"]
    wrist_lx, wrist_lz = lm["wrist_left"]
    wrist_rx, wrist_rz = lm["wrist_right"]
    elbow_lx = wrist_lx * 0.60
    elbow_rz = neck_z - 0.85
    # Left arm: shoulder → elbow → claw
    arm_l = [
        (-0.52, 0.0, neck_z - 0.10),
        (elbow_lx,      0.0, neck_z - 0.85),
        (wrist_lx,      0.0, wrist_lz),
    ]
    # Left claw prongs
    claw_l = [
        (wrist_lx - 0.08, 0.0, wrist_lz - 0.12),
        (wrist_lx,        0.0, wrist_lz),
        (wrist_lx + 0.04, 0.0, wrist_lz - 0.14),
    ]
    arm_r = [
        ( 0.52, 0.0, neck_z - 0.10),
        (-elbow_lx,     0.0, elbow_rz),
        (wrist_rx,      0.0, wrist_rz),
    ]
    claw_r = [
        (wrist_rx + 0.08, 0.0, wrist_rz - 0.12),
        (wrist_rx,        0.0, wrist_rz),
        (wrist_rx - 0.04, 0.0, wrist_rz - 0.14),
    ]
    return [
        StrokeSpec(points=arm_l,  material="GP.Suit", line_width=14, cyclic=False,
                   fill_color=params.arm_color),
        StrokeSpec(points=claw_l, material="GP.Outline", line_width=10, cyclic=False),
        StrokeSpec(points=arm_r,  material="GP.Suit", line_width=14, cyclic=False,
                   fill_color=params.arm_color),
        StrokeSpec(points=claw_r, material="GP.Outline", line_width=10, cyclic=False),
    ]


# ── Wheel base ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class WheelBaseParams:
    wheel_color: tuple = (0.10, 0.10, 0.10, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "WheelBaseParams":
        return cls(wheel_color=hex_to_rgba(colors.get("wheel", "#2A2A2A")))


def draw_wheel_base(lm: dict, params: WheelBaseParams) -> list[StrokeSpec]:
    hip_z = lm["hip_left"][1]
    wheel_cz = hip_z - 0.28
    wheel_pts = _oval_pts(0.0, wheel_cz, rx=0.48, rz=0.28, n=24)
    return [StrokeSpec(points=wheel_pts, material="GP.Suit", line_width=1, cyclic=True,
                       fill_color=params.wheel_color)]


# ── Antenna ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class AntennaParams:
    antenna_color: tuple = (0.55, 0.55, 0.48, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "AntennaParams":
        return cls(antenna_color=hex_to_rgba(colors.get("chassis", "#8B8B7A")))


def draw_antenna(lm: dict, params: AntennaParams) -> list[StrokeSpec]:
    top_z = lm["top"]
    return [
        StrokeSpec(points=[(-0.16, 0.0, top_z), (-0.22, 0.0, top_z + 0.40)],
                   material="GP.Suit", line_width=8, cyclic=False,
                   fill_color=params.antenna_color),
        StrokeSpec(points=[( 0.16, 0.0, top_z), ( 0.24, 0.0, top_z + 0.36)],
                   material="GP.Suit", line_width=8, cyclic=False,
                   fill_color=params.antenna_color),
    ]


# ── Chest display ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ChestDisplayParams:
    display_color: tuple = (0.0, 1.0, 1.0, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "ChestDisplayParams":
        return cls(display_color=hex_to_rgba(colors.get("display", "#00FFFF")))


def draw_chest_display(lm: dict, params: ChestDisplayParams) -> list[StrokeSpec]:
    neck_z  = lm["neck_bot"]
    disp_cz = neck_z - 0.58
    pts = [
        (-0.20, 0.01, disp_cz + 0.12), ( 0.20, 0.01, disp_cz + 0.12),
        ( 0.20, 0.01, disp_cz - 0.12), (-0.20, 0.01, disp_cz - 0.12),
    ]
    return [StrokeSpec(points=pts, material="GP.Glow", line_width=1, cyclic=True,
                       fill_color=params.display_color)]


# ── Stickers ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class StickersParams:
    glow_color: tuple = (0.0, 1.0, 1.0, 1.0)

    @classmethod
    def resolve(cls, anatomy: dict, colors: dict, overrides: dict = {}) -> "StickersParams":
        return cls(glow_color=hex_to_rgba(colors.get("accent", "#00FFFF")))


def draw_stickers(lm: dict, params: StickersParams) -> list[StrokeSpec]:
    neck_z = lm["neck_bot"]
    specs = []
    positions = [(-0.30, neck_z - 0.30), (0.32, neck_z - 0.45),
                 (-0.28, neck_z - 0.70), (0.26, neck_z - 0.85)]
    for sx, sz in positions:
        d = 0.06
        specs.append(StrokeSpec(
            points=[(sx, 0.02, sz + d), (sx + d, 0.02, sz),
                    (sx, 0.02, sz - d), (sx - d, 0.02, sz)],
            material="GP.Glow", line_width=6, cyclic=True,
            fill_color=params.glow_color,
        ))
    return specs
