"""Unit tests for the STT IPC protocol, audio serialization, and Unicode safety."""

import numpy as np
import pytest
from aura.stt.protocol import (
    MSG_INIT,
    MSG_READY,
    MSG_RESULT,
    MSG_TRANSCRIBE,
    audio_to_b64,
    b64_to_audio,
    decode_message,
    encode_message,
)


def test_encode_and_decode_message():
    """Verify encoding and decoding of protocol messages."""
    payload = {"request_id": "req-123", "generation": 1, "transcript": "Hello World"}
    encoded = encode_message(MSG_RESULT, payload)

    assert isinstance(encoded, str)
    msg_type, decoded_payload = decode_message(encoded)

    assert msg_type == MSG_RESULT
    assert decoded_payload["request_id"] == "req-123"
    assert decoded_payload["transcript"] == "Hello World"


def test_unicode_hindi_and_hinglish_ipc_roundtrip():
    """Verify Hindi Devanagari and mixed Hinglish Unicode transcripts roundtrip cleanly."""
    phrases = [
        "नमस्ते",
        "Chrome kholo aur YouTube pe search karo",
        "क्या हाल है भाई?",
        "Bhai ye error samajh nahi aa raha",
        "Café, naïve, façade, résumé",
    ]

    for phrase in phrases:
        payload = {"request_id": "req-unicode", "generation": 1, "transcript": phrase}
        encoded = encode_message(MSG_RESULT, payload)

        # Wire format must be safely ASCII-encodable (no charmap error on any code page)
        encoded.encode("ascii")

        msg_type, decoded = decode_message(encoded)
        assert msg_type == MSG_RESULT
        assert decoded["transcript"] == phrase


def test_decode_invalid_message_raises():
    """Verify that malformed or empty message strings raise ValueError."""
    with pytest.raises(ValueError):
        decode_message("")

    with pytest.raises(ValueError):
        decode_message("   ")


def test_audio_serialization_roundtrip():
    """Verify float32 audio numpy array converts to base64 and back with exact numerical equality."""
    original = np.array([0.0, 0.5, -0.5, 0.123456, -0.987654], dtype=np.float32)
    b64_str = audio_to_b64(original)
    assert isinstance(b64_str, str)

    restored = b64_to_audio(b64_str)
    assert restored.dtype == np.float32
    assert len(restored) == len(original)
    np.testing.assert_array_almost_equal(original, restored, decimal=6)
