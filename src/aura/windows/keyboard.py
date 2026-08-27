"""Controlled keyboard text entry and navigation key actions using native Windows SendInput."""

import ctypes
from ctypes import wintypes
import logging
import time
from typing import Literal, Optional
import win32con
import win32gui

from aura.windows.apps import ApplicationManager

logger = logging.getLogger(__name__)

# --- Windows SendInput API Definitions ---

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
INPUT_HARDWARE = 2

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008

ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("ki", KEYBDINPUT),
        ("mi", MOUSEINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("u", _INPUT_UNION),
    ]


SAFE_VK_MAP = {
    "ENTER": 0x0D,      # VK_RETURN
    "RETURN": 0x0D,     # VK_RETURN alias
    "ESCAPE": 0x1B,     # VK_ESCAPE
    "ESC": 0x1B,        # VK_ESCAPE alias
    "TAB": 0x09,        # VK_TAB
    "UP": 0x26,         # VK_UP
    "DOWN": 0x28,       # VK_DOWN
    "LEFT": 0x25,       # VK_LEFT
    "RIGHT": 0x27,      # VK_RIGHT
    "BACKSPACE": 0x08,  # VK_BACK
    "BACK": 0x08,       # VK_BACK alias
    "BKSP": 0x08,       # VK_BACK alias
    "DELETE": 0x2E,     # VK_DELETE
    "DEL": 0x2E,        # VK_DELETE alias
    "SPACE": 0x20,      # VK_SPACE
    "SPACEBAR": 0x20,   # VK_SPACE alias
    "HOME": 0x24,       # VK_HOME
    "END": 0x23,        # VK_END
    "PAGE_UP": 0x21,    # VK_PRIOR
    "PAGEUP": 0x21,     # VK_PRIOR alias
    "PGUP": 0x21,       # VK_PRIOR alias
    "PAGE_DOWN": 0x22,  # VK_NEXT
    "PAGEDOWN": 0x22,   # VK_NEXT alias
    "PGDN": 0x22,       # VK_NEXT alias
    "INSERT": 0x2D,     # VK_INSERT
    "INS": 0x2D,        # VK_INSERT alias
}

SafeKeyName = Literal[
    "ENTER",
    "RETURN",
    "ESCAPE",
    "ESC",
    "TAB",
    "UP",
    "DOWN",
    "LEFT",
    "RIGHT",
    "BACKSPACE",
    "BACK",
    "BKSP",
    "DELETE",
    "DEL",
    "SPACE",
    "SPACEBAR",
    "HOME",
    "END",
    "PAGE_UP",
    "PAGEUP",
    "PGUP",
    "PAGE_DOWN",
    "PAGEDOWN",
    "PGDN",
    "INSERT",
    "INS",
]


class KeyboardManager:
    """Safely types literal Unicode text and executes strictly allowlisted navigation keys."""

    def __init__(self, app_manager: Optional[ApplicationManager] = None) -> None:
        self.app_manager = app_manager or ApplicationManager()

    def is_sensitive_control_focused(self, hwnd: int) -> bool:
        """Detect if the currently focused window or control is a password/credential field."""
        if not hwnd or not win32gui.IsWindow(hwnd):
            return False

        try:
            # 1. Check window style for ES_PASSWORD
            style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
            if style & win32con.ES_PASSWORD:
                return True

            # 2. Check window class and title for password / credential indicators
            cls_name = win32gui.GetClassName(hwnd).lower()
            if "password" in cls_name or "credential" in cls_name:
                return True

            # 3. Check UI Automation if available
            try:
                from pywinauto.uia_element_info import UIAElementInfo
                elem = UIAElementInfo(hwnd)
                if getattr(elem, "is_password", False):
                    return True
            except Exception:
                pass

            return False
        except Exception:
            return False

    def is_window_responsive(self, hwnd: int) -> bool:
        """Check whether the target window message loop is responsive and not hung."""
        if not hwnd:
            return False
        try:
            user32 = ctypes.windll.user32
            if hasattr(user32, "IsHungAppWindow"):
                if user32.IsHungAppWindow(hwnd):
                    return False
            return True
        except Exception:
            return True

    def type_text(self, text: str, target_app: Optional[str] = None) -> tuple[bool, str, dict]:
        """Type literal Unicode text into the active or targeted application window with deterministic focus verification."""
        if not text:
            return False, "Text to type cannot be empty.", {}

        print(f"[AURA Tool Call] type_text target={target_app or 'active_window'} chars={len(text)}")

        target_hwnd: Optional[int] = None
        # 1. Resolve and focus target application if specified
        if target_app:
            app, err, _ = self.app_manager.resolver.resolve(target_app)
            if app is None:
                print(f"[AURA Typing] Window resolved=false (App '{target_app}' not resolved)")
                return False, f"Could not resolve target application '{target_app}': {err}", {
                    "target_app": target_app,
                    "resolved": False,
                }

            hwnds = self.app_manager.find_windows_for_app(app)
            if not hwnds:
                print(f"[AURA Typing] Window resolved=false (No open window for '{target_app}')")
                return False, f"No open window found for target application '{target_app}'. Please open it first.", {
                    "target_app": target_app,
                    "resolved": False,
                }

            target_hwnd = hwnds[0]
            print(f"[AURA Typing] Window resolved=true (HWND: {target_hwnd})")

            # Check if target window is responsive
            if not self.is_window_responsive(target_hwnd):
                return False, f"Target application '{target_app}' is not responding.", {
                    "target_app": target_app,
                    "responsive": False,
                }

            # Bounded retry focus acquisition (up to 3 attempts)
            focused = False
            for attempt in range(1, 4):
                focused = self.app_manager.focus_window(target_hwnd)
                if focused:
                    break
                time.sleep(0.05)

            if not focused:
                print(f"[AURA Typing] Foreground=false (Failed to focus {target_app})")
                return False, f"Could not bring target application '{target_app}' to the foreground.", {
                    "target_app": target_app,
                    "resolved": True,
                    "foreground": False,
                }
            print(f"[AURA Typing] Foreground=true ({target_app})")
            time.sleep(0.08)
        else:
            target_hwnd = win32gui.GetForegroundWindow()
            # If foreground window is AURA's own UI or invalid, attempt to find topmost user app
            if target_hwnd:
                try:
                    title = win32gui.GetWindowText(target_hwnd) or ""
                    cls_name = win32gui.GetClassName(target_hwnd) or ""
                    if "AURA" in title or "Qt" in cls_name:
                        fallback_hwnds: list[int] = []
                        def enum_fallback(h, extra):
                            if win32gui.IsWindowVisible(h) and not win32gui.IsIconic(h):
                                t = win32gui.GetWindowText(h) or ""
                                c = win32gui.GetClassName(h) or ""
                                if t and "AURA" not in t and "Qt" not in c and t not in ["Program Manager", "Default IME", "MSCTFIME UI", "Windows Shell Experience Host"]:
                                    extra.append(h)
                            return True
                        win32gui.EnumWindows(enum_fallback, fallback_hwnds)
                        if fallback_hwnds:
                            target_hwnd = fallback_hwnds[0]
                            focused = self.app_manager.focus_window(target_hwnd)
                            if not focused:
                                return False, "Could not switch focus away from AURA to the target application.", {"foreground": False}
                            time.sleep(0.05)
                except Exception:
                    pass

            if target_hwnd:
                print(f"[AURA Typing] Window resolved=true (Active HWND: {target_hwnd})")
                print(f"[AURA Typing] Foreground=true")
            else:
                print(f"[AURA Typing] Window resolved=false")
                print(f"[AURA Typing] Foreground=false")
                return False, "No active foreground window found to receive text input.", {"foreground": False}

        # 2. Check for sensitive field protection
        if self.is_sensitive_control_focused(target_hwnd):
            logger.warning("[AURA Typing] Sensitive credential field detected. Rejecting automatic text entry.")
            print("[AURA Typing] Sensitive field detected. Rejecting automatic typing.")
            return False, "Target input is a sensitive password/credential field. Please type credentials manually.", {
                "protected_field": True,
                "error_code": "PROTECTED_FIELD_REJECTED",
            }

        # 3. Inject literal Unicode characters via SendInput (single dispatch, no blind duplicate typing)
        print(f"[AURA Typing] Injection started (Chars: {len(text)})")
        try:
            success = self._send_unicode_string(text, target_hwnd=target_hwnd)
            print(f"[AURA Typing] Injection completed (Success: {success})")
        except Exception as e:
            logger.error("[AURA Typing] SendInput error: %s", e)
            print(f"[AURA Typing] Injection failed: {e}")
            return False, f"Failed to type text into window: {e}", {"error": str(e)}

        if not success:
            return False, "Windows SendInput rejected keyboard event injection.", {"error": "SEND_INPUT_FAILED"}

        # 4. Verification Check
        time.sleep(0.08)
        verified = self._verify_text_in_window(target_hwnd, text)
        print(f"[AURA Tool Result] type_text success=true verified={verified}")

        msg = f"Typed {len(text)} character(s) into {target_app or 'active window'}."
        return True, msg, {
            "length": len(text),
            "target_app": target_app or "active_window",
            "verified": verified,
            "hwnd": target_hwnd,
        }

    def _send_unicode_string(self, text: str, target_hwnd: Optional[int] = None) -> bool:
        """Send literal UTF-16 code points, newlines, and tabs to the foreground input queue with safe chunking."""
        # Normalize line endings
        normalized_text = text.replace("\r\n", "\n").replace("\r", "\n")

        inputs: list[INPUT] = []
        for ch in normalized_text:
            if ch == "\n":
                # Send standard VK_RETURN key event
                inp_down = INPUT(
                    type=INPUT_KEYBOARD,
                    u=_INPUT_UNION(ki=KEYBDINPUT(wVk=win32con.VK_RETURN, wScan=0, dwFlags=0, time=0, dwExtraInfo=0)),
                )
                inp_up = INPUT(
                    type=INPUT_KEYBOARD,
                    u=_INPUT_UNION(ki=KEYBDINPUT(wVk=win32con.VK_RETURN, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)),
                )
                inputs.extend([inp_down, inp_up])
            elif ch == "\t":
                # Send standard VK_TAB key event
                inp_down = INPUT(
                    type=INPUT_KEYBOARD,
                    u=_INPUT_UNION(ki=KEYBDINPUT(wVk=win32con.VK_TAB, wScan=0, dwFlags=0, time=0, dwExtraInfo=0)),
                )
                inp_up = INPUT(
                    type=INPUT_KEYBOARD,
                    u=_INPUT_UNION(ki=KEYBDINPUT(wVk=win32con.VK_TAB, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)),
                )
                inputs.extend([inp_down, inp_up])
            else:
                code = ord(ch)
                if code > 0xFFFF:
                    # UTF-16 surrogate pair
                    code -= 0x10000
                    high = 0xD800 + (code >> 10)
                    low = 0xDC00 + (code & 0x3FF)
                    for surrogate in (high, low):
                        inp_down = INPUT(
                            type=INPUT_KEYBOARD,
                            u=_INPUT_UNION(ki=KEYBDINPUT(wVk=0, wScan=surrogate, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)),
                        )
                        inp_up = INPUT(
                            type=INPUT_KEYBOARD,
                            u=_INPUT_UNION(ki=KEYBDINPUT(wVk=0, wScan=surrogate, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)),
                        )
                        inputs.extend([inp_down, inp_up])
                else:
                    inp_down = INPUT(
                        type=INPUT_KEYBOARD,
                        u=_INPUT_UNION(ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)),
                    )
                    inp_up = INPUT(
                        type=INPUT_KEYBOARD,
                        u=_INPUT_UNION(ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)),
                    )
                    inputs.extend([inp_down, inp_up])

        # Send in manageable chunks to prevent Windows message buffer overflow
        chunk_size = 60
        all_sent = True
        for i in range(0, len(inputs), chunk_size):
            chunk = inputs[i : i + chunk_size]
            n_chunk = len(chunk)
            arr = (INPUT * n_chunk)(*chunk)
            sent = ctypes.windll.user32.SendInput(n_chunk, arr, ctypes.sizeof(INPUT))
            if sent != n_chunk:
                all_sent = False
                break
            if len(inputs) > chunk_size:
                time.sleep(0.008)

        if all_sent:
            return True

        # Fallback: PostMessage WM_CHAR to target window / child edit controls
        if target_hwnd and win32gui.IsWindow(target_hwnd):
            child_hwnds = []

            def enum_child_cb(chwnd, _):
                child_hwnds.append(chwnd)
                return True

            try:
                win32gui.EnumChildWindows(target_hwnd, enum_child_cb, None)
            except Exception:
                pass

            dest_hwnd = child_hwnds[0] if child_hwnds else target_hwnd
            for ch in normalized_text:
                if ch == "\n":
                    win32gui.PostMessage(dest_hwnd, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
                    win32gui.PostMessage(dest_hwnd, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
                else:
                    win32gui.PostMessage(dest_hwnd, win32con.WM_CHAR, ord(ch), 0)
            return True

        return False

    def _verify_text_in_window(self, hwnd: int, text: str) -> bool:
        """Inspect window, child controls, or UI Automation elements to verify text insertion."""
        if not hwnd or not win32gui.IsWindow(hwnd):
            return False

        try:
            # 1. Top-level window text
            w_text = win32gui.GetWindowText(hwnd)
            if text in w_text:
                return True

            # 2. Child edit controls
            found = False
            def enum_child(child_hwnd, _):
                nonlocal found
                try:
                    c_text = win32gui.GetWindowText(child_hwnd)
                    if text in c_text:
                        found = True
                except Exception:
                    pass
                return True

            win32gui.EnumChildWindows(hwnd, enum_child, None)
            if found:
                return True

            # 3. UI Automation element value inspection
            try:
                from pywinauto.uia_element_info import UIAElementInfo
                elem = UIAElementInfo(hwnd)
                val = getattr(elem, "value", None) or getattr(elem, "name", None) or ""
                if text in str(val):
                    return True
            except Exception:
                pass

            return False
        except Exception:
            return False

    def press_key(self, key_name: str) -> tuple[bool, str, dict]:
        """Press an explicitly allowlisted safe navigation key with alias normalization."""
        import re
        clean_key = re.sub(r"[\s\-_]+", "_", key_name.strip()).upper()
        if clean_key not in SAFE_VK_MAP:
            # Try without underscores (e.g. PAGEUP -> PAGE_UP)
            no_under = clean_key.replace("_", "")
            if no_under in SAFE_VK_MAP:
                clean_key = no_under
            else:
                allowed = ["ENTER", "RETURN", "ESCAPE", "ESC", "TAB", "UP", "DOWN", "LEFT", "RIGHT", "BACKSPACE", "DELETE", "SPACE", "HOME", "END", "PAGE_UP", "PAGE_DOWN"]
                return False, f"Key '{key_name}' is not in the allowlist. Allowed keys: {', '.join(allowed)}", {
                    "allowed_keys": allowed
                }

        vk = SAFE_VK_MAP[clean_key]
        inp_down = INPUT(
            type=INPUT_KEYBOARD,
            u=_INPUT_UNION(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=0)),
        )
        inp_up = INPUT(
            type=INPUT_KEYBOARD,
            u=_INPUT_UNION(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)),
        )
        arr = (INPUT * 2)(inp_down, inp_up)
        sent = ctypes.windll.user32.SendInput(2, arr, ctypes.sizeof(INPUT))

        if sent == 2:
            return True, f"Pressed key '{clean_key}'.", {"key": clean_key}
        return False, f"Failed to send key '{clean_key}'.", {"key": clean_key}
