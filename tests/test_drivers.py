from unittest.mock import MagicMock


def test_add_driver_calls_driver_add_with_target_path():
    from pipeline.animation.infrastructure.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "location[0]", "var")
    target.driver_add.assert_called_once_with("location[0]")


def test_add_driver_sets_type_to_scripted():
    from pipeline.animation.infrastructure.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "location[0]", "var")
    assert target.driver_add.return_value.driver.type == "SCRIPTED"


def test_add_driver_sets_expression():
    from pipeline.animation.infrastructure.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    expr = "var * 3.14"
    add_driver(target, "location[0]", source, "location[0]", expr)
    assert target.driver_add.return_value.driver.expression == expr


def test_add_driver_creates_variable_with_single_prop_type():
    from pipeline.animation.infrastructure.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "location[0]", "var")
    fcurve = target.driver_add.return_value
    var = fcurve.driver.variables.new.return_value
    assert var.type == "SINGLE_PROP"


def test_add_driver_links_source_id_and_data_path_to_variable_target():
    from pipeline.animation.infrastructure.drivers import add_driver
    target = MagicMock()
    source = MagicMock()
    add_driver(target, "location[0]", source, "rotation_euler[2]", "var")
    fcurve = target.driver_add.return_value
    var_target = fcurve.driver.variables.new.return_value.targets[0]
    assert var_target.id is source
    assert var_target.data_path == "rotation_euler[2]"
