"""Reusable semantic web-automation primitives and safety boundaries for AURA V2."""

from dataclasses import dataclass, field
from enum import Enum
import threading
import time
from typing import Any, Callable, Optional


class SemanticActionType(str, Enum):
    """Supported atomic semantic web actions."""

    CLICK = "CLICK"
    FILL = "FILL"
    TYPE_APPEND = "TYPE_APPEND"
    PRESS_KEY = "PRESS_KEY"
    WAIT_FOR_SELECTOR = "WAIT_FOR_SELECTOR"
    WAIT_FOR_TEXT = "WAIT_FOR_TEXT"
    EXTRACT_TEXT = "EXTRACT_TEXT"
    CHECK_LOGIN_STATE = "CHECK_LOGIN_STATE"


@dataclass(frozen=True)
class SemanticLocator:
    """Represents a deterministic semantic DOM locator without raw screen coordinates.

    Supports role, accessible text, placeholder, aria-label, test-id, and CSS selectors.
    Model-generated (x, y) coordinates are strictly rejected.
    """

    selector: str
    by: str = "text"  # "text", "role", "placeholder", "label", "testid", "css"
    exact: bool = False
    role: Optional[str] = None
    timeout_ms: int = 10000

    def __post_init__(self) -> None:
        # Invariant: reject raw screen coordinate patterns
        if self.by in ("coord", "coordinates", "xy", "point"):
            raise ValueError(
                "Model-generated raw screen coordinates are strictly prohibited in AURA."
            )
        if not self.selector or not self.selector.strip():
            raise ValueError("Semantic locator selector cannot be empty.")


class CancellationToken:
    """Thread-safe cancellation token for immediate Emergency STOP and task abort."""

    def __init__(self) -> None:
        self._is_cancelled = threading.Event()
        self._reason: str = ""

    def cancel(self, reason: str = "Emergency STOP triggered") -> None:
        """Cancel active operations immediately."""
        self._reason = reason
        self._is_cancelled.set()

    def reset(self) -> None:
        """Reset cancellation token for new workflows."""
        self._reason = ""
        self._is_cancelled.clear()

    @property
    def is_cancelled(self) -> bool:
        """Return True if cancellation has been requested."""
        return self._is_cancelled.is_set()

    @property
    def reason(self) -> str:
        """Return reason for cancellation."""
        return self._reason

    def raise_if_cancelled(self) -> None:
        """Raise RuntimeError if cancellation was requested."""
        if self.is_cancelled:
            raise RuntimeError(f"Workflow cancelled: {self._reason or 'Emergency STOP'}")


@dataclass
class WorkflowExecutionState:
    """Holds active state, step progression, and execution metrics for a daily workflow."""

    workflow_id: str
    name: str
    target_profile: str
    started_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    is_paused_for_login: bool = False
    login_prompt_message: Optional[str] = None
    current_step_index: int = 0
    total_steps: int = 0
    extracted_data: dict[str, Any] = field(default_factory=dict)
    cancellation_token: CancellationToken = field(default_factory=CancellationToken)
