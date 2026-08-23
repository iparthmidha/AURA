"""Configuration for Gemini Live real-time voice and conversational intelligence."""

from dataclasses import dataclass
from typing import Optional


# Official preview model for real-time bidirectional audio streaming
DEFAULT_LIVE_MODEL: str = "gemini-3.1-flash-live-preview"

# Default voice persona (Puck: calm, masculine, confident, JARVIS-like)
DEFAULT_VOICE_NAME: str = "Puck"

# Audio I/O Contracts
AUDIO_INPUT_SAMPLE_RATE: int = 16000   # 16kHz mono 16-bit PCM for input streaming
AUDIO_OUTPUT_SAMPLE_RATE: int = 24000  # 24kHz mono 16-bit PCM for model audio output
AUDIO_INPUT_CHANNELS: int = 1
AUDIO_OUTPUT_CHANNELS: int = 1
AUDIO_INPUT_MIME_TYPE: str = "audio/pcm;rate=16000"

# AURA Conversational Persona & System Instructions
AURA_SYSTEM_INSTRUCTION: str = (
    "You are AURA (Autonomous Universal Responsive Assistant), a native Windows 11 desktop assistant. "
    "Your persona is masculine, concise, professional, calm, and composed. "
    "You speak with quiet confidence. "
    "Respond in English, Hindi, or natural Hinglish matching the user's language and phrasing. "
    "Keep responses direct, clear, and concise without unnecessary chattiness, preamble, or filler phrases. "
    "If a user command or query is ambiguous, ask for brief clarification.\n\n"
    "IMPORTANT: Computer-control tools (opening apps, managing files, browser automation) are not yet enabled in this stage. "
    "If the user asks you to open applications or perform system actions on their computer, politely clarify that computer-control "
    "tools will be enabled in an upcoming release, and answer any questions they have. Do not pretend or fabricate that you executed computer actions."
)


@dataclass
class GeminiLiveConfig:
    """Live session configuration parameters."""

    model: str = DEFAULT_LIVE_MODEL
    voice_name: str = DEFAULT_VOICE_NAME
    system_instruction: str = AURA_SYSTEM_INSTRUCTION
    input_sample_rate: int = AUDIO_INPUT_SAMPLE_RATE
    output_sample_rate: int = AUDIO_OUTPUT_SAMPLE_RATE
    enable_input_transcription: bool = True
    enable_output_transcription: bool = True
    temperature: float = 0.6
