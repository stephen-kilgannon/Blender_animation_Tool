from __future__ import annotations

from pipeline.draw.constants import ROLES

BASE_ROLES = ("skin", "hair", "suit", "shirt", "accent", "glow", "line", "line.warm", "iris", "lip")
DERIVED_SUFFIXES = (".shadow", ".hi")
# a character whose trousers match its suit need not declare them
OPTIONAL_ROLES = {"trousers": "suit", "sclera": "shirt"}

_SHIFTS = {".shadow": "shadow_shift", ".hi": "highlight_shift"}


def shift_hex(hex_str: str, amount: float) -> str:
    if not hex_str.startswith("#") or len(hex_str) != 7:
        raise ValueError(f"expected a #rrggbb colour, got {hex_str!r}")
    out = []
    for i in (1, 3, 5):
        c = int(hex_str[i:i + 2], 16)
        c = c + (255 - c) * amount if amount > 0 else c * (1.0 + amount)
        out.append(max(0, min(255, int(round(c)))))
    return "#{:02X}{:02X}{:02X}".format(*out)


# an emotion's glow strength: 1 is the palette colour, 0 black, 2 white
def glow_hex(hex_str: str, factor: float) -> str:
    return shift_hex(hex_str, factor - 1.0)


def build_palette(palette: dict, style: dict) -> dict:
    missing = [r for r in BASE_ROLES if r not in palette]
    if missing:
        raise KeyError(f"palette is missing required roles: {missing}")

    out = {role: palette[role] for role in BASE_ROLES}
    for role, fallback in OPTIONAL_ROLES.items():
        out[role] = palette.get(role, out[fallback])
    for role in ROLES:
        if role in out:
            continue
        if role in palette:
            out[role] = palette[role]
            continue
        for suffix in DERIVED_SUFFIXES:
            if role.endswith(suffix):
                base = role[: -len(suffix)]
                if base in out:
                    out[role] = shift_hex(out[base], float(style[_SHIFTS[suffix]]))
                break
    unresolved = sorted(ROLES - set(out))
    if unresolved:
        raise KeyError(f"palette could not resolve roles: {unresolved}")
    return out


def resolve_role(resolved: dict, role: str) -> str:
    try:
        return resolved[role]
    except KeyError:
        raise KeyError(
            f"unresolved material role {role!r}; resolved roles are {sorted(resolved)}"
        ) from None
