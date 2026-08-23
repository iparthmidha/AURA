"""Unit tests for AuraUIController lifecycle with Gemini Live, AudioWorker, and SpeakerPlayer."""

import pytest
from unittest.mock import MagicMock, patch

from aura.core.state import AuraState, StateEngine
from aura.ui.controller import AuraUIController


def test_controller_initialization() -> None:
    """Verify initial controller state is INACTIVE with isolated mic."""
    state_engine = StateEngine()
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    assert controller.currentState == "INACTIVE"
    assert controller.isActive is False
    assert controller.speechDetected is False
    assert "isolated" in controller.statusMessage.lower()


def test_controller_activate_and_ready_flow() -> None:
    """Test activation starts live connection, and session ready transitions to LISTENING."""
    state_engine = StateEngine()
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    with patch("aura.ui.controller.has_gemini_api_key", return_value=True):
        controller.activate()

    mock_live.connect.assert_called_once()

    # Simulate Live session ready callback
    controller._on_live_session_ready()

    assert controller.currentState == "LISTENING"
    assert controller.isActive is True
    mock_worker.start.assert_called_once()


def test_controller_audio_reception_and_speaking_state() -> None:
    """Test that incoming model audio chunks transition state to SPEAKING and play on speaker."""
    state_engine = StateEngine(initial_state=AuraState.LISTENING)
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_player.is_playing = True
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    # Receive audio chunk
    fake_pcm = b"\x01\x02" * 480
    controller._on_live_audio_chunk(fake_pcm)

    assert controller.currentState == "SPEAKING"
    mock_player.play_chunk.assert_called_once_with(fake_pcm)


def test_controller_multi_turn_conversation_loop() -> None:
    """Verify that multiple consecutive conversation turns execute without visiting INACTIVE or disconnecting."""
    state_engine = StateEngine(initial_state=AuraState.LISTENING)
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    # Run 3 consecutive turns
    for turn_idx in range(1, 4):
        # 1. User starts speaking
        controller._on_worker_speech_started()
        assert controller.speechDetected is True

        # 2. User finishes speaking
        controller._on_worker_speech_ended(1.0, 16000)
        assert controller.speechDetected is False

        # 3. Model starts sending audio chunks -> SPEAKING
        mock_player.is_playing = True
        fake_pcm = b"\x01\x02" * 480
        controller._on_live_audio_chunk(fake_pcm)
        assert controller.currentState == "SPEAKING"

        # 4. Turn generation completes (audio still playing in speaker)
        controller._on_live_turn_complete()
        assert controller.currentState == "SPEAKING"

        # 5. Speaker queue drains and playback ends -> Returns to LISTENING
        mock_player.is_playing = False
        controller._on_speaker_ended()
        assert controller.currentState == "LISTENING"
        assert controller.isActive is True

    # Verify session was NEVER disconnected or closed during multi-turn flow
    mock_live.disconnect.assert_not_called()
    mock_worker.stop.assert_not_called()


def test_controller_local_barge_in_flushes_speaker() -> None:
    """Test that user speech detection while in SPEAKING state triggers immediate barge-in flush."""
    state_engine = StateEngine(initial_state=AuraState.SPEAKING)
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    # User starts speaking
    controller._on_worker_speech_started()

    mock_player.flush.assert_called_once()
    assert controller.currentState == "LISTENING"


def test_controller_server_barge_in_flushes_speaker() -> None:
    """Test that server-side interruption event flushes speaker and restores LISTENING."""
    state_engine = StateEngine(initial_state=AuraState.SPEAKING)
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    controller._on_live_interrupted()

    mock_player.flush.assert_called_once()
    assert controller.currentState == "LISTENING"


def test_controller_deactivation_stops_all_streams() -> None:
    """Test that deactivation halts mic, speaker, live client, and resets to INACTIVE."""
    state_engine = StateEngine(initial_state=AuraState.LISTENING)
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    controller.deactivate()

    assert controller.currentState == "INACTIVE"
    assert controller.isActive is False
    mock_worker.stop.assert_called()
    mock_player.flush.assert_called()
    mock_player.stop.assert_called()
    mock_live.disconnect.assert_called()
