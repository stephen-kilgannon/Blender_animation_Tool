from __future__ import annotations
import math
from dataclasses import dataclass

import numpy as np

from pipeline.draw.types import Vec3
from pipeline.qa.measure.manifest import AZIMUTH

CONSISTENCY_SCALE = 0.02
RANK_TOL = 1e-6
AXIS_TOL = 1e-9


@dataclass
class Reconstruction:
    targets: dict
    consistency: dict
    prior_axes: dict
    weights: dict


def _azimuth(view) -> float:
    if isinstance(view, str):
        return AZIMUTH[view]
    return math.radians(view["angle"])


def _solve(name, rows, prior):
    a = np.array([[math.cos(az), math.sin(az)] for az, _, _ in rows])
    u = np.array([u for _, u, _ in rows])
    v = np.array([v for _, _, v in rows])
    z = float(v.mean())
    if np.linalg.matrix_rank(a, tol=RANK_TOL) == 2:
        x, y = np.linalg.lstsq(a, u, rcond=None)[0]
        axes = []
    else:
        if prior is None:
            raise ValueError(f"landmark {name!r} is seen along one direction only and has no prior")
        x, y = np.linalg.lstsq(a, u, rcond=None)[0]
        c, s = a[0]
        d = np.array([-s, c])
        depth = d[0] * prior.x + d[1] * prior.y
        x, y = x + depth * d[0], y + depth * d[1]
        if abs(d[0]) < AXIS_TOL:
            axes = ["y"]
        elif abs(d[1]) < AXIS_TOL:
            axes = ["x"]
        else:
            axes = ["x", "y"]
    residuals = np.concatenate([a @ np.array([x, y]) - u, v - z])
    rms = float(math.sqrt(float(np.mean(residuals ** 2))))
    return (float(x), float(y), z), rms, axes


def _gather(equations, prior):
    targets, consistency, prior_axes, weights = {}, {}, {}, {}
    for name, rows in equations.items():
        target, rms, axes = _solve(name, rows, (prior or {}).get(name))
        targets[name] = target
        consistency[name] = rms
        prior_axes[name] = axes
        weights[name] = 1.0 / (1.0 + (rms / CONSISTENCY_SCALE) ** 2)
    return Reconstruction(targets, consistency, prior_axes, weights)


def reconstruct(look_units: list, prior: dict) -> Reconstruction:
    equations: dict = {}
    for unit, points in look_units:
        if unit.projection != "orthographic":
            continue
        az = _azimuth(unit.view)
        for name, (u, v) in points.items():
            equations.setdefault(name, []).append((az, u, v))
    return _gather(equations, prior)


def prior_from_views(points_by_view: dict) -> dict:
    equations: dict = {}
    for view, points in points_by_view.items():
        az = _azimuth(view)
        for name, (u, v) in points.items():
            equations.setdefault(name, []).append((az, u, v))
    rec = _gather(equations, None)
    return {name: Vec3(*t) for name, t in rec.targets.items()}


def predict(reconstruction: Reconstruction, view) -> dict:
    az = _azimuth(view)
    c, s = math.cos(az), math.sin(az)
    return {name: (x * c + y * s, z) for name, (x, y, z) in reconstruction.targets.items()}
