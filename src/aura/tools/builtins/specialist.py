"""Specialist model delegation tool for high-quality writing, fast text processing, and deep reasoning."""

from typing import Any, Optional
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.ai.specialist import (
    SpecialistRouter,
    SpecialistClient,
    SpecialistTier,
    InvalidModelError,
)


class ConsultSpecialistArgs(BaseModel):
    """Arguments for consulting a Gemini specialist intelligence model."""

    task: str = Field(description="The text generation, drafting, rewriting, summary, or reasoning task")
    tier: Optional[str] = Field(
        default=None,
        description="Optional intelligence tier: 'FAST' (rewriting/classification), 'QUALITY' (emails/summaries/productivity), or 'DEEP' (complex reasoning)",
    )
    user_override: Optional[str] = Field(
        default=None,
        description="Optional user phrase such as 'use a better model', 'maximum quality', 'fast answer', 'think deeply'",
    )


class ConsultSpecialistTool(BaseTool):
    """Delegates complex drafting, fast rewriting, or deep reasoning to specialized Gemini models."""

    def __init__(
        self,
        router: Optional[SpecialistRouter] = None,
        client: Optional[SpecialistClient] = None,
    ) -> None:
        super().__init__(
            name="consult_specialist",
            description=(
                "Consult a specialized Gemini intelligence model for fast rewriting/classification (FAST), "
                "high-quality emails, professional documents, and summaries (QUALITY), or deep multi-step reasoning (DEEP). "
                "Returns structured text only."
            ),
            args_model=ConsultSpecialistArgs,
            category=ToolCategory.LOCAL_COMPUTE,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self._router = router or SpecialistRouter()
        self._client = client or SpecialistClient()

    def execute(self, args: ConsultSpecialistArgs, action_id: str) -> ToolResult:
        """Execute task on the deterministically selected Gemini specialist model."""
        try:
            decision = self._router.route(
                prompt=args.task,
                user_override=args.user_override,
                explicit_tier=args.tier,
            )

            # If routed to LIVE tier, use FAST tier for specialist text response
            tier_to_use = decision.tier if decision.tier != SpecialistTier.LIVE else SpecialistTier.FAST
            model_to_use = decision.model_id if decision.tier != SpecialistTier.LIVE else None

            res = self._client.generate(
                prompt=args.task,
                tier=tier_to_use,
                model_id=model_to_use,
            )

            if not res.success:
                return ToolResult(
                    action_id=action_id,
                    tool_name=self.name,
                    success=False,
                    verified=False,
                    user_message=res.error_message or "Specialist generation failed.",
                    error_code="SPECIALIST_GENERATION_FAILED",
                    error_message=res.error_message,
                    payload={"tier": tier_to_use.value, "model": res.model_used},
                )

            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=f"Specialist ({tier_to_use.value} / {res.model_used}) completed task: {res.text}",
                payload={
                    "tier": tier_to_use.value,
                    "model": res.model_used,
                    "text": res.text,
                    "reason": decision.reason,
                },
            )

        except InvalidModelError as e:
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=str(e),
                error_code="INVALID_MODEL",
                error_message=str(e),
            )
        except Exception as e:
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Specialist execution error: {e}",
                error_code="SPECIALIST_ERROR",
                error_message=str(e),
            )
