"""Unit tests for built-in demonstration tools in Stage 5."""

import pytest
from aura.tools.builtins.status import AuraStatusTool, AuraStatusArgs
from aura.tools.builtins.calculate import CalculateTool, CalculateArgs
from aura.tools.builtins.demo import ConfirmationDemoTool, ConfirmationDemoArgs


def test_aura_status_tool():
    tool = AuraStatusTool()
    res = tool.execute(AuraStatusArgs(), "act_1")
    assert res.success is True
    assert res.verified is True
    assert res.payload.get("version") == "0.1.0"
    assert "AURA is running" in res.user_message


def test_calculate_tool_operations():
    tool = CalculateTool()

    # Add
    res = tool.execute(CalculateArgs(operation="add", a=10, b=5), "act_add")
    assert res.success is True
    assert res.payload.get("result") == 15.0

    # Subtract
    res = tool.execute(CalculateArgs(operation="subtract", a=10, b=5), "act_sub")
    assert res.success is True
    assert res.payload.get("result") == 5.0

    # Multiply
    res = tool.execute(CalculateArgs(operation="multiply", a=7, b=6), "act_mul")
    assert res.success is True
    assert res.payload.get("result") == 42.0

    # Divide
    res = tool.execute(CalculateArgs(operation="divide", a=20, b=4), "act_div")
    assert res.success is True
    assert res.payload.get("result") == 5.0

    # Divide by zero
    res = tool.execute(CalculateArgs(operation="divide", a=10, b=0), "act_div0")
    assert res.success is False
    assert res.error_code == "DIVISION_BY_ZERO"


def test_confirmation_demo_tool():
    tool = ConfirmationDemoTool()
    summary = tool.get_action_summary(ConfirmationDemoArgs(message="Test Hello"))
    assert "Test Hello" in summary

    res = tool.execute(ConfirmationDemoArgs(message="Test Hello"), "act_demo")
    assert res.success is True
    assert res.verified is True
    assert res.payload.get("confirmed_message") == "Test Hello"
