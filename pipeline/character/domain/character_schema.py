VALID_BUILDS = {"lean", "athletic", "broad_athletic", "stocky", "heavy", "average"}
VALID_HAIR_STYLES = {"bob", "tousled", "undercut", "buzzcut", "styled", "visor", "none"}
VALID_SILHOUETTES = {"clean_severe", "broad", "lean_hunched", "imposing", "hunched", "relaxed"}
VALID_ACCESSORY_TYPES = {
    "hip_pouch", "laptop_bag", "lanyard", "wallet_chain", "lapel_pin",
    "glasses", "clipboard", "compliance_shield", "tablet", "armor_plating",
    "pitch_device", "id_badge", "coiled_cable",
}
VALID_ATTACH_POINTS = {
    "belt_right", "belt_left", "shoulder_left", "shoulder_right",
    "neck", "face", "chest_left", "chest", "forearm_left",
    "hand_right", "hand_left", "full_body", "cargo_right",
}
VALID_FX_TYPES = {
    "scanning_line", "cage", "shield", "aura",
    "screen_glow", "lapel_glow", "denied_stamp", "terminal_data",
}
VALID_BOT_CLASSES = {"companion", "heavy_mech"}
VALID_LOCOMOTION = {"gyro_single", "tank_quad"}
VALID_DISPLAY_TYPES = {"crt_boxy", "industrial_lock"}
VALID_ANTENNA_STYLES = {"dual_bent", "none"}

_HUMANOID_REQUIRED_GEN = [
    "head_count", "build", "face_scale", "body_template",
    "skin_tone", "hair", "silhouette", "accessories", "signature_fx",
]
_BOT_REQUIRED_GEN = [
    "bot_class", "display_type", "locomotion", "antenna_style",
    "detail_stickers", "signature_fx",
]


def validate_character(name: str, cfg: dict) -> None:
    archetype = cfg.get("archetype")
    if archetype == "humanoid":
        _validate_humanoid(name, cfg)
    elif archetype == "bot":
        _validate_bot(name, cfg)
    else:
        raise ValueError(f"{name}: unknown archetype {archetype!r}")


def _validate_humanoid(name: str, cfg: dict) -> None:
    if "anatomy" in cfg:
        _validate_humanoid_new(name, cfg)
    else:
        _validate_humanoid_legacy(name, cfg)


def _validate_humanoid_new(name: str, cfg: dict) -> None:
    anatomy = cfg.get("anatomy", {})
    build = anatomy.get("build")
    if build is None:
        raise ValueError(f"{name}: anatomy.build is required")
    if build not in VALID_BUILDS:
        raise ValueError(f"{name}: invalid build {build!r}")
    hair = cfg.get("hair", {})
    if hair:
        style = hair.get("style", "none")
        if style not in VALID_HAIR_STYLES:
            raise ValueError(f"{name}: invalid hair style {style!r}")
    skin = cfg.get("skin", {})
    if not skin.get("tone"):
        raise ValueError(f"{name}: skin.tone is required")
    has_look = cfg.get("looks") or cfg.get("look") or cfg.get("costumes")
    if not has_look:
        raise ValueError(f"{name}: costumes block missing or empty")
    for acc in cfg.get("accessories", []):
        if "type" not in acc:
            raise ValueError(f"{name}: accessory missing 'type' key")
        if acc["type"] not in VALID_ACCESSORY_TYPES:
            raise ValueError(f"{name}: invalid accessory type {acc['type']!r}")
        if "attach" not in acc:
            raise ValueError(f"{name}: accessory missing 'attach' key")
        if acc["attach"] not in VALID_ATTACH_POINTS:
            raise ValueError(f"{name}: invalid attach point {acc['attach']!r}")
    for fx in cfg.get("fx", []):
        if "type" not in fx:
            raise ValueError(f"{name}: fx missing 'type' key")
        if fx["type"] not in VALID_FX_TYPES:
            raise ValueError(f"{name}: invalid fx type {fx['type']!r}")


def _validate_humanoid_legacy(name: str, cfg: dict) -> None:
    gen = cfg.get("gen", {})
    for field in _HUMANOID_REQUIRED_GEN:
        if field not in gen:
            raise ValueError(f"{name}: missing required gen field: {field}")
    has_look = cfg.get("looks") or cfg.get("look") or cfg.get("costumes")
    if not has_look:
        raise ValueError(f"{name}: costumes block missing or empty")
    hair = gen["hair"]
    if not isinstance(hair, dict) or "style" not in hair or "color" not in hair:
        raise ValueError(f"{name}: hair must be {{style, color}} dict")
    if hair["style"] not in VALID_HAIR_STYLES:
        raise ValueError(f"{name}: invalid hair style {hair['style']!r}")
    strand_count = hair.get("strand_count")
    if strand_count is not None and (not isinstance(strand_count, int) or strand_count < 1):
        raise ValueError(f"{name}: hair.strand_count must be a positive int")
    highlight_color = hair.get("highlight_color")
    if highlight_color is not None and not isinstance(highlight_color, str):
        raise ValueError(f"{name}: hair.highlight_color must be a hex string or null")
    if gen["build"] not in VALID_BUILDS:
        raise ValueError(f"{name}: invalid build {gen['build']!r}")
    if gen["silhouette"] not in VALID_SILHOUETTES:
        raise ValueError(f"{name}: invalid silhouette {gen['silhouette']!r}")
    for acc in gen.get("accessories", []):
        if "type" not in acc:
            raise ValueError(f"{name}: accessory missing 'type' key")
        if acc["type"] not in VALID_ACCESSORY_TYPES:
            raise ValueError(f"{name}: invalid accessory type {acc['type']!r}")
        if "attach" not in acc:
            raise ValueError(f"{name}: accessory missing 'attach' key")
        if acc["attach"] not in VALID_ATTACH_POINTS:
            raise ValueError(f"{name}: invalid attach point {acc['attach']!r}")
    for fx in gen.get("signature_fx", []):
        if "type" not in fx:
            raise ValueError(f"{name}: signature_fx missing 'type' key")
        if fx["type"] not in VALID_FX_TYPES:
            raise ValueError(f"{name}: invalid fx type {fx['type']!r}")


def _validate_bot(name: str, cfg: dict) -> None:
    gen = cfg.get("gen", {})
    for field in _BOT_REQUIRED_GEN:
        if field not in gen:
            raise ValueError(f"{name}: missing required gen field: {field}")
    if gen["bot_class"] not in VALID_BOT_CLASSES:
        raise ValueError(f"{name}: invalid bot_class {gen['bot_class']!r}")
    if gen["locomotion"] not in VALID_LOCOMOTION:
        raise ValueError(f"{name}: invalid locomotion {gen['locomotion']!r}")
    if gen["display_type"] not in VALID_DISPLAY_TYPES:
        raise ValueError(f"{name}: invalid display_type {gen['display_type']!r}")
    if gen["antenna_style"] not in VALID_ANTENNA_STYLES:
        raise ValueError(f"{name}: invalid antenna_style {gen['antenna_style']!r}")
    for fx in gen.get("signature_fx", []):
        if "type" not in fx:
            raise ValueError(f"{name}: signature_fx missing 'type' key")
        if fx["type"] not in VALID_FX_TYPES:
            raise ValueError(f"{name}: invalid fx type {fx['type']!r}")
    has_look = cfg.get("looks") or cfg.get("look") or cfg.get("costumes")
    if not has_look:
        raise ValueError(f"{name}: looks block missing or empty")
