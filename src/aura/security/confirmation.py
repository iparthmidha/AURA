"""Physical on-screen confirmation engine for risky tool executions."""

import asyncio
from dataclasses import dataclass, field
import threading
import time
from typing import Any, Callable, Optional

from aura.tools.base import BaseTool, ToolCategory


@dataclass
class PendingConfirmation:
    """Represents an active, unapproved tool execution waiting for physical user confirmation."""

    action_id: str
    call_id: str
    tool_name: str
    args_dict: dict[str, Any]
    summary: str
    category: ToolCategory
    created_at: float = field(default_factory=time.time)
    future: asyncio.Future[bool] = field(default=None)  # type: ignore[assignment]
    resolved: bool = False
    approved: bool = False


class ConfirmationEngine:
    """Manages the lifecycle of pending on-screen confirmations."""

    def __init__(
        self,
        on_pending_changed: Optional[Callable[[Optional[PendingConfirmation]], None]] = None,
    ) -> None:
        self._pending: Optional[PendingConfirmation] = None
        self._lock = threading.RLock()
        self.on_pending_changed = on_pending_changed

    @property
    def current_pending(self) -> Optional[PendingConfirmation]:
        """Return the currently pending confirmation if one exists."""
        with self._lock:
            return self._pending

    @property
    def has_pending(self) -> bool:
        """Return True if an action is currently waiting for user confirmation."""
        with self._lock:
            return self._pending is not None and not self._pending.resolved

    def request_confirmation(
        self,
        action_id: str,
        call_id: str,
        tool: BaseTool,
        args_dict: dict[str, Any],
        summary: str,
        loop: asyncio.AbstractEventLoop,
    ) -> asyncio.Future[bool]:
        """Create a pending confirmation bound to the exact prepared action and return its future."""
        with self._lock:
            # Cancel any previous unresolved confirmation
            if self._pending is not None and not self._pending.resolved:
                self._cancel_unlocked("Superseded by new tool confirmation request")

            future = loop.create_future()
            pending = PendingConfirmation(
                action_id=action_id,
                call_id=call_id,
                tool_name=tool.name,
                args_dict=args_dict,
                summary=summary,
                category=tool.category,
                future=future,
            )
            self._pending = pending

        if self.on_pending_changed:
            self.on_pending_changed(pending)

        return future

    def resolve(self, action_id: str, approved: bool) -> bool:
        """Physically resolve a pending confirmation. Returns True if successfully resolved."""
        pending_to_notify: Optional[PendingConfirmation] = None
        with self._lock:
            if self._pending is None or self._pending.resolved:
                return False

            if self._pending.action_id != action_id:
                print(f"[ConfirmationEngine] Action ID mismatch (expected {self._pending.action_id}, got {action_id})")
                return False

            self._pending.resolved = True
            self._pending.approved = approved
            future = self._pending.future
            pending_to_notify = self._pending
            self._pending = None

        if future is not None and not future.done():
            # Resolve future on its loop
            future.get_loop().call_soon_threadsafe(future.set_result, approved)

        if self.on_pending_changed:
            self.on_pending_changed(None)

        return True

    def cancel_pending(self, reason: str = "Cancelled") -> None:
        """Cancel any active pending confirmation."""
        with self._lock:
            self._cancel_unlocked(reason)

    def _cancel_unlocked(self, reason: str) -> None:
        """Internal helper to cancel pending confirmation while holding lock."""
        if self._pending is not None and not self._pending.resolved:
            self._pending.resolved = True
            self._pending.approved = False
            future = self._pending.future
            self._pending = None
            if future is not None and not future.done():
                future.get_loop().call_soon_threadsafe(future.set_result, False)

            if self.on_pending_changed:
                self.on_pending_changed(None)
