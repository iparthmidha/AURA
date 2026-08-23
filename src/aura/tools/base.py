"""Base definitions and Pydantic v2 contracts for AURA tools."""

from abc import ABC, abstractmethod
from enum import Enum
import uuid
from typing import Any, Optional, Type
from pydantic import BaseModel, Field
from google.genai import types


class ToolCategory(str, Enum):
    """Categorization of tool capabilities for safety, auditing, and permissions."""

    READ = "READ"
    LOCAL_COMPUTE = "LOCAL_COMPUTE"
    MODIFY = "MODIFY"
    DESTRUCTIVE = "DESTRUCTIVE"
    EXTERNAL_FINAL = "EXTERNAL_FINAL"
    PRIVILEGED = "PRIVILEGED"


class RiskPolicy(str, Enum):
    """Deterministic permission requirements evaluated by the Permission Engine."""

    DIRECT_SAFE = "DIRECT_SAFE"
    CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"
    BLOCKED = "BLOCKED"


class ToolResult(BaseModel):
    """Normalized structured result returned by every tool execution."""

    action_id: str = Field(description="Unique ID for this tool execution action")
    tool_name: str = Field(description="Name of the executed tool")
    success: bool = Field(description="True if tool execution succeeded without runtime exceptions")
    verified: bool = Field(description="True if outcome verifier confirmed the expected system change")
    user_message: str = Field(description="Human-readable concise summary of outcome for model synthesis")
    payload: dict[str, Any] = Field(default_factory=dict, description="Structured outcome data")
    error_code: Optional[str] = Field(default=None, description="Standard error code if execution failed")
    error_message: Optional[str] = Field(default=None, description="Sanitized error description if failed")

    def to_gemini_response(self) -> dict[str, Any]:
        """Format as safe dictionary payload for Gemini function response."""
        res: dict[str, Any] = {
            "success": self.success,
            "verified": self.verified,
            "summary": self.user_message,
        }
        if self.payload:
            res["data"] = self.payload
        if self.error_code:
            res["error_code"] = self.error_code
        if self.error_message:
            res["error"] = self.error_message
        return res


class BaseTool(ABC):
    """Abstract base class for all AURA registered tools."""

    def __init__(
        self,
        name: str,
        description: str,
        args_model: Type[BaseModel],
        category: ToolCategory,
        risk_policy: RiskPolicy = RiskPolicy.DIRECT_SAFE,
        requires_unlocked: bool = True,
    ) -> None:
        self.name = name
        self.description = description
        self.args_model = args_model
        self.category = category
        self.risk_policy = risk_policy
        self.requires_unlocked = requires_unlocked

    @abstractmethod
    def execute(self, args: BaseModel, action_id: str) -> ToolResult:
        """Execute the tool deterministically and return structured ToolResult."""
        pass

    def verify(self, args: BaseModel, result: ToolResult) -> bool:
        """Verify the physical/actual outcome of the tool action. Default checks result.success."""
        return result.success

    def get_action_summary(self, args: BaseModel) -> str:
        """Generate human-readable summary for confirmation card or audit logs."""
        return f"Execute {self.name} with arguments {args.model_dump()}"

    def to_function_declaration(self) -> types.FunctionDeclaration:
        """Generate official Gemini types.FunctionDeclaration from Pydantic v2 schema."""
        json_schema = self.args_model.model_json_schema()
        return types.FunctionDeclaration(
            name=self.name,
            description=self.description,
            parameters=json_schema,
        )
