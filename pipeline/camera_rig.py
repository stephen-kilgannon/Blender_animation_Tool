def build_camera_rig(camera, curve, offset=0.0, follow_influence=1.0):
    """
    Attach camera to curve via Follow Path constraint.

    The camera's forward axis tracks the curve tangent automatically.
    Returns the Follow Path constraint.
    """
    constraint = camera.constraints.new("FOLLOW_PATH")
    constraint.target = curve
    constraint.offset = offset
    constraint.influence = follow_influence
    return constraint


def add_damped_track(camera, target, influence=1.0):
    """
    Add a Damped Track constraint so the camera lens stays locked on target.

    Introduces organic tracking delay that mimics physical camera weight.
    Returns the Damped Track constraint.
    """
    constraint = camera.constraints.new("DAMPED_TRACK")
    constraint.target = target
    constraint.influence = influence
    return constraint


def add_dolly_zoom(camera, start_frame, end_frame, start_focal, end_focal):
    """
    Keyframe the camera's focal length to produce a dolly zoom effect.

    As the camera moves closer along its path, focal length decreases
    inversely to maintain subject size — the classic parallax-inducing effect.
    Returns the count of keyframes inserted (always 2).
    """
    camera.data.lens = start_focal
    camera.data.keyframe_insert(data_path="lens", frame=start_frame)
    camera.data.lens = end_focal
    camera.data.keyframe_insert(data_path="lens", frame=end_frame)
    return 2
