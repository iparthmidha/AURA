"""Deterministic permission and risk policy evaluation engine for AURA tools."""

from typing import Optional
from pydantic import BaseModel

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy


class PermissionEngine:
    """Evaluates whether a tool execution may proceed directly, requires physical confirmation, or is blocked."""

    def __init__(self) -> None:
        pass

    def evaluate(self, tool: BaseTool, args: BaseModel) -> RiskPolicy:
        """Evaluate deterministic risk policy for a prepared tool execution.

        Note: Risk classification is governed exclusively by local tool metadata
        and category rules. The AI model's arguments or text cannot override or
        bypass confirmation requirements.
        """
        # If tool explicitly declares itself BLOCKED
        if tool.risk_policy == RiskPolicy.BLOCKED:
            return RiskPolicy.BLOCKED

        # Category-based deterministic policy enforcement
        if tool.category in (ToolCategory.READ, ToolCategory.LOCAL_COMPUTE):
            return RiskPolicy.DIRECT_SAFE

        if tool.category == ToolCategory.MODIFY:
            # Reversible modifications may be DIRECT_SAFE only if explicitly declared
            return tool.risk_policy

        if tool.category in (ToolCategory.DESTRUCTIVE, ToolCategory.EXTERNAL_FINAL, ToolCategory.PRIVILEGED):
            # Destructive, external dispatches, and privileged actions MANDATE confirmation
            return RiskPolicy.CONFIRMATION_REQUIRED

        return RiskPolicy.CONFIRMATION_REQUIRED
