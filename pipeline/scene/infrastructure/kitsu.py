# gazu is not bundled in wheels/; Kitsu integration is Phase 4 and unreachable until
# the wheel is added to both wheels/ and blender_manifest.toml.
import gazu


def connect(host, email, password):
    gazu.client.set_host(host)
    return gazu.log_in(email, password)


def get_shots(project_id):
    return gazu.shot.all_shots_for_project(project_id)


def update_task_status(task_id, status_name):
    status = gazu.task.get_task_status_by_name(status_name)
    return gazu.task.update_task(task_id, {"task_status_id": status["id"]})
