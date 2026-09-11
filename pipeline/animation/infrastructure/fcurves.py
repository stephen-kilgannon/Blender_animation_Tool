import bpy


def insert_keyframes_safe(obj, data_path, frames, interpolation="LINEAR"):
    count = 0
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        obj.keyframe_insert(data_path=data_path, frame=frame)
        count += 1
    _set_interpolation(obj, data_path, interpolation)
    return count


def insert_keyframes_bulk(obj, data_path, keyframes, interpolation="LINEAR"):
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
    if obj.animation_data and obj.animation_data.action:
        fcurve = obj.animation_data.action.fcurves.find(data_path)
        if fcurve:
            for kp in fcurve.keyframe_points:
                kp.interpolation = interpolation
