from unittest.mock import MagicMock, patch


def test_build_shot_collections_operator_has_correct_bl_idname():
    from pipeline.scene.infrastructure.shot_operators import BuildShotCollectionsOperator
    assert BuildShotCollectionsOperator.bl_idname == "pipeline.build_shot_collections"


def test_build_shot_collections_operator_execute_returns_finished():
    from pipeline.scene.infrastructure.shot_operators import BuildShotCollectionsOperator
    op = BuildShotCollectionsOperator()
    context = MagicMock()
    with patch("pipeline.scene.infrastructure.shot_operators.build_shot_collections"):
        result = op.execute(context)
    assert result == {"FINISHED"}
