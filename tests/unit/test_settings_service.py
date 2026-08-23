"""Unit tests for SettingsService persistence, default seeding, and privacy toggles."""

from pathlib import Path
import tempfile

from aura.persistence.db import DatabaseManager
from aura.settings.service import SettingsService, DEFAULT_SETTINGS


def test_settings_service_defaults_and_getters():
    """Verify default settings are seeded and accessible."""
    db = DatabaseManager(":memory:")
    svc = SettingsService(db)

    assert svc.is_memory_enabled() is True
    assert svc.is_reminder_sound_enabled() is True
    assert svc.is_notification_preview_enabled() is True

    all_settings = svc.get_all()
    for k, v in DEFAULT_SETTINGS.items():
        assert all_settings[k] == v

    db.close()


def test_settings_service_update_and_reload():
    """Verify modifying settings persists across service instances."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "settings_test.db"
        db = DatabaseManager(db_file)
        svc = SettingsService(db)

        # Toggle settings
        svc.set("memory_enabled", False)
        svc.set("reminder_sound_enabled", False)
        svc.set("voice_name", "Kore")

        assert svc.is_memory_enabled() is False
        assert svc.is_reminder_sound_enabled() is False
        assert svc.get("voice_name") == "Kore"

        db.close()

        # Re-open in new instance
        db2 = DatabaseManager(db_file)
        svc2 = SettingsService(db2)
        assert svc2.is_memory_enabled() is False
        assert svc2.is_reminder_sound_enabled() is False
        assert svc2.get("voice_name") == "Kore"
        db2.close()
