"""Unit tests for the AudioWorker lifecycle and state management."""

from unittest.mock import patch, MagicMock
from aura.voice.worker import AudioWorker


def test_worker_initializes_stopped():
    """Verify that AudioWorker does not start capturing automatically on initialization."""
    worker = AudioWorker()
    assert worker.is_running is False
    assert worker._stream is None


def test_worker_stop_is_idempotent():
    """Verify that calling stop on a stopped worker is safe and does not raise errors."""
    worker = AudioWorker()
    worker.stop()
    assert worker.is_running is False
    worker.stop()
    assert worker.is_running is False


@patch("sounddevice.InputStream")
def test_worker_start_and_stop_lifecycle(mock_stream_cls):
    """Verify worker opens sounddevice InputStream on start and stops/closes it on stop."""
    mock_instance = MagicMock()
    mock_stream_cls.return_value = mock_instance

    # Use explicit device to skip auto-detection probing
    worker = AudioWorker(device=0)
    worker.start()

    assert worker.is_running is True
    mock_stream_cls.assert_called_once()
    mock_instance.start.assert_called_once()
    # Verify device=0 was passed to InputStream
    call_kwargs = mock_stream_cls.call_args[1]
    assert call_kwargs["device"] == 0

    # Stop worker
    worker.stop()
    assert worker.is_running is False
    mock_instance.stop.assert_called_once()
    mock_instance.close.assert_called_once()


@patch("sounddevice.InputStream")
def test_worker_handles_callback_exceptions_gracefully(mock_stream_cls):
    """Verify audio callback handles processing without unhandled crash."""
    worker = AudioWorker()
    # Simulate an empty callback invocation
    worker._running = False
    worker._audio_callback(None, 0, {}, None)
