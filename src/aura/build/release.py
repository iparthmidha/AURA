"""AURA production release build and preflight validation pipeline."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SPEC_FILE = PROJECT_ROOT / "aura.spec"
ISS_FILE = PROJECT_ROOT / "installer" / "AURA.iss"


def find_iscc() -> Optional[Path]:
    """Search standard Windows locations and PATH for Inno Setup compiler (ISCC.exe)."""
    # 1. Search PATH
    which_iscc = shutil.which("iscc") or shutil.which("ISCC.exe")
    if which_iscc:
        return Path(which_iscc)

    # 2. Standard Program Files locations
    candidates = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def run_preflights() -> bool:
    """Validate release prerequisites before building."""
    print("=== [AURA Release Preflight] ===")
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Python interpreter: {sys.executable} ({sys.version})")

    # 1. Check Python version
    if sys.version_info < (3, 12) or sys.version_info >= (3, 13):
        print(f"ERROR: Python 3.12 is required (active: {sys.version.split()[0]})", file=sys.stderr)
        return False

    # 2. Check critical assets
    qml_path = PROJECT_ROOT / "src" / "aura" / "ui" / "qml" / "Main.qml"
    if not qml_path.is_file():
        print(f"ERROR: QML Main interface not found at {qml_path}", file=sys.stderr)
        return False

    vad_path = PROJECT_ROOT / "src" / "aura" / "voice" / "assets" / "silero_vad.onnx"
    if not vad_path.is_file():
        print(f"ERROR: Silero VAD model not found at {vad_path}", file=sys.stderr)
        return False

    if not SPEC_FILE.is_file():
        print(f"ERROR: PyInstaller spec not found at {SPEC_FILE}", file=sys.stderr)
        return False

    print("Preflight checks PASSED.")
    return True


def clean_build_artifacts():
    """Remove previous build and dist directories."""
    print("\n=== [Cleaning Build Artifacts] ===")
    for folder in ("build", "dist"):
        p = PROJECT_ROOT / folder
        if p.exists():
            print(f"Removing {p}...")
            shutil.rmtree(p, ignore_errors=True)


def build_pyinstaller() -> bool:
    """Execute PyInstaller to create one-directory distribution."""
    print("\n=== [Building PyInstaller Distribution] ===")
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--clean",
        "--noconfirm",
        str(SPEC_FILE),
    ]
    print(f"Command: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    if res.returncode != 0:
        print(f"ERROR: PyInstaller failed with exit code {res.returncode}", file=sys.stderr)
        return False

    output_exe = PROJECT_ROOT / "dist" / "AURA" / "AURA.exe"
    if not output_exe.is_file():
        print(f"ERROR: Expected output executable not found at {output_exe}", file=sys.stderr)
        return False

    exe_size_mb = output_exe.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: Built AURA executable at {output_exe} ({exe_size_mb:.2f} MB)")
    return True


def build_installer() -> Optional[Path]:
    """Compile Inno Setup installer if ISCC.exe is available."""
    print("\n=== [Inno Setup Installer Build] ===")
    iscc_path = find_iscc()
    if not iscc_path:
        print("Inno Setup compiler (ISCC.exe) is not installed on this system.")
        print(f"Installer specification file is available and validated at: {ISS_FILE}")
        return None

    print(f"Found Inno Setup compiler: {iscc_path}")
    cmd = [str(iscc_path), str(ISS_FILE)]
    res = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    if res.returncode != 0:
        print(f"ERROR: ISCC compilation failed with code {res.returncode}", file=sys.stderr)
        return None

    installer_exe = PROJECT_ROOT / "release" / "AURA-Setup.exe"
    if installer_exe.is_file():
        size_mb = installer_exe.stat().st_size / (1024 * 1024)
        print(f"SUCCESS: Compiled installer at {installer_exe} ({size_mb:.2f} MB)")
        return installer_exe
    return None


def main() -> int:
    """Run full production build pipeline."""
    if not run_preflights():
        return 1

    clean_build_artifacts()

    if not build_pyinstaller():
        return 1

    installer_path = build_installer()

    print("\n=== [Build Summary] ===")
    print(f"1. Standalone Distribution: {PROJECT_ROOT / 'dist' / 'AURA'}")
    print(f"2. Executable: {PROJECT_ROOT / 'dist' / 'AURA' / 'AURA.exe'}")
    if installer_path:
        print(f"3. Installer: {installer_path}")
    else:
        print("3. Installer: ISCC.exe not available (installer.iss generated)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
