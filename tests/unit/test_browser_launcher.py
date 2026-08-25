"""Unit tests for BrowserLauncher, session context, and Edge boundary rules."""

from unittest.mock import MagicMock, patch
import pytest

from aura.browser.launcher import BrowserLauncher
from aura.browser.profiles import ChromeProfileManager
from aura.browser.session_context import BrowserSessionContext


@pytest.fixture
def mock_profile_manager() -> ChromeProfileManager:
    manager = ChromeProfileManager()
    manager._canonical_mapping = {
        "personal": "Profile 2",
        "infinity": "Default",
        "college": "Profile 1",
    }
    return manager


def test_default_browser_and_profile_routing(mock_profile_manager: ChromeProfileManager) -> None:
    """Test that default launch targets Chrome with Personal profile (Profile 2)."""
    launcher = BrowserLauncher(profile_manager=mock_profile_manager)
    launcher._chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    with patch("subprocess.Popen") as mock_popen, patch.object(launcher, "find_matching_browser_window", return_value=None):
        success, msg, payload = launcher.open_target("chatgpt")

        assert success is True
        assert payload["browser"] == "chrome"
        assert payload["profile"] == "personal"
        assert payload["profile_directory"] == "Profile 2"
        assert payload["url"] == "https://chatgpt.com"

        mock_popen.assert_called_once()
        args_called = mock_popen.call_args[0][0]
        assert args_called[0] == r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        assert "--profile-directory=Profile 2" in args_called
        assert "https://chatgpt.com" in args_called


def test_explicit_infinity_profile_routing(mock_profile_manager: ChromeProfileManager) -> None:
    """Test routing to Infinity profile (Default)."""
    launcher = BrowserLauncher(profile_manager=mock_profile_manager)
    launcher._chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    with patch("subprocess.Popen") as mock_popen, patch.object(launcher, "find_matching_browser_window", return_value=None):
        success, msg, payload = launcher.open_target("gmail", profile="infinity")

        assert success is True
        assert payload["profile"] == "infinity"
        assert payload["profile_directory"] == "Default"
        assert payload["url"] == "https://mail.google.com"

        args_called = mock_popen.call_args[0][0]
        assert "--profile-directory=Default" in args_called


def test_explicit_college_profile_routing(mock_profile_manager: ChromeProfileManager) -> None:
    """Test routing to College profile (Profile 1)."""
    launcher = BrowserLauncher(profile_manager=mock_profile_manager)
    launcher._chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    with patch("subprocess.Popen") as mock_popen, patch.object(launcher, "find_matching_browser_window", return_value=None):
        success, msg, payload = launcher.open_target("drive", profile="college")

        assert success is True
        assert payload["profile"] == "college"
        assert payload["profile_directory"] == "Profile 1"
        assert payload["url"] == "https://drive.google.com"

        args_called = mock_popen.call_args[0][0]
        assert "--profile-directory=Profile 1" in args_called


def test_conversational_context_retention(mock_profile_manager: ChromeProfileManager) -> None:
    """Test that subsequent commands retain active profile within TTL."""
    session_ctx = BrowserSessionContext()
    launcher = BrowserLauncher(profile_manager=mock_profile_manager, session_context=session_ctx)
    launcher._chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    with patch("subprocess.Popen"), patch.object(launcher, "find_matching_browser_window", return_value=None):
        # 1. First command targets Infinity explicitly
        launcher.open_target("gmail", profile="infinity")

        # 2. Second command does not specify profile
        success, msg, payload = launcher.open_target("youtube")

        # Should continue using Infinity
        assert payload["profile"] == "infinity"
        assert payload["profile_directory"] == "Default"
        assert payload["profile_source"] == "context"


def test_strict_edge_isolation_no_silent_fallback(mock_profile_manager: ChromeProfileManager) -> None:
    """Test that Edge is only used when explicitly requested, and Chrome failure never falls back to Edge."""
    launcher = BrowserLauncher(profile_manager=mock_profile_manager)
    launcher._edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    launcher._chrome_path = None  # Simulate Chrome missing

    # 1. Regular request without Edge -> Fails honestly, does NOT open Edge silently
    with patch.object(launcher, "_locate_chrome", return_value=None), patch("subprocess.Popen") as mock_popen:
        success, msg, payload = launcher.open_target("chatgpt")
        assert success is False
        assert payload["error"] == "CHROME_NOT_FOUND"
        mock_popen.assert_not_called()

    # 2. Explicit request with Edge -> Opens Edge
    with patch("subprocess.Popen") as mock_popen, patch.object(launcher, "find_matching_browser_window", return_value=None):
        success, msg, payload = launcher.open_target("chatgpt", browser="edge")
        assert success is True
        assert payload["browser"] == "edge"
        mock_popen.assert_called_once()
