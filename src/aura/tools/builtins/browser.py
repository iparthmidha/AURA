"""Tool definitions for semantic Playwright browser automation."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.browser.controller import BrowserController


class BrowserOpenArgs(BaseModel):
    url: str = Field(default="https://www.google.com", description="Initial URL to open in browser (http/https only)")


class BrowserOpenTool(BaseTool):
    """Launch or focus browser session and navigate to a URL."""

    def __init__(self, controller: Optional[BrowserController] = None) -> None:
        super().__init__(
            name="browser_open",
            description="Open the browser and navigate to a starting web page.",
            args_model=BrowserOpenArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.controller = controller or BrowserController()

    def execute(self, args: BrowserOpenArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.controller.open_url(args.url)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "BROWSER_OPEN_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: BrowserOpenArgs) -> str:
        return f"Open browser to '{args.url}'"


class BrowserNavigateArgs(BaseModel):
    url: str = Field(description="Target web URL to navigate to (must begin with http:// or https://)")


class BrowserNavigateTool(BaseTool):
    """Navigate to a web URL in the active browser."""

    def __init__(self, controller: Optional[BrowserController] = None) -> None:
        super().__init__(
            name="browser_navigate",
            description="Navigate the browser to a specific URL (http/https).",
            args_model=BrowserNavigateArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.controller = controller or BrowserController()

    def execute(self, args: BrowserNavigateArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.controller.open_url(args.url)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "BROWSER_NAVIGATE_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: BrowserNavigateArgs) -> str:
        return f"Navigate to '{args.url}'"


class BrowserSearchArgs(BaseModel):
    query: str = Field(description="Web search query")
    engine: str = Field(default="google", description="Search engine (defaults to google)")


class BrowserSearchTool(BaseTool):
    """Perform a web search in the browser."""

    def __init__(self, controller: Optional[BrowserController] = None) -> None:
        super().__init__(
            name="browser_search",
            description="Perform a web search query on Google in the browser.",
            args_model=BrowserSearchArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.controller = controller or BrowserController()

    def execute(self, args: BrowserSearchArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.controller.search(args.query, engine=args.engine)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "BROWSER_SEARCH_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: BrowserSearchArgs) -> str:
        return f"Search for '{args.query}' on Google"


class BrowserGetPageInfoArgs(BaseModel):
    pass


class BrowserGetPageInfoTool(BaseTool):
    """Inspect current browser page title and URL."""

    def __init__(self, controller: Optional[BrowserController] = None) -> None:
        super().__init__(
            name="browser_get_page_info",
            description="Get the current web page title and URL from the active browser session.",
            args_model=BrowserGetPageInfoArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.controller = controller or BrowserController()

    def execute(self, args: BrowserGetPageInfoArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.controller.get_page_info()
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "BROWSER_PAGE_INFO_FAILED",
            error_message=None if success else msg,
        )


class BrowserClickArgs(BaseModel):
    selector: str = Field(description="Semantic text, button name, or label of the element to click")
    by: Literal["text", "role", "css"] = Field(default="text", description="Selector strategy: 'text', 'role', or 'css'")
    exact: bool = Field(default=False, description="Whether to require exact text match")


class BrowserClickTool(BaseTool):
    """Click a semantic DOM element in the browser."""

    def __init__(self, controller: Optional[BrowserController] = None) -> None:
        super().__init__(
            name="browser_click",
            description="Click a button, link, or element on the current web page by its visible text or role.",
            args_model=BrowserClickArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.controller = controller or BrowserController()

    def execute(self, args: BrowserClickArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.controller.click_element(
            args.selector, by=args.by, exact=args.exact
        )
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "BROWSER_CLICK_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: BrowserClickArgs) -> str:
        return f"Click element '{args.selector}' ({args.by})"


class BrowserTypeArgs(BaseModel):
    selector: str = Field(description="Placeholder, label, or name of the input field")
    text: str = Field(description="Literal text to type into the input field")
    by: Literal["text", "role", "css"] = Field(default="text", description="Selector strategy: 'text', 'role', or 'css'")


class BrowserTypeTool(BaseTool):
    """Type text into a web input field without auto-submitting."""

    def __init__(self, controller: Optional[BrowserController] = None) -> None:
        super().__init__(
            name="browser_type",
            description="Type literal text into an input field on the current web page.",
            args_model=BrowserTypeArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.controller = controller or BrowserController()

    def execute(self, args: BrowserTypeArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.controller.type_text(
            args.selector, args.text, by=args.by
        )
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "BROWSER_TYPE_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: BrowserTypeArgs) -> str:
        return f"Type into '{args.selector}': '{args.text}'"


class BrowserPressEnterArgs(BaseModel):
    selector: Optional[str] = Field(default=None, description="Optional element selector to press Enter on")


class BrowserPressEnterTool(BaseTool):
    """Press the Enter key in the active browser page or element."""

    def __init__(self, controller: Optional[BrowserController] = None) -> None:
        super().__init__(
            name="browser_press_enter",
            description="Press the Enter key in the current web page.",
            args_model=BrowserPressEnterArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.controller = controller or BrowserController()

    def execute(self, args: BrowserPressEnterArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.controller.press_enter(args.selector)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "BROWSER_ENTER_FAILED",
            error_message=None if success else msg,
        )
