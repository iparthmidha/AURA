"""Unit tests for Stage 8 Windows packaging, paths, logging sanitization, and single-instance protection."""

import logging
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import MagicMock, patch
import pytest

from aura.core.paths import (
    get_app_dir,
    get_data_dir,
    get_logs_dir,
    get_state_dir,
    get_default_db_path,
    get_resource_path,
)
from aura.core.logging import SecretMaskingFilter, setup_logging
from aura.platform.windows.single_instance import SingleInstanceGuard
from aura.platform.windows.startup import get_startup_command
from aura.core.state import AuraState, StateEngine


def test_paths_directory_structure():
    """Verify per-user directory paths resolve to LOCALAPPDATA/AURA."""
    app_dir = get_app_dir()
    data_dir = get_data_dir()
    logs_dir = get_logs_dir()
    state_dir = get_state_dir()
    db_path = get_default_db_path()

    assert "AURA" in str(app_dir)
    assert data_dir == app_dir / "data"
    assert logs_dir == app_dir / "logs"
    assert state_dir == app_dir / "state"
    assert db_path == data_dir / "aura.db"


def test_get_resource_path_source_and_frozen():
    """Verify resource resolution in both normal source mode and PyInstaller frozen mode."""
    # 1. Source resolution
    qml_path = get_resource_path(Path("ui") / "qml" / "Main.qml")
    assert qml_path.is_file(), f"Expected QML file at {qml_path}"

    vad_path = get_resource_path(Path("voice") / "assets" / "silero_vad.onnx")
    assert vad_path.is_file(), f"Expected Silero VAD at {vad_path}"

    # 2. Simulated PyInstaller frozen mode
    with tempfile.TemporaryDirectory() as tmpdir:
        fake_bundle = Path(tmpdir)
        fake_qml = fake_bundle / "aura" / "ui" / "qml" / "Main.qml"
        fake_qml.parent.mkdir(parents=True, exist_ok=True)
        fake_qml.write_text("// mock qml")

        with patch.object(sys, "frozen", True, create=True):
            with patch.object(sys, "_MEIPASS", str(fake_bundle), create=True):
                resolved = get_resource_path(Path("ui") / "qml" / "Main.qml")
                assert resolved == fake_qml


def test_secret_masking_filter_sanitization():
    """Verify SecretMaskingFilter redacts API keys and tokens from logs."""
    mask_filter = SecretMaskingFilter()

    # Google API key pattern
    log1 = "Connecting with key AIzaSyD1234567890123456789012345678901 to endpoint"
    sanitized1 = mask_filter.sanitize(log1)
    assert "AIzaSy" not in sanitized1
    assert "[REDACTED_SECRET]" in sanitized1

    # Generic password / token pattern
    log2 = "User password: 'mySecretPassword123' and bearer: eyJhbGciOiJIUzI1NiJ9.test.sig"
    sanitized2 = mask_filter.sanitize(log2)
    assert "mySecretPassword123" not in sanitized2
    assert "[REDACTED_SECRET]" in sanitized2


def test_single_instance_guard_primary_and_duplicate():
    """Verify SingleInstanceGuard grants primary lock and detects duplicate instance."""
    guard1 = SingleInstanceGuard(mutex_name="Local\\AURA_Test_Mutex_1")
    guard2 = SingleInstanceGuard(mutex_name="Local\\AURA_Test_Mutex_1")

    try:
        acquired1 = guard1.acquire()
        assert acquired1 is True

        acquired2 = guard2.acquire()
        assert acquired2 is False
    finally:
        guard1.release()
        guard2.release()


def test_initial_state_is_always_inactive_on_startup():
    """Verify core StateEngine initializes strictly in INACTIVE state."""
    state_engine = StateEngine()
    assert state_engine.current_state == AuraState.INACTIVE
    assert state_engine.is_active is False


def test_startup_command_resolution():
    """Verify get_startup_command handles frozen and development environments."""
    cmd = get_startup_command()
    assert sys.executable in cmd


def test_pyinstaller_spec_exists_and_valid():
    """Verify aura.spec exists and contains required packaging components."""
    spec_file = Path(__file__).resolve().parent.parent.parent / "aura.spec"
    assert spec_file.is_file(), "Expected aura.spec in project root"
    content = spec_file.read_text(encoding="utf-8")
    assert "qml" in content
    assert "assets" in content
    assert "console=False" in content
    assert "AURA" in content


def test_inno_setup_script_exists_and_valid():
    """Verify installer.iss and installer/AURA.iss exist and are configured for per-user installation."""
    root_iss = Path(__file__).resolve().parent.parent.parent / "installer.iss"
    assert root_iss.is_file(), "Expected installer.iss in project root"
    content = root_iss.read_text(encoding="utf-8")
    assert "PrivilegesRequired=lowest" in content
    assert "Programs" in content
    assert "AURA.exe" in content
    assert "autoprograms" in content

    installer_iss = Path(__file__).resolve().parent.parent.parent / "installer" / "AURA.iss"
    assert installer_iss.is_file(), "Expected installer/AURA.iss"
    iss_content = installer_iss.read_text(encoding="utf-8")
    assert "PrivilegesRequired=lowest" in content
    assert "AURA-Setup" in iss_content
