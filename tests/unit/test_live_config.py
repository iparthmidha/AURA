"""Unit tests for Gemini Live configuration and persona settings."""

import pytest
from aura.ai.live.config import (
    DEFAULT_LIVE_MODEL,
    DEFAULT_VOICE_NAME,
    LOCKED_VOICE_NAME,
    AUDIO_INPUT_SAMPLE_RATE,
    AUDIO_OUTPUT_SAMPLE_RATE,
    AURA_SYSTEM_INSTRUCTION,
    GeminiLiveConfig,
)


def test_live_config_defaults() -> None:
    """Validate centralized default constants for Gemini Live."""
    assert DEFAULT_LIVE_MODEL == "gemini-3.1-flash-live-preview"
    assert DEFAULT_VOICE_NAME == "Aoede"
    assert LOCKED_VOICE_NAME == "Aoede"
    assert AUDIO_INPUT_SAMPLE_RATE == 16000
    assert AUDIO_OUTPUT_SAMPLE_RATE == 24000

    cfg = GeminiLiveConfig()
    assert cfg.model == "gemini-3.1-flash-live-preview"
    assert cfg.voice_name == "Aoede"
    assert cfg.input_sample_rate == 16000
    assert cfg.output_sample_rate == 24000
    assert cfg.enable_input_transcription is True
    assert cfg.enable_output_transcription is True


def test_system_instruction_persona_and_guard() -> None:
    """Validate that AURA system instruction defines persona, tool capabilities, and guards against fabrication."""
    assert "AURA" in AURA_SYSTEM_INSTRUCTION
    assert "concise" in AURA_SYSTEM_INSTRUCTION
    assert "Hinglish" in AURA_SYSTEM_INSTRUCTION
    # Verify tool enablement and anti-fabrication guard
    assert "REGISTERED TOOLS" in AURA_SYSTEM_INSTRUCTION
    assert "Never fabricate or hallucinate" in AURA_SYSTEM_INSTRUCTION
    assert "open_application" in AURA_SYSTEM_INSTRUCTION
