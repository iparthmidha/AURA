"""Unit tests for the WebRTC audio preprocessing wrapper."""

import numpy as np
from aura.voice.webrtc import WebRTCAudioProcessor


def test_webrtc_exact_frame_processing():
    """Verify processing of exact 160-sample (10ms) frames through WebRTC."""
    proc = WebRTCAudioProcessor()
    frame = np.zeros(160, dtype=np.float32)

    output = proc.process(frame)
    assert output.shape == (160,)
    assert output.dtype == np.float32
    assert np.all(np.abs(output) < 1e-4)


def test_webrtc_streaming_accumulator_and_flush():
    """Verify handling of chunk sizes not aligned to 160 samples via accumulator and flush."""
    proc = WebRTCAudioProcessor()

    # Feed 500 samples (3 frames of 160 = 480 processed, 20 buffered)
    chunk = (np.sin(np.linspace(0, 100, 500)) * 0.5).astype(np.float32)
    output = proc.process(chunk)
    assert output.shape == (480,)

    # Flush remaining 20 samples
    flushed = proc.flush()
    assert flushed.shape == (20,)

    total_out = np.concatenate([output, flushed])
    assert total_out.shape == (500,)
    assert total_out.dtype == np.float32


def test_webrtc_far_end_echo_reference():
    """Verify WebRTC processing with both near-end and far-end echo reference inputs."""
    proc = WebRTCAudioProcessor(echo_cancellation=True)

    near = (np.sin(np.linspace(0, 50, 320)) * 0.2).astype(np.float32)
    far = (np.sin(np.linspace(0, 50, 320)) * 0.8).astype(np.float32)

    output = proc.process(near=near, far=far)
    assert output.shape == (320,)
    assert output.dtype == np.float32


def test_webrtc_reset():
    """Verify reset executes without errors and clears internal accumulators."""
    proc = WebRTCAudioProcessor()
    chunk = np.zeros(50, dtype=np.float32)
    proc.process(chunk)
    assert len(proc._near_accumulator) == 50

    proc.reset()
    assert len(proc._near_accumulator) == 0
