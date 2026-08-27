"""Unit tests for KeyboardManager literal Unicode typing, target resolution, and sensitive field protection."""

from unittest.mock import MagicMock, patch
import pytest

from aura.windows.keyboard import KeyboardManager, SAFE_VK_MAP
from aura.windows.apps import ApplicationManager
from aura.windows.resolver import ResolvedApp


def test_type_text_empty_rejected():
    """Verify empty text string is rejected."""
    km = KeyboardManager()
    success, msg, payload = km.type_text("")
    assert success is False
    assert "cannot be empty" in msg


def test_type_text_target_app_resolution_success():
    """Verify target application is resolved and focused before typing."""
    mock_apps = MagicMock()
    app = ResolvedApp(
        name="Notepad",
        canonical_id="notepad",
        command="notepad.exe",
        args=[],
        process_names=["notepad.exe"],
        window_titles=["Notepad"],
    )
    mock_apps.resolver.resolve.return_value = (app, None, [])
    mock_apps.find_windows_for_app.return_value = [12345]
    mock_apps.focus_window.return_value = True

    km = KeyboardManager(app_manager=mock_apps)

    with patch.object(km, "_send_unicode_string", return_value=True) as mock_send:
        with patch.object(km, "is_sensitive_control_focused", return_value=False):
            with patch.object(km, "_verify_text_in_window", return_value=True):
                success, msg, payload = km.type_text("Hello from AURA", target_app="Notepad")

                assert success is True
                assert payload["target_app"] == "Notepad"
                assert payload["verified"] is True
                mock_apps.resolver.resolve.assert_called_with("Notepad")
                mock_apps.find_windows_for_app.assert_called_with(app)
                mock_apps.focus_window.assert_called_with(12345)
                mock_send.assert_called_once_with("Hello from AURA", target_hwnd=12345)


def test_type_text_target_app_not_running():
    """Verify clean structured failure if target app is not running."""
    mock_apps = MagicMock()
    app = ResolvedApp(
        name="Notepad",
        canonical_id="notepad",
        command="notepad.exe",
        args=[],
        process_names=["notepad.exe"],
        window_titles=["Notepad"],
    )
    mock_apps.resolver.resolve.return_value = (app, None, [])
    mock_apps.find_windows_for_app.return_value = []

    km = KeyboardManager(app_manager=mock_apps)
    success, msg, payload = km.type_text("Hello", target_app="Notepad")

    assert success is False
    assert "No open window found" in msg
    assert payload["resolved"] is False


def test_type_text_target_app_focus_failure():
    """Verify clean failure if target app window cannot be foregrounded."""
    mock_apps = MagicMock()
    app = ResolvedApp(
        name="Notepad",
        canonical_id="notepad",
        command="notepad.exe",
        args=[],
        process_names=["notepad.exe"],
        window_titles=["Notepad"],
    )
    mock_apps.resolver.resolve.return_value = (app, None, [])
    mock_apps.find_windows_for_app.return_value = [99999]
    mock_apps.focus_window.return_value = False

    km = KeyboardManager(app_manager=mock_apps)
    success, msg, payload = km.type_text("Hello", target_app="Notepad")

    assert success is False
    assert "Could not bring target application" in msg
    assert payload["foreground"] is False


def test_type_text_literal_special_characters():
    """Verify special characters +^%~{}()[] are transmitted literally via Unicode SendInput without macro expansion."""
    km = KeyboardManager()
    text = "C++ & Python: {key: (value) [100%] + 50^2 ~ test}"

    with patch.object(km, "is_sensitive_control_focused", return_value=False):
        with patch.object(km, "_send_unicode_string", return_value=True) as mock_send:
            with patch("win32gui.GetForegroundWindow", return_value=12345):
                success, msg, payload = km.type_text(text)
                assert success is True
                # Must be called with the exact literal string, untouched
                mock_send.assert_called_once_with(text, target_hwnd=12345)


def test_type_text_unicode_hinglish_hindi():
    """Verify Devanagari Hindi and Hinglish strings are supported literally."""
    km = KeyboardManager()
    hindi_text = "यह AURA का टेस्ट है।"

    with patch.object(km, "is_sensitive_control_focused", return_value=False):
        with patch.object(km, "_send_unicode_string", return_value=True) as mock_send:
            with patch("win32gui.GetForegroundWindow", return_value=12345):
                success, msg, payload = km.type_text(hindi_text)
                assert success is True
                mock_send.assert_called_once_with(hindi_text, target_hwnd=12345)


def test_type_text_sensitive_field_protection():
    """Verify typing is blocked when sensitive password or credential control is focused."""
    km = KeyboardManager()

    with patch("win32gui.GetForegroundWindow", return_value=12345):
        with patch.object(km, "is_sensitive_control_focused", return_value=True):
            with patch.object(km, "_send_unicode_string") as mock_send:
                success, msg, payload = km.type_text("my_secret_password")

                assert success is False
                assert "sensitive password/credential field" in msg
                assert payload.get("protected_field") is True
                mock_send.assert_not_called()


def test_type_text_verification_semantics():
    """Verify verified flag is True only when text is verified, and False when read-back is unavailable."""
    km = KeyboardManager()

    with patch("win32gui.GetForegroundWindow", return_value=12345):
        with patch.object(km, "is_sensitive_control_focused", return_value=False):
            with patch.object(km, "_send_unicode_string", return_value=True):
                # When verified
                with patch.object(km, "_verify_text_in_window", return_value=True):
                    _, _, p1 = km.type_text("Test")
                    assert p1["verified"] is True

                # When read-back unavailable
                with patch.object(km, "_verify_text_in_window", return_value=False):
                    _, _, p2 = km.type_text("Test")
                    assert p2["verified"] is False


def test_press_key_allowlist_and_rejection():
    """Verify only allowlisted navigation keys can be pressed."""
    km = KeyboardManager()

    # Allowlisted keys succeed
    with patch("ctypes.windll.user32.SendInput", return_value=2):
        for key in ("ENTER", "ESCAPE", "TAB", "UP", "DOWN", "LEFT", "RIGHT", "BACKSPACE", "SPACE"):
            success, msg, _ = km.press_key(key)
            assert success is True, f"Expected {key} to be allowed"

    # Arbitrary hotkeys / shortcuts are strictly rejected
    for dangerous in ("Ctrl+C", "Alt+F4", "Win+R", "Ctrl+Alt+Del", "cmd", "exec"):
        success, msg, _ = km.press_key(dangerous)
        assert success is False
        assert "not in the allowlist" in msg


def test_press_key_aliases_and_case_insensitivity():
    """Verify key aliases (esc, return, del, home, end, pgdn) and case-insensitivity work smoothly."""
    km = KeyboardManager()
    with patch("ctypes.windll.user32.SendInput", return_value=2):
        for alias in ("esc", "return", "del", "delete", "home", "end", "back", "pgdn", "page-down", "PAGE_UP", "spacebar", "ins"):
            success, msg, payload = km.press_key(alias)
            assert success is True, f"Expected alias '{alias}' to succeed"
            assert "key" in payload


def test_send_unicode_string_newlines_and_tabs():
    """Verify newlines and tabs generate appropriate virtual key inputs."""
    km = KeyboardManager()
    with patch("ctypes.windll.user32.SendInput", side_effect=lambda n, *args: n) as mock_send:
        # "a\nb\t" -> 'a' (2 inputs), '\n' (2 inputs for VK_RETURN), 'b' (2 inputs), '\t' (2 inputs for VK_TAB)
        res = km._send_unicode_string("a\nb\t")
        assert res is True
        assert mock_send.called
