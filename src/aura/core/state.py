"""Authoritative state model and transition engine for AURA."""

from enum import Enum
import threading
from typing import Callable, Set


class AuraState(str, Enum):
    """Authoritative public states for AURA."""

    INACTIVE = "INACTIVE"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    EXECUTING = "EXECUTING"
    SPEAKING = "SPEAKING"
    ERROR = "ERROR"


# Allowed state transitions based on ARCHITECTURE.md Section 5
VALID_TRANSITIONS: dict[AuraState, Set[AuraState]] = {
    AuraState.INACTIVE: {AuraState.LISTENING},
    AuraState.LISTENING: {AuraState.PROCESSING, AuraState.SPEAKING, AuraState.INACTIVE, AuraState.ERROR},
    AuraState.PROCESSING: {
        AuraState.EXECUTING,
        AuraState.SPEAKING,
        AuraState.LISTENING,
        AuraState.INACTIVE,
        AuraState.ERROR,
    },
    AuraState.EXECUTING: {
        AuraState.PROCESSING,
        AuraState.SPEAKING,
        AuraState.LISTENING,
        AuraState.INACTIVE,
        AuraState.ERROR,
    },
    AuraState.SPEAKING: {AuraState.LISTENING, AuraState.INACTIVE, AuraState.ERROR},
    AuraState.ERROR: {AuraState.LISTENING, AuraState.INACTIVE},
}


class StateTransitionError(Exception):
    """Raised when an illegal state transition is attempted."""

    pass


class StateEngine:
    """Thread-safe authoritative state manager for AURA."""

    def __init__(self, initial_state: AuraState = AuraState.INACTIVE) -> None:
        self._state: AuraState = initial_state
        self._lock = threading.RLock()
        self._listeners: list[Callable[[AuraState, AuraState, str], None]] = []

    @property
    def current_state(self) -> AuraState:
        """Return the current authoritative state."""
        with self._lock:
            return self._state

    @property
    def is_active(self) -> bool:
        """Return True if AURA is in any active operational state."""
        with self._lock:
            return self._state != AuraState.INACTIVE

    def add_listener(self, callback: Callable[[AuraState, AuraState, str], None]) -> None:
        """Register a callback for state transition notifications."""
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[AuraState, AuraState, str], None]) -> None:
        """Unregister a state transition callback."""
        with self._lock:
            if callback in self._listeners:
                self._listeners.remove(callback)

    def transition_to(self, target_state: AuraState, reason: str = "") -> bool:
        """Attempt to transition to target_state with validation.

        Returns True if transition succeeded, or raises StateTransitionError for invalid transition.
        """
        with self._lock:
            old_state = self._state
            if old_state == target_state:
                return True

            # Emergency/Safety override: Transition to INACTIVE is always permitted from any state
            if target_state == AuraState.INACTIVE:
                self._state = target_state
                self._notify_listeners(old_state, target_state, reason)
                return True

            # Standard state machine transition validation
            allowed = VALID_TRANSITIONS.get(old_state, set())
            if target_state not in allowed:
                err_msg = f"Illegal transition from {old_state.value} to {target_state.value} (reason: {reason})"
                raise StateTransitionError(err_msg)

            self._state = target_state
            self._notify_listeners(old_state, target_state, reason)
            return True

    def activate(self) -> bool:
        """Activate AURA from INACTIVE to LISTENING."""
        return self.transition_to(AuraState.LISTENING, reason="User activated")

    def deactivate(self, reason: str = "User deactivated") -> bool:
        """Deactivate AURA to INACTIVE and isolate microphone/automation."""
        return self.transition_to(AuraState.INACTIVE, reason=reason)

    def emergency_inactive(self, reason: str = "Emergency stop") -> bool:
        """Emergency override transitioning directly to INACTIVE from any state."""
        return self.transition_to(AuraState.INACTIVE, reason=reason)

    def emergency_stop(self, reason: str = "Emergency stop") -> bool:
        """Alias for emergency_inactive."""
        return self.emergency_inactive(reason=reason)

    def set_error(self, reason: str = "Internal error") -> bool:
        """Transition into ERROR state."""
        return self.transition_to(AuraState.ERROR, reason=reason)

    def _notify_listeners(self, old_state: AuraState, new_state: AuraState, reason: str) -> None:
        """Broadcast state transition to registered listeners."""
        for listener in list(self._listeners):
            try:
                listener(old_state, new_state, reason)
            except Exception as e:
                print(f"[StateEngine] Error in listener callback: {e}")
