"""Unit tests for Gmail visible web compose, iterative draft edits, and physical confirmation gate."""

import pytest
from unittest.mock import MagicMock

from aura.workflow.gmail import GmailWebWorkflow, GmailDraft, GmailWebResult
from aura.security.confirmation import ConfirmationEngine


@pytest.fixture
def mock_launcher():
    launcher = MagicMock()
    launcher.open_target = MagicMock(
        return_value=(True, "Opened Gmail in Chrome", {"reused_window": True})
    )
    launcher.find_matching_browser_window = MagicMock(return_value=12345)
    launcher.focus_window = MagicMock(return_value=True)
    return launcher


@pytest.fixture
def mock_keyboard():
    keyboard = MagicMock()
    keyboard.type_text = MagicMock()
    keyboard.press_key = MagicMock()
    return keyboard


@pytest.fixture
def mock_confirmation_engine():
    engine = MagicMock()
    engine.cancel_pending = MagicMock()
    return engine


@pytest.mark.anyio
async def test_compose_draft_async(mock_launcher, mock_keyboard, mock_confirmation_engine):
    workflow = GmailWebWorkflow(
        launcher=mock_launcher,
        keyboard_manager=mock_keyboard,
        confirmation_engine=mock_confirmation_engine,
    )

    result = await workflow.compose_draft_async(
        recipient="parthmidha2007@gmail.com",
        subject="Project Update",
        body="Here is the weekly update.",
        profile="personal",
    )

    assert result.success is True
    assert result.status == "AWAITING_PHYSICAL_CONFIRMATION"
    assert result.draft is not None
    assert result.draft.recipient == "parthmidha2007@gmail.com"
    assert result.draft.is_confirmed is False
    assert result.draft.is_sent is False
    assert result.draft.action_id.startswith("action_")
    assert workflow.active_draft == result.draft

    mock_launcher.open_target.assert_called_once()
    mock_keyboard.type_text.assert_called()


@pytest.mark.anyio
async def test_update_draft_invalidates_previous_confirmation(
    mock_launcher, mock_keyboard, mock_confirmation_engine
):
    workflow = GmailWebWorkflow(
        launcher=mock_launcher,
        keyboard_manager=mock_keyboard,
        confirmation_engine=mock_confirmation_engine,
    )

    # Initial draft
    res1 = await workflow.compose_draft_async(
        recipient="parthmidha2007@gmail.com",
        subject="Initial Subject",
        body="Initial Body",
        profile="personal",
    )
    old_action_id = res1.draft.action_id

    # Edit draft
    res2 = await workflow.update_draft_async(
        new_subject="Revised Subject",
        new_body="Revised Body",
    )

    assert res2.success is True
    assert res2.draft.subject == "Revised Subject"
    assert res2.draft.body == "Revised Body"
    assert res2.draft.action_id != old_action_id
    mock_confirmation_engine.cancel_pending.assert_called_with(
        "Draft edited; previous confirmation invalidated"
    )


@pytest.mark.anyio
async def test_send_draft_confirmed_requires_matching_action_id(
    mock_launcher, mock_keyboard, mock_confirmation_engine
):
    workflow = GmailWebWorkflow(
        launcher=mock_launcher,
        keyboard_manager=mock_keyboard,
        confirmation_engine=mock_confirmation_engine,
    )

    # Initial draft
    res = await workflow.compose_draft_async(
        recipient="parthmidha2007@gmail.com",
        subject="Meeting Notes",
        body="Attached notes.",
        profile="personal",
    )
    valid_action_id = res.draft.action_id

    # Try sending with wrong / stale action_id -> MUST FAIL
    fail_res = await workflow.send_draft_confirmed_async(action_id="stale_action_999")
    assert fail_res.success is False
    assert fail_res.error == "ACTION_ID_MISMATCH"

    # Send with valid action_id -> SUCСEEDS
    success_res = await workflow.send_draft_confirmed_async(action_id=valid_action_id)
    assert success_res.success is True
    assert success_res.status == "SENT"
    assert success_res.draft.is_sent is True
    assert workflow.active_draft is None
