"""Unit test for AURA native QML desktop window shell."""

import os
from pathlib import Path
import pytest
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine


@pytest.fixture(scope="module")
def qapp():
    """Ensure a QGuiApplication instance exists for offscreen QML testing."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QGuiApplication.instance()
    if app is None:
        app = QGuiApplication([])
    yield app


def test_qml_file_exists():
    """Verify that Main.qml exists in the expected package path."""
    qml_path = Path(__file__).parent.parent.parent / "src" / "aura" / "ui" / "qml" / "Main.qml"
    assert qml_path.is_file(), f"Main.qml not found at {qml_path}"


def test_qml_loads_and_instantiates(qapp):
    """Verify that Main.qml loads with controller context and creates a valid root window."""
    from unittest.mock import MagicMock
    from aura.core.state import StateEngine
    from aura.ui.controller import AuraUIController
    from aura.stt.client import STTClient

    qml_path = Path(__file__).parent.parent.parent / "src" / "aura" / "ui" / "qml" / "Main.qml"
    engine = QQmlApplicationEngine()

    state_engine = StateEngine()
    mock_stt = MagicMock(spec=STTClient)
    mock_stt.is_ready = True
    controller = AuraUIController(state_engine=state_engine, stt_client=mock_stt)
    engine.rootContext().setContextProperty("controller", controller)

    try:
        engine.load(str(qml_path.resolve()))

        root_objects = engine.rootObjects()
        assert len(root_objects) == 1, "Expected exactly 1 root QML object"

        window = root_objects[0]
        assert window.property("title") == "AURA"
        assert window.property("minimumWidth") >= 380
        assert window.property("minimumHeight") >= 520
        assert window.property("visible") is True
        assert window.property("auraState") == "INACTIVE"
        assert window.property("isAuraActive") is False
    finally:
        controller.shutdown()
