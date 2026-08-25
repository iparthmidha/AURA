"""Short-lived conversational browser and profile session context for multi-turn commands."""

import time
from typing import Optional


class BrowserSessionContext:
    """Maintains short-lived conversational state across sequential browser commands."""

    DEFAULT_TTL_SECONDS = 300.0  # 5 minutes

    def __init__(self, default_browser: str = "chrome", default_profile: str = "personal", default_profile_dir: str = "Profile 2") -> None:
        self.default_browser = default_browser
        self.default_profile = default_profile
        self.default_profile_dir = default_profile_dir

        self._active_browser: str = default_browser
        self._active_profile: str = default_profile
        self._active_profile_dir: str = default_profile_dir
        self._last_url: str = ""
        self._last_site_name: str = ""
        self._last_updated: float = 0.0

    @property
    def is_fresh(self) -> bool:
        """Check if conversational context is within the active TTL window."""
        return (time.time() - self._last_updated) < self.DEFAULT_TTL_SECONDS

    def get_effective_browser(self, explicit_browser: Optional[str] = None) -> str:
        """Resolve browser choice with strict Edge isolation (Edge only when explicitly asked)."""
        if explicit_browser:
            clean = explicit_browser.strip().lower()
            if "edge" in clean or "msedge" in clean:
                return "edge"
            return "chrome"

        # If recent conversation explicitly chose Edge, preserve it within TTL; else default to Chrome
        if self.is_fresh and self._active_browser == "edge":
            return "edge"
        return "chrome"

    def get_effective_profile(self, explicit_profile: Optional[str] = None) -> tuple[Optional[str], Optional[str]]:
        """Resolve profile request or fallback to fresh conversational context / default.

        Returns (profile_query, source) where source is 'explicit', 'context', or 'default'.
        """
        if explicit_profile and explicit_profile.strip():
            return explicit_profile.strip(), "explicit"

        if self.is_fresh and self._active_profile:
            return self._active_profile, "context"

        return self.default_profile, "default"

    def update(
        self,
        browser: str,
        canonical_profile: str,
        profile_dir: str,
        url: str = "",
        site_name: str = "",
    ) -> None:
        """Record successful browser command in session context."""
        self._active_browser = browser
        self._active_profile = canonical_profile
        self._active_profile_dir = profile_dir
        self._last_url = url
        self._last_site_name = site_name
        self._last_updated = time.time()

    def get_summary(self) -> dict:
        """Return snapshot of active browser context."""
        return {
            "browser": self._active_browser,
            "profile": self._active_profile,
            "profile_dir": self._active_profile_dir,
            "last_url": self._last_url,
            "last_site": self._last_site_name,
            "is_fresh": self.is_fresh,
        }
