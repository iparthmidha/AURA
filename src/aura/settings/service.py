"""Persistent settings and master privacy preferences service."""

import json
import logging
from typing import Any, Optional
from aura.persistence.db import DatabaseManager
from aura.persistence.models import SettingRecord, utc_now

logger = logging.getLogger(__name__)

DEFAULT_SETTINGS: dict[str, Any] = {
    "memory_enabled": True,
    "reminder_sound_enabled": True,
    "notification_preview_enabled": True,
    "launch_on_startup": False,
    "voice_name": "Aoede",
    "default_browser": "chrome",
    "default_chrome_profile": "personal",
    "chrome_profile_mappings": {
        "personal": "Profile 2",
        "infinity": "Default",
        "college": "Profile 1",
    },
}


class SettingsService:
    """Manages persistent application settings and master privacy controls."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager
        self._ensure_defaults()

    def _ensure_defaults(self) -> None:
        """Seed default settings if missing."""
        try:
            with self._db.session() as sess:
                for key, default_val in DEFAULT_SETTINGS.items():
                    existing = sess.query(SettingRecord).filter(SettingRecord.key == key).first()
                    if not existing:
                        sess.add(
                            SettingRecord(
                                key=key,
                                value_json=json.dumps(default_val),
                                updated_at=utc_now(),
                            )
                        )
        except Exception as e:
            logger.error("[Settings] Failed to seed defaults: %s", e)

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        """Retrieve a setting value parsed from JSON."""
        with self._db.session() as sess:
            record = sess.query(SettingRecord).filter(SettingRecord.key == key).first()
            if record and record.value_json is not None:
                try:
                    return json.loads(record.value_json)
                except Exception:
                    return record.value_json
        if default is not None:
            return default
        return DEFAULT_SETTINGS.get(key)

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Retrieve a boolean setting value."""
        val = self.get(key, default)
        return bool(val)

    def set(self, key: str, value: Any) -> None:
        """Persist a setting value as JSON."""
        with self._db.session() as sess:
            record = sess.query(SettingRecord).filter(SettingRecord.key == key).first()
            val_json = json.dumps(value)
            if record:
                record.value_json = val_json
                record.updated_at = utc_now()
            else:
                record = SettingRecord(key=key, value_json=val_json, updated_at=utc_now())
                sess.add(record)
        logger.info("[Settings] Set %s = %s", key, value)

    def get_all(self) -> dict[str, Any]:
        """Return all persisted settings merged with defaults."""
        result = dict(DEFAULT_SETTINGS)
        with self._db.session() as sess:
            records = sess.query(SettingRecord).all()
            for r in records:
                try:
                    result[r.key] = json.loads(r.value_json)
                except Exception:
                    result[r.key] = r.value_json
        return result

    # Master privacy convenience methods
    def is_memory_enabled(self) -> bool:
        """Check if long-term memory creation/recall is enabled."""
        return self.get_bool("memory_enabled", default=True)

    def is_reminder_sound_enabled(self) -> bool:
        """Check if reminder sound notifications are enabled."""
        return self.get_bool("reminder_sound_enabled", default=True)

    def is_notification_preview_enabled(self) -> bool:
        """Check if lock/screen preview for reminder text is enabled."""
        return self.get_bool("notification_preview_enabled", default=True)
