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
    mock_player.has_buffered_audio = True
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


def test_streamed_chunks_do_not_flicker_state() -> None:
    """Regression Test: 10 streamed audio chunks in one turn must NOT cause repeated state flips."""
    state_engine = StateEngine(initial_state=AuraState.LISTENING)
    state_history = []
    state_engine.add_listener(lambda old_s, new_s, reason: state_history.append((old_s.value, new_s.value)))

    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_player.is_playing = True
    mock_player.has_buffered_audio = True
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    # 1. User finishes speaking
    controller._on_worker_speech_ended(1.0, 16000)
    assert controller.currentState == "PROCESSING"

    # 2. Stream 10 audio chunks, simulating temporary buffer empty between chunks
    for i in range(10):
        fake_pcm = b"\x01\x02" * 480
        controller._on_live_audio_chunk(fake_pcm)
        assert controller.currentState == "SPEAKING"

        # Simulate micro-gap where speaker queue temporarily emptied before next chunk arrived
        mock_player.is_playing = False
        mock_player.has_buffered_audio = False
        controller._on_speaker_ended()
        # MUST REMAIN SPEAKING (server has not completed turn!)
        assert controller.currentState == "SPEAKING"

    # 3. Server turn completes (audio still playing in speaker buffer)
    mock_player.is_playing = True
    mock_player.has_buffered_audio = True
    controller._on_live_turn_complete()
    assert controller.currentState == "SPEAKING"

    # 4. Speaker queue finally drains
    mock_player.is_playing = False
    mock_player.has_buffered_audio = False
    controller._on_speaker_ended()
    assert controller.currentState == "LISTENING"

    # Verify transitions in history:
    # 1. LISTENING -> PROCESSING (User speech ended)
    # 2. PROCESSING -> SPEAKING (First audio chunk arrived)
    # 3. SPEAKING -> LISTENING (Turn generation & speaker playback drained)
    # NO OTHER INTERMEDIATE FLIPS!
    assert state_history == [
        ("LISTENING", "PROCESSING"),
        ("PROCESSING", "SPEAKING"),
        ("SPEAKING", "LISTENING"),
    ]


def test_turn_complete_after_speaker_already_drained() -> None:
    """Test case where speaker buffer drains just before turn_complete event arrives."""
    state_engine = StateEngine(initial_state=AuraState.LISTENING)
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_player.is_playing = True
    mock_player.has_buffered_audio = True
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    # Chunk arrives -> SPEAKING
    fake_pcm = b"\x01\x02" * 480
    controller._on_live_audio_chunk(fake_pcm)
    assert controller.currentState == "SPEAKING"

    # Speaker buffer drains before turn_complete arrives
    mock_player.is_playing = False
    mock_player.has_buffered_audio = False
    controller._on_speaker_ended()
    # Remains SPEAKING waiting for server completion
    assert controller.currentState == "SPEAKING"

    # turn_complete arrives -> immediately recognizes speaker is already empty and transitions to LISTENING
    controller._on_live_turn_complete()
    assert controller.currentState == "LISTENING"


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
        assert controller.currentState == "PROCESSING"

        # 3. Model starts sending audio chunks -> SPEAKING
        mock_player.is_playing = True
        mock_player.has_buffered_audio = True
        fake_pcm = b"\x01\x02" * 480
        controller._on_live_audio_chunk(fake_pcm)
        assert controller.currentState == "SPEAKING"

        # 4. Turn generation completes (audio still playing in speaker)
        controller._on_live_turn_complete()
        assert controller.currentState == "SPEAKING"

        # 5. Speaker queue drains and playback ends -> Returns to LISTENING
        mock_player.is_playing = False
        mock_player.has_buffered_audio = False
        controller._on_speaker_ended()
        assert controller.currentState == "LISTENING"
        assert controller.isActive is True

    # Verify session was NEVER disconnected or closed during multi-turn flow
    mock_live.disconnect.assert_not_called()
    mock_worker.stop.assert_not_called()


def test_controller_local_barge_in_flushes_speaker() -> None:
    """Test that user speech detection while in SPEAKING state updates speechDetected without self-interruption."""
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

    # VAD speech start detection (e.g. ambient voice or speaker sound)
    controller._on_worker_speech_started()

    # Must NOT self-interrupt speaker
    mock_player.flush.assert_not_called()
    assert controller.speechDetected is True
    assert controller.currentState == "SPEAKING"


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
