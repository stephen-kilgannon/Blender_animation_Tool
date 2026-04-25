def add_driver(target_obj, target_path, source_obj, source_path, expression="var"):
    """
    Add a SCRIPTED expression driver to target_obj[target_path] reading source_obj[source_path].

    The driver variable is named 'var'; expression may reference it directly (e.g. "var * 0.5").
    Returns the bpy.types.Driver object.
    """
    fcurve = target_obj.driver_add(target_path)
    driver = fcurve.driver
    driver.type = "SCRIPTED"
    driver.expression = expression

    var = driver.variables.new()
    var.name = "var"
    var.type = "SINGLE_PROP"
    vt = var.targets[0]
    vt.id = source_obj
    vt.data_path = source_path

    return driver
