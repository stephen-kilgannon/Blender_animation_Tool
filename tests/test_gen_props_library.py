import pytest


def test_all_new_prop_types_registered():
    from pipeline.asset.infrastructure.gen_props_library import PROPS
    required = {
        "hip_pouch", "laptop_bag", "lanyard", "wallet_chain", "lapel_pin",
        "glasses", "clipboard", "compliance_shield", "tablet",
        "armor_plating", "pitch_device", "id_badge", "coiled_cable",
    }
    missing = required - set(PROPS.keys())
    assert not missing, f"Missing props: {missing}"


def test_hip_pouch_has_fill():
    from pipeline.asset.infrastructure.gen_props_library import PROPS
    assert "fill" in PROPS["hip_pouch"]


def test_compliance_shield_has_fill():
    from pipeline.asset.infrastructure.gen_props_library import PROPS
    assert "fill" in PROPS["compliance_shield"]
