"""AURA Stage 5 & 6 Safe Tool Framework package exports."""

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.tools.registry import ToolRegistry, DuplicateToolError
from aura.tools.builtins import (
    # Stage 5
    AuraStatusTool,
    CalculateTool,
    ConfirmationDemoTool,
    # Stage 6 Windows Apps
    OpenApplicationTool,
    FocusApplicationTool,
    CloseApplicationTool,
    # Stage 6 Windows Win & Input
    ListOpenWindowsTool,
    GetActiveWindowTool,
    TypeTextTool,
    PressKeyTool,
    # Stage 6 System
    GetVolumeTool,
    SetVolumeTool,
    MuteVolumeTool,
    # Stage 6 Filesystem
    FindFilesTool,
    GetFileInfoTool,
    OpenFileTool,
    RevealInExplorerTool,
    CreateFolderTool,
    RenameFileOrFolderTool,
    MoveFileOrFolderTool,
    # Stage 6 Browser
    BrowserOpenTool,
    BrowserNavigateTool,
    BrowserSearchTool,
    BrowserGetPageInfoTool,
    BrowserClickTool,
    BrowserTypeTool,
    BrowserPressEnterTool,
)


def create_default_tool_registry() -> ToolRegistry:
    """Create and initialize the standard default ToolRegistry with all built-in Stage 5 & Stage 6 tools."""
    registry = ToolRegistry()

    # Stage 5 Diagnostics
    registry.register(AuraStatusTool())
    registry.register(CalculateTool())
    registry.register(ConfirmationDemoTool())

    # Stage 6 Windows Applications
    registry.register(OpenApplicationTool())
    registry.register(FocusApplicationTool())
    registry.register(CloseApplicationTool())

    # Stage 6 Windows Window Inspection & Safe Input
    registry.register(ListOpenWindowsTool())
    registry.register(GetActiveWindowTool())
    registry.register(TypeTextTool())
    registry.register(PressKeyTool())

    # Stage 6 Master System Audio Controls
    registry.register(GetVolumeTool())
    registry.register(SetVolumeTool())
    registry.register(MuteVolumeTool())

    # Stage 6 Safe Filesystem Operations
    registry.register(FindFilesTool())
    registry.register(GetFileInfoTool())
    registry.register(OpenFileTool())
    registry.register(RevealInExplorerTool())
    registry.register(CreateFolderTool())
    registry.register(RenameFileOrFolderTool())
    registry.register(MoveFileOrFolderTool())

    # Stage 6 Semantic Browser Automation
    registry.register(BrowserOpenTool())
    registry.register(BrowserNavigateTool())
    registry.register(BrowserSearchTool())
    registry.register(BrowserGetPageInfoTool())
    registry.register(BrowserClickTool())
    registry.register(BrowserTypeTool())
    registry.register(BrowserPressEnterTool())

    return registry


__all__ = [
    "BaseTool",
    "ToolCategory",
    "RiskPolicy",
    "ToolResult",
    "ToolRegistry",
    "DuplicateToolError",
    "create_default_tool_registry",
    # Stage 5
    "AuraStatusTool",
    "CalculateTool",
    "ConfirmationDemoTool",
    # Stage 6 Windows Apps
    "OpenApplicationTool",
    "FocusApplicationTool",
    "CloseApplicationTool",
    # Stage 6 Windows Win & Input
    "ListOpenWindowsTool",
    "GetActiveWindowTool",
    "TypeTextTool",
    "PressKeyTool",
    # Stage 6 System
    "GetVolumeTool",
    "SetVolumeTool",
    "MuteVolumeTool",
    # Stage 6 Filesystem
    "FindFilesTool",
    "GetFileInfoTool",
    "OpenFileTool",
    "RevealInExplorerTool",
    "CreateFolderTool",
    "RenameFileOrFolderTool",
    "MoveFileOrFolderTool",
    # Stage 6 Browser
    "BrowserOpenTool",
    "BrowserNavigateTool",
    "BrowserSearchTool",
    "BrowserGetPageInfoTool",
    "BrowserClickTool",
    "BrowserTypeTool",
    "BrowserPressEnterTool",
]
