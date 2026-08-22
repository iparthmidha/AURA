"""Windows workstation lock and sleep lifecycle monitor for AURA."""

from typing import Callable, Optional
from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QGuiApplication


class WindowsSessionMonitor(QObject):
    """Monitors Windows workstation lock, sleep, and session state changes."""

    def __init__(
        self,
        on_lock_or_sleep: Optional[Callable[[str], None]] = None,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self.on_lock_or_sleep = on_lock_or_sleep

        app = QGuiApplication.instance()
        if app:
            app.applicationStateChanged.connect(self._handle_app_state_changed)

    def _handle_app_state_changed(self, state: Qt.ApplicationState) -> None:
        """Handle Qt application state transitions."""
        if state == Qt.ApplicationState.ApplicationSuspended:
            print("[SessionMonitor] System suspended / sleeping. Enforcing INACTIVE state.")
            if self.on_lock_or_sleep:
                self.on_lock_or_sleep("system_suspended")

    def trigger_lock_event(self, reason: str = "workstation_locked") -> None:
        """Programmatically trigger lock/sleep handling (for native hooks or tests)."""
        print(f"[SessionMonitor] Lock/Sleep event triggered ({reason}). Enforcing INACTIVE state.")
        if self.on_lock_or_sleep:
            self.on_lock_or_sleep(reason)
