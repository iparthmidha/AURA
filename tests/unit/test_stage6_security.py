"""Security invariant tests for Stage 6 tools and execution framework."""

import pytest
from aura.tools import create_default_tool_registry
from aura.tools.base import RiskPolicy


def test_no_arbitrary_shell_or_code_tools_registered():
    registry = create_default_tool_registry()
    registered_names = [t.name for t in registry.list_tools()]

    prohibited_substrings = [
        "shell",
        "powershell",
        "cmd",
        "bash",
        "eval",
        "exec",
        "script",
        "python",
        "terminal_run",
    ]

    for name in registered_names:
        for sub in prohibited_substrings:
            assert sub not in name.lower(), f"Prohibited tool name found in registry: {name}"


def test_no_deletion_tools_in_stage6():
    registry = create_default_tool_registry()
    registered_names = [t.name for t in registry.list_tools()]

    prohibited_actions = [
        "delete_file",
        "delete_folder",
        "empty_recycle_bin",
        "remove_file",
        "unlink",
        "rmdir",
    ]

    for action in prohibited_actions:
        assert action not in registered_names, f"Prohibited deletion tool registered: {action}"


def test_confirmation_required_policies():
    registry = create_default_tool_registry()

    confirmation_mandated_tools = [
        "close_application",
        "rename_file_or_folder",
        "move_file_or_folder",
        "confirmation_demo",
    ]

    for tool_name in confirmation_mandated_tools:
        tool = registry.get(tool_name)
        assert tool is not None, f"Expected tool '{tool_name}' not found in registry"
        assert tool.risk_policy == RiskPolicy.CONFIRMATION_REQUIRED, (
            f"Tool '{tool_name}' must require confirmation, got {tool.risk_policy}"
        )


def test_all_tools_generate_valid_gemini_declarations():
    registry = create_default_tool_registry()
    declarations = registry.get_function_declarations()

    assert len(declarations) >= 20, f"Expected >= 20 registered tools, got {len(declarations)}"
    for decl in declarations:
        assert decl.name
        assert decl.description
        assert decl.parameters is not None
        assert decl.parameters.type == "OBJECT"
