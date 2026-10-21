from __future__ import annotations
import re

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.engine import build_paths
from pipeline.draw.face import apply_emotion, face_anchors, feature_scale, resolve_emotion
from pipeline.draw.occlusion import occlude
from pipeline.draw.projection import project
from pipeline.draw.skeleton import solve_skeleton

# a turnaround frame draws the resting face, so its face landmarks are this emotion's
RESTING_EMOTION = "Neutral"
ANCHOR_VIEWS = ("front",)
PICKS = ("min_u", "max_u", "min_v", "max_v", "centroid")
# lo + 1.0 * (hi - lo) can round below hi, which would drop the extreme point from a band
_FRACTION_EPS = 1e-9


# same semantics as pipeline.qa.measure.vocabulary.source_matches, which pipeline.draw may not import
def source_matches(pattern: str, source: str) -> bool:
    target = source if "#" in pattern else source.split("#", 1)[0]
    regex = ".*".join(re.escape(piece) for piece in pattern.split("*"))
    return re.fullmatch(regex, target) is not None


def _eps(span: float) -> float:
    return _FRACTION_EPS * max(1.0, abs(span))


def _within(value: float, lo: float, hi: float, frac) -> bool:
    span = hi - lo
    eps = _eps(span)
    return lo + frac[0] * span - eps <= value <= lo + frac[1] * span + eps


def _centroid(pts: list) -> tuple:
    return (sum(u for u, _ in pts) / len(pts), sum(v for _, v in pts) / len(pts))


def part_point(paths: list, derive: dict, view: str) -> tuple | None:
    pick = derive["pick"]
    if pick not in PICKS:
        raise ValueError(f"unknown pick {pick!r}; valid picks are {list(PICKS)}")
    globs = derive["part"] if isinstance(derive["part"], list) else [derive["part"]]
    pts = [project(p, view)[:2] for path in paths
           if any(source_matches(g, path.source) for g in globs) for p in path.points]
    if not pts:
        return None
    us, vs = [u for u, _ in pts], [v for _, v in pts]
    if "band" in derive:
        pts = [p for p in pts if _within(p[1], min(vs), max(vs), derive["band"])]
    if "across" in derive:
        pts = [p for p in pts if _within(p[0], min(us), max(us), derive["across"])]
    if not pts:
        return None
    if pick == "centroid":
        return _centroid(pts)
    # path order must not choose among points tied at the extreme (a flat sole's ground)
    axis = 0 if pick.endswith("_u") else 1
    values = [p[axis] for p in pts]
    extreme = min(values) if pick.startswith("min") else max(values)
    eps = _eps(max(values) - min(values))
    return _centroid([p for p in pts if abs(p[axis] - extreme) <= eps])


def _skeleton(cfg: dict, registry_dir: str):
    anatomy = resolve_anatomy(load_anatomy(cfg.get("archetype", "humanoid"), registry_dir),
                              cfg.get("anatomy", {}))
    return solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})


def _anchors(cfg: dict, skeleton, emotion: str) -> dict:
    if "emotions" not in cfg:
        return {}
    face = cfg["face"]
    resolved = resolve_emotion(face, cfg["emotions"], emotion)
    return apply_emotion(face_anchors(skeleton, face), resolved, feature_scale(skeleton, face))


def _derivation(name: str, entry: dict, view: str) -> dict | None:
    if "derive_by_view" in entry:
        return entry["derive_by_view"].get(view)
    if "derive" in entry:
        return entry["derive"]
    raise ValueError(f"landmark {name!r} has neither 'derive' nor 'derive_by_view'")


def build_landmarks(cfg: dict, look: str, view: str, landmarks: dict,
                    registry_dir: str = "registry",
                    emotion: str | None = None) -> dict:
    if emotion is not None and "emotions" not in cfg:
        raise KeyError(f"character has no 'emotions' block, so emotion {emotion!r} has no landmarks")
    face_emotion = RESTING_EMOTION if emotion is None else emotion
    skeleton = _skeleton(cfg, registry_dir)
    anchors = _anchors(cfg, skeleton, face_emotion)
    # body and face are composited apart (assemble_characters), so each is occluded alone
    paths = occlude(build_paths(cfg, look, view, registry_dir), view)
    if "emotions" in cfg:
        paths = paths + occlude(build_paths(cfg, look, view, registry_dir, emotion=face_emotion), view)

    out = {}
    for name, entry in landmarks.items():
        if view not in entry["views"]:
            continue
        derive = _derivation(name, entry, view)
        if derive is None:
            continue
        if "joint" in derive:
            point = project(skeleton[derive["joint"]].pos, view)[:2]
        elif "anchor" in derive:
            if view not in ANCHOR_VIEWS:
                raise ValueError(f"landmark {name!r} derives anchor {derive['anchor']!r} in view {view!r}; "
                                 f"anchors are not fitted to the skull outside {list(ANCHOR_VIEWS)}")
            if not anchors:
                continue
            if derive["anchor"] not in anchors:
                raise KeyError(f"landmark {name!r} names anchor {derive['anchor']!r}; "
                               f"anchors are {sorted(anchors)}")
            point = project(anchors[derive["anchor"]], view)[:2]
        elif "part" in derive:
            point = part_point(paths, derive, view)
            if point is None:
                continue
        else:
            raise ValueError(f"landmark {name!r} derivation {derive} names no joint, anchor or part")
        out[name] = point
    return out
