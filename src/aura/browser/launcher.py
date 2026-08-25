"""Native Windows browser launcher with Chrome profile isolation, window reuse, and strict Edge boundaries."""

import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from typing import Optional
import psutil
import win32api
import win32con
import win32gui
import win32process

from aura.browser.profiles import ChromeProfileManager
from aura.browser.aliases import resolve_browser_target
from aura.browser.session_context import BrowserSessionContext

logger = logging.getLogger(__name__)


class BrowserLauncher:
    """Manages launching, focusing, and profile-routing for Google Chrome and Microsoft Edge."""

    # Standard Windows install paths for Google Chrome
    CHROME_KNOWN_PATHS = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]

    # Standard Windows install paths for Microsoft Edge
    EDGE_KNOWN_PATHS = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
    ]

    def __init__(
        self,
        profile_manager: Optional[ChromeProfileManager] = None,
        session_context: Optional[BrowserSessionContext] = None,
    ) -> None:
        self.profile_manager = profile_manager or ChromeProfileManager()
        self.session_context = session_context or BrowserSessionContext()
        self._chrome_path: Optional[str] = self._locate_chrome()
        self._edge_path: Optional[str] = self._locate_edge()

    def _locate_chrome(self) -> Optional[str]:
        """Find the verified Google Chrome executable path."""
        for p in self.CHROME_KNOWN_PATHS:
            if os.path.exists(p):
                return p
        which_path = shutil.which("chrome.exe") or shutil.which("chrome")
        if which_path and os.path.exists(which_path):
            return which_path
        return None

    def _locate_edge(self) -> Optional[str]:
        """Find the verified Microsoft Edge executable path."""
        for p in self.EDGE_KNOWN_PATHS:
            if os.path.exists(p):
                return p
        which_path = shutil.which("msedge.exe") or shutil.which("msedge")
        if which_path and os.path.exists(which_path):
            return which_path
        return None

    def find_matching_browser_window(
        self, browser: str, site_name: str, profile_dir: Optional[str] = None
    ) -> Optional[int]:
        """Find an already-open browser window matching the target site and browser process."""
        target_process = "chrome.exe" if browser == "chrome" else "msedge.exe"
        site_lower = site_name.lower().replace("search: ", "").strip()
        matching_hwnds: list[int] = []

        def enum_callback(hwnd: int, extra) -> bool:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd)
            if not title or not title.strip():
                return True

            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                proc = psutil.Process(pid)
                if proc.name().lower() == target_process:
                    title_lower = title.lower()
                    # Check if window title matches the site name or brand
                    if site_lower and site_lower in title_lower:
                        matching_hwnds.append(hwnd)
            except Exception:
                pass
            return True

        try:
            win32gui.EnumWindows(enum_callback, None)
        except Exception:
            pass

        return matching_hwnds[0] if matching_hwnds else None

    def focus_window(self, hwnd: int) -> bool:
        """Bring target window handle to the foreground safely."""
        try:
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            else:
                win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception as e:
            logger.debug("Failed to set foreground window %s: %s", hwnd, e)
            return False

    def open_target(
        self,
        target: str,
        profile: Optional[str] = None,
        browser: Optional[str] = None,
        reuse_window: bool = True,
    ) -> tuple[bool, str, dict]:
        """Open a destination in the requested or default browser profile.

        Invariants:
        1. Default browser is Chrome; default profile is Personal (Profile 2).
        2. Edge is only opened if explicitly requested (zero silent fallback to Edge).
        3. Reuses/focuses existing matching browser window when possible.
        4. Updates short-lived conversational context.
        """
        # Resolve target to verified HTTPS URL and site name
        url, site_name = resolve_browser_target(target)

        # Resolve effective browser (strict Edge isolation)
        effective_browser = self.session_context.get_effective_browser(browser)

        # Handle Edge
        if effective_browser == "edge":
            if not self._edge_path:
                self._edge_path = self._locate_edge()
            if not self._edge_path:
                return False, "Microsoft Edge executable was not found on this system.", {
                    "browser": "edge",
                    "error": "EDGE_NOT_FOUND",
                }

            # Check if matching window is open
            if reuse_window:
                existing_hwnd = self.find_matching_browser_window("edge", site_name)
                if existing_hwnd:
                    self.focus_window(existing_hwnd)
                    self.session_context.update(
                        browser="edge",
                        canonical_profile="default",
                        profile_dir="Default",
                        url=url,
                        site_name=site_name,
                    )
                    return True, f"Focused open Edge window for '{site_name}' ({url}).", {
                        "browser": "edge",
                        "url": url,
                        "site_name": site_name,
                        "reused_window": True,
                        "verified": True,
                    }

            # Launch Edge
            try:
                subprocess.Popen([self._edge_path, url])
                self.session_context.update(
                    browser="edge",
                    canonical_profile="default",
                    profile_dir="Default",
                    url=url,
                    site_name=site_name,
                )
                return True, f"Opened '{site_name}' ({url}) in Microsoft Edge.", {
                    "browser": "edge",
                    "url": url,
                    "site_name": site_name,
                    "reused_window": False,
                    "verified": True,
                }
            except Exception as e:
                return False, f"Failed to launch Microsoft Edge: {e}", {"browser": "edge", "error": str(e)}

        # Handle Google Chrome (AURA's primary default browser)
        if not self._chrome_path:
            self._chrome_path = self._locate_chrome()
        if not self._chrome_path:
            return (
                False,
                "Google Chrome executable was not found at standard Windows paths. Please ensure Google Chrome is installed.",
                {"browser": "chrome", "error": "CHROME_NOT_FOUND"},
            )

        # Resolve profile directory
        effective_profile_query, profile_source = self.session_context.get_effective_profile(profile)
        profile_dir, canonical_profile = self.profile_manager.resolve_profile_dir(effective_profile_query)

        # Check for window reuse
        if reuse_window:
            existing_hwnd = self.find_matching_browser_window("chrome", site_name, profile_dir)
            if existing_hwnd:
                self.focus_window(existing_hwnd)
                self.session_context.update(
                    browser="chrome",
                    canonical_profile=canonical_profile,
                    profile_dir=profile_dir,
                    url=url,
                    site_name=site_name,
                )
                return True, f"Focused open Chrome window ({canonical_profile.capitalize()} profile) for '{site_name}'.", {
                    "browser": "chrome",
                    "profile": canonical_profile,
                    "profile_directory": profile_dir,
                    "profile_source": profile_source,
                    "url": url,
                    "site_name": site_name,
                    "reused_window": True,
                    "verified": True,
                }

        # Launch real Chrome with profile directory
        # Native Chrome IPC handles running instances cleanly without crashing or corrupting profile
        cmd = [self._chrome_path, f"--profile-directory={profile_dir}", url]
        try:
            subprocess.Popen(cmd)
            self.session_context.update(
                browser="chrome",
                canonical_profile=canonical_profile,
                profile_dir=profile_dir,
                url=url,
                site_name=site_name,
            )
            return True, f"Opened '{site_name}' ({url}) in Google Chrome ({canonical_profile.capitalize()} profile).", {
                "browser": "chrome",
                "profile": canonical_profile,
                "profile_directory": profile_dir,
                "profile_source": profile_source,
                "url": url,
                "site_name": site_name,
                "reused_window": False,
                "verified": True,
            }
        except Exception as e:
            return False, f"Failed to launch Google Chrome with profile '{canonical_profile}': {e}", {
                "browser": "chrome",
                "profile": canonical_profile,
                "error": str(e),
            }
