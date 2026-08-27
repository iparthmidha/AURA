"""AURA application entry point and subsystem bootstrap."""

import logging
import sys
from pathlib import Path
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from aura.core.paths import get_resource_path
from aura.core.logging import setup_logging
from aura.core.state import AuraState, StateEngine
from aura.ui.controller import AuraUIController
from aura.platform.windows.session import WindowsSessionMonitor
from aura.platform.windows.single_instance import SingleInstanceGuard


def main() -> int:
    """Initialize and run the AURA Qt Quick desktop application."""
    # 0. Setup sanitized production and dev logging
    setup_logging()
    logger = logging.getLogger(__name__)

    # 1. Enforce single-instance protection
    single_instance = SingleInstanceGuard()
    if not single_instance.acquire():
        logger.info("[Main] Exiting duplicate instance cleanly.")
        return 0

    app = QGuiApplication(sys.argv)
    app.setApplicationName("AURA")
    app.setOrganizationName("AURA")
    app.setApplicationDisplayName("AURA")

    # 2. Initialize Authoritative Core State Engine (Always starts INACTIVE)
    state_engine = StateEngine()
    assert state_engine.current_state == AuraState.INACTIVE, "Privacy invariant: AURA must start INACTIVE"

    # 3. Initialize UI Controller bridging Core, Voice, and Tools
    ui_controller = AuraUIController(state_engine=state_engine)

    # 4. Initialize Windows Session Monitor for Lock & Sleep Safety
    session_monitor = WindowsSessionMonitor(
        on_lock_or_sleep=lambda reason: state_engine.deactivate(reason=f"Session event: {reason}")
    )

    # 5. Bind cleanup hooks on application quit
    def on_quit():
        logger.info("[Main] Application shutting down cleanly.")
        ui_controller.shutdown()
        single_instance.release()

    app.aboutToQuit.connect(on_quit)

    # 6. Initialize QML Application Engine with frozen-aware path resolution
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("controller", ui_controller)

    qml_file = get_resource_path(Path("ui") / "qml" / "Main.qml")
    if not qml_file.is_file():
        logger.error("[Main] QML file not found at %s", qml_file)
        on_quit()
        return 1

    engine.addImportPath(str(qml_file.parent.resolve()))
    engine.load(str(qml_file.resolve()))

    if not engine.rootObjects():
        logger.error("[Main] Failed to load root QML object from %s", qml_file)
        on_quit()
        return 1

    exit_code = app.exec()
    on_quit()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
