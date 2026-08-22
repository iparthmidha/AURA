"""Unit tests for the authoritative AURA StateEngine."""

import pytest
from aura.core.state import AuraState, StateEngine, StateTransitionError


def test_initial_state_is_inactive():
    """Verify that StateEngine strictly initializes in INACTIVE state."""
    engine = StateEngine()
    assert engine.current_state == AuraState.INACTIVE
    assert not engine.is_active


def test_valid_activation_lifecycle():
    """Verify activation from INACTIVE to LISTENING and back to INACTIVE."""
    engine = StateEngine()
    history = []

    def on_change(old_s, new_s, reason):
        history.append((old_s, new_s, reason))

    engine.add_listener(on_change)

    # Activate
    assert engine.activate() is True
    assert engine.current_state == AuraState.LISTENING
    assert engine.is_active is True

    # Deactivate
    assert engine.deactivate(reason="User toggle") is True
    assert engine.current_state == AuraState.INACTIVE
    assert engine.is_active is False

    assert len(history) == 2
    assert history[0] == (AuraState.INACTIVE, AuraState.LISTENING, "User activated")
    assert history[1] == (AuraState.LISTENING, AuraState.INACTIVE, "User toggle")


def test_invalid_transitions_rejected():
    """Verify that illegal state transitions raise StateTransitionError."""
    engine = StateEngine()
    assert engine.current_state == AuraState.INACTIVE

    # INACTIVE cannot jump directly to EXECUTING or SPEAKING
    with pytest.raises(StateTransitionError):
        engine.transition_to(AuraState.EXECUTING)

    with pytest.raises(StateTransitionError):
        engine.transition_to(AuraState.SPEAKING)

    assert engine.current_state == AuraState.INACTIVE


def test_emergency_inactive_override_from_any_state():
    """Verify that INACTIVE can be forced unconditionally from any state."""
    engine = StateEngine()
    engine.activate()
    assert engine.current_state == AuraState.LISTENING

    engine.transition_to(AuraState.PROCESSING)
    assert engine.current_state == AuraState.PROCESSING

    # Emergency deactivation
    engine.deactivate(reason="Lock/Sleep")
    assert engine.current_state == AuraState.INACTIVE
    assert not engine.is_active


def test_error_state_and_recovery():
    """Verify transition to ERROR and recovery back to INACTIVE or LISTENING."""
    engine = StateEngine()
    engine.activate()

    engine.set_error(reason="Mic disconnected")
    assert engine.current_state == AuraState.ERROR
    assert engine.is_active is True

    # Recovery to INACTIVE
    engine.deactivate()
    assert engine.current_state == AuraState.INACTIVE
