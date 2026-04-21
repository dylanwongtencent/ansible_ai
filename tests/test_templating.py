from ansible_ai_fabric.templating import render_value, truthy


def test_render_value_pure_expression():
    context = {"inputs": {"items": [1, 2, 3]}}
    assert render_value("{{ inputs.items }}", context) == [1, 2, 3]


def test_truthy_values():
    assert truthy(True) is True
    assert truthy("true") is True
    assert truthy("false") is False
    assert truthy(0) is False
