"""AURA application entry point and subsystem bootstrap."""

import sys
from pathlib import Path
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from aura.core.state import StateEngine
from aura.ui.controller import AuraUIController
from aura.platform.windows.session import WindowsSessionMonitor


def main() -> int:
    """Initialize and run the AURA Qt Quick desktop application."""
    app = QGuiApplication(sys.argv)
    app.setApplicationName("AURA")
    app.setOrganizationName("AURA")
    app.setApplicationDisplayName("AURA")

    # 1. Initialize Authoritative Core State Engine
    state_engine = StateEngine()

    # 2. Initialize UI Controller bridging Core and Audio Worker
    ui_controller = AuraUIController(state_engine=state_engine)

    # 3. Initialize Windows Session Monitor for Lock & Sleep Safety
    session_monitor = WindowsSessionMonitor(
        on_lock_or_sleep=lambda reason: state_engine.deactivate(reason=f"Session event: {reason}")
    )

    # 4. Bind cleanup hook on application quit
    app.aboutToQuit.connect(ui_controller.shutdown)

    # 5. Initialize QML Application Engine
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("controller", ui_controller)

    qml_file = Path(__file__).parent.parent / "ui" / "qml" / "Main.qml"
    engine.load(str(qml_file.resolve()))

    if not engine.rootObjects():
        print(f"Error: Failed to load QML from {qml_file}", file=sys.stderr)
        ui_controller.shutdown()
        return 1

    exit_code = app.exec()
    ui_controller.shutdown()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
