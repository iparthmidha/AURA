"""Built-in harmless system status inquiry tool."""

from typing import Literal
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult


class AuraStatusArgs(BaseModel):
    """Optional arguments for checking AURA system status."""

    include_tools: bool = Field(default=True, description="Whether to include registered tool list summary")


class AuraStatusTool(BaseTool):
    """Harmless system inquiry tool returning current AURA version and runtime status."""

    def __init__(self) -> None:
        super().__init__(
            name="get_aura_status",
            description="Get current AURA system status, active version, model, and registered capability summary.",
            args_model=AuraStatusArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )

    def execute(self, args: AuraStatusArgs, action_id: str) -> ToolResult:
        """Execute status check and return structured status info."""
        payload = {
            "version": "0.1.0",
            "runtime": "Native Windows 11 Desktop Client",
            "intelligence_model": "gemini-3.1-flash-live-preview",
            "voice": "Aoede",
            "state_architecture": "6-state Authoritative Engine",
            "tool_framework": "Stage 5 Safe Structured Tool Engine",
            "status": "Operational",
        }
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message="AURA is running normally on Windows 11 with Stage 5 Safe Tool Framework active.",
            payload=payload,
        )
