"""Security and privacy invariant tests for AURA V2 daily-work assistant."""

import inspect
import pytest
from unittest.mock import MagicMock

import aura.workflow
import aura.workflow.chatgpt
import aura.workflow.gmail
import aura.workflow.orchestrator
from aura.browser.primitives import SemanticLocator, CancellationToken
from aura.tools.builtins.workflow import GmailSendConfirmedTool
from aura.tools.base import RiskPolicy


def test_zero_openai_api_dependency():
    """Verify that OpenAI API SDK or endpoints are never imported or used in AURA workflows."""
    with pytest.raises(ImportError):
        import openai  # type: ignore

    # Inspect source code of workflow modules to ensure no OpenAI API client imports or endpoints
    chatgpt_source = inspect.getsource(aura.workflow.chatgpt)
    assert "import openai" not in chatgpt_source.lower()
    assert "from openai" not in chatgpt_source.lower()
    assert "api.openai.com" not in chatgpt_source.lower()


def test_zero_google_gmail_api_dependency():
    """Verify that Google Gmail/Contacts/Calendar API SDKs are never imported in AURA workflows."""
    gmail_source = inspect.getsource(aura.workflow.gmail)
    assert "googleapiclient" not in gmail_source.lower()
    assert "gmail_v1" not in gmail_source.lower()
    assert "oauth2" not in gmail_source.lower()


def test_gmail_send_confirmed_requires_mandatory_physical_confirmation():
    """Verify that sending emails requires CONFIRMATION_REQUIRED risk policy."""
    send_tool = GmailSendConfirmedTool()
    assert send_tool.risk_policy == RiskPolicy.CONFIRMATION_REQUIRED


def test_rejection_of_raw_screen_coordinates():
    """Verify that model-generated raw screen coordinates are strictly prohibited."""
    with pytest.raises(ValueError, match="Model-generated raw screen coordinates are strictly prohibited"):
        SemanticLocator(selector="500,300", by="coordinates")

    with pytest.raises(ValueError, match="Model-generated raw screen coordinates are strictly prohibited"):
        SemanticLocator(selector="100,200", by="xy")


def test_cancellation_token_emergency_stop():
    """Verify that cancellation token raises RuntimeError immediately on check."""
    token = CancellationToken()
    assert token.is_cancelled is False

    token.cancel(reason="Emergency Stop Voice Command")
    assert token.is_cancelled is True

    with pytest.raises(RuntimeError, match="Emergency Stop Voice Command"):
        token.raise_if_cancelled()
