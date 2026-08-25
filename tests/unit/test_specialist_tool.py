"""Unit tests for ConsultSpecialistTool execution, registry integration, and Gemini function declarations."""

from unittest.mock import MagicMock
import pytest

from aura.tools.builtins.specialist import ConsultSpecialistTool, ConsultSpecialistArgs
from aura.tools import create_default_tool_registry, ToolRegistry
from aura.ai.specialist import SpecialistResult, SpecialistTier


def test_consult_specialist_tool_execution() -> None:
    """Test successful tool execution with mocked SpecialistClient."""
    mock_client = MagicMock()
    mock_client.generate.return_value = SpecialistResult(
        success=True,
        tier=SpecialistTier.QUALITY,
        model_used="gemini-2.5-pro",
        text="Dear Team, Here is the project update...",
    )

    tool = ConsultSpecialistTool(client=mock_client)
    args = ConsultSpecialistArgs(
        task="Draft email to team about project update",
        user_override="use a better model",
    )

    res = tool.execute(args, action_id="act_spec_1")

    assert res.success is True
    assert res.verified is True
    assert res.payload.get("tier") == "QUALITY"
    assert res.payload.get("model") == "gemini-2.5-pro"
    assert "Dear Team" in res.payload.get("text", "")
    assert "Specialist (QUALITY / gemini-2.5-pro)" in res.user_message


def test_consult_specialist_tool_handles_invalid_tier() -> None:
    """Test that invalid tier is safely caught without unhandled exceptions."""
    tool = ConsultSpecialistTool()
    args = ConsultSpecialistArgs(
        task="Some task",
        tier="INVALID_TIER_NAME",
    )

    res = tool.execute(args, action_id="act_spec_err")
    assert res.success is False
    assert res.error_code == "INVALID_MODEL"


def test_consult_specialist_registered_in_default_registry() -> None:
    """Verify that consult_specialist tool is registered in default tool registry."""
    registry = create_default_tool_registry()
    tool = registry.get("consult_specialist")
    assert tool is not None
    assert isinstance(tool, ConsultSpecialistTool)

    # Test function declaration export for Gemini Live
    fd = tool.to_function_declaration()
    assert fd.name == "consult_specialist"
    assert "consult a specialized gemini" in fd.description.lower()
    assert fd.parameters is not None
    assert "task" in getattr(fd.parameters, "properties", {})
