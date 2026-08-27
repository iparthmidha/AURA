"""Application lifecycle management: safe launching, window focus, and graceful closure."""

import logging
import os
import subprocess
import time
from typing import Optional
import psutil
import win32api
import win32con
import win32gui
import win32process

from aura.windows.resolver import AppResolver, ResolvedApp

logger = logging.getLogger(__name__)


class ApplicationManager:
    """Manages launching, focusing, and closing allowlisted Windows applications."""

    def __init__(self, resolver: Optional[AppResolver] = None) -> None:
        self.resolver = resolver or AppResolver()

    def find_windows_for_app(self, app: ResolvedApp) -> list[int]:
        """Find top-level visible window handles matching a resolved application."""
        hwnds: list[int] = []

        def enum_callback(hwnd: int, extra) -> bool:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd)
            if not title:
                return True

            # Match by process ID or window title
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                proc = psutil.Process(pid)
                pname = proc.name().lower()

                if any(p.lower() == pname for p in app.process_names):
                    hwnds.append(hwnd)
                    return True
            except Exception:
                pass

            # Fallback title match
            if any(wt.lower() in title.lower() for wt in app.window_titles):
                hwnds.append(hwnd)

            return True

        try:
            win32gui.EnumWindows(enum_callback, None)
        except Exception:
            pass

        return hwnds

    def is_app_running(self, app: ResolvedApp) -> bool:
        """Check if any process matching the application is currently running."""
        for proc in psutil.process_iter(["name"]):
            try:
                name = proc.info["name"]
                if name and any(p.lower() == name.lower() for p in app.process_names):
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False

    def open_app(self, app_name: str) -> tuple[bool, str, dict]:
        """Launch an allowlisted application safely and verify its launch."""
        app, err, candidates = self.resolver.resolve(app_name)
        if app is None:
            return False, err or f"Could not resolve '{app_name}'", {"candidates": candidates}

        # Check if already running / focused
        existing_windows = self.find_windows_for_app(app)
        if existing_windows:
            self.focus_window(existing_windows[0])
            return True, f"{app.name} is already open and was brought to focus.", {
                "application": app.name,
                "already_open": True,
                "window_count": len(existing_windows),
            }

        # Launch application safely
        try:
            if app.command.startswith("start "):
                # URI protocol launch (e.g. ms-settings:)
                uri = app.command[len("start "):].strip()
                win32api.ShellExecute(0, "open", uri, None, None, win32con.SW_SHOW)
            else:
                # Use ShellExecute for Windows App Paths resolution (e.g. chrome.exe, calc.exe)
                args_str = " ".join(app.args) if app.args else None
                ret = win32api.ShellExecute(0, "open", app.command, args_str, None, win32con.SW_SHOW)
                if ret <= 32:
                    # Fallback to subprocess.Popen
                    subprocess.Popen([app.command] + app.args)
        except Exception as e:
            return False, f"Failed to launch {app.name}: {e}", {"error": str(e)}

        # Verify launch within 3 seconds
        t0 = time.perf_counter()
        launched = False
        launched_hwnd: Optional[int] = None
        while time.perf_counter() - t0 < 3.0:
            time.sleep(0.15)
            hwnds = self.find_windows_for_app(app)
            if hwnds:
                launched = True
                launched_hwnd = hwnds[0]
                self.focus_window(launched_hwnd)
                break
            if self.is_app_running(app):
                launched = True
                break

        if launched:
            return True, f"Successfully launched {app.name}.", {
                "application": app.name,
                "launched": True,
                "process_names": app.process_names,
                "hwnd": launched_hwnd,
            }
        else:
            return True, f"Launched command for {app.name} (verification timed out).", {
                "application": app.name,
                "launched": True,
                "process_found": False,
            }

    def focus_app(self, app_name: str) -> tuple[bool, str, dict]:
        """Bring the application's main window to the foreground with verified focus."""
        app, err, candidates = self.resolver.resolve(app_name)
        if app is None:
            return False, err or f"Could not resolve '{app_name}'", {"candidates": candidates}

        hwnds = self.find_windows_for_app(app)
        if not hwnds:
            return False, f"No open window found for {app.name}.", {"application": app.name}

        hwnd = hwnds[0]
        focused = self.focus_window(hwnd)
        if focused:
            return True, f"Focused {app.name} window.", {"application": app.name, "hwnd": hwnd, "verified": True}
        return False, f"Failed to focus window for {app.name}.", {"application": app.name, "hwnd": hwnd, "verified": False}

    def focus_window(self, hwnd: int, timeout: float = 0.35) -> bool:
        """Bring specific window handle to foreground with thread attachment and verified status."""
        if not hwnd or not win32gui.IsWindow(hwnd):
            return False

        try:
            # 1. Restore if minimized, otherwise ensure shown
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            else:
                win32gui.ShowWindow(hwnd, win32con.SW_SHOW)

            fore_hwnd = win32gui.GetForegroundWindow()
            if fore_hwnd == hwnd:
                return True

            import ctypes
            user32 = ctypes.windll.user32
            cur_thread = win32api.GetCurrentThreadId()
            fore_thread, _ = win32process.GetWindowThreadProcessId(fore_hwnd) if fore_hwnd else (0, 0)
            target_thread, target_pid = win32process.GetWindowThreadProcessId(hwnd)

            # 2. Attach thread inputs for foreground control transfer
            attached = False
            if fore_thread and fore_thread != target_thread:
                user32.AttachThreadInput(fore_thread, target_thread, True)
                user32.AttachThreadInput(cur_thread, target_thread, True)
                attached = True

            # 3. Simulate Menu key to release foreground lock
            user32.keybd_event(win32con.VK_MENU, 0, 0, 0)
            user32.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)

            try:
                user32.SetForegroundWindow(hwnd)
                win32gui.BringWindowToTop(hwnd)
                user32.SetFocus(hwnd)
                user32.SetActiveWindow(hwnd)
                user32.SwitchToThisWindow(hwnd, True)
            except Exception:
                pass

            if attached:
                try:
                    user32.AttachThreadInput(fore_thread, target_thread, False)
                    user32.AttachThreadInput(cur_thread, target_thread, False)
                except Exception:
                    pass

            # 4. Bounded verification polling loop
            start_time = time.perf_counter()
            while time.perf_counter() - start_time < timeout:
                curr_fore = win32gui.GetForegroundWindow()
                if curr_fore == hwnd:
                    return True
                # Check if focused window belongs to target process
                if curr_fore:
                    _, curr_pid = win32process.GetWindowThreadProcessId(curr_fore)
                    if curr_pid == target_pid:
                        return True
                time.sleep(0.03)
                # Retry set foreground once during wait
                user32.SetForegroundWindow(hwnd)

            # Final check
            curr_fore = win32gui.GetForegroundWindow()
            if curr_fore == hwnd:
                return True
            if curr_fore:
                _, curr_pid = win32process.GetWindowThreadProcessId(curr_fore)
                if curr_pid == target_pid:
                    return True

            return False
        except Exception as e:
            logger.debug("[ApplicationManager] focus_window error: %s", e)
            return False

    def close_app(self, app_name: str) -> tuple[bool, str, dict]:
        """Gracefully close all windows for the application via WM_CLOSE."""
        app, err, candidates = self.resolver.resolve(app_name)
        if app is None:
            return False, err or f"Could not resolve '{app_name}'", {"candidates": candidates}

        hwnds = self.find_windows_for_app(app)
        if not hwnds:
            return False, f"No active windows found for {app.name} to close.", {"application": app.name}

        closed_count = 0
        for hwnd in hwnds:
            try:
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                closed_count += 1
            except Exception:
                pass

        # Brief verification
        time.sleep(0.3)
        remaining = len(self.find_windows_for_app(app))

        return True, f"Sent graceful close signal to {closed_count} window(s) for {app.name}.", {
            "application": app.name,
            "closed_signals_sent": closed_count,
            "windows_remaining": remaining,
        }
