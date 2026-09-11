import bpy


def get_evaluated_object(obj, depsgraph=None):
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    return obj.evaluated_get(depsgraph)


def with_evaluated_mesh(obj, callback):
    """
    Evaluate obj's modifiers into a temporary mesh, pass it to callback,
    then unconditionally free the mesh — even if callback raises.
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = obj.evaluated_get(depsgraph)
    mesh = obj_eval.to_mesh()
    try:
        return callback(obj_eval, mesh)
    finally:
        obj_eval.to_mesh_clear()
