"""Built-in system, desktop, filesystem, and browser tools for AURA."""

from aura.tools.builtins.status import AuraStatusTool
from aura.tools.builtins.calculate import CalculateTool
from aura.tools.builtins.demo import ConfirmationDemoTool

# Windows application tools
from aura.tools.builtins.windows_app import (
    OpenApplicationTool,
    FocusApplicationTool,
    CloseApplicationTool,
)

# Windows window inspection and keyboard tools
from aura.tools.builtins.windows_win import (
    ListOpenWindowsTool,
    GetActiveWindowTool,
    TypeTextTool,
    PressKeyTool,
)

# System volume tools
from aura.tools.builtins.system import (
    GetVolumeTool,
    SetVolumeTool,
    MuteVolumeTool,
)

# Safe filesystem tools
from aura.tools.builtins.filesystem import (
    FindFilesTool,
    GetFileInfoTool,
    OpenFileTool,
    RevealInExplorerTool,
    CreateFolderTool,
    RenameFileOrFolderTool,
    MoveFileOrFolderTool,
)

# Semantic browser automation tools
from aura.tools.builtins.browser import (
    BrowserOpenTool,
    BrowserNavigateTool,
    BrowserSearchTool,
    BrowserGetPageInfoTool,
    BrowserClickTool,
    BrowserTypeTool,
    BrowserPressEnterTool,
)

__all__ = [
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
