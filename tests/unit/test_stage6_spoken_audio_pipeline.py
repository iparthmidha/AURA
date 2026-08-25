"""Regression tests for Stage 6 spoken audio output pipeline, tool continuation, and barge-in invariants."""

import asyncio
from unittest.mock import MagicMock, patch
import numpy as np
import pytest
from google.genai import types

from aura.core.state import AuraState, StateEngine
from aura.tools.base import ToolResult, ToolCategory
from aura.ui.controller import AuraUIController
from aura.voice.player import SpeakerPlayer


def test_normal_gemini_audio_chunk_reaches_speaker_player():
    """Verify that incoming Gemini Live audio chunks reach SpeakerPlayer and transition state to SPEAKING."""
    state_engine = StateEngine()
    state_engine.activate()

    speaker = MagicMock(spec=SpeakerPlayer)
    speaker.is_playing = False
    speaker.has_buffered_audio = False

    controller = AuraUIController(
        state_engine=state_engine,
        speaker_player=speaker,
    )

    test_pcm = b"\x00\x01" * 240  # 480 bytes

    # Simulate audio arrival from Gemini Live
    controller._on_live_audio_chunk(test_pcm)

    assert state_engine.current_state == AuraState.SPEAKING
    speaker.play_chunk.assert_called_once_with(test_pcm)


def test_tool_response_transitions_executing_to_processing():
    """Verify that when tool calls finish executing, state transitions EXECUTING -> PROCESSING."""
    state_engine = StateEngine()
    state_engine.activate()
    state_engine.transition_to(AuraState.PROCESSING, reason="Speech ended")
    state_engine.transition_to(AuraState.EXECUTING, reason="Executing tool")

    controller = AuraUIController(
        state_engine=state_engine,
    )

    # Mock tool coordinator
    controller._tool_coordinator = MagicMock()
    mock_res = ToolResult(
        action_id="act-1",
        tool_name="get_volume",
        success=True,
        verified=True,
        user_message="Volume is 50%",
        payload={"volume_percent": 50},
    )

    async def fake_execute(*args, **kwargs):
        return mock_res

    controller._tool_coordinator.execute_call_async = fake_execute

    func_calls = [
        types.FunctionCall(name="get_volume", id="fc-1", args={})
    ]

    responses = asyncio.run(controller._on_live_tool_call(func_calls))

    assert len(responses) == 1
    assert responses[0].name == "get_volume"
    assert state_engine.current_state == AuraState.PROCESSING


def test_audio_arriving_after_tool_response_queues_and_speaks():
    """Verify audio arriving after tool execution transitions to SPEAKING and does not get flushed."""
    state_engine = StateEngine()
    state_engine.activate()
    state_engine.transition_to(AuraState.PROCESSING, reason="Speech ended")
    state_engine.transition_to(AuraState.EXECUTING, reason="Executing tool")
    state_engine.transition_to(AuraState.PROCESSING, reason="Tool execution complete, awaiting response")

    speaker = MagicMock(spec=SpeakerPlayer)
    speaker.is_playing = False
    speaker.has_buffered_audio = False

    controller = AuraUIController(
        state_engine=state_engine,
        speaker_player=speaker,
    )

    # First audio chunk after tool execution
    chunk1 = b"\x10\x00" * 480
    controller._on_live_audio_chunk(chunk1)
    assert state_engine.current_state == AuraState.SPEAKING
    speaker.play_chunk.assert_called_with(chunk1)

    # Second audio chunk
    chunk2 = b"\x20\x00" * 480
    controller._on_live_audio_chunk(chunk2)
    speaker.play_chunk.assert_called_with(chunk2)
    assert speaker.play_chunk.call_count == 2
    assert speaker.flush.call_count == 0


def test_successful_tool_completion_does_not_flush_speaker():
    """Verify that successful tool execution does NOT flush the SpeakerPlayer."""
    state_engine = StateEngine()
    state_engine.activate()

    speaker = MagicMock(spec=SpeakerPlayer)
    controller = AuraUIController(
        state_engine=state_engine,
        speaker_player=speaker,
    )

    # Simulate tool start and finish
    controller._on_tool_started("act-1", "open_application")
    controller._on_tool_finished(MagicMock())

    assert speaker.flush.call_count == 0


def test_turn_complete_waits_for_playback_drain():
    """Verify that turn_complete does not transition back to LISTENING while speaker is playing."""
    state_engine = StateEngine()
    state_engine.activate()
    state_engine.transition_to(AuraState.PROCESSING, reason="Processing")
    state_engine.transition_to(AuraState.SPEAKING, reason="Speaking")

    speaker = MagicMock(spec=SpeakerPlayer)
    speaker.is_playing = True
    speaker.has_buffered_audio = True
    worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        speaker_player=speaker,
        audio_worker=worker,
    )

    # Turn complete arrives from server while audio is still actively playing
    controller._on_live_turn_complete()

    # Must remain in SPEAKING until playback drains
    assert state_engine.current_state == AuraState.SPEAKING
    assert controller._server_turn_complete is True

    # Now speaker drains
    speaker.is_playing = False
    speaker.has_buffered_audio = False
    controller._on_speaker_ended()

    # Now transition to LISTENING
    assert state_engine.current_state == AuraState.LISTENING


def test_local_vad_speech_start_does_not_self_interrupt_speaking():
    """Verify that local VAD speech detection during SPEAKING does not flush speaker."""
    state_engine = StateEngine()
    state_engine.activate()
    state_engine.transition_to(AuraState.PROCESSING, reason="Processing")
    state_engine.transition_to(AuraState.SPEAKING, reason="Speaking")

    speaker = MagicMock(spec=SpeakerPlayer)
    worker = MagicMock()
    controller = AuraUIController(
        state_engine=state_engine,
        speaker_player=speaker,
        audio_worker=worker,
    )

    # Local VAD fires (acoustic echo from speakers)
    controller._on_worker_speech_started()

    # Speaker must NOT be flushed and state must remain SPEAKING
    assert state_engine.current_state == AuraState.SPEAKING
    assert speaker.flush.call_count == 0
    assert controller.speechDetected is True


def test_server_interrupted_flushes_speaker_and_transitions_listening():
    """Verify that authoritative server-side barge-in immediately flushes speaker."""
    state_engine = StateEngine()
    state_engine.activate()
    state_engine.transition_to(AuraState.PROCESSING, reason="Processing")
    state_engine.transition_to(AuraState.SPEAKING, reason="Speaking")

    speaker = MagicMock(spec=SpeakerPlayer)
    worker = MagicMock()
    controller = AuraUIController(
        state_engine=state_engine,
        speaker_player=speaker,
        audio_worker=worker,
    )

    # Real barge-in detected by Gemini Live server
    controller._on_live_interrupted()

    speaker.flush.assert_called_once()
    assert state_engine.current_state == AuraState.LISTENING


def test_deactivate_and_emergency_stop_flush_speaker():
    """Verify that explicit user deactivation and Emergency Stop flush speaker output."""
    state_engine = StateEngine()
    state_engine.activate()
    state_engine.transition_to(AuraState.PROCESSING, reason="Processing")
    state_engine.transition_to(AuraState.SPEAKING, reason="Speaking")

    speaker = MagicMock(spec=SpeakerPlayer)
    worker = MagicMock()
    controller = AuraUIController(
        state_engine=state_engine,
        speaker_player=speaker,
        audio_worker=worker,
    )

    # Emergency stop
    controller.emergencyStop()
    speaker.flush.assert_called_once()
    assert state_engine.current_state == AuraState.LISTENING

    # Deactivate
    speaker.flush.reset_mock()
    controller.deactivate()
    assert speaker.flush.called
    assert state_engine.current_state == AuraState.INACTIVE
