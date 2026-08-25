"""AURA Workflow Package for multi-step browser and desktop automation."""

from aura.workflow.chatgpt import ChatGPTWebWorkflow, ChatGPTWebResult
from aura.workflow.gmail import GmailWebWorkflow, GmailWebResult, GmailDraft
from aura.workflow.orchestrator import (
    WorkflowOrchestrator,
    TaskPlan,
    WorkflowStep,
    StepType,
)

__all__ = [
    "ChatGPTWebWorkflow",
    "ChatGPTWebResult",
    "GmailWebWorkflow",
    "GmailWebResult",
    "GmailDraft",
    "WorkflowOrchestrator",
    "TaskPlan",
    "WorkflowStep",
    "StepType",
]
