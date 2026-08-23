"""Centralized Speech-to-Text configuration and profile management."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


PROFILE_TURBO = "large-v3-turbo"
PROFILE_ACCURACY = "large-v3"
VALID_PROFILES = {PROFILE_TURBO, PROFILE_ACCURACY}


@dataclass
class STTConfig:
    """Configuration parameters for local faster-whisper STT inference."""

    model_profile: str = PROFILE_TURBO
    models_root: Path = field(default_factory=lambda: Path(r"C:\AURA_MODELS"))
    device: str = "cuda"
    compute_type: str = "float16"
    beam_size: int = 5
    language: Optional[str] = None  # None enables multilingual English + Hinglish detection
    temperature: float = 0.0
    no_speech_threshold: float = 0.6
    condition_on_previous_text: bool = False

    def get_model_path(self) -> Path:
        """Resolve the absolute local directory for the configured model profile."""
        profile_folder_map = {
            PROFILE_TURBO: "whisper-large-v3-turbo",
            PROFILE_ACCURACY: "whisper-large-v3",
        }
        folder_name = profile_folder_map.get(self.model_profile, f"whisper-{self.model_profile}")
        return self.models_root / "STT" / folder_name

    def validate(self) -> None:
        """Validate that the configuration is legal and model files exist locally."""
        if self.model_profile not in VALID_PROFILES:
            raise ValueError(
                f"Unknown model profile '{self.model_profile}'. Valid profiles: {VALID_PROFILES}"
            )

        model_path = self.get_model_path()
        if not model_path.is_dir():
            raise FileNotFoundError(f"STT model directory not found at: {model_path}")

        model_bin = model_path / "model.bin"
        if not model_bin.is_file():
            raise FileNotFoundError(f"STT model weights not found at: {model_bin}")

    def to_dict(self) -> dict[str, Any]:
        """Convert configuration to dictionary for IPC serialization."""
        return {
            "model_profile": self.model_profile,
            "model_path": str(self.get_model_path().resolve()),
            "device": self.device,
            "compute_type": self.compute_type,
            "beam_size": self.beam_size,
            "language": self.language,
            "temperature": self.temperature,
            "no_speech_threshold": self.no_speech_threshold,
            "condition_on_previous_text": self.condition_on_previous_text,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "STTConfig":
        """Reconstitute STTConfig from dictionary."""
        return cls(
            model_profile=data.get("model_profile", PROFILE_TURBO),
            models_root=Path(data.get("models_root", r"C:\AURA_MODELS")),
            device=data.get("device", "cuda"),
            compute_type=data.get("compute_type", "float16"),
            beam_size=data.get("beam_size", 5),
            language=data.get("language"),
            temperature=data.get("temperature", 0.0),
            no_speech_threshold=data.get("no_speech_threshold", 0.6),
            condition_on_previous_text=data.get("condition_on_previous_text", False),
        )
