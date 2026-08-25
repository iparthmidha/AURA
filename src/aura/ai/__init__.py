"""AURA AI package providing Live bidirectional voice and deterministic specialist model routing."""

from aura.ai.live.config import (
    DEFAULT_LIVE_MODEL,
    DEFAULT_VOICE_NAME,
    LOCKED_VOICE_NAME,
    GeminiLiveConfig,
)
from aura.ai.live.client import GeminiLiveClient
from aura.ai.specialist import (
    SpecialistTier,
    SpecialistRouter,
    SpecialistClient,
    SpecialistRoutingDecision,
    SpecialistResult,
    InvalidModelError,
    GEMINI_MODEL_ALLOWLIST,
    TIER_DEFAULT_MODELS,
)

__all__ = [
    "DEFAULT_LIVE_MODEL",
    "DEFAULT_VOICE_NAME",
    "LOCKED_VOICE_NAME",
    "GeminiLiveConfig",
    "GeminiLiveClient",
    "SpecialistTier",
    "SpecialistRouter",
    "SpecialistClient",
    "SpecialistRoutingDecision",
    "SpecialistResult",
    "InvalidModelError",
    "GEMINI_MODEL_ALLOWLIST",
    "TIER_DEFAULT_MODELS",
]
