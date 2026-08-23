"""Persistent action audit sink backed by SQLite database."""

import logging
from typing import Optional
from aura.persistence.db import DatabaseManager
from aura.persistence.models import AuditEventRecord
from aura.tools.audit import AuditEvent, AuditSink

logger = logging.getLogger(__name__)


class PersistentAuditSink(AuditSink):
    """Stores sanitized action audit events in local SQLite."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    def record(self, event: AuditEvent) -> None:
        """Persist a sanitized audit record to SQLite."""
        try:
            with self._db.session() as sess:
                record = AuditEventRecord(
                    timestamp=event.timestamp,
                    action_id=event.action_id,
                    tool_name=event.tool_name,
                    category=event.category.value if hasattr(event.category, "value") else str(event.category),
                    args_summary=event.args_summary,
                    confirmation_required=event.confirmation_required,
                    confirmation_approved=event.confirmation_approved,
                    execution_success=event.execution_success,
                    verified_success=event.verified_success,
                    error_message=event.error_message,
                )
                sess.add(record)
        except Exception as e:
            logger.error("[AuditSink] Failed to persist audit event %s: %s", event.action_id, e)

    def get_events(self, limit: int = 100) -> list[dict]:
        """Fetch latest audit records for diagnostic inspection."""
        with self._db.session() as sess:
            records = (
                sess.query(AuditEventRecord)
                .order_by(AuditEventRecord.id.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": r.id,
                    "timestamp": r.timestamp,
                    "action_id": r.action_id,
                    "tool_name": r.tool_name,
                    "category": r.category,
                    "args_summary": r.args_summary,
                    "confirmation_required": r.confirmation_required,
                    "confirmation_approved": r.confirmation_approved,
                    "execution_success": r.execution_success,
                    "verified_success": r.verified_success,
                    "error_message": r.error_message,
                }
                for r in records
            ]
