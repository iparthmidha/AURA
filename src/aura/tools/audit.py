"""Structured action audit contracts and in-memory event sink for tool executions."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import threading
from typing import Any, Optional
from pydantic import BaseModel, Field

from aura.tools.base import ToolCategory


class AuditEvent(BaseModel):
    """Immutable audit record representing a single tool action invocation lifecycle."""

    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 UTC timestamp of the audit event",
    )
    action_id: str = Field(description="Unique action ID for the tool execution")
    tool_name: str = Field(description="Name of the tool requested")
    category: ToolCategory = Field(description="Tool category classification")
    args_summary: str = Field(description="Sanitized summary of arguments (no plaintext secrets)")
    confirmation_required: bool = Field(description="Whether physical confirmation was mandated")
    confirmation_approved: Optional[bool] = Field(
        default=None, description="User confirmation outcome if requested"
    )
    execution_success: bool = Field(description="Whether execution completed without exception")
    verified_success: bool = Field(description="Whether outcome verification succeeded")
    error_message: Optional[str] = Field(default=None, description="Sanitized error details if failed")


class AuditSink(ABC):
    """Abstract interface for recording action audit events."""

    @abstractmethod
    def record(self, event: AuditEvent) -> None:
        """Record an audit event."""
        pass


class InMemoryAuditSink(AuditSink):
    """Thread-safe in-memory audit event collector for verification and diagnostics."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []
        self._lock = threading.RLock()

    def record(self, event: AuditEvent) -> None:
        """Append an event to the in-memory audit log."""
        with self._lock:
            self._events.append(event)

    def get_events(self) -> list[AuditEvent]:
        """Return a snapshot of all recorded events."""
        with self._lock:
            return list(self._events)

    def clear(self) -> None:
        """Clear recorded events."""
        with self._lock:
            self._events.clear()
