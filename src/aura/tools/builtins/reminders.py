"""Local reminder, timer, and alarm tools."""

from datetime import datetime, timezone
import logging
from typing import Optional
from pydantic import BaseModel, Field

from aura.reminders.service import ReminderService
from aura.tools.base import BaseTool, RiskPolicy, ToolCategory, ToolResult

logger = logging.getLogger(__name__)


class CreateReminderArgs(BaseModel):
    title: str = Field(description="The task or message to be reminded about.")
    due_iso: str = Field(description="ISO 8601 formatted date and time for when the reminder should trigger.")


class CreateReminderTool(BaseTool):
    """Schedule a one-time reminder at a specific future date and time."""

    def __init__(self, reminder_service: ReminderService) -> None:
        super().__init__(
            name="create_reminder",
            description="Create a one-time reminder with a title and due date/time.",
            args_model=CreateReminderArgs,
            category=ToolCategory.LOCAL_COMPUTE,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = reminder_service

    def execute(self, args: CreateReminderArgs, action_id: str) -> ToolResult:
        try:
            # Parse ISO timestamp
            due_dt = datetime.fromisoformat(args.due_iso)
            record = self.service.create_reminder(
                title=args.title,
                due_at=due_dt,
                reminder_type="REMINDER",
            )
            msg = f"Reminder set for '{record.get('title')}' at {record.get('due_at')}."
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload=record,
            )
        except Exception as e:
            logger.error("[CreateReminderTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to create reminder: {e}",
                error_code="CREATE_REMINDER_FAILED",
                error_message=str(e),
            )


class CreateTimerArgs(BaseModel):
    duration_seconds: int = Field(ge=1, description="Timer duration in seconds (e.g. 300 for 5 minutes).")
    title: Optional[str] = Field(default="Timer", description="Optional title for the timer.")


class CreateTimerTool(BaseTool):
    """Set a timer for a given duration in seconds."""

    def __init__(self, reminder_service: ReminderService) -> None:
        super().__init__(
            name="create_timer",
            description="Set a countdown timer for a specified duration in seconds.",
            args_model=CreateTimerArgs,
            category=ToolCategory.LOCAL_COMPUTE,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = reminder_service

    def execute(self, args: CreateTimerArgs, action_id: str) -> ToolResult:
        try:
            record = self.service.create_timer(
                duration_seconds=args.duration_seconds,
                title=args.title,
            )
            mins = args.duration_seconds // 60
            secs = args.duration_seconds % 60
            dur_str = f"{mins} minute(s)" if mins and not secs else f"{args.duration_seconds} seconds"
            msg = f"Timer set for {dur_str} ('{record.get('title')}')."
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload=record,
            )
        except Exception as e:
            logger.error("[CreateTimerTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to set timer: {e}",
                error_code="CREATE_TIMER_FAILED",
                error_message=str(e),
            )


class CreateAlarmArgs(BaseModel):
    time_str: str = Field(description="Target local time (e.g. '07:30', '7:00 AM', '18:00').")
    title: Optional[str] = Field(default="Alarm", description="Optional title for the alarm.")


class CreateAlarmTool(BaseTool):
    """Set an alarm for a specific local clock time."""

    def __init__(self, reminder_service: ReminderService) -> None:
        super().__init__(
            name="create_alarm",
            description="Set an alarm for a specific clock time (e.g., '7:30 AM' or '19:00').",
            args_model=CreateAlarmArgs,
            category=ToolCategory.LOCAL_COMPUTE,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = reminder_service

    def execute(self, args: CreateAlarmArgs, action_id: str) -> ToolResult:
        try:
            record = self.service.create_alarm(
                time_str=args.time_str,
                title=args.title,
            )
            msg = f"Alarm set for {args.time_str} ('{record.get('title')}')."
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload=record,
            )
        except Exception as e:
            logger.error("[CreateAlarmTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to set alarm: {e}",
                error_code="CREATE_ALARM_FAILED",
                error_message=str(e),
            )


class ListRemindersArgs(BaseModel):
    pass


class ListRemindersTool(BaseTool):
    """List all pending reminders, timers, and alarms."""

    def __init__(self, reminder_service: ReminderService) -> None:
        super().__init__(
            name="list_pending_reminders",
            description="List all currently active pending reminders, timers, and alarms.",
            args_model=ListRemindersArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = reminder_service

    def execute(self, args: ListRemindersArgs, action_id: str) -> ToolResult:
        try:
            records = self.service.list_pending()
            if records:
                summaries = [f"• [{r.get('reminder_type')}] {r.get('title')} — due at {r.get('due_at')} [ID: {r.get('id')}]" for r in records]
                msg = f"Pending reminders ({len(records)}):\n" + "\n".join(summaries)
            else:
                msg = "No pending reminders."

            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=True,
                verified=True,
                user_message=msg,
                payload={"count": len(records), "reminders": records},
            )
        except Exception as e:
            logger.error("[ListRemindersTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to list reminders: {e}",
                error_code="LIST_REMINDERS_FAILED",
                error_message=str(e),
            )


class CancelReminderArgs(BaseModel):
    reminder_id: str = Field(description="Exact ID of the reminder or timer to cancel.")


class CancelReminderTool(BaseTool):
    """Cancel a pending reminder, timer, or alarm."""

    def __init__(self, reminder_service: ReminderService) -> None:
        super().__init__(
            name="cancel_reminder",
            description="Cancel an existing pending reminder, timer, or alarm by ID.",
            args_model=CancelReminderArgs,
            category=ToolCategory.LOCAL_COMPUTE,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.service = reminder_service

    def execute(self, args: CancelReminderArgs, action_id: str) -> ToolResult:
        try:
            success = self.service.cancel(args.reminder_id)
            if success:
                msg = f"Reminder {args.reminder_id} has been cancelled."
            else:
                msg = f"Pending reminder {args.reminder_id} not found."

            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=success,
                verified=success,
                user_message=msg,
                payload={"reminder_id": args.reminder_id, "cancelled": success},
            )
        except Exception as e:
            logger.error("[CancelReminderTool] Failed: %s", e)
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Failed to cancel reminder: {e}",
                error_code="CANCEL_REMINDER_FAILED",
                error_message=str(e),
            )
