"""Unit tests for Stage 7 tool declarations, argument schemas, execution, and confirmation policies."""

from unittest.mock import MagicMock
from datetime import timedelta
import pytest

from aura.persistence.db import DatabaseManager
from aura.persistence.models import utc_now
from aura.settings.service import SettingsService
from aura.memory.service import MemoryService
from aura.reminders.service import ReminderService
from aura.tools import create_default_tool_registry
from aura.tools.base import RiskPolicy, ToolCategory
from aura.tools.builtins.memory import (
    RememberTool,
    RecallMemoriesTool,
    ListMemoriesTool,
    ForgetMemoryTool,
    UpdateMemoryTool,
    ClearAllMemoriesTool,
    RememberArgs,
    ClearAllMemoriesArgs,
)
from aura.tools.builtins.reminders import (
    CreateReminderTool,
    CreateTimerTool,
    CreateAlarmTool,
    ListRemindersTool,
    CancelReminderTool,
    CreateTimerArgs,
)


def test_stage7_default_registry_contains_all_tools():
    """Verify default ToolRegistry registers all Stage 5, Stage 6, and Stage 7 tools."""
    registry = create_default_tool_registry()
    decls = registry.get_function_declarations()
    names = {d.name for d in decls}

    stage7_expected = {
        "remember",
        "recall_memories",
        "list_memories",
        "forget_memory",
        "update_memory",
        "clear_all_memories",
        "create_reminder",
        "create_timer",
        "create_alarm",
        "list_pending_reminders",
        "cancel_reminder",
    }
    for expected_name in stage7_expected:
        assert expected_name in names, f"Expected {expected_name} in registry declarations"

    # Assert screen understanding tools are NOT registered
    assert "describe_screen" not in names
    assert "inspect_active_window" not in names
    assert len(names) >= 27


def test_clear_all_memories_mandates_physical_confirmation():
    """Verify clear_all_memories has CONFIRMATION_REQUIRED risk policy."""
    db = DatabaseManager(":memory:")
    mem_svc = MemoryService(db)
    tool = ClearAllMemoriesTool(memory_service=mem_svc)

    assert tool.risk_policy == RiskPolicy.CONFIRMATION_REQUIRED
    assert tool.category == ToolCategory.DESTRUCTIVE


def test_remember_and_recall_tool_execution():
    """Verify RememberTool and RecallMemoriesTool persist and retrieve structured data."""
    db = DatabaseManager(":memory:")
    mem_svc = MemoryService(db)

    remember_tool = RememberTool(memory_service=mem_svc)
    recall_tool = RecallMemoriesTool(memory_service=mem_svc)

    rem_res = remember_tool.execute(
        RememberArgs(topic="os_preference", value="Windows 11 with dark theme", category="PREFERENCE"),
        action_id="act-rem-1",
    )
    assert rem_res.success is True
    assert "Saved memory" in rem_res.user_message

    recall_res = recall_tool.execute(
        recall_tool.args_model(query="dark theme os"),
        action_id="act-rec-1",
    )
    assert recall_res.success is True
    assert "Found 1" in recall_res.user_message
    assert "Windows 11 with dark theme" in recall_res.user_message


def test_timer_tool_execution():
    """Verify CreateTimerTool schedules timer via ReminderService."""
    db = DatabaseManager(":memory:")
    rem_svc = ReminderService(db)
    tool = CreateTimerTool(reminder_service=rem_svc)

    res = tool.execute(CreateTimerArgs(duration_seconds=30, title="Quick Break"), action_id="act-timer-1")
    assert res.success is True
    assert res.verified is True
    assert "Timer set" in res.user_message
    assert len(rem_svc.list_pending()) == 1
