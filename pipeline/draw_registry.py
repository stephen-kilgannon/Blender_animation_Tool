from pipeline.stroke_spec import StrokeSpec, GpAdapter
from pipeline.costume_pieces import (
    BlazerParams,        draw_blazer,
    ShirtVParams,        draw_shirt_v,
    LapelParams,         draw_lapels,
    CollarPointsParams,  draw_collar_points,
    TrousersSlimParams,  draw_trousers_slim,
    ShoesHeeledParams,   draw_shoes_heeled,
    CuffsParams,         draw_cuffs,
    ShirtButtonsParams,  draw_shirt_buttons,
    LapelPinParams,      draw_lapel_pin,
    LeatherJacketParams, draw_leather_jacket,
    TshirtParams,        draw_tshirt,
    JeansRippedParams,   draw_jeans_ripped,
    BootsCombatParams,   draw_boots_combat,
    BeltHolsterParams,   draw_belt_holster,
    HoodieParams,        draw_hoodie,
    JeansSlimParams,     draw_jeans_slim,
    ShoesCanvasParams,   draw_shoes_canvas,
    GlassesThickParams,  draw_glasses_thick,
    CargoTrousersParams, draw_cargo_trousers,
    BootsTacticalParams, draw_boots_tactical,
    GlassesWireParams,   draw_glasses_wire,
    TieParams,           draw_tie,
    DressShirtParams,    draw_dress_shirt,
    TrousersWideParams,  draw_trousers_wide,
    ShoesDressParams,    draw_shoes_dress,
)

DRAW_REGISTRY: dict = {
    "blazer":          (BlazerParams,        draw_blazer),
    "shirt_v":         (ShirtVParams,        draw_shirt_v),
    "lapels":          (LapelParams,         draw_lapels),
    "collar_points":   (CollarPointsParams,  draw_collar_points),
    "trousers_slim":   (TrousersSlimParams,  draw_trousers_slim),
    "shoes_heeled":    (ShoesHeeledParams,   draw_shoes_heeled),
    "cuffs":           (CuffsParams,         draw_cuffs),
    "shirt_buttons":   (ShirtButtonsParams,  draw_shirt_buttons),
    "lapel_pin":       (LapelPinParams,      draw_lapel_pin),
    "leather_jacket":  (LeatherJacketParams, draw_leather_jacket),
    "tshirt":          (TshirtParams,        draw_tshirt),
    "jeans_ripped":    (JeansRippedParams,   draw_jeans_ripped),
    "boots_combat":    (BootsCombatParams,   draw_boots_combat),
    "belt_holster":    (BeltHolsterParams,   draw_belt_holster),
    "hoodie":          (HoodieParams,        draw_hoodie),
    "jeans_slim":      (JeansSlimParams,     draw_jeans_slim),
    "shoes_canvas":    (ShoesCanvasParams,   draw_shoes_canvas),
    "glasses_thick":   (GlassesThickParams,  draw_glasses_thick),
    "cargo_trousers":  (CargoTrousersParams, draw_cargo_trousers),
    "boots_tactical":  (BootsTacticalParams, draw_boots_tactical),
    "glasses_wire":    (GlassesWireParams,   draw_glasses_wire),
    "tie":             (TieParams,           draw_tie),
    "dress_shirt":     (DressShirtParams,    draw_dress_shirt),
    "trousers_wide":   (TrousersWideParams,  draw_trousers_wide),
    "shoes_dress":     (ShoesDressParams,    draw_shoes_dress),
}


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
