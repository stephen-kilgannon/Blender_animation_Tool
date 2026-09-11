import bpy
from unittest.mock import MagicMock, patch


def test_mark_asset_calls_asset_mark():
    from pipeline.asset.infrastructure.asset_library import mark_asset
    obj = MagicMock()
    mark_asset(obj)
    obj.asset_mark.assert_called_once()


def test_mark_asset_sets_metadata():
    from pipeline.asset.infrastructure.asset_library import mark_asset
    obj = MagicMock()
    mark_asset(obj, catalog="weapons/guns", description="Plasma rifle", author="TD1")
    assert obj.asset_data.catalog_id == "weapons/guns"
    assert obj.asset_data.description == "Plasma rifle"
    assert obj.asset_data.author == "TD1"


def test_mark_asset_adds_tags():
    from pipeline.asset.infrastructure.asset_library import mark_asset
    obj = MagicMock()
    mark_asset(obj, tags=("sci-fi", "weapon"))
    assert obj.asset_data.tags.new.call_count == 2


def test_clear_asset_calls_asset_clear():
    from pipeline.asset.infrastructure.asset_library import clear_asset
    obj = MagicMock()
    clear_asset(obj)
    obj.asset_clear.assert_called_once()


def test_get_library_paths_returns_name_and_path():
    from pipeline.asset.infrastructure.asset_library import get_library_paths
    lib = MagicMock()
    lib.name = "SciFi Assets"
    lib.path = "/assets/scifi"
    with patch.object(bpy.context.preferences.filepaths, "asset_libraries", [lib]):
        result = get_library_paths()
    assert result == [{"name": "SciFi Assets", "path": "/assets/scifi"}]


def test_list_assets_in_file_returns_asset_tuples():
    from pipeline.asset.infrastructure.asset_library import list_assets_in_file
    data_from = MagicMock()
    data_from.objects = ["Ship_Hull", "Engine_Pod"]
    data_from.materials = []
    data_from.node_groups = []
    data_from.actions = []
    ctx_mgr = MagicMock()
    ctx_mgr.__enter__ = MagicMock(return_value=(data_from, MagicMock()))
    ctx_mgr.__exit__ = MagicMock(return_value=False)
    with patch.object(bpy.data.libraries, "load", return_value=ctx_mgr):
        result = list_assets_in_file("starship.blend")
    assert result == [("objects", "Ship_Hull"), ("objects", "Engine_Pod")]
