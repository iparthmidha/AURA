"""Unit tests for Gemini Live tool calling and AuraUIController Stage 5 wiring."""

import asyncio
from unittest.mock import MagicMock
import pytest
from google.genai import types

from aura.core.state import AuraState, StateEngine
from aura.ui.controller import AuraUIController
from aura.tools import create_default_tool_registry
from aura.security.permission import PermissionEngine
from aura.security.confirmation import ConfirmationEngine


def test_ui_controller_tool_call_execution():
    async def _test():
        state_engine = StateEngine()
        state_engine.activate()

        controller = AuraUIController(
            state_engine=state_engine,
        )

        # Simulate Gemini emitting a tool call for get_aura_status
        func_call = types.FunctionCall(
            name="get_aura_status",
            args={},
            id="fc_test_001",
        )

        responses = await controller._on_live_tool_call([func_call])
        assert len(responses) == 1
        resp = responses[0]
        assert resp.name == "get_aura_status"
        assert resp.id == "fc_test_001"
        assert resp.response.get("success") is True
        assert resp.response.get("verified") is True

    asyncio.run(_test())


def test_ui_controller_confirmation_approval_flow():
    async def _test():
        state_engine = StateEngine()
        state_engine.activate()

        controller = AuraUIController(
            state_engine=state_engine,
        )

        func_call = types.FunctionCall(
            name="confirmation_demo",
            args={"message": "System Upgrade"},
            id="fc_test_002",
        )

        # Launch tool call task
        task = asyncio.create_task(controller._on_live_tool_call([func_call]))
        await asyncio.sleep(0.02)

        # Verify controller reflects pending confirmation
        assert controller.confirmationPending is True
        assert controller.pendingToolName == "confirmation_demo"
        assert "System Upgrade" in controller.pendingActionSummary

        # Simulate user clicking [Confirm]
        controller.approveConfirmation()

        responses = await task
        assert len(responses) == 1
        assert responses[0].response.get("success") is True
        assert controller.confirmationPending is False

    asyncio.run(_test())


def test_ui_controller_emergency_stop():
    async def _test():
        state_engine = StateEngine()
        state_engine.activate()

        controller = AuraUIController(
            state_engine=state_engine,
        )

        func_call = types.FunctionCall(
            name="confirmation_demo",
            args={"message": "Dangerous Action"},
            id="fc_test_003",
        )

        task = asyncio.create_task(controller._on_live_tool_call([func_call]))
        await asyncio.sleep(0.02)

        assert controller.confirmationPending is True

        # User presses Emergency STOP button
        controller.emergencyStop()

        responses = await task
        assert len(responses) == 1
        assert responses[0].response.get("success") is False
        assert responses[0].response.get("error_code") == "CONFIRMATION_REJECTED"
        assert controller.confirmationPending is False
        assert controller.currentState == AuraState.LISTENING.value

    asyncio.run(_test())
