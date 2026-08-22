"""Unit tests for Silero VAD ONNX model and speech endpoint tracker."""

import numpy as np
import pytest
from aura.voice.vad import SileroVAD


def test_silero_vad_silence_probability():
    """Verify Silero VAD returns very low probability on synthetic silence."""
    vad = SileroVAD()
    silence_chunk = np.zeros(512, dtype=np.float32)

    prob = vad.compute_probability(silence_chunk)
    assert 0.0 <= prob <= 0.15, f"Expected low speech prob for silence, got {prob}"


def test_silero_vad_speech_start_and_end_events():
    """Verify stateful speech endpoint detection (speech_started and speech_ended callbacks)."""
    started_calls = []
    ended_calls = []

    vad = SileroVAD(
        speech_threshold=0.5,
        silence_threshold=0.35,
        min_speech_duration_ms=64,  # 2 frames
        silence_duration_ms=96,  # 3 frames
        on_speech_started=lambda: started_calls.append(True),
        on_speech_ended=lambda dur, samples: ended_calls.append((dur, samples)),
    )

    silence = np.zeros(512, dtype=np.float32)

    # 1. Feed silence -> No speech
    for _ in range(3):
        prob, is_speaking = vad.process_chunk(silence)
        assert not is_speaking

    assert len(started_calls) == 0

    # 2. Simulate speech bursts by mocking compute_probability to return high speech probability (0.95)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(vad, "compute_probability", lambda chunk: 0.95)

        for _ in range(4):
            prob, is_speaking = vad.process_chunk(silence)

        assert is_speaking is True
        assert len(started_calls) == 1, "Expected speech_started callback to fire"

    # 3. Feed silence frames (real compute_probability returns ~0.04) to trigger speech_ended
    for _ in range(5):
        prob, is_speaking = vad.process_chunk(silence)

    assert is_speaking is False
    assert len(ended_calls) == 1, "Expected speech_ended callback to fire"
    dur, samples = ended_calls[0]
    assert dur > 0.0
    assert samples > 0


def test_silero_vad_invalid_chunk_size():
    """Verify that chunks with non-512 sample size raise ValueError."""
    vad = SileroVAD()
    invalid_chunk = np.zeros(256, dtype=np.float32)

    with pytest.raises(ValueError):
        vad.compute_probability(invalid_chunk)


def test_silero_vad_reset():
    """Verify that reset clears recurrent hidden states."""
    vad = SileroVAD()
    chunk = np.zeros(512, dtype=np.float32)
    vad.process_chunk(chunk)
    vad.reset()
    assert vad._is_speaking is False
    assert vad._speech_frame_count == 0
