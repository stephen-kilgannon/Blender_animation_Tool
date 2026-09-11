from unittest.mock import MagicMock, patch


def test_build_shot_collections_links_three_collections_into_scene():
    from pipeline.scene.infrastructure.shot_builder import build_shot_collections
    scene = MagicMock()
    build_shot_collections(scene)
    assert scene.collection.children.link.call_count == 3


def test_build_shot_collections_returns_scene():
    from pipeline.scene.infrastructure.shot_builder import build_shot_collections
    scene = MagicMock()
    result = build_shot_collections(scene)
    assert result is scene


def test_link_asset_calls_wm_link_with_correct_args():
    from pipeline.scene.infrastructure.shot_builder import link_asset
    with patch("pipeline.scene.infrastructure.shot_builder.bpy") as mock_bpy:
        link_asset("starship.blend", "Object", "Ship_Hull")
        mock_bpy.ops.wm.link.assert_called_once_with(
            filepath="starship.blend",
            directory="starship.blend/Object/",
            filename="Ship_Hull",
        )


def test_link_asset_returns_name():
    from pipeline.scene.infrastructure.shot_builder import link_asset
    with patch("pipeline.scene.infrastructure.shot_builder.bpy"):
        result = link_asset("starship.blend", "Object", "Ship_Hull")
    assert result == "Ship_Hull"
