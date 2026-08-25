"""AURA Browser Automation and Profile Management Subsystem."""

from aura.browser.controller import BrowserController
from aura.browser.profiles import ChromeProfileManager, ChromeProfileInfo
from aura.browser.aliases import SITE_ALIASES, resolve_browser_target
from aura.browser.session_context import BrowserSessionContext
from aura.browser.launcher import BrowserLauncher

__all__ = [
    "BrowserController",
    "ChromeProfileManager",
    "ChromeProfileInfo",
    "SITE_ALIASES",
    "resolve_browser_target",
    "BrowserSessionContext",
    "BrowserLauncher",
]
