"""Tool definitions for Windows window inspection, text entry, and keyboard actions."""

from typing import Optional
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.windows.window_info import WindowManager
from aura.windows.keyboard import KeyboardManager, SafeKeyName


class ListWindowsArgs(BaseModel):
    include_minimized: bool = Field(default=True, description="Whether to include minimized windows")


class ListOpenWindowsTool(BaseTool):
    """List all open desktop windows with process and title metadata."""

    def __init__(self, manager: Optional[WindowManager] = None) -> None:
        super().__init__(
            name="list_open_windows",
            description="List visible top-level Windows desktop windows with process names and titles.",
            args_model=ListWindowsArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.manager = manager or WindowManager()

    def execute(self, args: ListWindowsArgs, action_id: str) -> ToolResult:
        windows = self.manager.list_open_windows(include_minimized=args.include_minimized)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message=f"Found {len(windows)} open window(s).",
            payload={"windows": windows, "count": len(windows)},
        )


class GetActiveWindowArgs(BaseModel):
    pass


class GetActiveWindowTool(BaseTool):
    """Get metadata for the currently active foreground window."""

    def __init__(self, manager: Optional[WindowManager] = None) -> None:
        super().__init__(
            name="get_active_window",
            description="Get the title and process name of the currently active foreground window.",
            args_model=GetActiveWindowArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.manager = manager or WindowManager()

    def execute(self, args: GetActiveWindowArgs, action_id: str) -> ToolResult:
        info = self.manager.get_active_window()
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message=f"Active window: '{info.get('title')}' ({info.get('process_name')}).",
            payload=info,
        )


class TypeTextArgs(BaseModel):
    text: str = Field(description="Literal text to type into the focused application")
    target_app: Optional[str] = Field(default=None, description="Optional application name to focus before typing")


class TypeTextTool(BaseTool):
    """Type literal text into the active or targeted application window."""

    def __init__(self, manager: Optional[KeyboardManager] = None) -> None:
        super().__init__(
            name="type_text",
            description="Type literal text into the active window or targeted application (does not press Enter).",
            args_model=TypeTextArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or KeyboardManager()

    def execute(self, args: TypeTextArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.type_text(args.text, target_app=args.target_app)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else payload.get("error_code", "TYPE_TEXT_FAILED"),
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: TypeTextArgs) -> str:
        return f"Type text into {args.target_app or 'active window'}: '{args.text}'"


class PressKeyArgs(BaseModel):
    key: str = Field(
        description="Navigation key name to press: 'ENTER', 'RETURN', 'ESCAPE', 'ESC', 'TAB', 'UP', 'DOWN', 'LEFT', 'RIGHT', 'BACKSPACE', 'DELETE', 'DEL', 'SPACE', 'HOME', 'END', 'PAGE_UP', 'PAGE_DOWN'"
    )


class PressKeyTool(BaseTool):
    """Press a strictly allowlisted safe navigation key."""

    def __init__(self, manager: Optional[KeyboardManager] = None) -> None:
        super().__init__(
            name="press_key",
            description="Press an allowlisted navigation key (e.g., ENTER, ESCAPE, TAB, UP, DOWN, LEFT, RIGHT, BACKSPACE, SPACE).",
            args_model=PressKeyArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or KeyboardManager()

    def execute(self, args: PressKeyArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.press_key(args.key)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "KEY_PRESS_FAILED",
            error_message=None if success else msg,
        )
