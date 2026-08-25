"""Unit tests for semantic browser automation and tools."""

from unittest.mock import MagicMock
import pytest

from aura.browser.controller import BrowserController
from aura.tools.builtins.browser import (
    BrowserClickArgs,
    BrowserClickTool,
    BrowserGetPageInfoArgs,
    BrowserGetPageInfoTool,
    BrowserNavigateArgs,
    BrowserNavigateTool,
    BrowserOpenArgs,
    BrowserOpenTool,
    BrowserPressEnterArgs,
    BrowserPressEnterTool,
    BrowserSearchArgs,
    BrowserSearchTool,
    BrowserTypeArgs,
    BrowserTypeTool,
)


def test_browser_controller_url_validation():
    controller = BrowserController()

    # Valid URLs
    url1, err1 = controller.validate_url("https://www.google.com")
    assert err1 is None
    assert url1 == "https://www.google.com"

    url2, err2 = controller.validate_url("github.com/microsoft")
    assert err2 is None
    assert url2 == "https://github.com/microsoft"

    # Blocked schemes
    url3, err3 = controller.validate_url("file:///C:/Windows/System32/calc.exe")
    assert url3 is None
    assert "blocked" in err3

    url4, err4 = controller.validate_url("javascript:alert(1)")
    assert url4 is None
    assert "blocked" in err4


def test_browser_controller_dangerous_actions():
    controller = BrowserController()
    assert controller.is_dangerous_action("Buy Now") is True
    assert controller.is_dangerous_action("Confirm Payment") is True
    assert controller.is_dangerous_action("Checkout") is True
    assert controller.is_dangerous_action("Search") is False
    assert controller.is_dangerous_action("Next Page") is False


def test_browser_open_tool():
    mock_launcher = MagicMock()
    mock_launcher.open_target.return_value = (
        True,
        "Opened 'Google' (https://www.google.com) in Google Chrome (Personal profile).",
        {"title": "Google", "url": "https://www.google.com", "verified": True, "browser": "chrome", "profile": "personal"},
    )
    tool = BrowserOpenTool(launcher=mock_launcher)

    res = tool.execute(BrowserOpenArgs(url="https://www.google.com"), action_id="act-1")
    assert res.success is True
    assert res.verified is True
    mock_launcher.open_target.assert_called_once_with(
        target="https://www.google.com",
        profile=None,
        browser=None,
        reuse_window=True,
    )


def test_browser_search_tool():
    mock_launcher = MagicMock()
    mock_launcher.open_target.return_value = (
        True,
        "Opened 'Search: Python documentation' in Google Chrome.",
        {"title": "Search Results", "verified": True, "browser": "chrome"},
    )
    tool = BrowserSearchTool(launcher=mock_launcher)

    res = tool.execute(BrowserSearchArgs(query="Python documentation"), action_id="act-2")
    assert res.success is True
    mock_launcher.open_target.assert_called_once_with(
        target="search for Python documentation",
        profile=None,
        browser=None,
        reuse_window=True,
    )


def test_browser_click_tool():
    mock_ctrl = MagicMock()
    mock_ctrl.click_element.return_value = (
        True,
        "Clicked element matching 'Sign in'.",
        {"selector": "Sign in", "page_title": "Sign in"},
    )
    tool = BrowserClickTool(controller=mock_ctrl)

    res = tool.execute(BrowserClickArgs(selector="Sign in", by="text"), action_id="act-3")
    assert res.success is True
    mock_ctrl.click_element.assert_called_once_with("Sign in", by="text", exact=False)
