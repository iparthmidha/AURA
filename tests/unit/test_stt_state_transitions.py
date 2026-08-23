"""Unit tests for STT state transitions (LISTENING -> PROCESSING -> LISTENING) and cancellation."""

from unittest.mock import MagicMock
import numpy as np
import pytest

from aura.core.state import AuraState, StateEngine
from aura.stt.client import STTClient
from aura.stt.provider import STTResult
from aura.ui.controller import AuraUIController


def test_listening_to_processing_to_listening_cycle():
    """Verify full state cycle: LISTENING -> PROCESSING (on utterance complete) -> LISTENING (on STT result)."""
    state_engine = StateEngine()
    mock_stt = MagicMock(spec=STTClient)
    mock_stt.is_ready = True
    mock_worker = MagicMock()

    controller = AuraUIController(state_engine=state_engine, stt_client=mock_stt, audio_worker=mock_worker)

    try:
        # 1. Activate
        controller.activate()
        assert state_engine.current_state == AuraState.LISTENING

        # 2. Simulate complete utterance captured
        dummy_audio = np.zeros(16000, dtype=np.float32)
        controller._on_worker_utterance_complete(dummy_audio, 1.0)

        assert state_engine.current_state == AuraState.PROCESSING
        mock_stt.transcribe_async.assert_called_once()

        # 3. Simulate STT result arriving
        mock_result = STTResult(
            request_id="req-1",
            generation=0,
            transcript="Test recognized text",
            detected_language="en",
            language_probability=0.95,
            audio_duration_s=1.0,
            inference_time_s=0.2,
            model_profile="large-v3-turbo",
        )
        controller._on_stt_result(mock_result)

        assert controller.latestTranscript == "Test recognized text"
        assert state_engine.current_state == AuraState.LISTENING
    finally:
        controller.shutdown()


def test_deactivation_during_processing_cancels_stt():
    """Verify that user deactivation during PROCESSING transitions to INACTIVE and cancels STT."""
    state_engine = StateEngine()
    mock_stt = MagicMock(spec=STTClient)
    mock_stt.is_ready = True
    mock_worker = MagicMock()

    controller = AuraUIController(state_engine=state_engine, stt_client=mock_stt, audio_worker=mock_worker)
    try:
        controller.activate()
        assert state_engine.current_state == AuraState.LISTENING

        dummy_audio = np.zeros(16000, dtype=np.float32)
        controller._on_worker_utterance_complete(dummy_audio, 1.0)
        assert state_engine.current_state == AuraState.PROCESSING

        # Deactivate while PROCESSING
        controller.deactivate()
        assert state_engine.current_state == AuraState.INACTIVE
        mock_stt.cancel_active.assert_called()
    finally:
        controller.shutdown()


def test_stt_error_transitions_to_error_state():
    """Verify STT transcription failure transitions state engine to ERROR."""
    state_engine = StateEngine()
    mock_stt = MagicMock(spec=STTClient)
    mock_stt.is_ready = True
    mock_worker = MagicMock()

    controller = AuraUIController(state_engine=state_engine, stt_client=mock_stt, audio_worker=mock_worker)
    try:
        controller.activate()

        dummy_audio = np.zeros(16000, dtype=np.float32)
        controller._on_worker_utterance_complete(dummy_audio, 1.0)
        assert state_engine.current_state == AuraState.PROCESSING

        controller._on_stt_error("Inference out of memory")
        assert state_engine.current_state == AuraState.ERROR
    finally:
        controller.shutdown()
