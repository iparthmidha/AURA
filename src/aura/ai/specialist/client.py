"""Specialist Gemini model client executing text/structured generations with strict privacy guarantees."""

import logging
from typing import Any, Optional
from google import genai
from google.genai import types

from aura.ai.specialist.models import (
    SpecialistTier,
    SpecialistResult,
    TIER_DEFAULT_MODELS,
    validate_model_id,
    InvalidModelError,
)
from aura.ai.specialist.privacy import prepare_sanitized_prompt
from aura.stt.credentials import get_gemini_api_key

logger = logging.getLogger(__name__)


class SpecialistClient:
    """Executes specialist text intelligence tasks strictly through approved Gemini models."""

    def __init__(self, api_key: Optional[str] = None, client: Optional[genai.Client] = None) -> None:
        self._api_key = api_key
        self._client = client

    def _get_client(self) -> genai.Client:
        """Lazily initialize genai.Client using configured API key."""
        if self._client is not None:
            return self._client

        key = self._api_key or get_gemini_api_key()
        if not key:
            raise RuntimeError("Gemini API key is not configured. Run 'aura-configure-gemini'.")

        self._client = genai.Client(api_key=key)
        return self._client

    async def generate_async(
        self,
        prompt: str,
        tier: SpecialistTier = SpecialistTier.QUALITY,
        model_id: Optional[str] = None,
        system_instruction: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
    ) -> SpecialistResult:
        """Asynchronously generate text/structured result using an approved Gemini specialist model."""
        target_model = model_id or TIER_DEFAULT_MODELS.get(tier, TIER_DEFAULT_MODELS[SpecialistTier.QUALITY])
        validated_model = validate_model_id(target_model)

        clean_prompt, clean_ctx = prepare_sanitized_prompt(prompt, context)

        # Build full prompt with sanitized context if provided
        full_content = clean_prompt
        if clean_ctx:
            ctx_lines = "\n".join(f"- {k}: {v}" for k, v in clean_ctx.items())
            full_content = f"Context:\n{ctx_lines}\n\nTask:\n{clean_prompt}"

        config = types.GenerateContentConfig(
            system_instruction=system_instruction or (
                f"You are AURA's specialist {tier.value} intelligence layer. "
                "Provide direct, high-quality, professional, accurate text output with no unnecessary filler."
            ),
            temperature=0.4 if tier in (SpecialistTier.FAST, SpecialistTier.DEEP) else 0.7,
        )

        try:
            client = self._get_client()
            response = await client.aio.models.generate_content(
                model=validated_model,
                contents=full_content,
                config=config,
            )

            response_text = response.text or ""
            return SpecialistResult(
                success=True,
                tier=tier,
                model_used=validated_model,
                text=response_text.strip(),
            )
        except InvalidModelError:
            raise
        except Exception as e:
            logger.error("[SpecialistClient] Generation error on model %s: %s", validated_model, e)
            return SpecialistResult(
                success=False,
                tier=tier,
                model_used=validated_model,
                text="",
                error_message=f"Specialist generation failed ({validated_model}): {e}",
            )

    def generate(
        self,
        prompt: str,
        tier: SpecialistTier = SpecialistTier.QUALITY,
        model_id: Optional[str] = None,
        system_instruction: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
    ) -> SpecialistResult:
        """Synchronously generate text/structured result using an approved Gemini specialist model."""
        target_model = model_id or TIER_DEFAULT_MODELS.get(tier, TIER_DEFAULT_MODELS[SpecialistTier.QUALITY])
        validated_model = validate_model_id(target_model)

        clean_prompt, clean_ctx = prepare_sanitized_prompt(prompt, context)

        full_content = clean_prompt
        if clean_ctx:
            ctx_lines = "\n".join(f"- {k}: {v}" for k, v in clean_ctx.items())
            full_content = f"Context:\n{ctx_lines}\n\nTask:\n{clean_prompt}"

        config = types.GenerateContentConfig(
            system_instruction=system_instruction or (
                f"You are AURA's specialist {tier.value} intelligence layer. "
                "Provide direct, high-quality, professional, accurate text output with no unnecessary filler."
            ),
            temperature=0.4 if tier in (SpecialistTier.FAST, SpecialistTier.DEEP) else 0.7,
        )

        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=validated_model,
                contents=full_content,
                config=config,
            )

            response_text = response.text or ""
            return SpecialistResult(
                success=True,
                tier=tier,
                model_used=validated_model,
                text=response_text.strip(),
            )
        except InvalidModelError:
            raise
        except Exception as e:
            logger.error("[SpecialistClient] Generation error on model %s: %s", validated_model, e)
            return SpecialistResult(
                success=False,
                tier=tier,
                model_used=validated_model,
                text="",
                error_message=f"Specialist generation failed ({validated_model}): {e}",
            )
