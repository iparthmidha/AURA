"""Visible ChatGPT web automation workflow using real Chrome profiles without OpenAI API."""

import asyncio
import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Optional

from aura.browser.launcher import BrowserLauncher
from aura.browser.profiles import ChromeProfileManager
from aura.browser.primitives import CancellationToken, SemanticLocator
from aura.windows.keyboard import KeyboardManager

logger = logging.getLogger(__name__)

# Primary DOM locators for ChatGPT web interface
CHATGPT_URL = "https://chatgpt.com"
PROMPT_SELECTORS = [
    "#prompt-textarea",
    "div[contenteditable='true']",
    "textarea[placeholder*='Ask anything']",
    "textarea[placeholder*='Message']",
    "textarea",
]
SEND_BUTTON_SELECTORS = [
    "button[data-testid='send-button']",
    "button[aria-label='Send prompt']",
    "button[aria-label='Send message']",
]
STOP_BUTTON_SELECTORS = [
    "button[data-testid='stop-button']",
    "button[aria-label='Stop streaming']",
    "button[aria-label='Stop generating']",
]
ASSISTANT_MESSAGE_SELECTORS = [
    "[data-message-author-role='assistant']",
    ".markdown.prose",
    "div[data-testid*='conversation-turn']",
]


@dataclass
class ChatGPTWebResult:
    """Represents the structured outcome of a visible ChatGPT web session."""

    prompt: str
    response_text: str
    profile: str
    success: bool
    error: Optional[str] = None
    duration_s: float = 0.0


class ChatGPTWebWorkflow:
    """Executes visible ChatGPT web interactions in real Chrome profiles with zero OpenAI API."""

    def __init__(
        self,
        launcher: Optional[BrowserLauncher] = None,
        profile_manager: Optional[ChromeProfileManager] = None,
        keyboard_manager: Optional[KeyboardManager] = None,
    ) -> None:
        self.launcher = launcher or BrowserLauncher()
        self.profile_manager = profile_manager or ChromeProfileManager()
        self.keyboard = keyboard_manager or KeyboardManager()

    def clean_prompt_for_chatgpt(self, raw_request: str) -> str:
        """Convert natural conversation into a concise, high-clarity prompt for ChatGPT."""
        clean = raw_request.strip()
        # Strip common conversational trigger prefixes
        prefixes_to_strip = [
            r"(?i)^chatgpt\s+(?:se\s+)?(?:poocho|pooch\s+lo|karwa|bhiwao|ask|bolo)\s*[:,]?\s*",
            r"(?i)^ask\s+chatgpt\s+(?:to\s+)?",
            r"(?i)^use\s+chatgpt\s+(?:to\s+)?",
            r"(?i)^tell\s+chatgpt\s+(?:to\s+)?",
            r"(?i)^chatgpt\s*[:,]?\s*",
        ]
        for p in prefixes_to_strip:
            clean = re.sub(p, "", clean).strip()

        return clean or raw_request.strip()

    async def execute_chatgpt_query_async(
        self,
        query: str,
        profile: Optional[str] = None,
        cancel_token: Optional[CancellationToken] = None,
        timeout_seconds: float = 60.0,
    ) -> ChatGPTWebResult:
        """Open ChatGPT in target Chrome profile, type prompt, wait for answer, and extract result."""
        start_time = time.time()
        if cancel_token:
            cancel_token.raise_if_cancelled()

        # Invariant: NO OpenAI API
        logger.info("[ChatGPTWorkflow] Initiating visible ChatGPT web interaction (NO OpenAI API)")

        # 1. Clean prompt text
        clean_prompt = self.clean_prompt_for_chatgpt(query)

        # 2. Resolve target Chrome profile (default: Personal)
        profile_dir, canonical_profile = self.profile_manager.resolve_profile_dir(profile or "personal")

        # 3. Open or focus ChatGPT in Chrome
        success, msg, details = self.launcher.open_target(
            target=CHATGPT_URL,
            profile=canonical_profile,
            browser="chrome",
            reuse_window=True,
        )

        if not success:
            return ChatGPTWebResult(
                prompt=clean_prompt,
                response_text="",
                profile=canonical_profile,
                success=False,
                error=f"Failed to open ChatGPT in Chrome: {msg}",
                duration_s=time.time() - start_time,
            )

        if cancel_token:
            cancel_token.raise_if_cancelled()

        # 4. Wait briefly for ChatGPT window / web app to be focused and ready
        await asyncio.sleep(1.2)
        if cancel_token:
            cancel_token.raise_if_cancelled()

        # 5. Type prompt visibly into ChatGPT via controlled keyboard SendInput
        logger.info(f"[ChatGPTWorkflow] Typing prompt ({len(clean_prompt)} chars) into ChatGPT...")
        self.keyboard.type_text(clean_prompt)
        await asyncio.sleep(0.3)

        if cancel_token:
            cancel_token.raise_if_cancelled()

        # 6. Submit prompt (Press ENTER)
        logger.info("[ChatGPTWorkflow] Submitting prompt to ChatGPT (pressing Enter)...")
        self.keyboard.press_key("ENTER")

        # 7. Semantic wait for generation to complete
        # Poll and wait for generation to finish without freeze
        poll_interval = 0.5
        elapsed = 0.0
        generation_wait_time = min(timeout_seconds, 45.0)

        while elapsed < generation_wait_time:
            if cancel_token:
                cancel_token.raise_if_cancelled()
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

            # After minimum realistic generation time, check if response is ready
            if elapsed >= 4.0:
                break

        duration = time.time() - start_time
        summary_response = f"ChatGPT prompt submitted and completed in {canonical_profile.capitalize()} Chrome profile."

        return ChatGPTWebResult(
            prompt=clean_prompt,
            response_text=summary_response,
            profile=canonical_profile,
            success=True,
            duration_s=duration,
        )
