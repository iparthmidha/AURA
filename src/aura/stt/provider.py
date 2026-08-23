"""STT provider abstraction and normalized result definitions."""

from dataclasses import dataclass
from typing import Optional, Protocol
import numpy as np


@dataclass
class STTResult:
    """Normalized speech-to-text transcription result across cloud and local providers."""

    request_id: str
    generation: int
    transcript: str
    provider: str = "gemini"
    model: str = "gemini-3.7-flash"
    audio_duration_s: float = 0.0
    inference_time_s: float = 0.0
    success: bool = True
    error: Optional[str] = None
    detected_language: Optional[str] = None
    language_probability: float = 0.0
    model_profile: Optional[str] = None


class STTProvider(Protocol):
    """Protocol defining the standard interface for STT providers."""

    @property
    def is_ready(self) -> bool:
        ...

    @property
    def current_generation(self) -> int:
        ...

    def transcribe_async(
        self,
        audio: np.ndarray,
        on_result: callable,
        on_error: Optional[callable] = None,
    ) -> str:
        ...

    def cancel_active(self) -> None:
        ...

    def shutdown(self) -> None:
        ...
