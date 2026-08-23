"""Tool Execution Coordinator managing validation, permissions, confirmations, and verification."""

import asyncio
import logging
import threading
import uuid
from typing import Any, Callable, Optional

from aura.core.state import AuraState, StateEngine
from aura.security.confirmation import ConfirmationEngine
from aura.security.permission import PermissionEngine
from aura.tools.audit import AuditEvent, AuditSink, InMemoryAuditSink
from aura.tools.base import BaseTool, RiskPolicy, ToolCategory, ToolResult
from aura.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class ToolCoordinator:
    """Coordinates tool execution, permission gating, confirmation awaiting, and outcome verification."""

    def __init__(
        self,
        registry: ToolRegistry,
        permission_engine: Optional[PermissionEngine] = None,
        confirmation_engine: Optional[ConfirmationEngine] = None,
        audit_sink: Optional[AuditSink] = None,
        state_engine: Optional[StateEngine] = None,
        on_execution_started: Optional[Callable[[str, str], None]] = None,
        on_execution_finished: Optional[Callable[[ToolResult], None]] = None,
    ) -> None:
        self.registry = registry
        self.permission_engine = permission_engine or PermissionEngine()
        self.confirmation_engine = confirmation_engine or ConfirmationEngine()
        self.audit_sink = audit_sink or InMemoryAuditSink()
        self.state_engine = state_engine
        self.on_execution_started = on_execution_started
        self.on_execution_finished = on_execution_finished

        self._active_action_id: Optional[str] = None
        self._lock = threading.RLock()

    @property
    def is_executing(self) -> bool:
        """Return True if a tool is currently executing."""
        with self._lock:
            return self._active_action_id is not None

    async def execute_call_async(
        self,
        call_id: str,
        tool_name: str,
        raw_args: dict[str, Any],
        loop: Optional[asyncio.AbstractEventLoop] = None,
    ) -> ToolResult:
        """Coordinate full execution lifecycle for an incoming Gemini function call."""
        action_id = str(uuid.uuid4())
        active_loop = loop or asyncio.get_running_loop()

        with self._lock:
            self._active_action_id = action_id

        # 1. Validate tool registration and Pydantic arguments
        tool, validated_args, val_error = self.registry.validate_call(tool_name, raw_args)
        if tool is None or validated_args is None:
            err_msg = val_error or f"Unknown tool '{tool_name}'"
            print(f"[ToolCoordinator] Validation failed for '{tool_name}': {err_msg}")
            res = ToolResult(
                action_id=action_id,
                tool_name=tool_name,
                success=False,
                verified=False,
                user_message=err_msg,
                error_code="VALIDATION_FAILED",
                error_message=err_msg,
            )
            self._record_audit(action_id, tool_name, ToolCategory.READ, str(raw_args), False, None, False, False, err_msg)
            with self._lock:
                self._active_action_id = None
            return res

        # 2. Evaluate Permission Engine policy
        risk = self.permission_engine.evaluate(tool, validated_args)

        if risk == RiskPolicy.BLOCKED:
            err_msg = f"Tool action '{tool_name}' is BLOCKED by safety policy."
            print(f"[ToolCoordinator] {err_msg}")
            res = ToolResult(
                action_id=action_id,
                tool_name=tool.name,
                success=False,
                verified=False,
                user_message=err_msg,
                error_code="PERMISSION_BLOCKED",
                error_message=err_msg,
            )
            self._record_audit(action_id, tool.name, tool.category, str(validated_args.model_dump()), True, False, False, False, err_msg)
            with self._lock:
                self._active_action_id = None
            return res

        # 3. Gated Confirmation if required
        confirmed = True
        if risk == RiskPolicy.CONFIRMATION_REQUIRED:
            summary = tool.get_action_summary(validated_args)
            print(f"[ToolCoordinator] Physical confirmation required for '{tool.name}': {summary}")
            future = self.confirmation_engine.request_confirmation(
                action_id=action_id,
                call_id=call_id,
                tool=tool,
                args_dict=validated_args.model_dump(),
                summary=summary,
                loop=active_loop,
            )

            try:
                confirmed = await future
            except asyncio.CancelledError:
                confirmed = False

            if not confirmed:
                err_msg = f"User declined or cancelled on-screen confirmation for '{tool.name}'."
                print(f"[ToolCoordinator] Confirmation rejected for '{tool.name}'")
                res = ToolResult(
                    action_id=action_id,
                    tool_name=tool.name,
                    success=False,
                    verified=False,
                    user_message=err_msg,
                    error_code="CONFIRMATION_REJECTED",
                    error_message=err_msg,
                )
                self._record_audit(action_id, tool.name, tool.category, str(validated_args.model_dump()), True, False, False, False, err_msg)
                with self._lock:
                    self._active_action_id = None
                return res

        # 4. Transition State Engine to EXECUTING
        if self.state_engine and self.state_engine.is_active:
            try:
                self.state_engine.transition_to(AuraState.EXECUTING, reason=f"Executing tool '{tool.name}'")
            except Exception as e:
                logger.debug("Transition to EXECUTING skipped: %s", e)

        if self.on_execution_started:
            self.on_execution_started(action_id, tool.name)

        # 5. Execute Tool in background thread pool to avoid blocking UI
        try:
            res = await active_loop.run_in_executor(None, tool.execute, validated_args, action_id)
        except Exception as e:
            err_msg = f"Tool '{tool.name}' raised runtime error: {e}"
            print(f"[ToolCoordinator] Runtime error in '{tool.name}': {e}")
            res = ToolResult(
                action_id=action_id,
                tool_name=tool.name,
                success=False,
                verified=False,
                user_message=err_msg,
                error_code="EXECUTION_EXCEPTION",
                error_message=str(e),
            )

        # 6. Post-Action Outcome Verification
        if res.success:
            try:
                verified = tool.verify(validated_args, res)
                res.verified = verified
                if not verified:
                    res.user_message = f"Tool executed but outcome verification failed: {res.user_message}"
            except Exception as e:
                print(f"[ToolCoordinator] Verifier exception for '{tool.name}': {e}")
                res.verified = False
                res.user_message = f"Tool executed but outcome verification raised error: {e}"

        # 7. Record structured audit event
        self._record_audit(
            action_id=action_id,
            tool_name=tool.name,
            category=tool.category,
            args_summary=str(validated_args.model_dump()),
            confirmation_required=(risk == RiskPolicy.CONFIRMATION_REQUIRED),
            confirmation_approved=confirmed if (risk == RiskPolicy.CONFIRMATION_REQUIRED) else None,
            execution_success=res.success,
            verified_success=res.verified,
            error_message=res.error_message,
        )

        with self._lock:
            self._active_action_id = None

        if self.on_execution_finished:
            self.on_execution_finished(res)

        return res

    def cancel_active(self, reason: str = "Emergency Stop") -> None:
        """Cancel any currently pending confirmation or execution."""
        with self._lock:
            self._active_action_id = None
        self.confirmation_engine.cancel_pending(reason)

    def _record_audit(
        self,
        action_id: str,
        tool_name: str,
        category: ToolCategory,
        args_summary: str,
        confirmation_required: bool,
        confirmation_approved: Optional[bool],
        execution_success: bool,
        verified_success: bool,
        error_message: Optional[str],
    ) -> None:
        """Create and record an immutable audit event."""
        try:
            event = AuditEvent(
                action_id=action_id,
                tool_name=tool_name,
                category=category,
                args_summary=args_summary,
                confirmation_required=confirmation_required,
                confirmation_approved=confirmation_approved,
                execution_success=execution_success,
                verified_success=verified_success,
                error_message=error_message,
            )
            self.audit_sink.record(event)
        except Exception as e:
            logger.debug("Failed to record audit event: %s", e)
