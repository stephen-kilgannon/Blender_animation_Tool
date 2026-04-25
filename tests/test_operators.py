from unittest.mock import MagicMock


def test_operator_has_non_empty_bl_idname():
    from pipeline.operators import PipelineModalOperator
    assert isinstance(PipelineModalOperator.bl_idname, str)
    assert len(PipelineModalOperator.bl_idname) > 0


def test_operator_has_non_empty_bl_label():
    from pipeline.operators import PipelineModalOperator
    assert isinstance(PipelineModalOperator.bl_label, str)
    assert len(PipelineModalOperator.bl_label) > 0


def test_operator_has_bl_options_set():
    from pipeline.operators import PipelineModalOperator
    assert isinstance(PipelineModalOperator.bl_options, (set, frozenset))


def test_invoke_registers_modal_handler_and_returns_running_modal():
    from pipeline.operators import PipelineModalOperator
    op = PipelineModalOperator()
    context = MagicMock()
    event = MagicMock()
    result = op.invoke(context, event)
    context.window_manager.modal_handler_add.assert_called_once_with(op)
    assert result == {"RUNNING_MODAL"}


def test_modal_returns_pass_through_for_non_escape_event():
    from pipeline.operators import PipelineModalOperator
    op = PipelineModalOperator()
    context = MagicMock()
    event = MagicMock()
    event.type = "MOUSEMOVE"
    result = op.modal(context, event)
    assert result == {"PASS_THROUGH"}


def test_modal_returns_cancelled_on_escape():
    from pipeline.operators import PipelineModalOperator
    op = PipelineModalOperator()
    context = MagicMock()
    event = MagicMock()
    event.type = "ESC"
    result = op.modal(context, event)
    assert result == {"CANCELLED"}
