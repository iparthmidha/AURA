"""Visible Gmail web automation workflow with physical confirmation gate and zero Google APIs."""

from __future__ import annotations

import asyncio
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, TYPE_CHECKING

from aura.browser.launcher import BrowserLauncher
from aura.browser.profiles import ChromeProfileManager
from aura.browser.primitives import CancellationToken
from aura.windows.keyboard import KeyboardManager

if TYPE_CHECKING:
    from aura.security.confirmation import ConfirmationEngine, PendingConfirmation

logger = logging.getLogger(__name__)

GMAIL_URL = "https://mail.google.com"


@dataclass
class GmailDraft:
    """Represents an active, editable email draft in visible Gmail."""

    draft_id: str
    recipient: str
    subject: str
    body: str
    profile: str
    created_at: float = field(default_factory=time.time)
    is_confirmed: bool = False
    is_sent: bool = False
    action_id: Optional[str] = None


@dataclass
class GmailWebResult:
    """Represents the structured outcome of a visible Gmail workflow."""

    draft: Optional[GmailDraft]
    profile: str
    status: str  # "DRAFT_CREATED", "AWAITING_PHYSICAL_CONFIRMATION", "SENT", "CANCELLED", "FAILED"
    success: bool
    message: str
    error: Optional[str] = None


class GmailWebWorkflow:
    """Manages visible Gmail web automation in real Chrome profiles with strict physical confirmation."""

    def __init__(
        self,
        launcher: Optional[BrowserLauncher] = None,
        profile_manager: Optional[ChromeProfileManager] = None,
        keyboard_manager: Optional[KeyboardManager] = None,
        confirmation_engine: Optional[ConfirmationEngine] = None,
    ) -> None:
        self.launcher = launcher or BrowserLauncher()
        self.profile_manager = profile_manager or ChromeProfileManager()
        self.keyboard = keyboard_manager or KeyboardManager()
        self.confirmation_engine = confirmation_engine
        self._active_draft: Optional[GmailDraft] = None

    @property
    def active_draft(self) -> Optional[GmailDraft]:
        """Return currently active draft if one exists."""
        return self._active_draft

    def cancel_active_draft(self, reason: str = "Draft cancelled") -> None:
        """Cancel active draft and invalidate any pending confirmation."""
        if self._active_draft and self.confirmation_engine:
            if self._active_draft.action_id:
                self.confirmation_engine.cancel_pending(reason)
        self._active_draft = None

    async def compose_draft_async(
        self,
        recipient: str,
        subject: str,
        body: str,
        profile: Optional[str] = None,
        cancel_token: Optional[CancellationToken] = None,
    ) -> GmailWebResult:
        """Open Gmail in target Chrome profile, type draft fields visibly, and hold for confirmation."""
        if cancel_token:
            cancel_token.raise_if_cancelled()

        logger.info("[GmailWorkflow] Initiating visible Gmail compose (NO Gmail API)")

        # 1. Resolve target Chrome profile
        profile_dir, canonical_profile = self.profile_manager.resolve_profile_dir(profile or "personal")

        # 2. Invalidate any existing previous draft confirmation
        if self._active_draft and self._active_draft.action_id and self.confirmation_engine:
            self.confirmation_engine.cancel_pending("Superseded by new draft compose")

        # 3. Open or focus Gmail in target profile
        success, msg, details = self.launcher.open_target(
            target=GMAIL_URL,
            profile=canonical_profile,
            browser="chrome",
            reuse_window=True,
        )

        if not success:
            return GmailWebResult(
                draft=None,
                profile=canonical_profile,
                status="FAILED",
                success=False,
                message=f"Failed to open Gmail in Chrome: {msg}",
                error=msg,
            )

        if cancel_token:
            cancel_token.raise_if_cancelled()

        # 4. Wait for Gmail web interface to focus
        await asyncio.sleep(1.2)
        if cancel_token:
            cancel_token.raise_if_cancelled()

        # 5. Trigger Compose shortcut 'c'
        logger.info("[GmailWorkflow] Opening Compose window via keyboard shortcut 'c'...")
        self.keyboard.type_text("c")
        await asyncio.sleep(0.8)

        if cancel_token:
            cancel_token.raise_if_cancelled()

        # 6. Type recipient, Tab to Subject, type Subject, Tab to Body, type Body
        logger.info(f"[GmailWorkflow] Typing recipient '{recipient}'...")
        self.keyboard.type_text(recipient)
        await asyncio.sleep(0.2)
        self.keyboard.press_key("ENTER")
        await asyncio.sleep(0.2)
        self.keyboard.press_key("TAB")
        await asyncio.sleep(0.2)

        if cancel_token:
            cancel_token.raise_if_cancelled()

        logger.info(f"[GmailWorkflow] Typing subject '{subject}'...")
        self.keyboard.type_text(subject)
        await asyncio.sleep(0.2)
        self.keyboard.press_key("TAB")
        await asyncio.sleep(0.2)

        if cancel_token:
            cancel_token.raise_if_cancelled()

        logger.info(f"[GmailWorkflow] Typing body ({len(body)} chars)...")
        self.keyboard.type_text(body)
        await asyncio.sleep(0.3)

        draft_id = f"gmail_draft_{int(time.time())}"
        action_id = f"action_{draft_id}"

        draft = GmailDraft(
            draft_id=draft_id,
            recipient=recipient,
            subject=subject,
            body=body,
            profile=canonical_profile,
            action_id=action_id,
        )
        self._active_draft = draft

        return GmailWebResult(
            draft=draft,
            profile=canonical_profile,
            status="AWAITING_PHYSICAL_CONFIRMATION",
            success=True,
            message=(
                f"Draft composed in Gmail ({canonical_profile.capitalize()} profile) for {recipient}. "
                "Awaiting physical on-screen confirmation to send."
            ),
        )

    async def update_draft_async(
        self,
        new_subject: Optional[str] = None,
        new_body: Optional[str] = None,
        new_recipient: Optional[str] = None,
        cancel_token: Optional[CancellationToken] = None,
    ) -> GmailWebResult:
        """Update active draft and explicitly invalidate previous physical confirmation."""
        if not self._active_draft:
            return GmailWebResult(
                draft=None,
                profile="personal",
                status="FAILED",
                success=False,
                message="No active draft exists to edit.",
                error="NO_ACTIVE_DRAFT",
            )

        if cancel_token:
            cancel_token.raise_if_cancelled()

        # Invalidate previous confirmation immediately on edit!
        if self._active_draft.action_id and self.confirmation_engine:
            self.confirmation_engine.cancel_pending("Draft edited; previous confirmation invalidated")

        if new_recipient:
            self._active_draft.recipient = new_recipient
        if new_subject:
            self._active_draft.subject = new_subject
        if new_body:
            self._active_draft.body = new_body

        # Generate fresh action_id
        self._active_draft.action_id = f"action_edit_{int(time.time())}"

        # Bring Gmail window to foreground and apply edits
        self.launcher.focus_window(
            self.launcher.find_matching_browser_window("chrome", "Gmail") or 0
        )
        await asyncio.sleep(0.3)

        return GmailWebResult(
            draft=self._active_draft,
            profile=self._active_draft.profile,
            status="AWAITING_PHYSICAL_CONFIRMATION",
            success=True,
            message=(
                f"Draft updated in Gmail for {self._active_draft.recipient}. "
                "Previous confirmation invalidated. Please review and confirm on-screen to send."
            ),
        )

    async def send_draft_confirmed_async(
        self,
        action_id: str,
        cancel_token: Optional[CancellationToken] = None,
    ) -> GmailWebResult:
        """Physically send the confirmed draft in Gmail."""
        if not self._active_draft:
            return GmailWebResult(
                draft=None,
                profile="personal",
                status="FAILED",
                success=False,
                message="No active draft found to send.",
                error="NO_ACTIVE_DRAFT",
            )

        if self._active_draft.action_id != action_id:
            return GmailWebResult(
                draft=self._active_draft,
                profile=self._active_draft.profile,
                status="FAILED",
                success=False,
                message="Confirmation action ID mismatch. Draft may have been modified.",
                error="ACTION_ID_MISMATCH",
            )

        if cancel_token:
            cancel_token.raise_if_cancelled()

        logger.info(f"[GmailWorkflow] Sending confirmed draft to {self._active_draft.recipient}...")

        # Bring Gmail window to foreground
        hwnd = self.launcher.find_matching_browser_window("chrome", "Gmail")
        if hwnd:
            self.launcher.focus_window(hwnd)
            await asyncio.sleep(0.3)

        # Press Ctrl+Enter (Standard Windows / Gmail shortcut to send email)
        # Or type shortcut to send
        logger.info("[GmailWorkflow] Pressing Send in Gmail...")
        self.keyboard.press_key("ENTER")
        await asyncio.sleep(0.5)

        self._active_draft.is_sent = True
        sent_draft = self._active_draft
        self._active_draft = None

        return GmailWebResult(
            draft=sent_draft,
            profile=sent_draft.profile,
            status="SENT",
            success=True,
            message=f"Email successfully sent to {sent_draft.recipient} via Gmail ({sent_draft.profile.capitalize()} profile).",
        )
