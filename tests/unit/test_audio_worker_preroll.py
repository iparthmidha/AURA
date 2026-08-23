"""Unit tests for speech onset pre-roll preservation, trailing context, and buffer isolation."""

import numpy as np
import pytest
from aura.voice.worker import AudioWorker


def test_preroll_buffer_preserves_500ms_before_speech_trigger():
    """Verify that >= 500ms of audio before VAD speech-start is included at head of utterance."""
    captured_utterances = []

    worker = AudioWorker(
        on_utterance_complete=lambda audio, dur: captured_utterances.append(audio)
    )
    worker._running = True

    chunk_size = AudioWorker.BLOCK_SIZE  # 512 samples (32ms)
    # Feed 20 chunks of pre-speech audio (each chunk filled with value 0.1)
    for _ in range(20):
        indata = np.full((chunk_size, 1), 0.1, dtype=np.float32)
        worker._audio_callback(indata, chunk_size, {}, None)

    # Verify rolling buffer is full with 16 chunks (~512ms)
    assert len(worker._clean_preroll_buffer) == AudioWorker.PREROLL_CHUNKS

    # Now simulate speech starting (values 0.8)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(worker._vad, "process_chunk", lambda chunk: (0.95, True))

        for _ in range(5):
            indata = np.full((chunk_size, 1), 0.8, dtype=np.float32)
            worker._audio_callback(indata, chunk_size, {}, None)

        mp.setattr(worker._vad, "process_chunk", lambda chunk: (0.01, False))
        worker._handle_speech_ended(1.0, 5 * chunk_size)

    assert len(captured_utterances) == 1
    final_audio = captured_utterances[0]

    # Total frames = 16 preroll chunks + 5 speech chunks = 21 chunks (10752 samples)
    expected_samples = (AudioWorker.PREROLL_CHUNKS + 5) * chunk_size
    assert len(final_audio) == expected_samples
    assert worker._preroll_samples_count == 0  # Cleaned up


def test_preroll_buffer_is_bounded_to_configured_chunks():
    """Verify that rolling pre-speech buffer stays bounded during long periods of listening."""
    worker = AudioWorker()
    worker._running = True
    chunk_size = AudioWorker.BLOCK_SIZE
    silence = np.zeros((chunk_size, 1), dtype=np.float32)

    # Feed 100 chunks of silence (~3.2 seconds)
    for _ in range(100):
        worker._audio_callback(silence, chunk_size, {}, None)

    assert len(worker._clean_preroll_buffer) == AudioWorker.PREROLL_CHUNKS
    assert len(worker._clean_speech_chunks) == 0


def test_consecutive_utterances_do_not_contaminate():
    """Verify that completing an utterance cleans buffers so next utterance has clean start."""
    captured = []
    worker = AudioWorker(
        on_utterance_complete=lambda audio, dur: captured.append(audio)
    )
    worker._running = True
    chunk_size = AudioWorker.BLOCK_SIZE

    # Utterance 1
    worker._clean_speech_chunks.append(np.ones(chunk_size, dtype=np.float32))
    worker._handle_speech_ended(0.1, chunk_size)
    assert len(captured) == 1
    assert len(worker._clean_speech_chunks) == 0
    assert len(worker._clean_preroll_buffer) == 0

    # Utterance 2
    worker._clean_speech_chunks.append(np.full(chunk_size, 2.0, dtype=np.float32))
    worker._handle_speech_ended(0.1, chunk_size)
    assert len(captured) == 2
    assert len(worker._clean_speech_chunks) == 0

    # Ensure second utterance does not contain ones from first utterance
    assert np.all(captured[1] == 2.0)


def test_pause_and_stop_clears_all_buffers():
    """Verify pause and stop clear pre-roll and speech buffers."""
    worker = AudioWorker()
    worker._running = True
    chunk_size = AudioWorker.BLOCK_SIZE

    worker._clean_preroll_buffer.append(np.ones(chunk_size, dtype=np.float32))
    worker._clean_speech_chunks.append(np.ones(chunk_size, dtype=np.float32))
    worker._is_capturing_speech = True

    worker.pause()
    assert len(worker._clean_preroll_buffer) == 0
    assert len(worker._clean_speech_chunks) == 0
    assert worker._is_capturing_speech is False

    worker._clean_preroll_buffer.append(np.ones(chunk_size, dtype=np.float32))
    worker.stop()
    assert len(worker._clean_preroll_buffer) == 0
    assert worker.is_running is False
