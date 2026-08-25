"""Deterministic Gemini-only specialist router classifying tasks and honoring user overrides."""

import re
from typing import Optional, Union

from aura.ai.specialist.models import (
    SpecialistTier,
    SpecialistRoutingDecision,
    TIER_DEFAULT_MODELS,
    GEMINI_MODEL_ALLOWLIST,
    validate_model_id,
    InvalidModelError,
)

# User Override Patterns
OVERRIDE_FAST_PATTERNS = [
    re.compile(r"(?i)\b(?:fast answer|quick answer|be fast|fast model|speed over quality|give me a fast)\b"),
    re.compile(r"(?i)\b(?:speedy|quick response|answer quickly)\b"),
]

OVERRIDE_QUALITY_PATTERNS = [
    re.compile(r"(?i)\b(?:use a better model|maximum quality|best model|highest quality|high quality|quality model|pro model)\b"),
    re.compile(r"(?i)\b(?:write professionally|professional quality|top quality)\b"),
]

OVERRIDE_DEEP_PATTERNS = [
    re.compile(r"(?i)\b(?:think deeply|deep reasoning|deep analysis|complex reasoning|reason step by step|maximum reasoning|deep model)\b"),
    re.compile(r"(?i)\b(?:rigorous proof|deep think|think step by step)\b"),
]

# Task Intent Keywords
# 1. FAST Intent: Lightweight rewriting, classification, grammar check, short formatting
FAST_INTENT_PATTERNS = [
    re.compile(r"(?i)\b(?:rewrite|rephrase|paraphrase|fix grammar|spell check|correct spelling)\b"),
    re.compile(r"(?i)\b(?:classify this|sentiment analysis|categorize this text|extract keywords)\b"),
    re.compile(r"(?i)\b(?:format as bullet points|clean up text|shorten this paragraph|translate word)\b"),
]

# 2. QUALITY Intent: Professional emails, formal letters, memos, document summaries, productivity
QUALITY_INTENT_PATTERNS = [
    re.compile(r"(?i)\b(?:draft (?:an? )?email|write (?:an? )?email|compose (?:an? )?email)\b"),
    re.compile(r"(?i)\b(?:draft (?:a )?message|compose (?:a )?letter|cover letter|formal proposal)\b"),
    re.compile(r"(?i)\b(?:summarize document|executive summary|meeting summary|generate report)\b"),
    re.compile(r"(?i)\b(?:write (?:a )?memo|write (?:a )?blog post|press release|business proposal)\b"),
]

# 3. DEEP Intent: Genuinely complex reasoning, math proofs, multi-step system architecture
DEEP_INTENT_PATTERNS = [
    re.compile(r"(?i)\b(?:mathematical proof|prove that|calculate integral|solve differential equation)\b"),
    re.compile(r"(?i)\b(?:complex algorithm|evaluate game theory|multi-variable logic|logic puzzle)\b"),
    re.compile(r"(?i)\b(?:architectural trade-offs|distributed system consensus proof|cryptographic analysis)\b"),
]

# 4. LIVE Intent: Device, OS, Window, File, Browser, Volume, Typing, Reminders, Memory, Chat
LIVE_INTENT_PATTERNS = [
    re.compile(r"(?i)\b(?:open|launch|close|focus|switch to)\s+(?:app|application|chrome|notepad|calculator|spotify|explorer|window)\b"),
    re.compile(r"(?i)\b(?:click|type text|press key|volume|mute|unmute|brightness)\b"),
    re.compile(r"(?i)\b(?:find file|search file|open file|create folder|reveal in explorer)\b"),
    re.compile(r"(?i)\b(?:browse|navigate to|search web|google search|open website)\b"),
    re.compile(r"(?i)\b(?:set reminder|create timer|set alarm|cancel reminder|list reminders)\b"),
    re.compile(r"(?i)\b(?:remember that|recall|forget memory|list memories)\b"),
]


class SpecialistRouter:
    """Deterministic, rule-based specialist router for Gemini models with strict validation."""

    def __init__(self, default_models: Optional[dict[SpecialistTier, str]] = None) -> None:
        self._tier_models = dict(default_models or TIER_DEFAULT_MODELS)

    def route(
        self,
        prompt: str,
        user_override: Optional[str] = None,
        explicit_tier: Optional[Union[SpecialistTier, str]] = None,
        explicit_model: Optional[str] = None,
    ) -> SpecialistRoutingDecision:
        """Deterministically route a prompt to the appropriate intelligence tier and Gemini model."""
        # 1. If explicit model is supplied, validate it against allowlist
        if explicit_model:
            validated_model = validate_model_id(explicit_model)
            # Find matching tier or default based on model capability
            if "live" in validated_model:
                tier = SpecialistTier.LIVE
            elif "flash-lite" in validated_model or validated_model == "gemini-2.5-flash":
                tier = SpecialistTier.FAST
            elif "pro" in validated_model:
                tier = SpecialistTier.QUALITY
            else:
                tier = SpecialistTier.QUALITY

            return SpecialistRoutingDecision(
                tier=tier,
                model_id=validated_model,
                reason=f"Explicit model override: {validated_model}",
                is_specialist=(tier != SpecialistTier.LIVE),
            )

        # 2. If explicit tier is supplied, resolve its default model
        if explicit_tier:
            if isinstance(explicit_tier, str):
                try:
                    resolved_tier = SpecialistTier(explicit_tier.upper())
                except ValueError:
                    raise InvalidModelError(f"Invalid specialist tier '{explicit_tier}'.")
            else:
                resolved_tier = explicit_tier

            model_id = self._tier_models.get(resolved_tier, TIER_DEFAULT_MODELS[resolved_tier])
            return SpecialistRoutingDecision(
                tier=resolved_tier,
                model_id=model_id,
                reason=f"Explicit tier request: {resolved_tier.value}",
                is_specialist=(resolved_tier != SpecialistTier.LIVE),
            )

        # 3. Check for User Overrides in user_override string or prompt text
        combined_text = f"{user_override or ''} {prompt or ''}".strip()

        # Check explicit model names in prompt text (e.g. "use gemini-2.5-pro")
        for allow_model in GEMINI_MODEL_ALLOWLIST:
            if allow_model in combined_text.lower():
                # If an approved model is mentioned in text, route to it
                if "live" in allow_model:
                    tier = SpecialistTier.LIVE
                elif "pro" in allow_model:
                    tier = SpecialistTier.QUALITY
                else:
                    tier = SpecialistTier.FAST
                return SpecialistRoutingDecision(
                    tier=tier,
                    model_id=allow_model,
                    reason=f"User requested specific model in prompt: {allow_model}",
                    is_specialist=(tier != SpecialistTier.LIVE),
                )

        # Check for unapproved model names in prompt (e.g. "use gpt-4o", "use claude-3")
        for unapproved in ("gpt-4", "gpt-3.5", "claude-", "llama-", "deepseek-", "groq"):
            if unapproved in combined_text.lower():
                raise InvalidModelError(f"Unapproved external model mentioned in prompt: '{unapproved}'")

        # Evaluate phrase-based user overrides
        for p in OVERRIDE_FAST_PATTERNS:
            if p.search(combined_text):
                return SpecialistRoutingDecision(
                    tier=SpecialistTier.FAST,
                    model_id=self._tier_models[SpecialistTier.FAST],
                    reason="User override matched fast answer intent",
                    is_specialist=True,
                )

        for p in OVERRIDE_DEEP_PATTERNS:
            if p.search(combined_text):
                return SpecialistRoutingDecision(
                    tier=SpecialistTier.DEEP,
                    model_id=self._tier_models[SpecialistTier.DEEP],
                    reason="User override matched deep reasoning intent",
                    is_specialist=True,
                )

        for p in OVERRIDE_QUALITY_PATTERNS:
            if p.search(combined_text):
                return SpecialistRoutingDecision(
                    tier=SpecialistTier.QUALITY,
                    model_id=self._tier_models[SpecialistTier.QUALITY],
                    reason="User override matched maximum quality intent",
                    is_specialist=True,
                )

        # 4. Deterministic Intent Classification without override

        # First check if prompt involves OS / Device / Tool actions -> LIVE
        for p in LIVE_INTENT_PATTERNS:
            if p.search(prompt):
                return SpecialistRoutingDecision(
                    tier=SpecialistTier.LIVE,
                    model_id=self._tier_models[SpecialistTier.LIVE],
                    reason="Matched standard OS / device tool action (LIVE tier)",
                    is_specialist=False,
                )

        # Check DEEP intent (math proofs, complex algorithms)
        for p in DEEP_INTENT_PATTERNS:
            if p.search(prompt):
                return SpecialistRoutingDecision(
                    tier=SpecialistTier.DEEP,
                    model_id=self._tier_models[SpecialistTier.DEEP],
                    reason="Matched deep complex reasoning task",
                    is_specialist=True,
                )

        # Check QUALITY intent (emails, formal writing, summaries)
        for p in QUALITY_INTENT_PATTERNS:
            if p.search(prompt):
                return SpecialistRoutingDecision(
                    tier=SpecialistTier.QUALITY,
                    model_id=self._tier_models[SpecialistTier.QUALITY],
                    reason="Matched professional document / email / summary task",
                    is_specialist=True,
                )

        # Check FAST intent (rewriting, classification, grammar)
        for p in FAST_INTENT_PATTERNS:
            if p.search(prompt):
                return SpecialistRoutingDecision(
                    tier=SpecialistTier.FAST,
                    model_id=self._tier_models[SpecialistTier.FAST],
                    reason="Matched lightweight rewriting / classification task",
                    is_specialist=True,
                )

        # Default fallback for general spoken conversation -> LIVE
        return SpecialistRoutingDecision(
            tier=SpecialistTier.LIVE,
            model_id=self._tier_models[SpecialistTier.LIVE],
            reason="Standard conversational query routed to LIVE layer",
            is_specialist=False,
        )
