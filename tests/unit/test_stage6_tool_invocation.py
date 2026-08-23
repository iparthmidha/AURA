"""Automated regression tests for Stage 6 tool invocation, system instruction, and safety boundaries."""

import pytest
from aura.ai.live.config import AURA_SYSTEM_INSTRUCTION
from aura.tools import create_default_tool_registry
from aura.windows.resolver import AppResolver


def test_default_registry_contains_open_application():
    registry = create_default_tool_registry()
    tool = registry.get("open_application")
    assert tool is not None
    assert tool.name == "open_application"


def test_gemini_live_declarations_contain_open_application():
    registry = create_default_tool_registry()
    decls = registry.get_function_declarations()
    decl_names = [d.name for d in decls]
    assert "open_application" in decl_names
    assert "close_application" in decl_names
    assert "find_files" in decl_names
    assert "browser_open" in decl_names


def test_system_instruction_does_not_say_computer_control_unavailable():
    stale_phrases = [
        "not yet enabled",
        "tools are unavailable",
        "decline computer",
        "do not perform computer actions",
        "stage 5 only",
        "will be enabled in an upcoming",
    ]
    lowered_instruction = AURA_SYSTEM_INSTRUCTION.lower()
    for phrase in stale_phrases:
        assert phrase not in lowered_instruction, f"Found stale phrase in system instruction: '{phrase}'"


def test_system_instruction_instructs_gemini_to_call_registered_tools():
    lowered = AURA_SYSTEM_INSTRUCTION.lower()
    assert "registered" in lowered
    assert "call that tool" in lowered or "call" in lowered
    assert "open_application" in lowered


def test_open_application_routes_through_app_resolver():
    resolver = AppResolver()
    app, err, candidates = resolver.resolve("Chrome")
    assert err is None
    assert app is not None
    assert app.name == "Google Chrome"
    assert app.command == "chrome.exe"

    app_np, err_np, _ = resolver.resolve("Notepad")
    assert err_np is None
    assert app_np is not None
    assert app_np.name == "Notepad"


def test_app_resolver_rejects_arbitrary_executable_paths():
    resolver = AppResolver()
    for bad_path in [
        "C:\\Windows\\System32\\cmd.exe",
        "C:\\Windows\\notepad.exe",
        "/bin/sh",
        "powershell.exe",
        "calc.exe; notepad",
    ]:
        app, err, _ = resolver.resolve(bad_path)
        assert app is None
        assert "not permitted" in err or "Unknown application" in err


def test_no_shell_or_code_eval_tools_in_registry():
    registry = create_default_tool_registry()
    names = [t.name for t in registry.list_tools()]
    forbidden = ["shell", "powershell", "cmd", "bash", "eval", "exec", "python_eval"]
    for name in names:
        for f in forbidden:
            assert f not in name.lower(), f"Forbidden tool registered: {name}"
