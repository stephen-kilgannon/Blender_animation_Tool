from __future__ import annotations


def block_number(block: dict, path: str, block_name: str, owner: str) -> float:
    cur = block
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            raise KeyError(
                f"{owner} reads {block_name}.{path}, which does not exist"
            )
        cur = cur[key]
    if isinstance(cur, bool) or not isinstance(cur, (int, float)):
        raise KeyError(
            f"{owner} reads {block_name}.{path}, which is {cur!r}, not a number"
        )
    return float(cur)


def scale_factor(block: dict, paths, block_name: str, owner: str) -> float:
    if isinstance(paths, str):
        paths = [paths]
    factor = 1.0
    for path in paths:
        factor *= block_number(block, path, block_name, owner)
    return factor
