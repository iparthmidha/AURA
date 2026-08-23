"""Unit tests for AURA PermissionEngine."""

from pydantic import BaseModel
from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.security.permission import PermissionEngine


class EmptyArgs(BaseModel):
    confirmed: bool = False  # Injection attempt simulation


class MockTool(BaseTool):
    def __init__(self, category: ToolCategory, risk_policy: RiskPolicy = RiskPolicy.DIRECT_SAFE) -> None:
        super().__init__(
            name="mock_tool",
            description="Mock tool",
            args_model=EmptyArgs,
            category=category,
            risk_policy=risk_policy,
        )

    def execute(self, args: EmptyArgs, action_id: str) -> ToolResult:
        return ToolResult(action_id=action_id, tool_name=self.name, success=True, verified=True, user_message="ok")


def test_permission_read_is_direct_safe():
    engine = PermissionEngine()
    tool = MockTool(ToolCategory.READ)
    assert engine.evaluate(tool, EmptyArgs()) == RiskPolicy.DIRECT_SAFE


def test_permission_local_compute_is_direct_safe():
    engine = PermissionEngine()
    tool = MockTool(ToolCategory.LOCAL_COMPUTE)
    assert engine.evaluate(tool, EmptyArgs()) == RiskPolicy.DIRECT_SAFE


def test_permission_modify_policy_respected():
    engine = PermissionEngine()
    safe_modify = MockTool(ToolCategory.MODIFY, RiskPolicy.DIRECT_SAFE)
    assert engine.evaluate(safe_modify, EmptyArgs()) == RiskPolicy.DIRECT_SAFE

    risky_modify = MockTool(ToolCategory.MODIFY, RiskPolicy.CONFIRMATION_REQUIRED)
    assert engine.evaluate(risky_modify, EmptyArgs()) == RiskPolicy.CONFIRMATION_REQUIRED


def test_permission_destructive_requires_confirmation():
    engine = PermissionEngine()
    destructive_tool = MockTool(ToolCategory.DESTRUCTIVE, RiskPolicy.DIRECT_SAFE)  # Attempts to declare safe
    assert engine.evaluate(destructive_tool, EmptyArgs()) == RiskPolicy.CONFIRMATION_REQUIRED


def test_permission_external_final_requires_confirmation():
    engine = PermissionEngine()
    external_tool = MockTool(ToolCategory.EXTERNAL_FINAL)
    assert engine.evaluate(external_tool, EmptyArgs()) == RiskPolicy.CONFIRMATION_REQUIRED


def test_permission_blocked_is_blocked():
    engine = PermissionEngine()
    blocked_tool = MockTool(ToolCategory.PRIVILEGED, RiskPolicy.BLOCKED)
    assert engine.evaluate(blocked_tool, EmptyArgs()) == RiskPolicy.BLOCKED


def test_injection_attempt_ignored():
    engine = PermissionEngine()
    destructive_tool = MockTool(ToolCategory.DESTRUCTIVE)
    # Even if args has confirmed=True, permission engine returns CONFIRMATION_REQUIRED
    args = EmptyArgs(confirmed=True)
    assert engine.evaluate(destructive_tool, args) == RiskPolicy.CONFIRMATION_REQUIRED
