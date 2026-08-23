"""Tool definitions for Windows application launching, focusing, and closing."""

from typing import Optional
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.windows.apps import ApplicationManager


class OpenAppArgs(BaseModel):
    app_name: str = Field(description="Name or alias of the application to open (e.g. 'Chrome', 'Notepad', 'Calculator', 'VS Code')")


class OpenApplicationTool(BaseTool):
    """Launch an allowlisted Windows desktop application safely."""

    def __init__(self, manager: Optional[ApplicationManager] = None) -> None:
        super().__init__(
            name="open_application",
            description="Open an allowlisted Windows application (e.g., 'Chrome', 'Notepad', 'Calculator', 'File Explorer', 'Settings', 'VS Code').",
            args_model=OpenAppArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or ApplicationManager()

    def execute(self, args: OpenAppArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.open_app(args.app_name)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("launched", False) or payload.get("already_open", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "APP_LAUNCH_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: OpenAppArgs) -> str:
        return f"Open application '{args.app_name}'"


class FocusAppArgs(BaseModel):
    app_name: str = Field(description="Name or alias of the running application to bring to foreground focus")


class FocusApplicationTool(BaseTool):
    """Bring an open application window to foreground focus."""

    def __init__(self, manager: Optional[ApplicationManager] = None) -> None:
        super().__init__(
            name="focus_application",
            description="Bring an already running application window to the foreground focus.",
            args_model=FocusAppArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or ApplicationManager()

    def execute(self, args: FocusAppArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.focus_app(args.app_name)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "FOCUS_FAILED",
            error_message=None if success else msg,
        )


class CloseAppArgs(BaseModel):
    app_name: str = Field(description="Name or alias of the application to close gracefully")


class CloseApplicationTool(BaseTool):
    """Gracefully close an application window via WM_CLOSE (mandates confirmation)."""

    def __init__(self, manager: Optional[ApplicationManager] = None) -> None:
        super().__init__(
            name="close_application",
            description="Close all open windows for a given application gracefully (requires confirmation to avoid data loss).",
            args_model=CloseAppArgs,
            category=ToolCategory.DESTRUCTIVE,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
            requires_unlocked=True,
        )
        self.manager = manager or ApplicationManager()

    def execute(self, args: CloseAppArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.close_app(args.app_name)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "CLOSE_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: CloseAppArgs) -> str:
        return f"Close application '{args.app_name}' (potential unsaved work)"
