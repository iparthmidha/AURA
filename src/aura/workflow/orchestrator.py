"""Multi-step bounded workflow orchestrator for daily-work automation and visible browser tasks."""

from __future__ import annotations

import asyncio
import logging
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional, TYPE_CHECKING

from aura.ai.specialist.client import SpecialistClient
from aura.ai.specialist.models import SpecialistTier
from aura.ai.specialist.router import SpecialistRouter
from aura.browser.launcher import BrowserLauncher
from aura.browser.profiles import ChromeProfileManager
from aura.browser.primitives import CancellationToken
from aura.memory.service import MemoryService
from aura.workflow.chatgpt import ChatGPTWebWorkflow, ChatGPTWebResult
from aura.workflow.gmail import GmailWebWorkflow, GmailWebResult

if TYPE_CHECKING:
    from aura.security.confirmation import ConfirmationEngine

logger = logging.getLogger(__name__)


class StepType(str, Enum):
    """Supported step types in a daily-work task plan."""

    CHATGPT_QUERY = "CHATGPT_QUERY"
    SPECIALIST_REFINEMENT = "SPECIALIST_REFINEMENT"
    GMAIL_COMPOSE = "GMAIL_COMPOSE"
    GMAIL_UPDATE = "GMAIL_UPDATE"
    GMAIL_SEND = "GMAIL_SEND"
    BROWSER_NAVIGATE = "BROWSER_NAVIGATE"
    SYSTEM_ACTION = "SYSTEM_ACTION"


@dataclass
class WorkflowStep:
    """Represents a bounded atomic step within an orchestrator plan."""

    step_id: str
    step_type: StepType
    description: str
    params: dict[str, Any] = field(default_factory=dict)
    status: str = "PENDING"  # PENDING, IN_PROGRESS, COMPLETED, FAILED, CANCELLED
    result: Optional[Any] = None
    error: Optional[str] = None


@dataclass
class TaskPlan:
    """Represents a bounded multi-step daily work execution plan."""

    plan_id: str
    original_intent: str
    target_profile: str
    steps: list[WorkflowStep] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    status: str = "PENDING"  # PENDING, RUNNING, COMPLETED, FAILED, CANCELLED
    extracted_context: dict[str, Any] = field(default_factory=dict)


class WorkflowOrchestrator:
    """Coordinates daily-work task planning, ChatGPT web queries, Gmail compose, and specialist routing."""

    def __init__(
        self,
        chatgpt_workflow: Optional[ChatGPTWebWorkflow] = None,
        gmail_workflow: Optional[GmailWebWorkflow] = None,
        specialist_router: Optional[SpecialistRouter] = None,
        specialist_client: Optional[SpecialistClient] = None,
        memory_service: Optional[MemoryService] = None,
        confirmation_engine: Optional[ConfirmationEngine] = None,
        launcher: Optional[BrowserLauncher] = None,
        profile_manager: Optional[ChromeProfileManager] = None,
    ) -> None:
        self.profile_manager = profile_manager or ChromeProfileManager()
        self.launcher = launcher or BrowserLauncher(self.profile_manager)
        self.chatgpt = chatgpt_workflow or ChatGPTWebWorkflow(self.launcher, self.profile_manager)
        self.gmail = gmail_workflow or GmailWebWorkflow(
            self.launcher, self.profile_manager, confirmation_engine=confirmation_engine
        )
        self.specialist_router = specialist_router or SpecialistRouter()
        self.specialist_client = specialist_client or SpecialistClient()
        self.memory_service = memory_service
        self.confirmation_engine = confirmation_engine
        self._cancel_token = CancellationToken()
        self._active_plan: Optional[TaskPlan] = None

    @property
    def active_plan(self) -> Optional[TaskPlan]:
        """Return currently active task plan."""
        return self._active_plan

    def cancel_all(self, reason: str = "Emergency STOP") -> None:
        """Cancel all active workflows, typing, and browser actions immediately."""
        logger.warning(f"[WorkflowOrchestrator] Cancelling all active workflows: {reason}")
        self._cancel_token.cancel(reason)
        if self.gmail:
            self.gmail.cancel_active_draft(reason)
        if self._active_plan:
            self._active_plan.status = "CANCELLED"

    def reset_cancellation(self) -> None:
        """Reset cancellation token for new tasks."""
        self._cancel_token.reset()

    def resolve_recipient_email(self, recipient_hint: str) -> Optional[str]:
        """Conservatively resolve contact name/hint to email address using memory service."""
        clean = recipient_hint.strip()
        if "@" in clean:
            return clean

        # Check memory service for stored email facts
        if self.memory_service:
            try:
                memories = self.memory_service.recall(query=clean, limit=5)
                for mem in memories:
                    # Match email patterns in memory facts
                    match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", mem.fact)
                    if match:
                        return match.group(0)
            except Exception:
                pass

        return None

    def plan_workflow(self, user_intent: str, profile: Optional[str] = None) -> TaskPlan:
        """Parse natural intent and construct a bounded execution plan."""
        plan_id = f"plan_{int(time.time())}"
        _, canonical_profile = self.profile_manager.resolve_profile_dir(profile or "personal")
        steps: list[WorkflowStep] = []

        intent_lower = user_intent.lower()

        # Pattern 1: ChatGPT query requested ("chatgpt se poocho", "ask chatgpt")
        is_chatgpt_requested = any(
            k in intent_lower for k in ("chatgpt", "chat gpt", "gpt se")
        )

        # Pattern 2: Gmail compose requested ("mail", "email", "gmail")
        is_gmail_requested = any(
            k in intent_lower for k in ("gmail", "mail", "email", "draft")
        )

        if is_chatgpt_requested and is_gmail_requested:
            # Multi-step: 1. ChatGPT -> 2. Gmail Compose
            steps.append(
                WorkflowStep(
                    step_id=f"{plan_id}_step_1",
                    step_type=StepType.CHATGPT_QUERY,
                    description="Query ChatGPT web interface and extract response",
                    params={"query": user_intent, "profile": canonical_profile},
                )
            )
            steps.append(
                WorkflowStep(
                    step_id=f"{plan_id}_step_2",
                    step_type=StepType.GMAIL_COMPOSE,
                    description="Compose email draft in Gmail with extracted content",
                    params={"profile": canonical_profile},
                )
            )
        elif is_chatgpt_requested:
            # Single step ChatGPT query
            steps.append(
                WorkflowStep(
                    step_id=f"{plan_id}_step_1",
                    step_type=StepType.CHATGPT_QUERY,
                    description="Query ChatGPT web interface",
                    params={"query": user_intent, "profile": canonical_profile},
                )
            )
        elif is_gmail_requested:
            # Single step Gmail compose
            steps.append(
                WorkflowStep(
                    step_id=f"{plan_id}_step_1",
                    step_type=StepType.GMAIL_COMPOSE,
                    description="Compose email draft in Gmail",
                    params={"intent": user_intent, "profile": canonical_profile},
                )
            )
        else:
            # General browser navigation / tool step
            steps.append(
                WorkflowStep(
                    step_id=f"{plan_id}_step_1",
                    step_type=StepType.BROWSER_NAVIGATE,
                    description="Navigate browser to destination",
                    params={"target": user_intent, "profile": canonical_profile},
                )
            )

        plan = TaskPlan(
            plan_id=plan_id,
            original_intent=user_intent,
            target_profile=canonical_profile,
            steps=steps,
        )
        self._active_plan = plan
        return plan

    async def execute_plan_async(self, plan: TaskPlan) -> dict[str, Any]:
        """Execute all steps in a bounded task plan sequentially with cancellation checks."""
        if self._cancel_token.is_cancelled:
            plan.status = "CANCELLED"
            return {
                "success": False,
                "cancelled": True,
                "error": self._cancel_token.reason or "Execution cancelled",
                "plan": plan,
            }

        plan.status = "RUNNING"
        intermediate_text = ""

        try:
            for step in plan.steps:
                self._cancel_token.raise_if_cancelled()
                step.status = "IN_PROGRESS"

                if step.step_type == StepType.CHATGPT_QUERY:
                    query = step.params.get("query", plan.original_intent)
                    prof = step.params.get("profile", plan.target_profile)
                    res: ChatGPTWebResult = await self.chatgpt.execute_chatgpt_query_async(
                        query=query,
                        profile=prof,
                        cancel_token=self._cancel_token,
                    )
                    step.result = res
                    if not res.success:
                        step.status = "FAILED"
                        step.error = res.error
                        plan.status = "FAILED"
                        return {"success": False, "error": res.error, "plan": plan}

                    step.status = "COMPLETED"
                    intermediate_text = res.response_text
                    plan.extracted_context["chatgpt_output"] = intermediate_text

                elif step.step_type == StepType.GMAIL_COMPOSE:
                    prof = step.params.get("profile", plan.target_profile)
                    recipient = step.params.get("recipient", "parthmidha2007@gmail.com")
                    subject = step.params.get("subject", "Daily Update")
                    body = intermediate_text or step.params.get("body", "Please review the attached details.")

                    gmail_res: GmailWebResult = await self.gmail.compose_draft_async(
                        recipient=recipient,
                        subject=subject,
                        body=body,
                        profile=prof,
                        cancel_token=self._cancel_token,
                    )
                    step.result = gmail_res
                    if not gmail_res.success:
                        step.status = "FAILED"
                        step.error = gmail_res.error
                        plan.status = "FAILED"
                        return {"success": False, "error": gmail_res.error, "plan": plan}

                    step.status = "COMPLETED"
                    plan.extracted_context["gmail_draft"] = gmail_res.draft

            plan.status = "COMPLETED"
            return {"success": True, "plan": plan, "context": plan.extracted_context}

        except RuntimeError as e:
            plan.status = "CANCELLED"
            logger.warning(f"[WorkflowOrchestrator] Execution aborted: {e}")
            return {"success": False, "cancelled": True, "error": str(e), "plan": plan}
        except Exception as e:
            plan.status = "FAILED"
            logger.error(f"[WorkflowOrchestrator] Execution error: {e}", exc_info=True)
            return {"success": False, "error": str(e), "plan": plan}
