from __future__ import annotations


def gated(part: dict, cfg: dict) -> dict | None:
    gate = part.get("enabled_by")
    if gate is None:
        return part
    cur = cfg
    for key in gate.split("."):
        if not isinstance(cur, dict) or key not in cur:
            return None
        cur = cur[key]
    if isinstance(cur, bool) or not isinstance(cur, (int, float)) or cur <= 0:
        return None
    return {k: v for k, v in part.items() if k != "enabled_by"}
