"""Unit tests for AURA ToolCoordinator."""

import asyncio
import pytest
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.tools.registry import ToolRegistry
from aura.security.permission import PermissionEngine
from aura.security.confirmation import ConfirmationEngine
from aura.tools.coordinator import ToolCoordinator
from aura.tools.audit import InMemoryAuditSink


class SafeArgs(BaseModel):
    num: int = Field(default=42)


class SafeTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(
            name="safe_tool",
            description="Safe test tool",
            args_model=SafeArgs,
            category=ToolCategory.LOCAL_COMPUTE,
            risk_policy=RiskPolicy.DIRECT_SAFE,
        )

    def execute(self, args: SafeArgs, action_id: str) -> ToolResult:
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message=f"Computed: {args.num * 2}",
            payload={"output": args.num * 2},
        )


class RiskyTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(
            name="risky_tool",
            description="Risky test tool",
            args_model=SafeArgs,
            category=ToolCategory.DESTRUCTIVE,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
        )

    def execute(self, args: SafeArgs, action_id: str) -> ToolResult:
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message=f"Destructive action on {args.num}",
        )


class ExplodingTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(
            name="exploding_tool",
            description="Tool that raises exception",
            args_model=SafeArgs,
            category=ToolCategory.LOCAL_COMPUTE,
        )

    def execute(self, args: SafeArgs, action_id: str) -> ToolResult:
        raise RuntimeError("Explosion in tool execution")


def test_coordinator_safe_execution():
    async def _test():
        registry = ToolRegistry()
        registry.register(SafeTool())
        audit_sink = InMemoryAuditSink()
        coordinator = ToolCoordinator(registry=registry, audit_sink=audit_sink)

        res = await coordinator.execute_call_async("call_1", "safe_tool", {"num": 10})
        assert res.success is True
        assert res.verified is True
        assert res.payload.get("output") == 20
        assert len(audit_sink.get_events()) == 1

    asyncio.run(_test())


def test_coordinator_unknown_tool():
    async def _test():
        registry = ToolRegistry()
        audit_sink = InMemoryAuditSink()
        coordinator = ToolCoordinator(registry=registry, audit_sink=audit_sink)

        res = await coordinator.execute_call_async("call_2", "nonexistent", {})
        assert res.success is False
        assert res.error_code == "VALIDATION_FAILED"
        assert "not registered" in res.user_message

    asyncio.run(_test())


def test_coordinator_risky_tool_confirmed():
    async def _test():
        registry = ToolRegistry()
        registry.register(RiskyTool())
        conf_engine = ConfirmationEngine()
        coordinator = ToolCoordinator(registry=registry, confirmation_engine=conf_engine)

        task = asyncio.create_task(coordinator.execute_call_async("call_3", "risky_tool", {"num": 5}))
        await asyncio.sleep(0.01)

        assert conf_engine.has_pending
        pending = conf_engine.current_pending
        conf_engine.resolve(pending.action_id, approved=True)

        res = await task
        assert res.success is True
        assert res.verified is True

    asyncio.run(_test())


def test_coordinator_risky_tool_rejected():
    async def _test():
        registry = ToolRegistry()
        registry.register(RiskyTool())
        conf_engine = ConfirmationEngine()
        coordinator = ToolCoordinator(registry=registry, confirmation_engine=conf_engine)

        task = asyncio.create_task(coordinator.execute_call_async("call_4", "risky_tool", {"num": 5}))
        await asyncio.sleep(0.01)

        pending = conf_engine.current_pending
        conf_engine.resolve(pending.action_id, approved=False)

        res = await task
        assert res.success is False
        assert res.error_code == "CONFIRMATION_REJECTED"

    asyncio.run(_test())


def test_coordinator_handles_runtime_exception():
    async def _test():
        registry = ToolRegistry()
        registry.register(ExplodingTool())
        coordinator = ToolCoordinator(registry=registry)

        res = await coordinator.execute_call_async("call_5", "exploding_tool", {})
        assert res.success is False
        assert res.error_code == "EXECUTION_EXCEPTION"
        assert "Explosion" in res.error_message

    asyncio.run(_test())
