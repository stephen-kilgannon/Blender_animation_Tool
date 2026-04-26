import gazu


def connect(host, email, password):
    """
    Authenticate with a Kitsu server. Returns the logged-in user dict.

    Must be called before any other kitsu function in a session.
    """
    gazu.client.set_host(host)
    return gazu.log_in(email, password)


def get_shots(project_id):
    """Return all shots for project_id as a list of shot dicts."""
    return gazu.shot.all_shots_for_project(project_id)


def update_task_status(task_id, status_name):
    """
    Set task task_id to the named status.

    Looks up the status UUID by name first — Kitsu requires the UUID in the
    update payload, not the human-readable name.
    Returns the updated task dict.
    """
    status = gazu.task.get_task_status_by_name(status_name)
    return gazu.task.update_task(task_id, {"task_status_id": status["id"]})
