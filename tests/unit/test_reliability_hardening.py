"""Unit tests for AURA Reliability Hardening: deterministic focus, typing verification, browser post-action validation, and thread-safe QTimer control."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from aura.windows.apps import ApplicationManager
from aura.windows.keyboard import KeyboardManager
from aura.windows.resolver import ResolvedApp
from aura.browser.controller import BrowserController
from aura.core.state import AuraState, StateEngine
from aura.ui.controller import AuraUIController


# --- 1. Window Focus & Precondition Hardening Tests ---

def test_focus_window_immediate_success():
    """Verify focus_window returns True when target HWND is immediately foreground."""
    app_mgr = ApplicationManager()
    with patch("win32gui.IsWindow", return_value=True):
        with patch("win32gui.IsIconic", return_value=False):
            with patch("win32gui.ShowWindow"):
                with patch("win32gui.GetForegroundWindow", return_value=12345):
                    assert app_mgr.focus_window(12345) is True


def test_focus_window_invalid_hwnd():
    """Verify focus_window rejects invalid or null HWND immediately."""
    app_mgr = ApplicationManager()
    assert app_mgr.focus_window(0) is False
    with patch("win32gui.IsWindow", return_value=False):
        assert app_mgr.focus_window(99999) is False


def test_focus_window_minimized_restoration_and_polling():
    """Verify focus_window restores iconic window and polls until foreground matches."""
    app_mgr = ApplicationManager()
    foreground_sequence = [54321, 54321, 12345]  # Becomes foreground on 3rd poll

    def get_fore():
        if foreground_sequence:
            return foreground_sequence.pop(0)
        return 12345

    def get_tid_pid(h):
        if h == 12345:
            return (100, 200)
        return (101, 300)

    with patch("win32gui.IsWindow", return_value=True):
        with patch("win32gui.IsIconic", return_value=True):
            with patch("win32gui.ShowWindow") as mock_show:
                with patch("win32gui.GetForegroundWindow", side_effect=get_fore):
                    with patch("win32process.GetWindowThreadProcessId", side_effect=get_tid_pid):
                        with patch("win32api.GetCurrentThreadId", return_value=50):
                            with patch("ctypes.windll.user32.AttachThreadInput"):
                                with patch("ctypes.windll.user32.SetForegroundWindow"):
                                    with patch("ctypes.windll.user32.keybd_event"):
                                        assert app_mgr.focus_window(12345, timeout=0.2) is True
                                        mock_show.assert_called()


def test_focus_window_timeout_failure():
    """Verify focus_window returns False if foreground never switches to target HWND."""
    app_mgr = ApplicationManager()

    def get_tid_pid(h):
        if h == 12345:
            return (100, 200)
        return (101, 300)

    with patch("win32gui.IsWindow", return_value=True):
        with patch("win32gui.IsIconic", return_value=False):
            with patch("win32gui.ShowWindow"):
                with patch("win32gui.GetForegroundWindow", return_value=99999):
                    with patch("win32process.GetWindowThreadProcessId", side_effect=get_tid_pid):
                        with patch("win32api.GetCurrentThreadId", return_value=50):
                            with patch("ctypes.windll.user32.AttachThreadInput"):
                                with patch("ctypes.windll.user32.SetForegroundWindow"):
                                    with patch("ctypes.windll.user32.keybd_event"):
                                        assert app_mgr.focus_window(12345, timeout=0.08) is False


# --- 2. KeyboardManager Deterministic Typing & Non-Duplication Tests ---

def test_type_text_hung_window_rejection():
    """Verify type_text rejects typing if target application window is hung/unresponsive."""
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

    km = KeyboardManager(app_manager=mock_apps)
    with patch.object(km, "is_window_responsive", return_value=False):
        success, msg, payload = km.type_text("Hello", target_app="Notepad")
        assert success is False
        assert "not responding" in msg
        assert payload.get("responsive") is False


def test_type_text_single_dispatch_no_duplicate():
    """Verify SendInput is called exactly once without duplicate character injection."""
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
    with patch.object(km, "is_window_responsive", return_value=True):
        with patch.object(km, "is_sensitive_control_focused", return_value=False):
            with patch.object(km, "_send_unicode_string", return_value=True) as mock_send:
                with patch.object(km, "_verify_text_in_window", return_value=True):
                    success, msg, payload = km.type_text("Deterministic Typing Test", target_app="Notepad")
                    assert success is True
                    assert payload["verified"] is True
                    # Must be called exactly once
                    assert mock_send.call_count == 1
                    mock_send.assert_called_once_with("Deterministic Typing Test", target_hwnd=12345)


def test_type_text_fallback_from_aura_ui():
    """Verify type_text switches focus away from AURA UI window to top user window before typing."""
    mock_apps = MagicMock()
    mock_apps.focus_window.return_value = True
    km = KeyboardManager(app_manager=mock_apps)

    with patch("win32gui.GetForegroundWindow", return_value=111):
        with patch("win32gui.IsWindow", return_value=True):
            with patch("win32gui.GetWindowText", side_effect=lambda h: "AURA Desktop" if h == 111 else "Document - Word"):
                with patch("win32gui.GetClassName", return_value="QtWindow"):
                    def mock_enum(cb, extra):
                        extra.append(222)  # User's Word window
                        return True
                    with patch("win32gui.EnumWindows", side_effect=mock_enum):
                        with patch.object(km, "is_sensitive_control_focused", return_value=False):
                            with patch.object(km, "_send_unicode_string", return_value=True) as mock_send:
                                with patch.object(km, "_verify_text_in_window", return_value=True):
                                    success, msg, payload = km.type_text("Hello User App")
                                    assert success is True
                                    mock_apps.focus_window.assert_called_with(222)
                                    mock_send.assert_called_once_with("Hello User App", target_hwnd=222)


# --- 3. Browser Controller Verification Tests ---

@pytest.mark.anyio
async def test_browser_type_text_post_action_verification():
    """Verify BrowserController type_text_async verifies input_value."""
    controller = BrowserController()
    mock_page = MagicMock()
    mock_page.title = AsyncMock(return_value="Test Page")
    mock_target = AsyncMock()
    mock_target.is_visible = AsyncMock(return_value=True)
    mock_target.is_editable = AsyncMock(return_value=True)
    mock_target.input_value = AsyncMock(return_value="Search Query")
    mock_target.focus = AsyncMock()
    mock_target.fill = AsyncMock()

    mock_locator = MagicMock()
    mock_locator.count = AsyncMock(return_value=1)
    mock_locator.first = mock_target

    mock_or_target = MagicMock()
    mock_or_target.or_ = MagicMock(return_value=mock_locator)
    mock_page.get_by_placeholder.return_value = mock_or_target
    controller._page = mock_page

    with patch.object(controller, "_async_ensure_page", AsyncMock(return_value=mock_page)):
        success, msg, payload = await controller.type_text_async("search-box", "Search Query")
        assert success is True
        assert payload["verified"] is True
        mock_target.focus.assert_called_once()
        mock_target.fill.assert_called_once_with("Search Query", timeout=3000)


@pytest.mark.anyio
async def test_browser_click_precondition_check():
    """Verify BrowserController click_element_async fails cleanly if element is disabled."""
    controller = BrowserController()
    mock_page = MagicMock()
    mock_page.title = AsyncMock(return_value="Test Page")
    mock_target = AsyncMock()
    mock_target.is_visible = AsyncMock(return_value=True)
    mock_target.is_enabled = AsyncMock(return_value=False)  # Disabled button
    mock_target.click = AsyncMock()

    mock_locator = MagicMock()
    mock_locator.count = AsyncMock(return_value=1)
    mock_locator.first = mock_target

    mock_page.get_by_text.return_value = mock_locator
    controller._page = mock_page

    with patch.object(controller, "_async_ensure_page", AsyncMock(return_value=mock_page)):
        success, msg, payload = await controller.click_element_async("Submit Button")
        assert success is False
        assert "disabled" in msg
        assert payload.get("enabled") is False
        mock_target.click.assert_not_called()


# --- 4. AuraUIController Thread-Safe Timer & Audio Routing Tests ---

def test_ui_controller_timer_signals_and_turn_audio(qapp):
    """Verify QTimer thread-safe helper calls and turn-state aware audio streaming."""
    state_engine = StateEngine()
    mock_live = MagicMock()
    mock_live.is_connected = True

    controller = AuraUIController(state_engine=state_engine, live_client=mock_live)

    # 1. Thread-safe timer signals
    assert not controller._processing_timeout_timer.isActive()
    controller._start_processing_timer()
    qapp.processEvents()
    assert controller._processing_timeout_timer.isActive()

    controller._stop_processing_timer()
    qapp.processEvents()
    assert not controller._processing_timeout_timer.isActive()

    # 2. Turn-state aware audio streaming
    pcm_chunk = b"\x00\x00" * 256

    # When LISTENING: streams audio
    state_engine.activate()
    assert state_engine.current_state == AuraState.LISTENING
    controller._on_worker_audio_chunk(pcm_chunk)
    mock_live.send_audio.assert_called_with(pcm_chunk)
    mock_live.send_audio.reset_mock()

    # When PROCESSING and no speech detected: suppresses audio chunk
    state_engine.transition_to(AuraState.PROCESSING, reason="Thinking")
    controller._speech_detected = False
    controller._on_worker_audio_chunk(pcm_chunk)
    mock_live.send_audio.assert_not_called()

    # When PROCESSING and speech detected (barge-in): streams audio chunk
    controller._speech_detected = True
    controller._on_worker_audio_chunk(pcm_chunk)
    mock_live.send_audio.assert_called_with(pcm_chunk)
