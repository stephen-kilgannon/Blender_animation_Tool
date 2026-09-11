from unittest.mock import patch


def test_connect_sets_host():
    from pipeline.scene.infrastructure.kitsu import connect
    with patch("pipeline.scene.infrastructure.kitsu.gazu") as mock_gazu:
        connect("http://kitsu.studio", "td@studio.com", "secret")
        mock_gazu.client.set_host.assert_called_once_with("http://kitsu.studio")


def test_connect_returns_login_result():
    from pipeline.scene.infrastructure.kitsu import connect
    with patch("pipeline.scene.infrastructure.kitsu.gazu") as mock_gazu:
        mock_gazu.log_in.return_value = {"login": True}
        result = connect("http://kitsu.studio", "td@studio.com", "secret")
        assert result == {"login": True}


def test_get_shots_returns_all_shots_for_project():
    from pipeline.scene.infrastructure.kitsu import get_shots
    with patch("pipeline.scene.infrastructure.kitsu.gazu") as mock_gazu:
        mock_gazu.shot.all_shots_for_project.return_value = [{"name": "sh010"}]
        result = get_shots("project-uuid")
        mock_gazu.shot.all_shots_for_project.assert_called_once_with("project-uuid")
        assert result == [{"name": "sh010"}]


def test_update_task_status_passes_status_id_to_update_task():
    from pipeline.scene.infrastructure.kitsu import update_task_status
    with patch("pipeline.scene.infrastructure.kitsu.gazu") as mock_gazu:
        mock_gazu.task.get_task_status_by_name.return_value = {"id": "status-uuid"}
        update_task_status("task-uuid", "Done")
        mock_gazu.task.update_task.assert_called_once_with(
            "task-uuid", {"task_status_id": "status-uuid"}
        )
