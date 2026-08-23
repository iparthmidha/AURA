"""Unit tests for AURA ConfirmationEngine."""

import asyncio
import pytest
from pydantic import BaseModel

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.security.confirmation import ConfirmationEngine, PendingConfirmation


class SampleArgs(BaseModel):
    target: str


class SampleTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(
            name="sample_tool",
            description="Sample tool",
            args_model=SampleArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
        )

    def execute(self, args: SampleArgs, action_id: str) -> ToolResult:
        return ToolResult(action_id=action_id, tool_name=self.name, success=True, verified=True, user_message="done")


def test_confirmation_lifecycle_approve():
    async def _test():
        callback_records = []

        def on_changed(pending):
            callback_records.append(pending)

        engine = ConfirmationEngine(on_pending_changed=on_changed)
        tool = SampleTool()
        loop = asyncio.get_running_loop()

        future = engine.request_confirmation(
            action_id="act_123",
            call_id="call_123",
            tool=tool,
            args_dict={"target": "file.txt"},
            summary="Delete file.txt",
            loop=loop,
        )

        assert engine.has_pending
        assert engine.current_pending is not None
        assert engine.current_pending.action_id == "act_123"
        assert len(callback_records) == 1
        assert callback_records[0].action_id == "act_123"

        # User clicks Confirm
        resolved = engine.resolve("act_123", approved=True)
        assert resolved is True

        # Future completes with True
        res = await future
        assert res is True
        assert not engine.has_pending
        assert engine.current_pending is None
        assert len(callback_records) == 2
        assert callback_records[1] is None

    asyncio.run(_test())


def test_confirmation_lifecycle_reject():
    async def _test():
        engine = ConfirmationEngine()
        tool = SampleTool()
        loop = asyncio.get_running_loop()

        future = engine.request_confirmation(
            action_id="act_456",
            call_id="call_456",
            tool=tool,
            args_dict={"target": "test"},
            summary="Modify test",
            loop=loop,
        )

        resolved = engine.resolve("act_456", approved=False)
        assert resolved is True

        res = await future
        assert res is False
        assert not engine.has_pending

    asyncio.run(_test())


def test_confirmation_cancel():
    async def _test():
        engine = ConfirmationEngine()
        tool = SampleTool()
        loop = asyncio.get_running_loop()

        future = engine.request_confirmation(
            action_id="act_789",
            call_id="call_789",
            tool=tool,
            args_dict={"target": "test"},
            summary="Modify test",
            loop=loop,
        )

        engine.cancel_pending(reason="Emergency Stop")
        res = await future
        assert res is False
        assert not engine.has_pending

    asyncio.run(_test())


def test_resolve_mismatched_id():
    engine = ConfirmationEngine()
    tool = SampleTool()
    loop = asyncio.new_event_loop()

    future = engine.request_confirmation(
        action_id="act_correct",
        call_id="call_1",
        tool=tool,
        args_dict={},
        summary="Test",
        loop=loop,
    )

    # Attempt to resolve with incorrect ID
    resolved = engine.resolve("act_wrong", approved=True)
    assert resolved is False
    assert engine.has_pending

    loop.close()
