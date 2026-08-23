"""Per-user Windows startup (launch-at-login) management via registry."""

import logging
import sys
import winreg
from typing import Optional

logger = logging.getLogger(__name__)

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_RUN_NAME = "AURA"


def get_startup_command() -> str:
    """Return the appropriate launch command for current runtime environment."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return f'"{sys.executable}" -m aura.app.main'


def is_startup_enabled() -> bool:
    """Check if AURA is currently configured to launch at Windows sign-in."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, APP_RUN_NAME)
            return bool(val)
    except FileNotFoundError:
        return False
    except Exception as e:
        logger.debug("[Startup] Query startup key error: %s", e)
        return False


def set_startup_enabled(enabled: bool) -> bool:
    """Configure or remove AURA launch-at-login in per-user Windows Run registry."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                cmd = get_startup_command()
                winreg.SetValueEx(key, APP_RUN_NAME, 0, winreg.REG_SZ, cmd)
                logger.info("[Startup] Configured AURA startup command -> %s", cmd)
            else:
                try:
                    winreg.DeleteValue(key, APP_RUN_NAME)
                    logger.info("[Startup] Removed AURA startup registry value.")
                except FileNotFoundError:
                    pass
        return True
    except Exception as e:
        logger.error("[Startup] Failed to update startup registry: %s", e)
        return False
