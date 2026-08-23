"""Unit tests for ReminderService: local scheduling, timer creation, alarms, and overdue recovery."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import time
import pytest

from aura.persistence.db import DatabaseManager
from aura.persistence.models import ReminderRecord, ReminderStatus, utc_now
from aura.reminders.service import ReminderService, parse_time_string_to_next_utc


def test_parse_time_string_to_next_utc():
    """Verify local time string parser produces valid future UTC datetimes."""
    res = parse_time_string_to_next_utc("14:30")
    assert res.tzinfo == timezone.utc
    assert res > utc_now()

    res2 = parse_time_string_to_next_utc("7:00 AM")
    assert res2.tzinfo == timezone.utc
    assert res2 > utc_now()

    with pytest.raises(ValueError):
        parse_time_string_to_next_utc("invalid-time-string")


def test_reminder_creation_and_validation():
    """Verify reminder and timer creation validation rules."""
    db = DatabaseManager(":memory:")
    svc = ReminderService(db)

    # Valid future reminder
    future_time = utc_now() + timedelta(minutes=15)
    r = svc.create_reminder(title="Submit report", due_at=future_time)
    assert r["status"] == "PENDING"
    assert r["title"] == "Submit report"

    # Past time rejection
    past_time = utc_now() - timedelta(minutes=5)
    with pytest.raises(ValueError, match="future"):
        svc.create_reminder(title="Past", due_at=past_time)

    # Empty title rejection
    with pytest.raises(ValueError, match="empty"):
        svc.create_reminder(title="", due_at=future_time)

    # Timer creation
    timer = svc.create_timer(duration_seconds=60, title="Tea timer")
    assert timer["reminder_type"] == "TIMER"
    assert timer["title"] == "Tea timer"

    # Invalid timer duration rejection
    with pytest.raises(ValueError, match="zero"):
        svc.create_timer(duration_seconds=0)

    # Alarm creation
    alarm = svc.create_alarm(time_str="18:00", title="Evening review")
    assert alarm["reminder_type"] == "ALARM"

    pending = svc.list_pending()
    assert len(pending) == 3

    # Cancel one
    success = svc.cancel(r["id"])
    assert success is True
    assert len(svc.list_pending()) == 2

    db.close()


def test_reminder_fires_callback():
    """Verify due reminders fire callback and update status to FIRED."""
    db = DatabaseManager(":memory:")
    fired_events = []

    svc = ReminderService(
        db_manager=db,
        on_reminder_fired=lambda item: fired_events.append(item),
    )

    # Create a 1-second timer
    timer = svc.create_timer(duration_seconds=1, title="Quick alert")
    assert len(svc.list_pending()) == 1

    # Simulate scheduler check
    time.sleep(1.1)
    svc._check_and_fire_due()

    assert len(fired_events) == 1
    assert fired_events[0]["id"] == timer["id"]
    assert fired_events[0]["title"] == "Quick alert"
    assert len(svc.list_pending()) == 0

    # Ensure second check doesn't fire duplicate
    svc._check_and_fire_due()
    assert len(fired_events) == 1

    db.close()


def test_startup_overdue_handling():
    """Verify reminders that expired while AURA was closed are marked OVERDUE on next start."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "reminders.db"
        db = DatabaseManager(db_file)

        # Insert a pending reminder due in the past
        past = utc_now() - timedelta(minutes=30)
        with db.session() as sess:
            rec = ReminderRecord(
                id="overdue-1",
                reminder_type="REMINDER",
                title="Missed deadline while offline",
                due_at=past,
                status=ReminderStatus.PENDING.value,
            )
            sess.add(rec)

        db.close()

        # New application launch with ReminderService
        db2 = DatabaseManager(db_file)
        svc2 = ReminderService(db2)
        assert len(svc2.list_pending()) == 0

        with db2.session() as sess:
            r = sess.query(ReminderRecord).filter(ReminderRecord.id == "overdue-1").first()
            assert r.status == ReminderStatus.OVERDUE.value
            assert r.fired_at is not None

        db2.close()
