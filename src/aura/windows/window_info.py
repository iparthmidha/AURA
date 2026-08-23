"""Windows window enumeration and active foreground window inspection."""

from typing import Optional
import psutil
import win32gui
import win32process


class WindowManager:
    """Provides sanitized metadata about currently open and active Windows desktop windows."""

    def __init__(self) -> None:
        pass

    def list_open_windows(self, include_minimized: bool = True) -> list[dict]:
        """List all visible top-level Windows desktop windows with process and title metadata."""
        windows: list[dict] = []
        foreground_hwnd = win32gui.GetForegroundWindow()

        def enum_handler(hwnd: int, extra) -> bool:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd)
            if not title or not title.strip():
                return True

            # Skip background tooltips / desktop framework hidden titles
            if title in ["Default IME", "MSCTFIME UI", "Program Manager", "Windows Shell Experience Host"]:
                return True

            is_minimized = win32gui.IsIconic(hwnd) != 0
            if not include_minimized and is_minimized:
                return True

            proc_name = "unknown"
            pid = 0
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                if pid > 0:
                    proc = psutil.Process(pid)
                    proc_name = proc.name()
            except Exception:
                pass

            windows.append({
                "hwnd": hwnd,
                "title": title.strip(),
                "process_name": proc_name,
                "pid": pid,
                "is_active": (hwnd == foreground_hwnd),
                "is_minimized": is_minimized,
            })
            return True

        try:
            win32gui.EnumWindows(enum_handler, None)
        except Exception:
            pass

        return windows

    def get_active_window(self) -> dict:
        """Get sanitized metadata for the currently active foreground window."""
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return {"active": False, "title": "", "process_name": "", "hwnd": 0}

        title = win32gui.GetWindowText(hwnd) or ""
        proc_name = "unknown"
        pid = 0
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid > 0:
                proc = psutil.Process(pid)
                proc_name = proc.name()
        except Exception:
            pass

        return {
            "active": True,
            "hwnd": hwnd,
            "title": title.strip(),
            "process_name": proc_name,
            "pid": pid,
        }
