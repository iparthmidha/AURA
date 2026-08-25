"""Semantic browser automation engine supporting visible interactions, streaming waits, and safe pauses."""

import asyncio
import logging
import re
import threading
import time
from typing import Any, Callable, Optional
from urllib.parse import urlparse

from playwright.async_api import Page, Locator, Playwright, async_playwright, Browser, BrowserContext

from aura.browser.primitives import (
    SemanticLocator,
    SemanticActionType,
    CancellationToken,
    WorkflowExecutionState,
)
from aura.browser.launcher import BrowserLauncher
from aura.browser.profiles import ChromeProfileManager

logger = logging.getLogger(__name__)

# Common login / auth wall indicators
LOGIN_INDICATORS = [
    re.compile(r"(?i)\b(?:log\s*in|sign\s*in|continue with google|continue with apple|enter password|verify you are human|cloudflare)\b"),
    re.compile(r"(?i)\b(?:authentication required|two-factor authentication|enter otp|2-step verification)\b"),
]

# Sensitive input field indicators that AURA must NEVER touch with credentials
SECRET_FIELD_INDICATORS = [
    re.compile(r"(?i)\b(?:password|passwd|pwd|otp|cvv|cvc|card number|credit card|secret key|token)\b"),
]


class SemanticWebEngine:
    """High-level semantic automation engine operating on real Chrome profiles and Playwright pages."""

    def __init__(
        self,
        launcher: Optional[BrowserLauncher] = None,
        profile_manager: Optional[ChromeProfileManager] = None,
    ) -> None:
        self.launcher = launcher or BrowserLauncher()
        self.profile_manager = profile_manager or ChromeProfileManager()
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._lock = threading.RLock()
        self._active_cancel_token: Optional[CancellationToken] = None

    def set_cancel_token(self, token: Optional[CancellationToken]) -> None:
        """Register active cancellation token for Emergency STOP propagation."""
        with self._lock:
            self._active_cancel_token = token

    def check_cancellation(self) -> None:
        """Check active cancellation token and abort immediately if set."""
        with self._lock:
            if self._active_cancel_token and self._active_cancel_token.is_cancelled:
                self._active_cancel_token.raise_if_cancelled()

    async def ensure_page_for_profile(
        self,
        target_url: str,
        profile: Optional[str] = None,
        reuse_existing: bool = True,
    ) -> tuple[bool, str, dict]:
        """Open or focus the target URL in the user's requested real Chrome profile."""
        self.check_cancellation()

        # Step 1: Open or focus target via native BrowserLauncher to ensure correct Chrome profile instance
        success, msg, details = self.launcher.open_target(
            target=target_url,
            profile=profile,
            browser="chrome",
            reuse_window=reuse_existing,
        )

        if not success:
            return False, msg, details

        # Wait briefly for window focus / render
        await asyncio.sleep(0.5)
        self.check_cancellation()

        return True, msg, details

    def resolve_locator(self, page: Page, sem_loc: SemanticLocator) -> Locator:
        """Map SemanticLocator to Playwright Locator cleanly."""
        by = sem_loc.by.lower()
        sel = sem_loc.selector

        if by == "text":
            return page.get_by_text(sel, exact=sem_loc.exact)
        elif by == "placeholder":
            return page.get_by_placeholder(sel, exact=sem_loc.exact)
        elif by == "label":
            return page.get_by_label(sel, exact=sem_loc.exact)
        elif by == "role":
            role_str = sem_loc.role or "button"
            return page.get_by_role(role_str, name=sel, exact=sem_loc.exact)  # type: ignore[arg-type]
        elif by == "testid":
            return page.get_by_test_id(sel)
        elif by == "css":
            return page.locator(sel)
        else:
            return page.locator(sel)

    async def detect_auth_wall(self, page: Page) -> tuple[bool, str]:
        """Detect whether the current page requires manual user login or CAPTCHA completion."""
        try:
            url = page.url.lower()
            title = await page.title()
            title_lower = title.lower()

            if "auth" in url or "login" in url or "signin" in url:
                return True, f"Authentication page detected ({url}). Please log in manually to continue."

            for pattern in LOGIN_INDICATORS:
                if pattern.search(title_lower):
                    return True, f"Login/Verification prompt detected: '{title}'. Please complete login manually."

            # Check for visible login buttons / forms
            login_buttons = page.locator("button:has-text('Log in'), button:has-text('Sign in'), a:has-text('Log in')")
            if await login_buttons.count() > 0:
                # If page is ChatGPT or Gmail landing page without active session
                if "chatgpt.com" in url and "auth" not in url:
                    # Check if prompt textarea is missing and login button is prominent
                    textarea = page.locator("#prompt-textarea, textarea, div[contenteditable='true']")
                    if await textarea.count() == 0:
                        return True, "ChatGPT session not logged in. Please log in to ChatGPT in this Chrome profile."

            return False, ""
        except Exception:
            return False, ""

    async def type_into_element_visibly(
        self,
        locator: Locator,
        text: str,
        token: Optional[CancellationToken] = None,
        delay_ms: float = 12.0,
    ) -> bool:
        """Type text into element character by character with visible feedback and cancellation support."""
        if token:
            token.raise_if_cancelled()

        # Click element to focus
        await locator.first.click(timeout=5000)
        await asyncio.sleep(0.1)

        # For long text (e.g. paragraphs or email bodies), use fast sequential chunk typing or fill + type
        if len(text) > 300:
            # Chunked typing to keep UI responsive and visible without stalling for minutes
            chunk_size = 50
            for i in range(0, len(text), chunk_size):
                if token:
                    token.raise_if_cancelled()
                chunk = text[i : i + chunk_size]
                await locator.first.press_sequentially(chunk, delay=5)
                await asyncio.sleep(0.02)
        else:
            # Visible character typing
            for char in text:
                if token:
                    token.raise_if_cancelled()
                await locator.first.press_sequentially(char, delay=int(delay_ms))

        return True

    async def wait_for_streaming_completion(
        self,
        stop_indicator_locator: Locator,
        done_indicator_locator: Optional[Locator] = None,
        max_wait_seconds: float = 45.0,
        poll_interval_seconds: float = 0.5,
        token: Optional[CancellationToken] = None,
    ) -> bool:
        """Wait semantically for text streaming or generation to complete (e.g. in ChatGPT)."""
        start_time = time.time()

        # Brief initial wait for generation to start
        await asyncio.sleep(1.0)

        while (time.time() - start_time) < max_wait_seconds:
            if token:
                token.raise_if_cancelled()

            # If stop indicator is visible, generation is still running
            stop_count = await stop_indicator_locator.count()
            if stop_count == 0:
                # Stop button is gone! Generation completed
                if done_indicator_locator is not None:
                    done_count = await done_indicator_locator.count()
                    if done_count > 0:
                        return True
                else:
                    return True

            await asyncio.sleep(poll_interval_seconds)

        return False
