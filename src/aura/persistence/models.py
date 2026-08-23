"""SQLAlchemy declarative models for AURA local SQLite database."""

from datetime import datetime, timezone
import enum
import uuid
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class MemoryCategory(str, enum.Enum):
    """Structured memory categories."""

    PREFERENCE = "PREFERENCE"
    PROFILE = "PROFILE"
    PROJECT = "PROJECT"
    WORKFLOW = "WORKFLOW"
    FACT = "FACT"


class ReminderType(str, enum.Enum):
    """Local scheduling types."""

    REMINDER = "REMINDER"
    TIMER = "TIMER"
    ALARM = "ALARM"


class ReminderStatus(str, enum.Enum):
    """Lifecycle statuses for reminders."""

    PENDING = "PENDING"
    FIRED = "FIRED"
    CANCELLED = "CANCELLED"
    OVERDUE = "OVERDUE"


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class MemoryRecord(Base):
    """Structured semantic memory record."""

    __tablename__ = "memories"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    category = Column(String(32), nullable=False, default=MemoryCategory.FACT.value, index=True)
    topic = Column(String(128), nullable=False, index=True)
    value = Column(Text, nullable=False)
    context_summary = Column(Text, nullable=True)
    user_explicit = Column(Boolean, nullable=False, default=True)
    confidence = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)
    is_deleted = Column(Boolean, nullable=False, default=False, index=True)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "category": self.category,
            "topic": self.topic,
            "value": self.value,
            "context_summary": self.context_summary,
            "user_explicit": self.user_explicit,
            "confidence": self.confidence,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "is_deleted": self.is_deleted,
        }


class ReminderRecord(Base):
    """Local one-time reminder, timer, or alarm."""

    __tablename__ = "reminders"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    reminder_type = Column(String(16), nullable=False, default=ReminderType.REMINDER.value, index=True)
    title = Column(Text, nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    status = Column(String(16), nullable=False, default=ReminderStatus.PENDING.value, index=True)
    fired_at = Column(DateTime(timezone=True), nullable=True)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "reminder_type": self.reminder_type,
            "title": self.title,
            "due_at": self.due_at.isoformat() if self.due_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "status": self.status,
            "fired_at": self.fired_at.isoformat() if self.fired_at else None,
        }


class SettingRecord(Base):
    """Persistent key-value setting record."""

    __tablename__ = "settings"

    key = Column(String(64), primary_key=True)
    value_json = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class AuditEventRecord(Base):
    """Persistent sanitized action audit event."""

    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(String(36), nullable=False, index=True)
    action_id = Column(String(64), nullable=False, index=True)
    tool_name = Column(String(64), nullable=False, index=True)
    category = Column(String(32), nullable=False)
    args_summary = Column(Text, nullable=False)
    confirmation_required = Column(Boolean, nullable=False, default=False)
    confirmation_approved = Column(Boolean, nullable=True)
    execution_success = Column(Boolean, nullable=False, default=False)
    verified_success = Column(Boolean, nullable=False, default=False)
    error_message = Column(Text, nullable=True)
