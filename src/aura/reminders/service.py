"""Local one-time reminders, timers, and alarms scheduling service."""

from datetime import datetime, timedelta, timezone
import logging
import threading
import time
from typing import Callable, Optional
import uuid

from aura.persistence.db import DatabaseManager
from aura.persistence.models import (
    ReminderRecord,
    ReminderStatus,
    ReminderType,
    utc_now,
)
from aura.settings.service import SettingsService

logger = logging.getLogger(__name__)


def parse_time_string_to_next_utc(time_str: str) -> datetime:
    """Parse local time string like '14:30' or '7:00 AM' to next future UTC datetime."""
    now_local = datetime.now().astimezone()
    time_str = time_str.strip()

    # Try standard formats
    formats = ["%H:%M", "%I:%M %p", "%I:%M%p", "%H:%M:%S", "%I:%M:%S %p"]
    parsed_time = None
    for fmt in formats:
        try:
            parsed_time = datetime.strptime(time_str, fmt).time()
            break
        except ValueError:
            continue

    if parsed_time is None:
        raise ValueError(f"Invalid time format: '{time_str}'. Expected formats like '14:30' or '7:30 AM'.")

    # Combine with today's date
    candidate = now_local.replace(
        hour=parsed_time.hour,
        minute=parsed_time.minute,
        second=parsed_time.second,
        microsecond=0,
    )
    # If the time is in the past for today, schedule for tomorrow
    if candidate <= now_local:
        candidate += timedelta(days=1)

    return candidate.astimezone(timezone.utc)


class ReminderService:
    """Manages persistent one-time reminders, timers, and alarms with deterministic scheduling."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        settings_service: Optional[SettingsService] = None,
        on_reminder_fired: Optional[Callable[[dict], None]] = None,
    ) -> None:
        self._db = db_manager
        self._settings = settings_service
        self._on_fired = on_reminder_fired

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

        # Check startup overdue items
        self._handle_startup_overdue()

    def start(self) -> None:
        """Start background timer check loop."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._thread = threading.Thread(target=self._scheduler_loop, daemon=True, name="AuraReminderScheduler")
            self._thread.start()
            logger.info("[ReminderService] Scheduler thread started")

    def stop(self) -> None:
        """Stop background scheduler."""
        with self._lock:
            self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
            logger.info("[ReminderService] Scheduler thread stopped")

    def _handle_startup_overdue(self) -> list[dict]:
        """Scan for reminders that expired while the application was closed."""
        now = utc_now()
        overdue_list = []
        with self._db.session() as sess:
            pending = (
                sess.query(ReminderRecord)
                .filter(
                    ReminderRecord.status == ReminderStatus.PENDING.value,
                    ReminderRecord.due_at <= now,
                )
                .all()
            )
            for r in pending:
                r.status = ReminderStatus.OVERDUE.value
                r.fired_at = now
                overdue_list.append(r.to_dict())
                logger.warning("[ReminderService] Overdue reminder on startup: %s (%s)", r.id, r.title)

        return overdue_list

    def _scheduler_loop(self) -> None:
        """Periodic loop checking for due reminders."""
        while self._running:
            try:
                self._check_and_fire_due()
            except Exception as e:
                logger.error("[ReminderService] Error in scheduler loop: %s", e)
            time.sleep(1.0)

    def _check_and_fire_due(self) -> None:
        """Find and fire all pending reminders whose due time has arrived."""
        now = utc_now()
        due_items = []
        with self._db.session() as sess:
            records = (
                sess.query(ReminderRecord)
                .filter(
                    ReminderRecord.status == ReminderStatus.PENDING.value,
                    ReminderRecord.due_at <= now,
                )
                .all()
            )
            for r in records:
                r.status = ReminderStatus.FIRED.value
                r.fired_at = now
                due_items.append(r.to_dict())

        for item in due_items:
            logger.info("[ReminderService] Reminder fired: %s [%s] '%s'", item["id"], item["reminder_type"], item["title"])
            if self._on_fired:
                try:
                    self._on_fired(item)
                except Exception as e:
                    logger.error("[ReminderService] Error invoking fired callback: %s", e)

    def create_reminder(
        self,
        title: str,
        due_at: datetime,
        reminder_type: str = "REMINDER",
    ) -> dict:
        """Create a persistent future reminder."""
        norm_title = title.strip()
        if not norm_title:
            raise ValueError("Reminder title cannot be empty.")

        # Ensure due_at has timezone
        if due_at.tzinfo is None:
            due_at = due_at.replace(tzinfo=timezone.utc)
        else:
            due_at = due_at.astimezone(timezone.utc)

        if due_at <= utc_now():
            raise ValueError("Reminder due time must be in the future.")

        norm_type = reminder_type.upper()
        if norm_type not in ReminderType.__members__:
            norm_type = ReminderType.REMINDER.value

        with self._db.session() as sess:
            record = ReminderRecord(
                id=str(uuid.uuid4()),
                reminder_type=norm_type,
                title=norm_title,
                due_at=due_at,
                created_at=utc_now(),
                status=ReminderStatus.PENDING.value,
            )
            sess.add(record)
            sess.flush()
            logger.info("[ReminderService] Created reminder %s: '%s' due at %s", record.id, norm_title, due_at.isoformat())
            return record.to_dict()

    def create_timer(self, duration_seconds: int, title: str = "Timer") -> dict:
        """Create a timer expiring after duration_seconds."""
        if duration_seconds <= 0:
            raise ValueError("Timer duration must be greater than zero seconds.")

        due_at = utc_now() + timedelta(seconds=duration_seconds)
        return self.create_reminder(
            title=title or f"Timer ({duration_seconds}s)",
            due_at=due_at,
            reminder_type=ReminderType.TIMER.value,
        )

    def create_alarm(self, time_str: str, title: str = "Alarm") -> dict:
        """Create an alarm for a given local time string (e.g. '07:30')."""
        due_utc = parse_time_string_to_next_utc(time_str)
        return self.create_reminder(
            title=title or f"Alarm ({time_str})",
            due_at=due_utc,
            reminder_type=ReminderType.ALARM.value,
        )

    def list_pending(self) -> list[dict]:
        """List all pending reminders."""
        with self._db.session() as sess:
            records = (
                sess.query(ReminderRecord)
                .filter(ReminderRecord.status == ReminderStatus.PENDING.value)
                .order_by(ReminderRecord.due_at.asc())
                .all()
            )
            return [r.to_dict() for r in records]

    def cancel(self, reminder_id: str) -> bool:
        """Cancel a pending reminder."""
        with self._db.session() as sess:
            record = (
                sess.query(ReminderRecord)
                .filter(
                    ReminderRecord.id == reminder_id,
                    ReminderRecord.status == ReminderStatus.PENDING.value,
                )
                .first()
            )
            if not record:
                return False
            record.status = ReminderStatus.CANCELLED.value
            logger.info("[ReminderService] Cancelled reminder %s (%s)", reminder_id, record.title)
            return True
