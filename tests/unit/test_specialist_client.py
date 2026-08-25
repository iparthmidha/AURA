"""Unit tests for SpecialistClient generation, structured results, error propagation, and API contracts."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from aura.ai.specialist import (
    SpecialistTier,
    SpecialistClient,
    SpecialistResult,
    InvalidModelError,
)


def test_specialist_client_sync_generation() -> None:
    """Test synchronous generation via SpecialistClient."""
    mock_genai_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "This is a polished executive summary."
    mock_genai_client.models.generate_content.return_value = mock_response

    client = SpecialistClient(client=mock_genai_client)
    res = client.generate(
        prompt="Summarize the meeting",
        tier=SpecialistTier.QUALITY,
    )

    assert res.success is True
    assert res.tier == SpecialistTier.QUALITY
    assert res.model_used == "gemini-2.5-pro"
    assert "executive summary" in res.text
    mock_genai_client.models.generate_content.assert_called_once()


def test_specialist_client_async_generation() -> None:
    """Test asynchronous generation via SpecialistClient."""
    async def run_test():
        mock_genai_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "Fixed: He went to school yesterday."
        mock_genai_client.aio.models.generate_content = AsyncMock(return_value=mock_response)

        client = SpecialistClient(client=mock_genai_client)
        res = await client.generate_async(
            prompt="Fix grammar: He go to school yesterday",
            tier=SpecialistTier.FAST,
        )

        assert res.success is True
        assert res.tier == SpecialistTier.FAST
        assert res.model_used == "gemini-2.5-flash"
        assert "went to school" in res.text
        mock_genai_client.aio.models.generate_content.assert_called_once()

    asyncio.run(run_test())


def test_specialist_client_rejects_unapproved_model() -> None:
    """Test that specifying an unapproved model raises InvalidModelError."""
    client = SpecialistClient(api_key="fake_key")
    with pytest.raises(InvalidModelError):
        client.generate(prompt="Hello", model_id="invented-llm")


def test_specialist_client_error_handling_no_silent_fallback() -> None:
    """Test that API generation error is reported honestly with no silent provider fallback."""
    mock_genai_client = MagicMock()
    mock_genai_client.models.generate_content.side_effect = RuntimeError("Service Unavailable (503)")

    client = SpecialistClient(client=mock_genai_client)
    res = client.generate(prompt="Draft email", tier=SpecialistTier.QUALITY)

    assert res.success is False
    assert "503" in res.error_message
    assert res.text == ""
