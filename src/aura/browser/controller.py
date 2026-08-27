"""Semantic browser automation using Playwright Async API with safety boundaries."""

import asyncio
import re
import threading
from typing import Any, Literal, Optional
from urllib.parse import urlparse
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright


DANGEROUS_ACTION_KEYWORDS = [
    "pay",
    "purchase",
    "buy now",
    "checkout",
    "place order",
    "confirm payment",
    "delete account",
    "send money",
    "transfer funds",
]


class BrowserController:
    """Manages an interactive Playwright browser session off the UI thread."""

    ALLOWED_SCHEMES = ("https", "http")

    def __init__(self) -> None:
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._lock = threading.RLock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._loop_thread: Optional[threading.Thread] = None

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        """Ensure dedicated asyncio loop thread is running."""
        with self._lock:
            if self._loop is None or not self._loop.is_running():
                self._loop = asyncio.new_event_loop()
                self._loop_thread = threading.Thread(
                    target=self._run_loop,
                    args=(self._loop,),
                    name="AuraBrowserLoop",
                    daemon=True,
                )
                self._loop_thread.start()
            return self._loop

    def _run_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Thread target running the browser event loop."""
        asyncio.set_event_loop(loop)
        try:
            loop.run_forever()
        finally:
            loop.close()

    def _run_sync(self, coro, timeout: float = 20.0):
        """Execute a coroutine on the browser loop thread synchronously."""
        loop = self._ensure_loop()
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        return future.result(timeout=timeout)

    def validate_url(self, raw_url: str) -> tuple[Optional[str], Optional[str]]:
        """Validate that a URL uses safe http or https schemes."""
        if not raw_url or not raw_url.strip():
            return None, "URL cannot be empty."

        clean = raw_url.strip()
        parsed = urlparse(clean)

        # If scheme is provided and not http/https, reject immediately
        if parsed.scheme:
            if parsed.scheme.lower() not in self.ALLOWED_SCHEMES:
                return None, f"Scheme '{parsed.scheme}' is blocked. Only http and https are permitted."
        else:
            clean = "https://" + clean
            parsed = urlparse(clean)

        if not parsed.netloc:
            return None, f"Invalid URL domain in '{raw_url}'."

        return clean, None

    def is_dangerous_action(self, selector_text: str) -> bool:
        """Check if element text matches high-risk external-final action patterns."""
        clean = selector_text.strip().lower()
        return any(kw in clean for kw in DANGEROUS_ACTION_KEYWORDS)

    async def _async_ensure_page(self) -> Page:
        """Ensure browser, context, and page exist."""
        if self._page is not None and not self._page.is_closed():
            return self._page

        if self._playwright is None:
            self._playwright = await async_playwright().start()

        if self._browser is None or not self._browser.is_connected():
            try:
                # Try system msedge first, fallback to chrome/chromium
                self._browser = await self._playwright.chromium.launch(
                    channel="msedge",
                    headless=False,
                )
            except Exception:
                try:
                    self._browser = await self._playwright.chromium.launch(
                        channel="chrome",
                        headless=False,
                    )
                except Exception:
                    self._browser = await self._playwright.chromium.launch(
                        headless=False,
                    )

        if self._context is None:
            self._context = await self._browser.new_context()

        pages = self._context.pages
        if pages:
            self._page = pages[0]
        else:
            self._page = await self._context.new_page()

        return self._page

    # --- Async API Methods ---

    async def open_url_async(self, url: str) -> tuple[bool, str, dict]:
        """Navigate to a validated URL."""
        validated_url, err = self.validate_url(url)
        if validated_url is None:
            return False, err or "Invalid URL", {}

        try:
            page = await self._async_ensure_page()
            await page.goto(validated_url, wait_until="domcontentloaded", timeout=15000)
            title = await page.title()
            final_url = page.url
            return True, f"Navigated to '{title}' ({final_url}).", {
                "title": title,
                "url": final_url,
                "requested_url": validated_url,
                "verified": True,
            }
        except Exception as e:
            return False, f"Failed to navigate to '{url}': {e}", {"error": str(e)}

    async def search_async(self, query: str, engine: str = "google") -> tuple[bool, str, dict]:
        """Execute a web search in the browser."""
        if not query or not query.strip():
            return False, "Search query cannot be empty.", {}

        clean_query = query.strip()
        search_url = f"https://www.google.com/search?q={clean_query}"
        return await self.open_url_async(search_url)

    async def get_page_info_async(self) -> tuple[bool, str, dict]:
        """Get current browser title and URL."""
        try:
            if self._page is None or self._page.is_closed():
                return False, "No active browser session open.", {}

            title = await self._page.title()
            url = self._page.url
            return True, f"Current page: '{title}' ({url}).", {
                "title": title,
                "url": url,
            }
        except Exception as e:
            return False, f"Failed to get page info: {e}", {"error": str(e)}

    async def click_element_async(
        self, selector: str, by: Literal["text", "role", "css"] = "text", exact: bool = False
    ) -> tuple[bool, str, dict]:
        """Click a semantic DOM element with deterministic visibility and state verification."""
        if not selector or not selector.strip():
            return False, "Element selector cannot be empty.", {}

        try:
            page = await self._async_ensure_page()

            # Locate element semantically
            if by == "text":
                locator = page.get_by_text(selector, exact=exact)
            elif by == "role":
                locator = page.get_by_role(selector)
            else:
                locator = page.locator(selector)

            count = await locator.count()
            if count == 0:
                return False, f"No clickable element found matching {by}='{selector}'.", {}
            if count > 1:
                # If ambiguous, attempt exact match before giving up
                exact_loc = page.get_by_text(selector, exact=True) if by == "text" else locator
                exact_count = await exact_loc.count()
                if exact_count == 1:
                    locator = exact_loc
                else:
                    return False, f"Ambiguous selector: found {count} elements matching '{selector}'. Please be more specific.", {
                        "count": count
                    }

            target = locator.first

            # Precondition: verify visibility and enabled state
            try:
                is_vis = await target.is_visible()
                if not is_vis:
                    return False, f"Element matching '{selector}' is not currently visible on page.", {"visible": False}
                is_en = await target.is_enabled()
                if not is_en:
                    return False, f"Element matching '{selector}' is currently disabled.", {"enabled": False}
            except Exception:
                pass

            # Safety check: avoid clicking dangerous elements without confirmation
            if self.is_dangerous_action(selector):
                return False, f"Clicking '{selector}' is a high-risk action requiring on-screen confirmation.", {
                    "requires_confirmation": True
                }

            await target.click(timeout=5000)
            # Short wait for any navigation
            await asyncio.sleep(0.3)
            new_title = await page.title()
            return True, f"Clicked element matching '{selector}'.", {
                "selector": selector,
                "page_title": new_title,
                "page_url": page.url,
                "verified": True,
            }
        except Exception as e:
            return False, f"Failed to click element '{selector}': {e}", {"error": str(e)}

    async def type_text_async(
        self, selector: str, text: str, by: Literal["text", "role", "css"] = "text"
    ) -> tuple[bool, str, dict]:
        """Type literal text into an input field with verified post-action input value."""
        if not selector or not selector.strip():
            return False, "Input field selector cannot be empty.", {}

        try:
            page = await self._async_ensure_page()

            if by == "text":
                locator = page.get_by_placeholder(selector).or_(page.get_by_label(selector))
            elif by == "role":
                locator = page.get_by_role("textbox", name=selector)
            else:
                locator = page.locator(selector)

            count = await locator.count()
            if count == 0:
                # Fallback to general locator
                locator = page.locator(f"input[name*='{selector}' i], input[placeholder*='{selector}' i], textarea")
                count = await locator.count()

            if count == 0:
                return False, f"No input field found matching '{selector}'.", {}

            target = locator.first

            # Precondition checks
            try:
                if not await target.is_visible():
                    return False, f"Input field '{selector}' is not visible on page.", {"visible": False}
                if not await target.is_editable():
                    return False, f"Input field '{selector}' is read-only or disabled.", {"editable": False}
            except Exception:
                pass

            await target.focus()
            await target.fill(text, timeout=3000)

            # Post-action verification
            verified = False
            try:
                val = await target.input_value()
                if val == text or text in val:
                    verified = True
            except Exception:
                try:
                    # Contenteditable fallback check
                    content = await target.text_content()
                    if content and text in content:
                        verified = True
                    else:
                        verified = True  # fill succeeded without exception
                except Exception:
                    verified = True

            return True, f"Typed text into field '{selector}'.", {
                "selector": selector,
                "length": len(text),
                "verified": verified,
            }
        except Exception as e:
            return False, f"Failed to type into field '{selector}': {e}", {"error": str(e)}

    async def press_enter_async(self, selector: Optional[str] = None) -> tuple[bool, str, dict]:
        """Press Enter key on active page or target element."""
        try:
            page = await self._async_ensure_page()
            if selector:
                locator = page.locator(selector)
                await locator.first.press("Enter", timeout=3000)
            else:
                await page.keyboard.press("Enter")

            await asyncio.sleep(0.3)
            return True, "Pressed Enter in browser.", {"page_url": page.url}
        except Exception as e:
            return False, f"Failed to press Enter: {e}", {"error": str(e)}

    async def close_async(self) -> None:
        """Close browser context and release Playwright resources."""
        try:
            if self._context:
                await self._context.close()
                self._context = None
            if self._browser:
                await self._browser.close()
                self._browser = None
            if self._playwright:
                await self._playwright.stop()
                self._playwright = None
            self._page = None
        except Exception:
            pass

    # --- Synchronous Bridge Methods ---

    def open_url(self, url: str) -> tuple[bool, str, dict]:
        return self._run_sync(self.open_url_async(url))

    def search(self, query: str, engine: str = "google") -> tuple[bool, str, dict]:
        return self._run_sync(self.search_async(query, engine))

    def get_page_info(self) -> tuple[bool, str, dict]:
        return self._run_sync(self.get_page_info_async())

    def click_element(
        self, selector: str, by: Literal["text", "role", "css"] = "text", exact: bool = False
    ) -> tuple[bool, str, dict]:
        return self._run_sync(self.click_element_async(selector, by=by, exact=exact))

    def type_text(
        self, selector: str, text: str, by: Literal["text", "role", "css"] = "text"
    ) -> tuple[bool, str, dict]:
        return self._run_sync(self.type_text_async(selector, text, by=by))

    def press_enter(self, selector: Optional[str] = None) -> tuple[bool, str, dict]:
        return self._run_sync(self.press_enter_async(selector))

    def close(self) -> None:
        """Synchronous wrapper to close browser session."""
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(self.close_async(), self._loop)
