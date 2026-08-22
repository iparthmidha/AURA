"""Unit tests for the WebRTC audio preprocessing wrapper."""

import numpy as np
from aura.voice.webrtc import WebRTCAudioProcessor


def test_webrtc_silence_processing():
    """Verify processing of silent audio frames through WebRTC."""
    proc = WebRTCAudioProcessor()
    silence = np.zeros(512, dtype=np.float32)

    output = proc.process(silence)
    assert output.shape == (512,)
    assert output.dtype == np.float32
    assert np.all(np.abs(output) < 1e-4)


def test_webrtc_variable_chunk_sizes():
    """Verify handling of chunk sizes not aligned to exact 160-sample frame boundaries."""
    proc = WebRTCAudioProcessor()

    # 500 samples (not a multiple of 160)
    chunk = (np.sin(np.linspace(0, 100, 500)) * 0.5).astype(np.float32)
    output = proc.process(chunk)

    assert output.shape == (500,)
    assert output.dtype == np.float32


def test_webrtc_far_end_echo_reference():
    """Verify WebRTC processing with both near-end and far-end echo reference inputs."""
    proc = WebRTCAudioProcessor(echo_cancellation=True)

    near = (np.sin(np.linspace(0, 50, 320)) * 0.2).astype(np.float32)
    far = (np.sin(np.linspace(0, 50, 320)) * 0.8).astype(np.float32)

    output = proc.process(near=near, far=far)
    assert output.shape == (320,)
    assert output.dtype == np.float32


def test_webrtc_reset():
    """Verify reset executes without errors."""
    proc = WebRTCAudioProcessor()
    proc.reset()
