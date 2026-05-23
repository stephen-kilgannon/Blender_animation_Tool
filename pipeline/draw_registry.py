from pipeline.stroke_spec import StrokeSpec, GpAdapter

# Populated by later tasks as pieces are implemented.
# Each entry: "piece_name": (ParamClass, draw_fn)
DRAW_REGISTRY: dict = {}


def draw_look(frame, lm: dict, anatomy: dict, look: dict, gp_data) -> None:
    adapter = GpAdapter()
    colors  = look.get("colors", {})

    for entry in look.get("pieces", []):
        if isinstance(entry, str):
            piece_name, piece_params = entry, {}
        else:
            piece_name   = entry["type"]
            piece_params = entry.get("params", {})

        if piece_name not in DRAW_REGISTRY:
            print(f"[draw_registry] Unknown piece: {piece_name!r} — skipped")
            continue

        param_class, draw_fn = DRAW_REGISTRY[piece_name]
        resolved = param_class.resolve(anatomy, colors, piece_params)
        specs    = draw_fn(lm, resolved)
        adapter.apply(frame, specs, gp_data)
