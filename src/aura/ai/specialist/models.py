"""Specialist model tier definitions, official Gemini allowlist, and data contracts."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class SpecialistTier(str, Enum):
    """Categorized specialist intelligence tiers for deterministic routing."""

    LIVE = "LIVE"          # Bidirectional real-time voice, conversation, and device tool execution
    FAST = "FAST"          # Lightweight rewriting, classification, grammar, short formatting
    QUALITY = "QUALITY"    # Emails, professional writing, formal documents, summaries, productivity
    DEEP = "DEEP"          # Complex multi-step reasoning, mathematical logic, architectural analysis


# Official verified Gemini model IDs from Google GenAI SDK & API
GEMINI_MODEL_ALLOWLIST: frozenset[str] = frozenset({
    "gemini-3.1-flash-live-preview",  # Live bidirectional preview
    "gemini-2.5-flash",               # Fast lightweight / multimodal standard
    "gemini-2.5-flash-lite",          # Ultralight fast
    "gemini-2.5-pro",                 # High quality / deep reasoning
    "gemini-3.7-flash",               # Advanced quality reasoning flash
    "gemini-3.1-pro-preview",         # Advanced deep reasoning preview
    "gemini-3.1-flash-lite",          # Fast preview
})

# Default verified Gemini model for each specialist tier
TIER_DEFAULT_MODELS: dict[SpecialistTier, str] = {
    SpecialistTier.LIVE: "gemini-3.1-flash-live-preview",
    SpecialistTier.FAST: "gemini-2.5-flash",
    SpecialistTier.QUALITY: "gemini-2.5-pro",
    SpecialistTier.DEEP: "gemini-2.5-pro",
}


class InvalidModelError(ValueError):
    """Raised when an unapproved, invented, or non-Gemini model ID is specified."""

    def __init__(self, model_id: str) -> None:
        super().__init__(
            f"Model '{model_id}' is not in the approved Gemini model allowlist. "
            f"Approved models: {', '.join(sorted(GEMINI_MODEL_ALLOWLIST))}"
        )
        self.model_id = model_id


def validate_model_id(model_id: str) -> str:
    """Validate that a model ID exists in the approved Gemini allowlist.

    Normalizes 'models/...' prefix if present and checks against allowlist.
    Raises InvalidModelError if unapproved or invented.
    """
    clean_id = model_id.removeprefix("models/").strip()
    if clean_id not in GEMINI_MODEL_ALLOWLIST:
        raise InvalidModelError(model_id)
    return clean_id


@dataclass(frozen=True)
class SpecialistRoutingDecision:
    """Authoritative deterministic routing outcome."""

    tier: SpecialistTier
    model_id: str
    reason: str
    is_specialist: bool  # True for FAST, QUALITY, DEEP; False for standard LIVE


class SpecialistResult(BaseModel):
    """Structured text result returned by a specialist model execution."""

    success: bool = Field(description="True if specialist model generation succeeded")
    tier: SpecialistTier = Field(description="The specialist tier used for generation")
    model_used: str = Field(description="The exact Gemini model ID used for generation")
    text: str = Field(description="Generated text response from specialist model")
    error_message: Optional[str] = Field(default=None, description="Sanitized error description if failed")
