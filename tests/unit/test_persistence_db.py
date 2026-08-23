"""Unit tests for SQLite database manager, session scopes, and ORM records."""

import pytest
from datetime import datetime, timezone
from pathlib import Path
import tempfile

from aura.persistence.db import DatabaseManager
from aura.persistence.models import (
    MemoryRecord,
    ReminderRecord,
    SettingRecord,
    AuditEventRecord,
    utc_now,
)


def test_database_manager_memory_lifecycle():
    """Verify in-memory SQLite schema initialization and CRUD."""
    db = DatabaseManager(":memory:")
    assert db.engine is not None

    with db.session() as sess:
        mem = MemoryRecord(
            category="PREFERENCE",
            topic="theme",
            value="dark",
            user_explicit=True,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        sess.add(mem)

    with db.session() as sess:
        fetched = sess.query(MemoryRecord).filter(MemoryRecord.topic == "theme").first()
        assert fetched is not None
        assert fetched.value == "dark"
        assert fetched.category == "PREFERENCE"
        d = fetched.to_dict()
        assert d["topic"] == "theme"
        assert d["is_deleted"] is False

    db.close()


def test_database_manager_temp_file_lifecycle():
    """Verify file-based SQLite database persistence and schema creation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "test_aura.db"
        db = DatabaseManager(db_file)
        assert db_file.exists()

        with db.session() as sess:
            setting = SettingRecord(key="screen_enabled", value_json="true", updated_at=utc_now())
            sess.add(setting)

        db.close()

        # Reopen with new manager instance
        db2 = DatabaseManager(db_file)
        with db2.session() as sess:
            s = sess.query(SettingRecord).filter(SettingRecord.key == "screen_enabled").first()
            assert s is not None
            assert s.value_json == "true"
        db2.close()


def test_session_rollback_on_error():
    """Verify transactional rollback on unhandled exception."""
    db = DatabaseManager(":memory:")

    with pytest.raises(RuntimeError):
        with db.session() as sess:
            mem = MemoryRecord(category="FACT", topic="temp", value="val", created_at=utc_now())
            sess.add(mem)
            raise RuntimeError("Forced transaction failure")

    with db.session() as sess:
        count = sess.query(MemoryRecord).count()
        assert count == 0

    db.close()
