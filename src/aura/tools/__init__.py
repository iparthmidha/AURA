"""AURA Stage 5, 6 & 7 Safe Tool Framework package exports."""

from __future__ import annotations

from typing import Optional, TYPE_CHECKING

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
    # Stage 7 Memory
    RememberTool,
    RecallMemoriesTool,
    ListMemoriesTool,
    ForgetMemoryTool,
    UpdateMemoryTool,
    ClearAllMemoriesTool,
    # Stage 7 Reminders
    CreateReminderTool,
    CreateTimerTool,
    CreateAlarmTool,
    ListRemindersTool,
    CancelReminderTool,
    # Specialist Model Routing
    ConsultSpecialistTool,
    # Workflow Tools
    ChatGPTWebTaskTool,
    GmailComposeDraftTool,
    GmailUpdateDraftTool,
    GmailSendConfirmedTool,
)
from aura.memory.service import MemoryService
from aura.reminders.service import ReminderService
from aura.persistence.db import DatabaseManager

if TYPE_CHECKING:
    from aura.security.confirmation import ConfirmationEngine


def create_default_tool_registry(
    db_manager: Optional[DatabaseManager] = None,
    memory_service: Optional[MemoryService] = None,
    reminder_service: Optional[ReminderService] = None,
    confirmation_engine: Optional[ConfirmationEngine] = None,
) -> ToolRegistry:
    """Create and initialize the standard default ToolRegistry with all built-in Stage 5, 6, 7 & V2 tools."""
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

    # Stage 7 Structured Long-Term Memory
    if memory_service is None:
        db = db_manager or DatabaseManager()
        memory_service = MemoryService(db_manager=db)

    registry.register(RememberTool(memory_service=memory_service))
    registry.register(RecallMemoriesTool(memory_service=memory_service))
    registry.register(ListMemoriesTool(memory_service=memory_service))
    registry.register(ForgetMemoryTool(memory_service=memory_service))
    registry.register(UpdateMemoryTool(memory_service=memory_service))
    registry.register(ClearAllMemoriesTool(memory_service=memory_service))

    # Stage 7 Reminders, Timers & Alarms
    if reminder_service is None:
        db = db_manager or DatabaseManager()
        reminder_service = ReminderService(db_manager=db)

    registry.register(CreateReminderTool(reminder_service=reminder_service))
    registry.register(CreateTimerTool(reminder_service=reminder_service))
    registry.register(CreateAlarmTool(reminder_service=reminder_service))
    registry.register(ListRemindersTool(reminder_service=reminder_service))
    registry.register(CancelReminderTool(reminder_service=reminder_service))

    # Specialist Intelligence Delegation
    registry.register(ConsultSpecialistTool())

    # V2 Daily Work Workflows
    registry.register(ChatGPTWebTaskTool())
    registry.register(GmailComposeDraftTool())
    registry.register(GmailUpdateDraftTool())
    registry.register(GmailSendConfirmedTool())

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
    # Stage 7 Memory
    "RememberTool",
    "RecallMemoriesTool",
    "ListMemoriesTool",
    "ForgetMemoryTool",
    "UpdateMemoryTool",
    "ClearAllMemoriesTool",
    # Stage 7 Reminders
    "CreateReminderTool",
    "CreateTimerTool",
    "CreateAlarmTool",
    "ListRemindersTool",
    "CancelReminderTool",
    # Specialist Model Routing
    "ConsultSpecialistTool",
]
