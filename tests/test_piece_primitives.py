import pytest
from pipeline.character.application.anatomy_profiles import resolve_anatomy
from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks
from pipeline.gp.domain.stroke_spec import StrokeSpec


def _base_lm():
    return compute_landmarks(resolve_anatomy({"head_count": 5.5, "gender": "female"}))


def test_draw_blazer_returns_two_panels():
    from pipeline.costume.infrastructure.costume_pieces import draw_blazer, BlazerParams
    lm = _base_lm()
    params = BlazerParams.resolve(resolve_anatomy({"gender": "female"}), {"blazer": "#2A3447"})
    specs = draw_blazer(lm, params)
    assert len(specs) == 4  # 2 jacket panels + 2 gorge lines
    assert all(isinstance(s, StrokeSpec) for s in specs)
    assert all(s.material == "GP.Suit" for s in specs)
    # First 2 specs are jacket panels (cyclic), last 2 are gorge lines (non-cyclic)
    cyclic_specs = [s for s in specs if s.cyclic]
    non_cyclic_specs = [s for s in specs if not s.cyclic]
    assert len(cyclic_specs) == 2  # jacket body panels
    assert len(non_cyclic_specs) == 2  # gorge lines


def test_draw_blazer_no_bpy_import():
    import pipeline.costume.infrastructure.costume_pieces as m
    import inspect
    src = inspect.getsource(m.draw_blazer)
    assert "bpy" not in src


def test_draw_shirt_v_returns_stroke_spec():
    from pipeline.costume.infrastructure.costume_pieces import draw_shirt_v, ShirtVParams
    lm = _base_lm()
    params = ShirtVParams.resolve(resolve_anatomy({}), {"shirt": "#B8D0E4"})
    specs = draw_shirt_v(lm, params)
    assert len(specs) >= 1
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_lapels_returns_two_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_lapels, LapelParams
    lm = _base_lm()
    params = LapelParams.resolve(resolve_anatomy({"gender": "female"}), {"blazer": "#2A3447"})
    specs = draw_lapels(lm, params)
    assert len(specs) == 2


def test_draw_trousers_slim_returns_two_legs():
    from pipeline.costume.infrastructure.costume_pieces import draw_trousers_slim, TrousersSlimParams
    lm = _base_lm()
    params = TrousersSlimParams.resolve(resolve_anatomy({"gender": "female"}), {"trousers": "#2A3447"})
    specs = draw_trousers_slim(lm, params)
    assert len(specs) == 2


def test_draw_shoes_heeled_returns_two_shoes():
    from pipeline.costume.infrastructure.costume_pieces import draw_shoes_heeled, ShoesHeeledParams
    lm = _base_lm()
    params = ShoesHeeledParams.resolve(resolve_anatomy({}), {"shoes": "#1E2535"})
    specs = draw_shoes_heeled(lm, params)
    assert len(specs) == 2


def test_draw_collar_points_returns_two_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_collar_points, CollarPointsParams
    lm = _base_lm()
    params = CollarPointsParams.resolve({}, {"shirt": "#B8D0E4"})
    specs = draw_collar_points(lm, params)
    assert len(specs) == 2


def test_draw_cuffs_returns_two_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_cuffs, CuffsParams
    lm = _base_lm()
    params = CuffsParams.resolve({}, {"shirt": "#B8D0E4"})
    specs = draw_cuffs(lm, params)
    assert len(specs) == 2
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_shirt_buttons_returns_four_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_shirt_buttons, ShirtButtonsParams
    lm = _base_lm()
    params = ShirtButtonsParams.resolve({}, {})
    specs = draw_shirt_buttons(lm, params)
    assert len(specs) == 4
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_lapel_pin_returns_one_spec():
    from pipeline.costume.infrastructure.costume_pieces import draw_lapel_pin, LapelPinParams
    lm = _base_lm()
    params = LapelPinParams.resolve({}, {"accent": "#00FFFF"})
    specs = draw_lapel_pin(lm, params)
    assert len(specs) == 1
    assert specs[0].material == "GP.Glow"


def test_all_office_pieces_registered():
    from pipeline.gp.application.draw_registry import DRAW_REGISTRY
    for key in ("blazer", "shirt_v", "lapels", "collar_points",
                "trousers_slim", "shoes_heeled", "cuffs", "shirt_buttons", "lapel_pin"):
        assert key in DRAW_REGISTRY, f"Missing registry entry: {key!r}"


# ── Trevor pieces ─────────────────────────────────────────────────────────────

def _trevor_lm():
    return compute_landmarks(resolve_anatomy({"head_count": 7.0, "gender": "male",
                                               "face_shape": "square_jaw"}))


def test_draw_leather_jacket_returns_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_leather_jacket, LeatherJacketParams
    lm = _trevor_lm()
    params = LeatherJacketParams.resolve(resolve_anatomy({"gender": "male"}), {"jacket": "#181C14"})
    specs = draw_leather_jacket(lm, params)
    assert len(specs) >= 3
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_tshirt_returns_spec():
    from pipeline.costume.infrastructure.costume_pieces import draw_tshirt, TshirtParams
    lm = _trevor_lm()
    params = TshirtParams.resolve(resolve_anatomy({"gender": "male"}), {"shirt": "#747A6A"})
    specs = draw_tshirt(lm, params)
    assert len(specs) == 1
    assert isinstance(specs[0], StrokeSpec)


def test_draw_jeans_ripped_returns_legs_and_rips():
    from pipeline.costume.infrastructure.costume_pieces import draw_jeans_ripped, JeansRippedParams
    lm = _trevor_lm()
    params = JeansRippedParams.resolve(resolve_anatomy({"gender": "male"}), {"jeans": "#4A5575"})
    specs = draw_jeans_ripped(lm, params)
    assert len(specs) >= 2


def test_draw_boots_combat_returns_two_boots():
    from pipeline.costume.infrastructure.costume_pieces import draw_boots_combat, BootsCombatParams
    lm = _trevor_lm()
    params = BootsCombatParams.resolve(resolve_anatomy({}), {"boots": "#2A2015"})
    specs = draw_boots_combat(lm, params)
    assert len(specs) == 2


def test_draw_belt_holster_returns_belt_and_holster():
    from pipeline.costume.infrastructure.costume_pieces import draw_belt_holster, BeltHolsterParams
    lm = _trevor_lm()
    params = BeltHolsterParams.resolve(resolve_anatomy({}), {})
    specs = draw_belt_holster(lm, params)
    assert len(specs) == 2


def test_all_trevor_pieces_registered():
    from pipeline.gp.application.draw_registry import DRAW_REGISTRY
    for key in ("leather_jacket", "tshirt", "jeans_ripped", "boots_combat", "belt_holster"):
        assert key in DRAW_REGISTRY, f"Missing registry entry: {key!r}"


# ── Neil / Lynx / Auditor pieces ─────────────────────────────────────────────

def _neil_lm():
    return compute_landmarks(resolve_anatomy({"head_count": 6.5, "gender": "male",
                                               "face_shape": "round_soft"}))


def test_draw_hoodie_returns_at_least_three_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_hoodie, HoodieParams
    lm = _neil_lm()
    params = HoodieParams.resolve(resolve_anatomy({"gender": "male"}), {"hoodie": "#454840"})
    specs = draw_hoodie(lm, params)
    assert len(specs) >= 3
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_glasses_thick_returns_two_lenses():
    from pipeline.costume.infrastructure.costume_pieces import draw_glasses_thick, GlassesThickParams
    lm = _neil_lm()
    params = GlassesThickParams.resolve({}, {})
    specs = draw_glasses_thick(lm, params)
    assert len(specs) == 2


def test_draw_glasses_wire_thinner_than_thick():
    from pipeline.costume.infrastructure.costume_pieces import draw_glasses_thick, GlassesThickParams, draw_glasses_wire, GlassesWireParams
    lm = _neil_lm()
    thick_specs = draw_glasses_thick(lm, GlassesThickParams.resolve({}, {}))
    wire_specs  = draw_glasses_wire(lm,  GlassesWireParams.resolve({}, {}))
    assert wire_specs[0].line_width < thick_specs[0].line_width


def test_draw_tie_returns_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_tie, TieParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 6.0, "gender": "male"}))
    params = TieParams.resolve({}, {"tie": "#444444"})
    specs = draw_tie(lm, params)
    assert len(specs) >= 1


def test_draw_cargo_trousers_has_pocket_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_cargo_trousers, CargoTrousersParams
    lm = _neil_lm()
    params = CargoTrousersParams.resolve({}, {})
    specs = draw_cargo_trousers(lm, params)
    assert len(specs) >= 4  # 2 legs + 2 pockets


def test_all_neil_pieces_registered():
    from pipeline.gp.application.draw_registry import DRAW_REGISTRY
    for key in ("hoodie", "jeans_slim", "shoes_canvas", "glasses_thick",
                "cargo_trousers", "boots_tactical", "glasses_wire",
                "tie", "dress_shirt", "trousers_wide", "shoes_dress"):
        assert key in DRAW_REGISTRY, f"Missing registry entry: {key!r}"


# ── Task 10: Corp / field / bot pieces ────────────────────────────────────────

def test_draw_bodysuit_seamless_returns_body_spec():
    from pipeline.costume.infrastructure.costume_pieces import draw_bodysuit_seamless, BodysuitParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 7.5, "build": "heavy"}))
    params = BodysuitParams.resolve({}, {"bodysuit": "#DC143C"})
    specs = draw_bodysuit_seamless(lm, params)
    assert len(specs) >= 1
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_visor_head_returns_spec():
    from pipeline.costume.infrastructure.costume_pieces import draw_visor_head, VisorParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 7.5}))
    params = VisorParams.resolve({}, {"visor": "#1A1A1A"})
    specs = draw_visor_head(lm, params)
    assert len(specs) >= 1
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_field_vest_returns_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_field_vest_sp, FieldVestParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 5.5, "gender": "female"}))
    params = FieldVestParams.resolve(resolve_anatomy({"gender": "female"}), {"vest": "#2A3447"})
    specs = draw_field_vest_sp(lm, params)
    assert len(specs) >= 1
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_belt_glow_returns_specs():
    from pipeline.costume.infrastructure.costume_pieces import draw_belt_glow, BeltGlowParams
    lm = compute_landmarks(resolve_anatomy({}))
    params = BeltGlowParams.resolve({}, {})
    specs = draw_belt_glow(lm, params)
    assert len(specs) >= 1


def test_draw_crt_head_returns_specs():
    from pipeline.costume.infrastructure.bot_pieces import draw_crt_head, CrtHeadParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 5.0}))
    params = CrtHeadParams.resolve({}, {"display": "#00FFFF", "chassis": "#8B8B7A"})
    specs = draw_crt_head(lm, params)
    assert len(specs) >= 2
    assert all(isinstance(s, StrokeSpec) for s in specs)


def test_draw_box_torso_returns_body_plus_panels():
    from pipeline.costume.infrastructure.bot_pieces import draw_box_torso, BoxTorsoParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 5.0}))
    params = BoxTorsoParams.resolve({}, {"chassis": "#8B8B7A"})
    specs = draw_box_torso(lm, params)
    assert len(specs) >= 3


def test_draw_wheel_base_returns_one_circle():
    from pipeline.costume.infrastructure.bot_pieces import draw_wheel_base, WheelBaseParams
    lm = compute_landmarks(resolve_anatomy({"head_count": 5.0}))
    params = WheelBaseParams.resolve({}, {})
    specs = draw_wheel_base(lm, params)
    assert len(specs) == 1


def test_all_corp_bot_pieces_registered():
    from pipeline.gp.application.draw_registry import DRAW_REGISTRY
    for key in ("bodysuit_seamless", "visor_head", "field_vest",
                "shirt_collar", "belt_glow",
                "crt_head", "box_torso", "claw_arms", "wheel_base",
                "antenna", "chest_display", "stickers"):
        assert key in DRAW_REGISTRY, f"Missing registry entry: {key!r}"
