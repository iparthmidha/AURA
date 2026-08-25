"""AURA Specialist Intelligence & Deterministic Model Routing package."""

from aura.ai.specialist.models import (
    SpecialistTier,
    SpecialistRoutingDecision,
    SpecialistResult,
    InvalidModelError,
    GEMINI_MODEL_ALLOWLIST,
    TIER_DEFAULT_MODELS,
    validate_model_id,
)
from aura.ai.specialist.router import SpecialistRouter
from aura.ai.specialist.client import SpecialistClient
from aura.ai.specialist.privacy import (
    redact_secrets,
    sanitize_specialist_context,
    prepare_sanitized_prompt,
)

__all__ = [
    "SpecialistTier",
    "SpecialistRoutingDecision",
    "SpecialistResult",
    "InvalidModelError",
    "GEMINI_MODEL_ALLOWLIST",
    "TIER_DEFAULT_MODELS",
    "validate_model_id",
    "SpecialistRouter",
    "SpecialistClient",
    "redact_secrets",
    "sanitize_specialist_context",
    "prepare_sanitized_prompt",
]
