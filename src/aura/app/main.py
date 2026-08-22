"""AURA application entry point."""

import sys
from pathlib import Path
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine


def main() -> int:
    """Initialize and run the AURA Qt Quick desktop application."""
    app = QGuiApplication(sys.argv)
    app.setApplicationName("AURA")
    app.setOrganizationName("AURA")
    app.setApplicationDisplayName("AURA")

    engine = QQmlApplicationEngine()

    qml_file = Path(__file__).parent.parent / "ui" / "qml" / "Main.qml"
    engine.load(str(qml_file.resolve()))

    if not engine.rootObjects():
        print(f"Error: Failed to load QML from {qml_file}", file=sys.stderr)
        return 1

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
