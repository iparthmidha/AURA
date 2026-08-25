"""Unit tests for ChatGPT web workflow prompt cleaning, profile resolution, and execution."""

import pytest
from unittest.mock import MagicMock

from aura.workflow.chatgpt import ChatGPTWebWorkflow, ChatGPTWebResult


@pytest.fixture
def mock_launcher():
    launcher = MagicMock()
    launcher.open_target = MagicMock(
        return_value=(True, "Opened ChatGPT in Chrome", {"reused_window": True})
    )
    return launcher


@pytest.fixture
def mock_keyboard():
    keyboard = MagicMock()
    keyboard.type_text = MagicMock()
    keyboard.press_key = MagicMock()
    return keyboard


def test_clean_prompt_for_chatgpt():
    workflow = ChatGPTWebWorkflow()

    assert workflow.clean_prompt_for_chatgpt("ChatGPT se poocho: what is quantum computing?") == "what is quantum computing?"
    assert workflow.clean_prompt_for_chatgpt("Ask ChatGPT to write a poem about trees") == "write a poem about trees"
    assert workflow.clean_prompt_for_chatgpt("tell chatgpt to summarize this document") == "summarize this document"
    assert workflow.clean_prompt_for_chatgpt("ChatGPT: explain neural networks") == "explain neural networks"
    assert workflow.clean_prompt_for_chatgpt("chatgpt karwa summarize report") == "summarize report"


@pytest.mark.anyio
async def test_execute_chatgpt_query_async(mock_launcher, mock_keyboard):
    workflow = ChatGPTWebWorkflow(launcher=mock_launcher, keyboard_manager=mock_keyboard)

    result = await workflow.execute_chatgpt_query_async(
        query="ChatGPT se poocho what are 3 key marketing pillars",
        profile="personal",
    )

    assert result.success is True
    assert result.profile == "personal"
    assert "what are 3 key marketing pillars" in result.prompt
    mock_launcher.open_target.assert_called_once()
    mock_keyboard.type_text.assert_called_once()
    mock_keyboard.press_key.assert_called_with("ENTER")
