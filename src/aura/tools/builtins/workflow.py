"""Built-in tools for visible daily-work workflows: ChatGPT web tasks, Gmail compose & physical confirmation."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Optional, TYPE_CHECKING
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, RiskPolicy, ToolCategory, ToolResult
from aura.workflow.chatgpt import ChatGPTWebWorkflow
from aura.workflow.gmail import GmailWebWorkflow

if TYPE_CHECKING:
    from aura.security.confirmation import ConfirmationEngine

logger = logging.getLogger(__name__)


# --- 1. ChatGPT Web Task Tool ---

class ChatGPTWebTaskArgs(BaseModel):
    query: str = Field(
        description="The prompt to ask ChatGPT on its visible web interface."
    )
    profile: Optional[str] = Field(
        default="personal",
        description="Chrome profile to use: 'personal' (default), 'infinity', or 'college'.",
    )


class ChatGPTWebTaskTool(BaseTool):
    """Executes a visible ChatGPT query in the user's real Chrome profile without OpenAI API."""

    def __init__(self, workflow: Optional[ChatGPTWebWorkflow] = None) -> None:
        super().__init__(
            name="chatgpt_web_task",
            description=(
                "Visibly opens ChatGPT (chatgpt.com) in Google Chrome (Personal by default, or Infinity/College), "
                "types the prompt, submits it, waits for the response, and extracts the answer. "
                "Never uses the OpenAI API."
            ),
            args_model=ChatGPTWebTaskArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.workflow = workflow or ChatGPTWebWorkflow()

    def execute(self, args: ChatGPTWebTaskArgs, action_id: str) -> ToolResult:
        if not args.query or not args.query.strip():
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message="Query prompt cannot be empty.",
                error_code="EMPTY_QUERY",
                error_message="Query prompt cannot be empty.",
            )

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        res = loop.run_until_complete(
            self.workflow.execute_chatgpt_query_async(query=args.query, profile=args.profile)
        )

        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=res.success,
            verified=res.success,
            user_message=res.response_text if res.success else (res.error or "Failed to query ChatGPT"),
            payload={
                "prompt": res.prompt,
                "profile": res.profile,
                "duration_s": res.duration_s,
            },
            error_code=None if res.success else "CHATGPT_WEB_ERROR",
            error_message=None if res.success else res.error,
        )


# --- 2. Gmail Compose Draft Tool ---

class GmailComposeDraftArgs(BaseModel):
    recipient: str = Field(
        description="The destination email address (e.g. 'parthmidha2007@gmail.com')."
    )
    subject: str = Field(
        description="The email subject line."
    )
    body: str = Field(
        description="The email message body text."
    )
    profile: Optional[str] = Field(
        default="personal",
        description="Chrome profile to use: 'personal' (default), 'infinity', or 'college'.",
    )


class GmailComposeDraftTool(BaseTool):
    """Composes a visible email draft in Gmail and holds it for mandatory physical confirmation."""

    def __init__(self, workflow: Optional[GmailWebWorkflow] = None) -> None:
        super().__init__(
            name="gmail_compose_draft",
            description=(
                "Visibly opens Gmail (mail.google.com) in the requested real Chrome profile, clicks Compose, "
                "types recipient, subject, and body, and leaves the draft open for review. "
                "Never sends automatically; requires physical on-screen user confirmation. Never uses Google APIs."
            ),
            args_model=GmailComposeDraftArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.workflow = workflow or GmailWebWorkflow()

    def execute(self, args: GmailComposeDraftArgs, action_id: str) -> ToolResult:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        res = loop.run_until_complete(
            self.workflow.compose_draft_async(
                recipient=args.recipient,
                subject=args.subject,
                body=args.body,
                profile=args.profile,
            )
        )

        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=res.success,
            verified=res.success,
            user_message=res.message,
            payload={
                "status": res.status,
                "profile": res.profile,
                "draft_id": res.draft.draft_id if res.draft else None,
                "action_id": res.draft.action_id if res.draft else None,
                "requires_physical_confirmation": True,
            },
            error_code=None if res.success else "GMAIL_COMPOSE_ERROR",
            error_message=None if res.success else res.error,
        )


# --- 3. Gmail Update Draft Tool ---

class GmailUpdateDraftArgs(BaseModel):
    new_subject: Optional[str] = Field(
        default=None,
        description="Updated subject line, if modified.",
    )
    new_body: Optional[str] = Field(
        default=None,
        description="Updated body text, if modified.",
    )
    new_recipient: Optional[str] = Field(
        default=None,
        description="Updated recipient email, if modified.",
    )


class GmailUpdateDraftTool(BaseTool):
    """Updates an active Gmail draft and invalidates previous physical confirmation."""

    def __init__(self, workflow: Optional[GmailWebWorkflow] = None) -> None:
        super().__init__(
            name="gmail_update_draft",
            description=(
                "Updates an active Gmail draft's subject or body and explicitly invalidates any pending physical confirmation."
            ),
            args_model=GmailUpdateDraftArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.workflow = workflow or GmailWebWorkflow()

    def execute(self, args: GmailUpdateDraftArgs, action_id: str) -> ToolResult:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        res = loop.run_until_complete(
            self.workflow.update_draft_async(
                new_subject=args.new_subject,
                new_body=args.new_body,
                new_recipient=args.new_recipient,
            )
        )

        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=res.success,
            verified=res.success,
            user_message=res.message,
            payload={
                "status": res.status,
                "draft_id": res.draft.draft_id if res.draft else None,
                "action_id": res.draft.action_id if res.draft else None,
                "requires_physical_confirmation": True,
            },
            error_code=None if res.success else "GMAIL_UPDATE_ERROR",
            error_message=None if res.success else res.error,
        )


# --- 4. Gmail Send Confirmed Tool ---

class GmailSendConfirmedArgs(BaseModel):
    action_id: str = Field(
        description="The exact action ID bound to the verified draft."
    )


class GmailSendConfirmedTool(BaseTool):
    """Sends a physically confirmed email draft in Gmail."""

    def __init__(self, workflow: Optional[GmailWebWorkflow] = None) -> None:
        super().__init__(
            name="gmail_send_confirmed",
            description=(
                "Physically dispatches the open Gmail draft after explicit on-screen physical user confirmation. "
                "Spoken confirmation alone is strictly prohibited."
            ),
            args_model=GmailSendConfirmedArgs,
            category=ToolCategory.EXTERNAL_FINAL,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
            requires_unlocked=True,
        )
        self.workflow = workflow or GmailWebWorkflow()

    def execute(self, args: GmailSendConfirmedArgs, action_id: str) -> ToolResult:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        res = loop.run_until_complete(
            self.workflow.send_draft_confirmed_async(action_id=args.action_id)
        )

        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=res.success,
            verified=res.success,
            user_message=res.message,
            payload={
                "status": res.status,
                "profile": res.profile,
            },
            error_code=None if res.success else "GMAIL_SEND_ERROR",
            error_message=None if res.success else res.error,
        )
