"""Unit tests for GeminiLiveClient connection, streaming, persistent multi-turn session, and error handling."""

import asyncio
from typing import AsyncIterator
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from google.genai import types
from aura.ai.live.client import GeminiLiveClient
from aura.ai.live.config import GeminiLiveConfig


def test_live_client_connect_and_receive_events() -> None:
    """Test full event handling pipeline from LiveServerMessage stream."""
    async def run_test():
        session_ready_mock = MagicMock()
        input_transcript_mock = MagicMock()
        output_transcript_mock = MagicMock()
        audio_chunk_mock = MagicMock()
        turn_complete_mock = MagicMock()
        interrupted_mock = MagicMock()

        client = GeminiLiveClient(
            api_key="fake_test_key",
            on_session_ready=session_ready_mock,
            on_input_transcript=input_transcript_mock,
            on_output_transcript=output_transcript_mock,
            on_audio_chunk=audio_chunk_mock,
            on_turn_complete=turn_complete_mock,
            on_interrupted=interrupted_mock,
        )

        # Prepare simulated server messages
        msg_setup = types.LiveServerMessage(setup_complete=types.LiveServerSetupComplete())

        # User input transcription event
        input_trans = types.Transcription(text="Hello AURA")
        msg_input = types.LiveServerMessage(
            server_content=types.LiveServerContent(input_transcription=input_trans)
        )

        # Model audio chunk event
        fake_audio_bytes = b"\x01\x02" * 1200
        blob = types.Blob(data=fake_audio_bytes, mime_type="audio/pcm;rate=24000")
        part_audio = types.Part(inline_data=blob)
        part_text = types.Part(text="Hello! How can I assist you?")
        turn_content = types.Content(parts=[part_audio, part_text])
        msg_output = types.LiveServerMessage(
            server_content=types.LiveServerContent(model_turn=turn_content)
        )

        # Interruption event
        msg_interrupt = types.LiveServerMessage(
            server_content=types.LiveServerContent(interrupted=True)
        )

        # Turn complete event
        msg_complete = types.LiveServerMessage(
            server_content=types.LiveServerContent(turn_complete=True)
        )

        mock_session = AsyncMock()
        mock_session._receive.side_effect = [
            msg_setup,
            msg_input,
            msg_output,
            msg_interrupt,
            msg_complete,
            None,
        ]

        # Run receive loop directly
        await client._receive_loop(mock_session, generation=client._generation)

        # Assertions
        input_transcript_mock.assert_called_once_with("Hello AURA")
        output_transcript_mock.assert_called_once_with("Hello! How can I assist you?")
        audio_chunk_mock.assert_called_once_with(fake_audio_bytes)
        interrupted_mock.assert_called_once()
        turn_complete_mock.assert_called_once()

    asyncio.run(run_test())


def test_live_client_multi_turn_persists_session() -> None:
    """Verify that multiple consecutive turns are received on the same session without closing."""
    async def run_test():
        turn_complete_mock = MagicMock()
        close_mock = MagicMock()

        client = GeminiLiveClient(
            api_key="fake_test_key",
            on_turn_complete=turn_complete_mock,
            on_close=close_mock,
        )
        client._is_connected = True

        # Turn 1 msg + complete
        t1_content = types.Content(parts=[types.Part.from_text(text="Response 1")])
        t1_msg = types.LiveServerMessage(server_content=types.LiveServerContent(model_turn=t1_content))
        t1_complete = types.LiveServerMessage(server_content=types.LiveServerContent(turn_complete=True))

        # Turn 2 msg + complete
        t2_content = types.Content(parts=[types.Part.from_text(text="Response 2")])
        t2_msg = types.LiveServerMessage(server_content=types.LiveServerContent(model_turn=t2_content))
        t2_complete = types.LiveServerMessage(server_content=types.LiveServerContent(turn_complete=True))

        # Turn 3 msg + complete
        t3_content = types.Content(parts=[types.Part.from_text(text="Response 3")])
        t3_msg = types.LiveServerMessage(server_content=types.LiveServerContent(model_turn=t3_content))
        t3_complete = types.LiveServerMessage(server_content=types.LiveServerContent(turn_complete=True))

        mock_session = AsyncMock()
        mock_session._receive.side_effect = [
            t1_msg, t1_complete,
            t2_msg, t2_complete,
            t3_msg, t3_complete,
            None,
        ]

        await client._receive_loop(mock_session, generation=client._generation)

        assert turn_complete_mock.call_count == 3
        # Close is called only at the very end when session ends (None received)
        assert close_mock.call_count == 1

    asyncio.run(run_test())


def test_live_client_audio_and_text_send() -> None:
    """Test send_realtime_input and send_text methods."""
    async def run_test():
        client = GeminiLiveClient(api_key="fake_test_key")
        mock_session = AsyncMock()

        # Test audio send
        fake_pcm = b"\x00\x00" * 512
        await client._async_send_audio(mock_session, fake_pcm)
        mock_session.send_realtime_input.assert_called_once()
        call_kwargs = mock_session.send_realtime_input.call_args[1]
        assert "audio" in call_kwargs
        assert call_kwargs["audio"].data == fake_pcm

        # Test text send via send_realtime_input
        mock_session.reset_mock()
        await client._async_send_text(mock_session, "Tell me a joke")
        mock_session.send_realtime_input.assert_called_once_with(text="Tell me a joke")

    asyncio.run(run_test())


def test_live_client_missing_key_dispatches_error() -> None:
    """Test that missing API key reports clean error without raising."""
    async def run_test():
        error_mock = MagicMock()
        client = GeminiLiveClient(on_error=error_mock)

        with patch("aura.ai.live.client.get_gemini_api_key", return_value=""):
            await client._async_connect(generation=client._generation)

        error_mock.assert_called_once()
        assert "API key" in error_mock.call_args[0][0]

    asyncio.run(run_test())


def test_live_client_generational_cancellation_discards_stale() -> None:
    """Test that messages from older generation are discarded upon disconnect."""
    async def run_test():
        input_mock = MagicMock()
        client = GeminiLiveClient(api_key="fake_key", on_input_transcript=input_mock)

        input_trans = types.Transcription(text="Stale message")
        msg = types.LiveServerMessage(
            server_content=types.LiveServerContent(input_transcription=input_trans)
        )

        mock_session = AsyncMock()
        mock_session._receive.side_effect = [msg, None]

        # Run with generation = 0 while client is at generation = 1
        await client._receive_loop(mock_session, generation=client._generation - 1)

        input_mock.assert_not_called()

    asyncio.run(run_test())


def test_live_client_disconnect_is_idempotent() -> None:
    """Test that calling disconnect multiple times cleanly shuts down once without errors."""
    async def run_test():
        client = GeminiLiveClient(api_key="fake_key")
        mock_ctx = AsyncMock()
        mock_task = MagicMock()
        mock_task.done.return_value = False

        await client._async_disconnect(mock_ctx, mock_task)
        mock_task.cancel.assert_called_once()
        mock_ctx.__aexit__.assert_called_once_with(None, None, None)

        # Second call with None references does not raise
        await client._async_disconnect(None, None)

    asyncio.run(run_test())
