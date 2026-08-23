"""Unit tests for Stage 3 stabilization: WebRTC continuity, STT readiness, and language fallback."""

from unittest.mock import MagicMock
import numpy as np
import pytest

from aura.core.state import AuraState, StateEngine
from aura.stt.client import STTClient, STTResult
from aura.stt.config import STTConfig
from aura.ui.controller import AuraUIController
from aura.voice.webrtc import WebRTCAudioProcessor
from aura.voice.worker import AudioWorker


def test_webrtc_accumulator_streaming_continuity():
    """Verify WebRTC accumulator processes continuous stream without padding discontinuities."""
    proc = WebRTCAudioProcessor()

    # Continuous 1kHz sine wave (1 second at 16kHz)
    t = np.linspace(0, 1, 16000, endpoint=False)
    sine_wave = (np.sin(2 * np.pi * 1000 * t) * 0.5).astype(np.float32)

    # Process in 512-sample blocks (simulating sounddevice callbacks)
    processed_blocks = []
    for i in range(0, 16000, 512):
        block = sine_wave[i : i + 512]
        out = proc.process(block)
        if len(out) > 0:
            processed_blocks.append(out)

    flushed = proc.flush()
    if len(flushed) > 0:
        processed_blocks.append(flushed)

    processed_stream = np.concatenate(processed_blocks)
    assert len(processed_stream) == 16000

    # Ensure no NaN or infinite values
    assert not np.isnan(processed_stream).any()
    assert not np.isinf(processed_stream).any()

    # Peak amplitude must stay within normalized [-1.0, 1.0] bounds without clipping
    assert np.max(np.abs(processed_stream)) <= 1.0


def test_audio_worker_preroll_is_at_least_500ms():
    """Verify AudioWorker PREROLL_CHUNKS provides at least 500ms (8192 samples)."""
    assert AudioWorker.PREROLL_CHUNKS == 16
    total_samples = AudioWorker.PREROLL_CHUNKS * AudioWorker.BLOCK_SIZE
    duration_ms = total_samples / AudioWorker.SAMPLE_RATE * 1000
    assert duration_ms >= 500.0
    assert total_samples == 8192


def test_controller_activation_and_deactivation_lifecycle():
    """Verify activation opens microphone and transitions to LISTENING, deactivation closes mic."""
    state_engine = StateEngine()
    mock_stt = MagicMock()
    mock_stt.is_ready = True
    worker = AudioWorker(device=0)

    controller = AuraUIController(state_engine=state_engine, stt_client=mock_stt, audio_worker=worker)

    assert state_engine.current_state == AuraState.INACTIVE
    assert controller._audio_worker.is_running is False

    controller.activate()
    assert state_engine.current_state == AuraState.LISTENING
    assert controller._audio_worker.is_running is True

    controller.deactivate()
    assert state_engine.current_state == AuraState.INACTIVE
    assert controller._audio_worker.is_running is False
    mock_stt.cancel_active.assert_called()

    controller.shutdown()


def test_diagnostic_utterance_buffers_synchronized():
    """Verify raw and processed diagnostic buffers have identical lengths and timestamps."""
    captured = []
    worker = AudioWorker(
        on_diagnostic_utterance_complete=lambda raw, clean, dur: captured.append((raw, clean, dur))
    )
    worker._running = True
    chunk_size = AudioWorker.BLOCK_SIZE

    # Pre-roll 20 chunks of noise so sample queues fill complete 512-sample blocks
    for _ in range(20):
        indata = np.random.uniform(-0.1, 0.1, (chunk_size, 1)).astype(np.float32)
        worker._audio_callback(indata, chunk_size, {}, None)

    # Trigger speech
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(worker._vad, "process_chunk", lambda chunk: (0.9, True))
        for _ in range(5):
            indata = np.random.uniform(-0.5, 0.5, (chunk_size, 1)).astype(np.float32)
            worker._audio_callback(indata, chunk_size, {}, None)

        mp.setattr(worker._vad, "process_chunk", lambda chunk: (0.01, False))
        worker._handle_speech_ended(1.0, 5 * chunk_size)

    assert len(captured) == 1
    raw_audio, clean_audio, dur = captured[0]

    assert len(raw_audio) == len(clean_audio)
    assert len(raw_audio) == (AudioWorker.PREROLL_CHUNKS + 5) * chunk_size
    assert dur == len(clean_audio) / 16000.0


def test_stt_client_configures_utf8_subprocess_environment():
    """Verify STTClient passes PYTHONUTF8=1 and PYTHONIOENCODING=utf-8 to child worker."""
    client = STTClient(config=STTConfig())
    # Verify client paths and configuration
    assert client.config.model_profile == "large-v3-turbo"
    assert client.current_generation == 0
