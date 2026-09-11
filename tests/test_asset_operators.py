from unittest.mock import MagicMock, patch


def test_mark_asset_operator_has_correct_bl_idname():
    from pipeline.asset.infrastructure.asset_operators import MarkAssetOperator
    assert MarkAssetOperator.bl_idname == "pipeline.mark_asset"


def test_mark_asset_operator_cancels_if_no_active_object():
    from pipeline.asset.infrastructure.asset_operators import MarkAssetOperator
    op = MarkAssetOperator()
    op.catalog = ""
    op.description = ""
    op.author = ""
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}


def test_clear_asset_operator_has_correct_bl_idname():
    from pipeline.asset.infrastructure.asset_operators import ClearAssetOperator
    assert ClearAssetOperator.bl_idname == "pipeline.clear_asset"


def test_clear_asset_operator_cancels_if_no_active_object():
    from pipeline.asset.infrastructure.asset_operators import ClearAssetOperator
    op = ClearAssetOperator()
    context = MagicMock()
    context.active_object = None
    result = op.execute(context)
    assert result == {"CANCELLED"}
