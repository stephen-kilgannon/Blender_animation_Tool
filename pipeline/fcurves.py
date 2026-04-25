import bpy


def insert_keyframes_safe(obj, data_path, frames, interpolation="LINEAR"):
    """
    Insert keyframes by setting scene frame and calling keyframe_insert.

    Evaluates constraints and drivers on each frame — safe but slow for large datasets.
    frames: list of frame numbers (int). The object's current property value at each
    frame is recorded; set the object's values before calling if needed.
    Returns count of frames processed.
    """
    count = 0
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        obj.keyframe_insert(data_path=data_path, frame=frame)
        count += 1
    _set_interpolation(obj, data_path, interpolation)
    return count


def insert_keyframes_bulk(obj, data_path, keyframes, interpolation="LINEAR"):
    """
    Insert keyframes directly into F-Curve arrays. Fast for large datasets.

    NOTE: This function calls fcurve.update() before returning — Blender's renderer outputs static geometry if the cache is not invalidated.
    Skipping fcurve.update() causes the renderer to output static geometry despite
    the presence of keyframe data in the F-Curve arrays.

    keyframes: list of (frame, value) pairs.
    Returns count of keyframes inserted.
    """
    if obj.animation_data is None:
        obj.animation_data_create()
    if obj.animation_data.action is None:
        obj.animation_data.action = bpy.data.actions.new(name=f"{obj.name}Action")
    action = obj.animation_data.action
    fcurve = action.fcurves.find(data_path)
    if fcurve is None:
        fcurve = action.fcurves.new(data_path)
    for frame, value in keyframes:
        kp = fcurve.keyframe_points.insert(frame, value)
        kp.interpolation = interpolation
    fcurve.update()
    return len(keyframes)


def _set_interpolation(obj, data_path, interpolation):
    """Set interpolation mode on all keyframes for data_path in obj's active action."""
    if obj.animation_data and obj.animation_data.action:
        fcurve = obj.animation_data.action.fcurves.find(data_path)
        if fcurve:
            for kp in fcurve.keyframe_points:
                kp.interpolation = interpolation
