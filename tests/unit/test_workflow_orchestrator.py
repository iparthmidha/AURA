"""Unit tests for WorkflowOrchestrator plan creation, execution, and cancellation."""

import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock

from aura.workflow.orchestrator import (
    WorkflowOrchestrator,
    TaskPlan,
    WorkflowStep,
    StepType,
)
from aura.workflow.chatgpt import ChatGPTWebResult
from aura.workflow.gmail import GmailWebResult, GmailDraft


@pytest.fixture
def mock_chatgpt():
    mock = MagicMock()
    mock.execute_chatgpt_query_async = AsyncMock(
        return_value=ChatGPTWebResult(
            prompt="summarize quarterly earnings",
            response_text="Here is the summary of quarterly earnings.",
            profile="personal",
            success=True,
            duration_s=2.5,
        )
    )
    return mock


@pytest.fixture
def mock_gmail():
    mock = MagicMock()
    draft = GmailDraft(
        draft_id="draft_123",
        recipient="parthmidha2007@gmail.com",
        subject="Earnings Summary",
        body="Here is the summary of quarterly earnings.",
        profile="personal",
        action_id="action_draft_123",
    )
    mock.compose_draft_async = AsyncMock(
        return_value=GmailWebResult(
            draft=draft,
            profile="personal",
            status="AWAITING_PHYSICAL_CONFIRMATION",
            success=True,
            message="Draft composed and awaiting physical confirmation.",
        )
    )
    mock.cancel_active_draft = MagicMock()
    return mock


def test_plan_workflow_chatgpt_and_gmail(mock_chatgpt, mock_gmail):
    orchestrator = WorkflowOrchestrator(
        chatgpt_workflow=mock_chatgpt,
        gmail_workflow=mock_gmail,
    )
    plan = orchestrator.plan_workflow(
        "ChatGPT se poocho quarterly earnings summary and Parth ko mail draft karo",
        profile="personal",
    )

    assert plan.plan_id.startswith("plan_")
    assert plan.target_profile == "personal"
    assert len(plan.steps) == 2
    assert plan.steps[0].step_type == StepType.CHATGPT_QUERY
    assert plan.steps[1].step_type == StepType.GMAIL_COMPOSE


def test_plan_workflow_chatgpt_only(mock_chatgpt, mock_gmail):
    orchestrator = WorkflowOrchestrator(
        chatgpt_workflow=mock_chatgpt,
        gmail_workflow=mock_gmail,
    )
    plan = orchestrator.plan_workflow(
        "Ask ChatGPT for top 3 startup priorities",
        profile="personal",
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].step_type == StepType.CHATGPT_QUERY


def test_plan_workflow_gmail_only(mock_chatgpt, mock_gmail):
    orchestrator = WorkflowOrchestrator(
        chatgpt_workflow=mock_chatgpt,
        gmail_workflow=mock_gmail,
    )
    plan = orchestrator.plan_workflow(
        "Infinity Chrome mein Gmail kholo and draft an email to team",
        profile="infinity",
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].step_type == StepType.GMAIL_COMPOSE
    assert plan.target_profile == "infinity"


@pytest.mark.anyio
async def test_execute_plan_async_success(mock_chatgpt, mock_gmail):
    orchestrator = WorkflowOrchestrator(
        chatgpt_workflow=mock_chatgpt,
        gmail_workflow=mock_gmail,
    )
    plan = orchestrator.plan_workflow(
        "ChatGPT se poocho quarterly earnings and draft email",
        profile="personal",
    )

    result = await orchestrator.execute_plan_async(plan)
    assert result["success"] is True
    assert plan.status == "COMPLETED"
    assert plan.extracted_context["chatgpt_output"] == "Here is the summary of quarterly earnings."
    assert plan.extracted_context["gmail_draft"].draft_id == "draft_123"


@pytest.mark.anyio
async def test_cancel_all_aborts_active_execution(mock_chatgpt, mock_gmail):
    orchestrator = WorkflowOrchestrator(
        chatgpt_workflow=mock_chatgpt,
        gmail_workflow=mock_gmail,
    )
    plan = orchestrator.plan_workflow(
        "ChatGPT se poocho and draft email",
        profile="personal",
    )

    # Trigger cancel before execution
    orchestrator.cancel_all("Emergency Stop test")
    result = await orchestrator.execute_plan_async(plan)

    assert result["success"] is False
    assert result.get("cancelled") is True
    assert plan.status == "CANCELLED"
    mock_gmail.cancel_active_draft.assert_called()
