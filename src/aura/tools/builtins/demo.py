"""Harmless demonstration tool requiring physical on-screen user confirmation."""

from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult


class ConfirmationDemoArgs(BaseModel):
    """Arguments for confirmation demonstration tool."""

    message: str = Field(description="Demonstration message to be confirmed by the user")


class ConfirmationDemoTool(BaseTool):
    """Developer demonstration tool that mandates physical UI confirmation without altering system state."""

    def __init__(self) -> None:
        super().__init__(
            name="confirmation_demo",
            description="Demonstrate the physical on-screen confirmation workflow before executing an action.",
            args_model=ConfirmationDemoArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
            requires_unlocked=True,
        )

    def execute(self, args: ConfirmationDemoArgs, action_id: str) -> ToolResult:
        """Execute demonstration action after verified confirmation."""
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message=f"Action confirmed physically. Demonstration message: '{args.message}'",
            payload={"confirmed_message": args.message, "action_id": action_id},
        )

    def get_action_summary(self, args: ConfirmationDemoArgs) -> str:
        """Generate human-readable summary for the confirmation card."""
        return f"Confirm demo action: '{args.message}'"
