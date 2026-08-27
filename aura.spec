# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification file for AURA Windows 11 Desktop Assistant."""

import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

project_root = Path(os.path.abspath(SPECPATH))
src_root = project_root / "src"

# 1. Collect required application assets
datas = [
    (str(src_root / "aura" / "ui" / "qml"), "aura/ui/qml"),
    (str(src_root / "aura" / "ui" / "qml"), "ui/qml"),
    (str(src_root / "aura" / "voice" / "assets"), "aura/voice/assets"),
    (str(src_root / "aura" / "voice" / "assets"), "voice/assets"),
    (str(src_root / "aura" / "persistence" / "migrations"), "aura/persistence/migrations"),
    (str(src_root / "aura" / "persistence" / "migrations"), "persistence/migrations"),
]

# 2. Explicit hidden imports required at runtime
hiddenimports = [
    # PySide6 & QML runtime
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuickLayouts",
    "PySide6.QtNetwork",
    # Windows Security & Keyring
    "keyring.backends.Windows",
    "keyring.backends",
    # Audio & Voice Processing
    "sounddevice",
    "pywebrtc_audio",
    "onnxruntime",
    "numpy",
    "base64",
    # Google GenAI & AI Modules
    "google.genai",
    "google.genai.types",
    "aura.ai",
    "aura.ai.live",
    "aura.ai.specialist",
    # Browser & Profile Automation
    "aura.browser",
    "aura.browser.profiles",
    "aura.browser.aliases",
    "aura.browser.session_context",
    "aura.browser.launcher",
    "aura.browser.primitives",
    "aura.browser.automation",
    # V2 Daily-Work Workflows
    "aura.workflow",
    "aura.workflow.chatgpt",
    "aura.workflow.gmail",
    "aura.workflow.orchestrator",
    "aura.tools.builtins.workflow",
    # SQLAlchemy & Alembic
    "sqlalchemy.dialects.sqlite",
    "sqlalchemy.dialects.sqlite.pysqlite",
    "alembic",
    # Windows Automation & Win32 APIs
    "win32api",
    "win32con",
    "win32gui",
    "win32process",
    "win32event",
    "win32file",
    "comtypes",
    "pycaw",
    "pycaw.pycaw",
    "pywinauto",
    "playwright",
]

# 3. Exclude heavy dev-only and unapproved offline models
excludes = [
    "torch",
    "torchvision",
    "torchaudio",
    "scipy",
    "matplotlib",
    "faster_whisper",
    "ctranslate2",
    "pytest",
    "pytest_qt",
    "tkinter",
    "IPython",
    "notebook",
]

a = Analysis(
    [str(src_root / "aura" / "app" / "main.py")],
    pathex=[str(src_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher,
)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AURA",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="AURA",
)
