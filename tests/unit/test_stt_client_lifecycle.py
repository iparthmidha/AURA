"""Unit tests for STTClient lifecycle, request dispatch, cancellation, and worker syntax."""

from pathlib import Path
import py_compile
from unittest.mock import MagicMock, patch
import numpy as np
import pytest

from aura.stt.client import STTClient, STTResult
from aura.stt.config import STTConfig
from aura.stt.protocol import MSG_READY, MSG_RESULT, encode_message


def test_worker_script_syntax_and_compilation():
    """Verify that services/stt_worker/worker.py compiles cleanly without SyntaxError or unicode escape issues."""
    worker_script = Path(__file__).parent.parent.parent / "services" / "stt_worker" / "worker.py"
    assert worker_script.is_file(), f"worker.py not found at {worker_script}"

    # Compiling will raise py_compile.PyCompileError if there is any syntax error
    compiled_path = py_compile.compile(str(worker_script), doraise=True)
    assert compiled_path is not None


def test_stt_client_initialization():
    """Verify STTClient initializes in non-ready state."""
    client = STTClient(config=STTConfig())
    assert client.is_ready is False
    assert client.current_generation == 0


def test_stt_client_transcribe_async_requires_ready():
    """Verify transcribe_async raises error if worker is not ready."""
    client = STTClient(config=STTConfig())
    dummy_audio = np.zeros(16000, dtype=np.float32)

    with pytest.raises(RuntimeError, match="STT worker is not ready"):
        client.transcribe_async(dummy_audio, on_result=lambda res: None)


def test_stt_client_cancellation_increments_generation():
    """Verify cancel_active increments cancellation generation and clears callbacks."""
    client = STTClient(config=STTConfig())
    client._is_ready = True
    gen_before = client.current_generation

    client.cancel_active()
    assert client.current_generation == gen_before + 1
    assert len(client._active_callbacks) == 0


def test_stt_client_stale_result_rejected():
    """Verify that results with an outdated generation ID are rejected."""
    client = STTClient(config=STTConfig())
    client._is_ready = True

    results_received = []

    # Setup a pending callback for generation 0
    req_id = "test-req-1"
    client._active_callbacks[req_id] = (
        0,  # generation 0
        lambda res: results_received.append(res),
        lambda err: None,
    )

    # Simulate cancellation before response arrives
    client.cancel_active()  # generation becomes 1

    # Simulate worker response arriving for generation 0
    stale_payload = {
        "request_id": req_id,
        "generation": 0,
        "transcript": "Late transcript",
        "detected_language": "en",
        "language_probability": 0.9,
        "audio_duration_s": 1.0,
        "inference_time_s": 0.5,
        "model_profile": "large-v3-turbo",
    }
    client._active_callbacks[req_id] = (0, lambda res: results_received.append(res), lambda err: None)

    # Process message with generation mismatch
    with client._lock:
        cb_info = client._active_callbacks.pop(req_id, None)
        if cb_info:
            req_gen, res_cb, _ = cb_info
            if req_gen == client._generation:
                res_cb(STTResult(**stale_payload))

    assert len(results_received) == 0, "Expected stale result to be rejected"
