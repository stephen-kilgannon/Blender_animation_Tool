from __future__ import annotations

from pipeline.draw.constants import ROLES, VIEWS

SHADE_SIDES = {"left": -1.0, "right": 1.0}


def shade_role(role: str) -> str:
    shadow = f"{role}.shadow"
    if shadow not in ROLES:
        raise ValueError(
            f"shade needs a {shadow!r} role, which does not exist; roles with a "
            f"shadow are {sorted(r[:-7] for r in ROLES if r.endswith('.shadow'))}"
        )
    return shadow


def check_shade(shade: float, side: str, views) -> None:
    if not 0.0 <= shade <= 0.5:
        raise ValueError(f"shade must be in [0, 0.5], got {shade!r}")
    if side not in SHADE_SIDES:
        raise ValueError(f"shade_side must be one of {sorted(SHADE_SIDES)}, got {side!r}")
    if not isinstance(views, (list, tuple)):
        raise ValueError(f"shade_views must be a list of views, got {views!r}")
    if not views:
        raise ValueError("shade_views is empty")
    unknown = [v for v in views if v not in VIEWS]
    if unknown:
        raise ValueError(f"shade_views has unknown views {unknown}; valid views are {list(VIEWS)}")


def wants_shade(shade: float, views, view: str) -> bool:
    return shade > 0.0 and view in tuple(views)
