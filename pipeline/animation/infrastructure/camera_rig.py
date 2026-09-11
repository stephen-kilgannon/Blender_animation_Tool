def build_camera_rig(camera, curve, offset=0.0, follow_influence=1.0):
    constraint = camera.constraints.new("FOLLOW_PATH")
    constraint.target = curve
    constraint.offset = offset
    constraint.influence = follow_influence
    return constraint


def add_damped_track(camera, target, influence=1.0):
    constraint = camera.constraints.new("DAMPED_TRACK")
    constraint.target = target
    constraint.influence = influence
    return constraint


def add_dolly_zoom(camera, start_frame, end_frame, start_focal, end_focal):
    camera.data.lens = start_focal
    camera.data.keyframe_insert(data_path="lens", frame=start_frame)
    camera.data.lens = end_focal
    camera.data.keyframe_insert(data_path="lens", frame=end_frame)
    return 2
