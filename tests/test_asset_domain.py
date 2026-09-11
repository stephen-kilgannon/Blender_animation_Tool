from pipeline.asset.domain.types import AssetSpec


def test_asset_spec():
    spec = AssetSpec(name="hair_bob", category="hair")
    assert spec.category == "hair"
