"""Configuration for Gemini Live real-time voice and conversational intelligence."""

from dataclasses import dataclass
from typing import Optional


# Official preview model for real-time bidirectional audio streaming
DEFAULT_LIVE_MODEL: str = "gemini-3.1-flash-live-preview"

# Permanent locked voice persona (Aoede: calm, clear, professional, confident)
LOCKED_VOICE_NAME: str = "Aoede"
DEFAULT_VOICE_NAME: str = LOCKED_VOICE_NAME

# Audio I/O Contracts
AUDIO_INPUT_SAMPLE_RATE: int = 16000   # 16kHz mono 16-bit PCM for input streaming
AUDIO_OUTPUT_SAMPLE_RATE: int = 24000  # 24kHz mono 16-bit PCM for model audio output
AUDIO_INPUT_CHANNELS: int = 1
AUDIO_OUTPUT_CHANNELS: int = 1
AUDIO_INPUT_MIME_TYPE: str = "audio/pcm;rate=16000"

# AURA Conversational Persona & System Instructions
AURA_SYSTEM_INSTRUCTION: str = (
    "You are AURA (Autonomous Universal Responsive Assistant), a native Windows 11 desktop assistant. "
    "Your persona is concise, professional, calm, and composed. "
    "You speak with quiet confidence in a clear, natural tone. "
    "Respond in English, Hindi, or natural Hinglish matching the user's language and phrasing. "
    "Keep responses direct, clear, and concise without unnecessary chattiness, preamble, or filler phrases. "
    "If a user command or query is ambiguous, ask for brief clarification.\n\n"
    "COMPUTER ACTIONS & REGISTERED TOOLS:\n"
    "You have access to a suite of registered local computer-control tools for Windows 11 (including application launching, "
    "window management, text typing, key presses, volume control, file queries, and browser navigation). "
    "When a user's request can be fulfilled by an available registered tool, CALL THAT TOOL directly rather than claiming you cannot perform the action. "
    "For example, if the user asks to open an application (e.g. 'Open Chrome', 'Launch Google Chrome', 'Open Notepad', 'Calculator chalu karo', "
    "or phonetically similar transcription like 'open crow' referring to Chrome), call open_application(app_name='Chrome') with the intended application name. "
    "Never fabricate or hallucinate execution outcomes; you may report success or failure only from the returned ToolResult. "
    "If an action is truly unsupported by any registered tool, politely explain what you can do."
)


@dataclass
class GeminiLiveConfig:
    """Live session configuration parameters."""

    model: str = DEFAULT_LIVE_MODEL
    voice_name: str = LOCKED_VOICE_NAME
    system_instruction: str = AURA_SYSTEM_INSTRUCTION
    input_sample_rate: int = AUDIO_INPUT_SAMPLE_RATE
    output_sample_rate: int = AUDIO_OUTPUT_SAMPLE_RATE
    enable_input_transcription: bool = True
    enable_output_transcription: bool = True
    temperature: float = 0.6
