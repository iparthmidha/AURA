"""Structured local long-term memory tools."""

import logging
from typing import Optional
from pydantic import BaseModel, Field

from aura.memory.service import MemoryService
from aura.tools.base import BaseTool, RiskPolicy, ToolCategory, ToolResult

logger = logging.getLogger(__name__)


class RememberArgs(BaseModel):
    topic: str = Field(description="Subject or key of the memory (e.g., 'explanation_preference', 'favorite_browser').")
    value: str = Field(description="Fact or preference to remember (e.g., 'Prefers concise bullet points').")
    category: str = Field(
        default="FACT",
        description="Category: 'PREFERENCE', 'PROFILE', 'PROJECT', 'WORKFLOW', or 'FACT'.",
    )


class RememberTool(BaseTool):
    """Store a structured fact or preference in local long-term memory."""

    def __init__(self, memory_service: MemoryService) -> None:
        super().__init__(
            name="remember",
            description="Save a structured user preference, profile detail, or fact to local long-term memory.",
            args_model=RememberArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = memory_service

    def execute(self, args: RememberArgs, action_id: str) -> ToolResult:
        try:
            record = self.service.remember(
                topic=args.topic,
                value=args.value,
                category=args.category,
                user_explicit=True,
            )
            msg = f"Saved memory for '{record.get('topic')}': {record.get('value')}"
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload=record,
            )
        except Exception as e:
            logger.error("[RememberTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Could not save memory: {e}",
                error_code="REMEMBER_FAILED",
                error_message=str(e),
            )


class RecallMemoriesArgs(BaseModel):
    query: str = Field(description="Search keywords to retrieve relevant memories.")
    category: Optional[str] = Field(default=None, description="Optional category filter.")
    max_results: int = Field(default=5, ge=1, le=20, description="Maximum number of memories to return.")


class RecallMemoriesTool(BaseTool):
    """Retrieve relevant structured facts or preferences from local memory."""

    def __init__(self, memory_service: MemoryService) -> None:
        super().__init__(
            name="recall_memories",
            description="Search local memory for saved user facts, preferences, or project details.",
            args_model=RecallMemoriesArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = memory_service

    def execute(self, args: RecallMemoriesArgs, action_id: str) -> ToolResult:
        try:
            records = self.service.recall(
                query=args.query,
                category=args.category,
                max_results=args.max_results,
            )
            if records:
                summaries = [f"• [{r.get('category')}] {r.get('topic')}: {r.get('value')}" for r in records]
                msg = f"Found {len(records)} relevant memory records:\n" + "\n".join(summaries)
            else:
                msg = f"No memories found matching '{args.query}'."

            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload={"count": len(records), "memories": records},
            )
        except Exception as e:
            logger.error("[RecallMemoriesTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to recall memories: {e}",
                error_code="RECALL_FAILED",
                error_message=str(e),
            )


class ListMemoriesArgs(BaseModel):
    category: Optional[str] = Field(default=None, description="Optional category filter.")


class ListMemoriesTool(BaseTool):
    """List all saved long-term memories."""

    def __init__(self, memory_service: MemoryService) -> None:
        super().__init__(
            name="list_memories",
            description="List all active saved memories stored locally.",
            args_model=ListMemoriesArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = memory_service

    def execute(self, args: ListMemoriesArgs, action_id: str) -> ToolResult:
        try:
            records = self.service.list_memories(category=args.category)
            if records:
                summaries = [f"• {r.get('topic')} ({r.get('category')}): {r.get('value')} [ID: {r.get('id')}]" for r in records]
                msg = f"Saved memories ({len(records)}):\n" + "\n".join(summaries)
            else:
                msg = "No saved memories found."

            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload={"count": len(records), "memories": records},
            )
        except Exception as e:
            logger.error("[ListMemoriesTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to list memories: {e}",
                error_code="LIST_MEMORIES_FAILED",
                error_message=str(e),
            )


class ForgetMemoryArgs(BaseModel):
    memory_id: str = Field(description="Exact ID of the memory to remove.")


class ForgetMemoryTool(BaseTool):
    """Delete a specific memory by its unique ID."""

    def __init__(self, memory_service: MemoryService) -> None:
        super().__init__(
            name="forget_memory",
            description="Delete a specific saved memory record using its memory ID.",
            args_model=ForgetMemoryArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = memory_service

    def execute(self, args: ForgetMemoryArgs, action_id: str) -> ToolResult:
        try:
            success = self.service.forget(args.memory_id)
            if success:
                msg = f"Memory {args.memory_id} has been forgotten."
            else:
                msg = f"Memory {args.memory_id} not found."

            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=success,
                verified=success,
                user_message=msg,
                payload={"memory_id": args.memory_id, "deleted": success},
            )
        except Exception as e:
            logger.error("[ForgetMemoryTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to forget memory: {e}",
                error_code="FORGET_FAILED",
                error_message=str(e),
            )


class UpdateMemoryArgs(BaseModel):
    memory_id: str = Field(description="Exact ID of the memory to update.")
    value: str = Field(description="New value for the memory.")
    topic: Optional[str] = Field(default=None, description="Optional new topic for the memory.")


class UpdateMemoryTool(BaseTool):
    """Update the content of an existing memory record."""

    def __init__(self, memory_service: MemoryService) -> None:
        super().__init__(
            name="update_memory",
            description="Update the value or topic of an existing memory record.",
            args_model=UpdateMemoryArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = memory_service

    def execute(self, args: UpdateMemoryArgs, action_id: str) -> ToolResult:
        try:
            record = self.service.update_memory(
                memory_id=args.memory_id,
                value=args.value,
                topic=args.topic,
            )
            if record:
                msg = f"Updated memory for '{record.get('topic')}': {record.get('value')}"
                return ToolResult(
                    action_id=action_id,
                    tool_name=self.name,
                    success=True,
                    verified=True,
                    user_message=msg,
                    payload=record,
                )
            else:
                return ToolResult(
                    action_id=action_id,
                    tool_name=self.name,
                    success=False,
                    verified=False,
                    user_message=f"Memory {args.memory_id} not found.",
                    error_code="MEMORY_NOT_FOUND",
                )
        except Exception as e:
            logger.error("[UpdateMemoryTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to update memory: {e}",
                error_code="UPDATE_MEMORY_FAILED",
                error_message=str(e),
            )


class ClearAllMemoriesArgs(BaseModel):
    confirm: bool = Field(default=True, description="Confirmation flag to delete all memories.")


class ClearAllMemoriesTool(BaseTool):
    """Purge all stored memories. Mandates visible physical on-screen confirmation."""

    def __init__(self, memory_service: MemoryService) -> None:
        super().__init__(
            name="clear_all_memories",
            description="Delete all saved memories permanently. Requires user on-screen physical confirmation.",
            args_model=ClearAllMemoriesArgs,
            category=ToolCategory.DESTRUCTIVE,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
            requires_unlocked=True,
        )
        self.service = memory_service

    def execute(self, args: ClearAllMemoriesArgs, action_id: str) -> ToolResult:
        try:
            count = self.service.clear_all()
            msg = f"All {count} memories have been permanently cleared."
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload={"cleared_count": count},
            )
        except Exception as e:
            logger.error("[ClearAllMemoriesTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to clear memories: {e}",
                error_code="CLEAR_MEMORIES_FAILED",
                error_message=str(e),
            )
