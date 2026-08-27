"""Production per-user path management and frozen resource resolution."""

import os
from pathlib import Path
import sys
from typing import Union


def get_app_dir() -> Path:
    """Return base per-user application directory (%LOCALAPPDATA%/AURA)."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base_dir = Path(local_app_data) / "AURA"
    else:
        base_dir = Path.home() / ".aura"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir


def get_data_dir() -> Path:
    """Return per-user database and persistent data directory (%LOCALAPPDATA%/AURA/data)."""
    data_dir = get_app_dir() / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_logs_dir() -> Path:
    """Return per-user technical logs directory (%LOCALAPPDATA%/AURA/logs)."""
    logs_dir = get_app_dir() / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    return logs_dir


def get_state_dir() -> Path:
    """Return per-user transient state directory (%LOCALAPPDATA%/AURA/state)."""
    state_dir = get_app_dir() / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir


def get_default_db_path() -> Path:
    """Return default per-user database path in %LOCALAPPDATA%/AURA/data/aura.db."""
    target_db = get_data_dir() / "aura.db"
    
    # Backward compatibility: migrate legacy %LOCALAPPDATA%/AURA/aura.db if present
    legacy_db = get_app_dir() / "aura.db"
    if legacy_db.is_file() and not target_db.exists():
        try:
            import shutil
            shutil.move(str(legacy_db), str(target_db))
        except Exception:
            return legacy_db

    return target_db


def get_resource_path(relative_path: Union[str, Path]) -> Path:
    """Resolve an application asset path in both source development and PyInstaller frozen runtime."""
    rel = Path(relative_path)
    if getattr(sys, "frozen", False):
        # 1. PyInstaller _MEIPASS extraction / _internal directory
        if hasattr(sys, "_MEIPASS"):
            bundle_root = Path(sys._MEIPASS)
            for cand in (
                bundle_root / rel,
                bundle_root / "aura" / rel,
                bundle_root / "src" / "aura" / rel,
            ):
                if cand.exists():
                    return cand

        # 2. Executable parent directory (one-directory distribution mode)
        exe_dir = Path(sys.executable).parent
        for cand in (
            exe_dir / rel,
            exe_dir / "aura" / rel,
            exe_dir / "_internal" / rel,
            exe_dir / "_internal" / "aura" / rel,
            exe_dir / "_internal" / "src" / "aura" / rel,
        ):
            if cand.exists():
                return cand

        fallback = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / rel
        return fallback

    # Source development: relative to src/aura/ or project root
    src_aura_root = Path(__file__).resolve().parent.parent
    cand_src = src_aura_root / rel
    if cand_src.exists():
        return cand_src

    project_root = src_aura_root.parent.parent
    cand_proj = project_root / rel
    if cand_proj.exists():
        return cand_proj

    return cand_src
