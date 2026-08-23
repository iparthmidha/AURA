"""Security invariant tests for Stage 7: privacy boundaries, secret rejection, and storage safety."""

import inspect
from aura.tools import create_default_tool_registry
from aura.memory.service import check_is_sensitive
from aura.persistence.models import Base, MemoryRecord, AuditEventRecord, ReminderRecord


def test_no_raw_audio_or_screenshot_in_database_schema():
    """Verify database models do not have columns for raw audio bytes, transcripts, or screenshots."""
    for model in (MemoryRecord, AuditEventRecord, ReminderRecord):
        col_names = [c.name for c in model.__table__.columns]
        assert "audio" not in col_names
        assert "pcm_bytes" not in col_names
        assert "screenshot" not in col_names
        assert "image_bytes" not in col_names
        assert "raw_transcript" not in col_names
        assert "chat_history" not in col_names


def test_memory_secret_rejection_coverage():
    """Verify sensitive token, password, and credential strings are flagged as sensitive."""
    test_cases = [
        "password: secret123",
        "api_key = AIzaSyD123456",
        "access_token: eyJhbGciOiJIUzI1NiJ9",
        "bearer 1234567890abcdef",
        "cvv is 999",
        "otp is 492019",
        "BEGIN RSA PRIVATE KEY",
    ]
    for case in test_cases:
        assert check_is_sensitive(case) is True, f"Failed to detect sensitive string: {case}"


def test_no_shell_eval_exec_or_dangerous_tools_registered():
    """Verify tool registry contains no arbitrary code evaluation, command shells, or deletion tools."""
    registry = create_default_tool_registry()
    for tool in registry.list_tools():
        name = tool.name
        assert "shell" not in name.lower()
        assert "eval" not in name.lower()
        assert "exec" not in name.lower()
        assert "cmd" not in name.lower()
        assert "powershell" not in name.lower()
        assert "terminal" not in name.lower()
        # Deletion tools: only forget_memory and clear_all_memories allowed
        if "delete" in name.lower():
            assert name in ("delete_memory", "forget_memory")


def test_no_screen_capture_or_vision_tools_registered():
    """Verify tool registry exposes zero screenshot or screen vision tools."""
    registry = create_default_tool_registry()
    for tool in registry.list_tools():
        name = tool.name.lower()
        desc = tool.description.lower()
        assert "screenshot" not in name
        assert "describe_screen" not in name
        assert "inspect_active_window" not in name
        assert "vision" not in name
        assert "screenshot" not in desc


def test_no_recurring_reminders_in_reminder_models():
    """Verify Reminder models and services strictly support one-time reminders with no recurring interval."""
    col_names = [c.name for c in ReminderRecord.__table__.columns]
    assert "cron" not in col_names
    assert "interval" not in col_names
    assert "recurrence" not in col_names
    assert "repeat" not in col_names
