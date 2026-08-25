"""Unit tests for deterministic SpecialistRouter classification, overrides, allowlist validation, and privacy."""

import pytest
from aura.ai.specialist import (
    SpecialistTier,
    SpecialistRouter,
    SpecialistRoutingDecision,
    InvalidModelError,
    GEMINI_MODEL_ALLOWLIST,
    TIER_DEFAULT_MODELS,
    validate_model_id,
    redact_secrets,
    sanitize_specialist_context,
    prepare_sanitized_prompt,
)


def test_specialist_tiers_and_allowlist() -> None:
    """Verify official Gemini model IDs exist in allowlist and tier mapping is sound."""
    assert "gemini-3.1-flash-live-preview" in GEMINI_MODEL_ALLOWLIST
    assert "gemini-2.5-flash" in GEMINI_MODEL_ALLOWLIST
    assert "gemini-2.5-pro" in GEMINI_MODEL_ALLOWLIST

    assert TIER_DEFAULT_MODELS[SpecialistTier.LIVE] == "gemini-3.1-flash-live-preview"
    assert TIER_DEFAULT_MODELS[SpecialistTier.FAST] == "gemini-2.5-flash"
    assert TIER_DEFAULT_MODELS[SpecialistTier.QUALITY] == "gemini-2.5-pro"
    assert TIER_DEFAULT_MODELS[SpecialistTier.DEEP] == "gemini-2.5-pro"


def test_validate_model_id() -> None:
    """Test model validation against allowlist and rejection of unapproved models."""
    assert validate_model_id("gemini-2.5-flash") == "gemini-2.5-flash"
    assert validate_model_id("models/gemini-2.5-pro") == "gemini-2.5-pro"

    with pytest.raises(InvalidModelError):
        validate_model_id("gpt-4o")

    with pytest.raises(InvalidModelError):
        validate_model_id("claude-3-5-sonnet")

    with pytest.raises(InvalidModelError):
        validate_model_id("gemini-invented-model")


def test_router_deterministic_intent_classification() -> None:
    """Test standard intent classification for LIVE, FAST, QUALITY, DEEP."""
    router = SpecialistRouter()

    # LIVE actions (OS, apps, device, browser, files)
    d_live_1 = router.route("Open Google Chrome and search for flights")
    assert d_live_1.tier == SpecialistTier.LIVE
    assert d_live_1.is_specialist is False

    d_live_2 = router.route("Set system volume to 50 percent")
    assert d_live_2.tier == SpecialistTier.LIVE

    d_live_3 = router.route("Set a timer for 10 minutes")
    assert d_live_3.tier == SpecialistTier.LIVE

    # FAST actions (rewriting, classification, grammar)
    d_fast_1 = router.route("Rewrite this sentence to be clearer: The thing is good.")
    assert d_fast_1.tier == SpecialistTier.FAST
    assert d_fast_1.is_specialist is True
    assert d_fast_1.model_id == "gemini-2.5-flash"

    d_fast_2 = router.route("Fix grammar: He go to school yesterday")
    assert d_fast_2.tier == SpecialistTier.FAST

    d_fast_3 = router.route("Classify this text sentiment: I love this tool")
    assert d_fast_3.tier == SpecialistTier.FAST

    # QUALITY actions (emails, formal writing, summaries, memos)
    d_qual_1 = router.route("Draft an email to my manager explaining our Q3 goals")
    assert d_qual_1.tier == SpecialistTier.QUALITY
    assert d_qual_1.is_specialist is True
    assert d_qual_1.model_id == "gemini-2.5-pro"

    d_qual_2 = router.route("Summarize document into an executive summary")
    assert d_qual_2.tier == SpecialistTier.QUALITY

    d_qual_3 = router.route("Write a formal cover letter for a software engineer role")
    assert d_qual_3.tier == SpecialistTier.QUALITY

    # DEEP actions (math proofs, complex algorithms)
    d_deep_1 = router.route("Provide a mathematical proof that the square root of 2 is irrational")
    assert d_deep_1.tier == SpecialistTier.DEEP
    assert d_deep_1.is_specialist is True
    assert d_deep_1.model_id == "gemini-2.5-pro"

    d_deep_2 = router.route("Solve this complex algorithm logic puzzle with trade-off analysis")
    assert d_deep_2.tier == SpecialistTier.DEEP


def test_router_user_overrides() -> None:
    """Test user override phrases forcing specific tiers."""
    router = SpecialistRouter()

    # Fast overrides
    d1 = router.route("Summarize this document", user_override="fast answer")
    assert d1.tier == SpecialistTier.FAST

    d2 = router.route("Give me a quick answer on how photosynthesis works")
    assert d2.tier == SpecialistTier.FAST

    # Quality overrides
    d3 = router.route("Rewrite this paragraph", user_override="use a better model")
    assert d3.tier == SpecialistTier.QUALITY

    d4 = router.route("Write this with maximum quality and polish")
    assert d4.tier == SpecialistTier.QUALITY

    # Deep overrides
    d5 = router.route("Explain quantum entanglement", user_override="think deeply")
    assert d5.tier == SpecialistTier.DEEP

    d6 = router.route("Reason step by step about our database migration strategy")
    assert d6.tier == SpecialistTier.DEEP


def test_router_explicit_tier_and_model() -> None:
    """Test router handling of explicit tier and model arguments."""
    router = SpecialistRouter()

    d_tier = router.route("Any prompt", explicit_tier="QUALITY")
    assert d_tier.tier == SpecialistTier.QUALITY
    assert d_tier.model_id == "gemini-2.5-pro"

    d_model = router.route("Any prompt", explicit_model="gemini-3.7-flash")
    assert d_model.model_id == "gemini-3.7-flash"

    with pytest.raises(InvalidModelError):
        router.route("Any prompt", explicit_model="fake-llm-3000")

    with pytest.raises(InvalidModelError):
        router.route("Use gpt-4o to write a story")


def test_privacy_and_secret_redaction() -> None:
    """Verify that secrets, tokens, and sensitive details are stripped before model dispatch."""
    raw_prompt = "Here is my secret api_key='AIzaSyAbc1234567890abcdef1234567890abc' and password='mySuperSecretPassword123'."
    redacted = redact_secrets(raw_prompt)
    assert "AIzaSy" not in redacted
    assert "[REDACTED_SECRET]" in redacted

    raw_ctx = {
        "user_name": "Alice",
        "api_key": "secret_key_12345",
        "nested": {"token": "bearer_secret_xyz", "topic": "Quarterly Report"},
    }
    clean_ctx = sanitize_specialist_context(raw_ctx)
    assert "api_key" not in clean_ctx
    assert clean_ctx["user_name"] == "Alice"
    assert "token" not in clean_ctx.get("nested", {})
    assert clean_ctx["nested"]["topic"] == "Quarterly Report"

    p, c = prepare_sanitized_prompt(raw_prompt, raw_ctx)
    assert "AIzaSy" not in p
    assert "api_key" not in c
