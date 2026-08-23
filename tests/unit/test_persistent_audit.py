"""Unit tests for PersistentAuditSink SQLite persistence and query retrieval."""

from aura.persistence.db import DatabaseManager
from aura.persistence.audit import PersistentAuditSink
from aura.tools.audit import AuditEvent
from aura.tools.base import ToolCategory


def test_persistent_audit_sink_records_and_retrieves():
    """Verify action audit events are safely persisted in SQLite and retrievable."""
    db = DatabaseManager(":memory:")
    sink = PersistentAuditSink(db)

    event1 = AuditEvent(
        action_id="act-1",
        tool_name="describe_screen",
        category=ToolCategory.READ,
        args_summary="scope=active_window",
        confirmation_required=False,
        confirmation_approved=None,
        execution_success=True,
        verified_success=True,
    )
    sink.record(event1)

    event2 = AuditEvent(
        action_id="act-2",
        tool_name="clear_all_memories",
        category=ToolCategory.DESTRUCTIVE,
        args_summary="confirm=True",
        confirmation_required=True,
        confirmation_approved=True,
        execution_success=True,
        verified_success=True,
    )
    sink.record(event2)

    events = sink.get_events()
    assert len(events) == 2
    assert events[0]["action_id"] == "act-2"  # Order is descending
    assert events[0]["tool_name"] == "clear_all_memories"
    assert events[0]["confirmation_approved"] is True
    assert events[1]["action_id"] == "act-1"
    assert events[1]["tool_name"] == "describe_screen"

    db.close()
