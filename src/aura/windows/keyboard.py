"""Controlled keyboard text entry and navigation key actions."""

import time
from typing import Literal, Optional
from pywinauto.keyboard import send_keys

from aura.windows.apps import ApplicationManager


SAFE_KEY_MAP = {
    "ENTER": "{ENTER}",
    "ESCAPE": "{ESC}",
    "TAB": "{TAB}",
    "UP": "{UP}",
    "DOWN": "{DOWN}",
    "LEFT": "{LEFT}",
    "RIGHT": "{RIGHT}",
    "BACKSPACE": "{BACKSPACE}",
    "SPACE": "{SPACE}",
    "PAGE_UP": "{PGUP}",
    "PAGE_DOWN": "{PGDN}",
}

SafeKeyName = Literal[
    "ENTER",
    "ESCAPE",
    "TAB",
    "UP",
    "DOWN",
    "LEFT",
    "RIGHT",
    "BACKSPACE",
    "SPACE",
    "PAGE_UP",
    "PAGE_DOWN",
]


class KeyboardManager:
    """Safely types literal text and executes strictly allowlisted navigation keys."""

    def __init__(self, app_manager: Optional[ApplicationManager] = None) -> None:
        self.app_manager = app_manager or ApplicationManager()

    def type_text(self, text: str, target_app: Optional[str] = None) -> tuple[bool, str, dict]:
        """Type literal text into the active or targeted application window without auto-submitting."""
        if not text:
            return False, "Text to type cannot be empty.", {}

        # If target app is specified, bring it to focus first
        if target_app:
            focused, msg, _ = self.app_manager.focus_app(target_app)
            if not focused:
                return False, f"Could not focus target application '{target_app}': {msg}", {}
            time.sleep(0.15)

        # Clean text for literal transmission (no macro expansion)
        # Using pywinauto send_keys with with_spaces=True and with_newlines=True
        # Escape pywinauto special characters: + ^ % ~ { } ( ) [ ]
        escaped_text = ""
        for ch in text:
            if ch in "+^%~{}()[]":
                escaped_text += f"{{{ch}}}"
            else:
                escaped_text += ch

        try:
            send_keys(escaped_text, with_spaces=True, pause=0.01)
            return True, f"Typed {len(text)} character(s) into active window.", {
                "length": len(text),
                "target_app": target_app or "active_window",
            }
        except Exception as e:
            return False, f"Failed to type text: {e}", {"error": str(e)}

    def press_key(self, key_name: str) -> tuple[bool, str, dict]:
        """Press an explicitly allowlisted navigation key."""
        clean_key = key_name.strip().upper()
        if clean_key not in SAFE_KEY_MAP:
            allowed = list(SAFE_KEY_MAP.keys())
            return False, f"Key '{key_name}' is not in the allowlist. Allowed keys: {', '.join(allowed)}", {
                "allowed_keys": allowed
            }

        pywinauto_code = SAFE_KEY_MAP[clean_key]
        try:
            send_keys(pywinauto_code, pause=0.05)
            return True, f"Pressed key '{clean_key}'.", {"key": clean_key}
        except Exception as e:
            return False, f"Failed to press key '{clean_key}': {e}", {"error": str(e)}
