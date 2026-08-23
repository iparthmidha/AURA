"""Unit tests for STT configuration and model profile resolution."""

from pathlib import Path
import pytest
from aura.stt.config import PROFILE_ACCURACY, PROFILE_TURBO, STTConfig


def test_stt_config_defaults():
    """Verify default STTConfig values."""
    config = STTConfig()
    assert config.model_profile == PROFILE_TURBO
    assert config.device == "cuda"
    assert config.compute_type == "float16"
    assert config.beam_size == 5
    assert config.language is None  # Multilingual auto-detection
    assert config.no_speech_threshold == 0.6


def test_stt_config_model_paths():
    """Verify model path resolution for both benchmark candidates."""
    models_root = Path(r"C:\AURA_MODELS")

    config_turbo = STTConfig(model_profile=PROFILE_TURBO, models_root=models_root)
    assert config_turbo.get_model_path() == models_root / "STT" / "whisper-large-v3-turbo"

    config_acc = STTConfig(model_profile=PROFILE_ACCURACY, models_root=models_root)
    assert config_acc.get_model_path() == models_root / "STT" / "whisper-large-v3"


def test_stt_config_validation(tmp_path):
    """Verify validation passes for model directories and rejects invalid profiles."""
    models_root = tmp_path / "MODELS"
    turbo_dir = models_root / "STT" / "whisper-large-v3-turbo"
    turbo_dir.mkdir(parents=True)
    (turbo_dir / "model.bin").touch()

    acc_dir = models_root / "STT" / "whisper-large-v3"
    acc_dir.mkdir(parents=True)
    (acc_dir / "model.bin").touch()

    config_turbo = STTConfig(model_profile=PROFILE_TURBO, models_root=models_root)
    config_turbo.validate()

    config_acc = STTConfig(model_profile=PROFILE_ACCURACY, models_root=models_root)
    config_acc.validate()

    # Invalid profile
    invalid_config = STTConfig(model_profile="non-existent-profile", models_root=models_root)
    with pytest.raises(ValueError, match="Unknown model profile"):
        invalid_config.validate()


def test_stt_config_serialization_roundtrip():
    """Verify dictionary serialization and deserialization."""
    orig = STTConfig(
        model_profile=PROFILE_ACCURACY,
        compute_type="int8_float16",
        beam_size=3,
        language="hi",
    )
    d = orig.to_dict()
    reconstituted = STTConfig.from_dict(d)

    assert reconstituted.model_profile == PROFILE_ACCURACY
    assert reconstituted.compute_type == "int8_float16"
    assert reconstituted.beam_size == 3
    assert reconstituted.language == "hi"
