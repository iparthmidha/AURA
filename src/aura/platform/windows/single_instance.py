"""Single-instance process protection for Windows desktop deployment."""

import ctypes
import logging
from typing import Optional
import win32api
import win32con
import win32event
import win32gui
try:
    import winerror
    ERROR_ALREADY_EXISTS = winerror.ERROR_ALREADY_EXISTS
except ImportError:
    ERROR_ALREADY_EXISTS = 183

logger = logging.getLogger(__name__)

MUTEX_NAME = "Local\\AURA_SingleInstance_Mutex_v1"


class SingleInstanceGuard:
    """Ensures only a single instance of AURA runs concurrently per user session."""

    def __init__(self, mutex_name: str = MUTEX_NAME) -> None:
        self._mutex_name = mutex_name
        self._mutex_handle: Optional[int] = None
        self._is_primary: bool = False

    def acquire(self) -> bool:
        """Attempt to acquire the named mutex. Return True if primary instance, False if duplicate."""
        try:
            # Create or open named mutex
            self._mutex_handle = win32event.CreateMutex(None, False, self._mutex_name)
            last_error = win32api.GetLastError()

            if last_error == ERROR_ALREADY_EXISTS:
                self._is_primary = False
                logger.info("[SingleInstance] Another AURA instance is already running.")
                self.bring_existing_to_foreground()
                return False

            self._is_primary = True
            return True
        except Exception as e:
            logger.warning("[SingleInstance] Mutex acquisition error: %s. Continuing as primary.", e)
            self._is_primary = True
            return True

    def bring_existing_to_foreground(self) -> bool:
        """Find and foreground the already running AURA window."""
        try:
            found_hwnd = 0

            def enum_cb(hwnd: int, extra) -> bool:
                nonlocal found_hwnd
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    if title == "AURA" or "AURA" in title:
                        found_hwnd = hwnd
                        return False
                return True

            win32gui.EnumWindows(enum_cb, None)

            if found_hwnd:
                logger.info("[SingleInstance] Bringing existing AURA window (HWND: %d) to foreground.", found_hwnd)
                if win32gui.IsIconic(found_hwnd):
                    win32gui.ShowWindow(found_hwnd, win32con.SW_RESTORE)
                else:
                    win32gui.ShowWindow(found_hwnd, win32con.SW_SHOW)

                # Foreground unlock & switch
                user32 = ctypes.windll.user32
                user32.keybd_event(win32con.VK_MENU, 0, 0, 0)
                user32.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
                user32.SetForegroundWindow(found_hwnd)
                user32.BringWindowToTop(found_hwnd)
                return True
        except Exception as e:
            logger.debug("[SingleInstance] Could not foreground existing window: %s", e)
        return False

    def release(self) -> None:
        """Release mutex handle on application exit."""
        if self._mutex_handle is not None:
            try:
                win32api.CloseHandle(self._mutex_handle)
            except Exception:
                pass
            self._mutex_handle = None
            self._is_primary = False
