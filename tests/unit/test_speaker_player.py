"""Unit tests for SpeakerPlayer output stream and barge-in flush."""

import time
import numpy as np
import pytest
from unittest.mock import MagicMock, patch

from aura.voice.player import SpeakerPlayer


def test_speaker_player_initial_state() -> None:
    """Verify player initializes in stopped and not-playing state."""
    player = SpeakerPlayer()
    assert player.is_playing is False
    assert player.is_running is False
    assert player.sample_rate == 24000


def test_speaker_player_play_and_flush() -> None:
    """Test enqueueing audio and instant flush on barge-in."""
    started_mock = MagicMock()
    ended_mock = MagicMock()

    player = SpeakerPlayer(
        on_playback_started=started_mock,
        on_playback_ended=ended_mock,
    )

    with patch("sounddevice.RawOutputStream") as mock_stream_cls:
        mock_stream = MagicMock()
        mock_stream_cls.return_value = mock_stream

        # 1. Enqueue audio chunk
        fake_pcm = b"\x00\x01" * 2400  # 100ms of int16 audio
        player.play_chunk(fake_pcm)

        assert player.is_running is True
        assert player.is_playing is True
        started_mock.assert_called_once()

        # 2. Instant flush on barge-in
        player.flush()
        assert player.is_playing is False
        ended_mock.assert_called_once()

        # 3. Stop
        player.stop()
        assert player.is_running is False
        mock_stream.stop.assert_called_once()
        mock_stream.close.assert_called_once()


def test_speaker_player_render_frame_callback() -> None:
    """Verify that audio callback passes int16 render frames to AEC callback."""
    render_mock = MagicMock()
    player = SpeakerPlayer(on_render_frame=render_mock)

    # Simulate callback from sounddevice
    outdata = memoryview(bytearray(480 * 2))  # 480 frames, int16 = 960 bytes
    fake_pcm = b"\x10\x20" * 480
    player.play_chunk(fake_pcm)

    with patch("sounddevice.RawOutputStream"):
        player.start()
        player._audio_callback(outdata, 480, {}, 0)

    render_mock.assert_called_once()
    frame = render_mock.call_args[0][0]
    assert isinstance(frame, np.ndarray)
    assert frame.dtype == np.int16
    assert len(frame) == 480

    player.stop()
