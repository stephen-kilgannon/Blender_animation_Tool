from pipeline.draw.constants import ROLES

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
    "sclera": "line",
}


def shows_stroke(role: str) -> bool:
    return role in STROKE_ROLES or role in OUTLINE_ROLE or role in OVERLAY_ROLES


def shows_fill(role: str) -> bool:
    return role not in STROKE_ROLES
