"""Explicit IPC protocol definitions for AURA Core <-> STT Worker communication."""

import base64
import json
from typing import Any, Optional
import numpy as np


PROTOCOL_VERSION = "1.0"

# Message Types
MSG_INIT = "INIT"
MSG_READY = "READY"
MSG_TRANSCRIBE = "TRANSCRIBE"
MSG_RESULT = "RESULT"
MSG_CANCEL = "CANCEL"
MSG_SHUTDOWN = "SHUTDOWN"
MSG_ERROR = "ERROR"


def encode_message(msg_type: str, payload: Optional[dict[str, Any]] = None) -> str:
    """Encode a protocol message into a single-line JSON string.

    Uses ensure_ascii=True to escape non-ASCII Unicode sequences over the wire,
    guaranteeing 100% immunity against Windows legacy console code-page corruption.
    """
    msg = {
        "version": PROTOCOL_VERSION,
        "type": msg_type,
        "payload": payload or {},
    }
    return json.dumps(msg, ensure_ascii=True)


def decode_message(raw_line: str) -> tuple[str, dict[str, Any]]:
    """Decode a single-line JSON string into (msg_type, payload)."""
    clean_line = raw_line.strip()
    if not clean_line:
        raise ValueError("Empty message line received")

    data = json.loads(clean_line)
    msg_type = data.get("type")
    payload = data.get("payload", {})

    if not msg_type:
        raise ValueError(f"Invalid message format (missing type): {raw_line}")

    return msg_type, payload


def audio_to_b64(audio: np.ndarray) -> str:
    """Serialize 1D float32 numpy audio buffer to base64 string."""
    float_array = audio.astype(np.float32)
    raw_bytes = float_array.tobytes()
    return base64.b64encode(raw_bytes).decode("ascii")


def b64_to_audio(b64_str: str) -> np.ndarray:
    """Deserialize base64 string back into 1D float32 numpy audio buffer."""
    raw_bytes = base64.b64decode(b64_str.encode("ascii"))
    return np.frombuffer(raw_bytes, dtype=np.float32)
