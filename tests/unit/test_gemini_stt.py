"""Unit tests for Gemini Cloud Speech-to-Text client, WAV serialization, and credentials."""

import io
import time
import wave
from unittest.mock import MagicMock, patch
import numpy as np
import pytest

from aura.stt.credentials import (
    CREDENTIAL_GEMINI_KEY,
    SERVICE_NAME,
    delete_gemini_api_key,
    get_gemini_api_key,
    has_gemini_api_key,
    set_gemini_api_key,
)
from aura.stt.gemini import GeminiSTTClient, audio_to_wav_bytes
from aura.stt.provider import STTResult


def test_in_memory_wav_encoding():
    """Verify in-memory WAV encoding produces exact 16kHz mono 16-bit PCM WAV."""
    dummy_audio = np.zeros(16000, dtype=np.float32)
    wav_bytes = audio_to_wav_bytes(dummy_audio, sample_rate=16000)

    assert isinstance(wav_bytes, bytes)
    assert len(wav_bytes) > 0

    # Parse and inspect WAV header
    with wave.open(io.BytesIO(wav_bytes), "rb") as reader:
        assert reader.getnchannels() == 1  # Mono
        assert reader.getsampwidth() == 2  # 16-bit (2 bytes)
        assert reader.getframerate() == 16000  # 16kHz
        assert reader.getnframes() == 16000


def test_credentials_storage_and_retrieval(monkeypatch):
    """Verify Windows Credential Manager storage via keyring mock."""
    store = {}

    def mock_set_password(service, key, value):
        store[(service, key)] = value

    def mock_get_password(service, key):
        return store.get((service, key))

    def mock_delete_password(service, key):
        store.pop((service, key), None)

    monkeypatch.setattr("keyring.set_password", mock_set_password)
    monkeypatch.setattr("keyring.get_password", mock_get_password)
    monkeypatch.setattr("keyring.delete_password", mock_delete_password)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    assert has_gemini_api_key() is False
    assert get_gemini_api_key() is None

    set_gemini_api_key("test-secret-key-12345")
    assert has_gemini_api_key() is True
    assert get_gemini_api_key() == "test-secret-key-12345"

    delete_gemini_api_key()
    assert has_gemini_api_key() is False


def test_gemini_transcription_success_english(monkeypatch):
    """Verify English speech transcription with mocked Google GenAI client."""
    mock_genai_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "Open Chrome and search for the latest artificial intelligence news."
    mock_genai_client.models.generate_content.return_value = mock_response

    monkeypatch.setattr("google.genai.Client", lambda api_key: mock_genai_client)

    client = GeminiSTTClient(api_key="mock-api-key")
    assert client.is_ready is True

    dummy_audio = np.zeros(16000, dtype=np.float32)
    results = []
    errors = []

    client.transcribe_async(
        audio=dummy_audio,
        on_result=lambda res: results.append(res),
        on_error=lambda err: errors.append(err),
    )

    # Wait briefly for thread executor
    time.sleep(0.1)

    assert len(errors) == 0
    assert len(results) == 1
    res = results[0]
    assert res.transcript == "Open Chrome and search for the latest artificial intelligence news."
    assert res.provider == "gemini"
    assert res.model == "gemini-3.7-flash"
    assert res.success is True

    client.shutdown()


def test_gemini_transcription_success_hinglish_and_devanagari(monkeypatch):
    """Verify Hinglish and Hindi Devanagari transcripts preserve exact Unicode."""
    mock_genai_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "नमस्ते, Chrome kholo aur YouTube pe search karo."
    mock_genai_client.models.generate_content.return_value = mock_response

    monkeypatch.setattr("google.genai.Client", lambda api_key: mock_genai_client)

    client = GeminiSTTClient(api_key="mock-api-key")
    dummy_audio = np.zeros(16000, dtype=np.float32)
    results = []

    client.transcribe_async(
        audio=dummy_audio,
        on_result=lambda res: results.append(res),
    )

    time.sleep(0.1)

    assert len(results) == 1
    assert results[0].transcript == "नमस्ते, Chrome kholo aur YouTube pe search karo."
    client.shutdown()


def test_gemini_missing_api_key_dispatches_error(monkeypatch):
    """Verify missing API key produces clear actionable error without crashing."""
    monkeypatch.setattr("aura.stt.gemini.get_gemini_api_key", lambda: None)

    client = GeminiSTTClient(api_key=None)
    dummy_audio = np.zeros(16000, dtype=np.float32)
    errors = []

    client.transcribe_async(
        audio=dummy_audio,
        on_result=lambda res: None,
        on_error=lambda err: errors.append(err),
    )

    time.sleep(0.1)

    assert len(errors) == 1
    assert "aura-configure-gemini" in errors[0]
    client.shutdown()


def test_gemini_network_error_handled_cleanly(monkeypatch):
    """Verify network/API error produces user-facing error message."""
    mock_genai_client = MagicMock()
    mock_genai_client.models.generate_content.side_effect = RuntimeError("503 Service Unavailable")

    monkeypatch.setattr("google.genai.Client", lambda api_key: mock_genai_client)

    client = GeminiSTTClient(api_key="mock-key")
    dummy_audio = np.zeros(16000, dtype=np.float32)
    errors = []

    client.transcribe_async(
        audio=dummy_audio,
        on_result=lambda res: None,
        on_error=lambda err: errors.append(err),
    )

    time.sleep(0.1)

    assert len(errors) == 1
    assert "Gemini speech service unavailable" in errors[0]
    client.shutdown()


def test_gemini_cancellation_discards_stale_result(monkeypatch):
    """Verify that cancelling active request rejects late responses."""
    mock_genai_client = MagicMock()
    mock_response = MagicMock()
    def slow_generate(*args, **kwargs):
        time.sleep(0.05)
        return mock_response

    mock_genai_client.models.generate_content.side_effect = slow_generate

    monkeypatch.setattr("google.genai.Client", lambda api_key: mock_genai_client)

    client = GeminiSTTClient(api_key="mock-key")
    dummy_audio = np.zeros(16000, dtype=np.float32)
    results = []

    # Increment generation immediately before or during submission
    client.cancel_active()

    client.transcribe_async(
        audio=dummy_audio,
        on_result=lambda res: results.append(res),
    )

    # Cancel active before worker can deliver
    client.cancel_active()

    time.sleep(0.1)

    assert len(results) == 0
    client.shutdown()
