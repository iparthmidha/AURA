"""Unit tests for Windows desktop application, window inspection, and input tools."""

from unittest.mock import MagicMock
import pytest

from aura.tools.base import RiskPolicy, ToolCategory
from aura.tools.builtins.windows_app import (
    CloseAppArgs,
    CloseApplicationTool,
    FocusAppArgs,
    FocusApplicationTool,
    OpenAppArgs,
    OpenApplicationTool,
)
from aura.tools.builtins.windows_win import (
    GetActiveWindowArgs,
    GetActiveWindowTool,
    ListWindowsArgs,
    ListOpenWindowsTool,
    PressKeyArgs,
    PressKeyTool,
    TypeTextArgs,
    TypeTextTool,
)


def test_open_app_tool_metadata():
    tool = OpenApplicationTool()
    assert tool.name == "open_application"
    assert tool.category == ToolCategory.READ
    assert tool.risk_policy == RiskPolicy.DIRECT_SAFE
    assert tool.requires_unlocked is True


def test_open_app_tool_execution():
    mock_mgr = MagicMock()
    mock_mgr.open_app.return_value = (True, "Successfully launched Notepad.", {"launched": True})
    tool = OpenApplicationTool(manager=mock_mgr)

    res = tool.execute(OpenAppArgs(app_name="notepad"), action_id="act-1")
    assert res.success is True
    assert res.verified is True
    assert "Notepad" in res.user_message


def test_close_app_tool_risk_policy():
    tool = CloseApplicationTool()
    assert tool.name == "close_application"
    assert tool.category == ToolCategory.DESTRUCTIVE
    assert tool.risk_policy == RiskPolicy.CONFIRMATION_REQUIRED


def test_list_open_windows_tool():
    mock_mgr = MagicMock()
    mock_mgr.list_open_windows.return_value = [
        {"hwnd": 1234, "title": "Chrome", "process_name": "chrome.exe", "is_active": True}
    ]
    tool = ListOpenWindowsTool(manager=mock_mgr)

    res = tool.execute(ListWindowsArgs(include_minimized=True), action_id="act-2")
    assert res.success is True
    assert res.payload["count"] == 1


def test_get_active_window_tool():
    mock_mgr = MagicMock()
    mock_mgr.get_active_window.return_value = {
        "active": True,
        "title": "Visual Studio Code",
        "process_name": "Code.exe",
        "hwnd": 999,
    }
    tool = GetActiveWindowTool(manager=mock_mgr)

    res = tool.execute(GetActiveWindowArgs(), action_id="act-3")
    assert res.success is True
    assert "Visual Studio Code" in res.user_message


def test_type_text_tool():
    mock_mgr = MagicMock()
    mock_mgr.type_text.return_value = (True, "Typed 5 characters.", {"length": 5})
    tool = TypeTextTool(manager=mock_mgr)

    res = tool.execute(TypeTextArgs(text="hello"), action_id="act-4")
    assert res.success is True
    mock_mgr.type_text.assert_called_once_with("hello", target_app=None)


def test_press_key_tool_allowlist():
    mock_mgr = MagicMock()
    mock_mgr.press_key.return_value = (True, "Pressed key 'ENTER'.", {"key": "ENTER"})
    tool = PressKeyTool(manager=mock_mgr)

    res = tool.execute(PressKeyArgs(key="ENTER"), action_id="act-5")
    assert res.success is True
    mock_mgr.press_key.assert_called_once_with("ENTER")

    # Lowercase & alias support
    res2 = tool.execute(PressKeyArgs(key="esc"), action_id="act-6")
    assert res2.success is True
    mock_mgr.press_key.assert_called_with("esc")
