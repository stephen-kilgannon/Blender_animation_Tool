def resolve_anatomy(gen: dict) -> dict:
    params = dict(gen.get("anatomy", {}))
    params.setdefault("head_count", gen.get("head_count", 5.0))
    return params
