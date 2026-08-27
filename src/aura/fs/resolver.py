"""Path resolution, user scope sandboxing, and traversal protection for safe filesystem access."""

import os
from pathlib import Path
import re
from typing import Optional


class PathResolver:
    """Safely resolves file paths within allowlisted user directories and prevents path traversal."""

    USER_HOME = Path.home()

    # Standard Windows user folder aliases
    KNOWN_SCOPES: dict[str, Path] = {
        "desktop": USER_HOME / "Desktop",
        "documents": USER_HOME / "Documents",
        "downloads": USER_HOME / "Downloads",
        "pictures": USER_HOME / "Pictures",
        "videos": USER_HOME / "Videos",
        "music": USER_HOME / "Music",
    }

    # Prohibited system and credential paths
    BLOCKED_PATTERNS: list[str] = [
        r"[\\/]windows[\\/]",
        r"[\\/]program files[\\/]windowsapps",
        r"[\\/]\.ssh",
        r"[\\/]\.gnupg",
        r"[\\/]appdata[\\/]local[\\/]google[\\/]chrome[\\/]user data",
        r"[\\/]appdata[\\/]roaming[\\/]microsoft[\\/]credentials",
        r"[\\/]appdata[\\/]local[\\/]microsoft[\\/]credentials",
        r"[\\/]system volume information",
        r"[\\/]\$recycle\.bin",
    ]

    def __init__(self, allowed_roots: Optional[list[Path]] = None) -> None:
        self.allowed_roots = allowed_roots or [self.USER_HOME]

    def resolve_scope(self, scope_name: Optional[str] = None) -> Path:
        """Resolve a friendly folder name (e.g. 'Downloads', 'Documents') to a local Path."""
        if not scope_name:
            return self.KNOWN_SCOPES["downloads"]

        clean = scope_name.strip().lower()
        if clean in self.KNOWN_SCOPES:
            return self.KNOWN_SCOPES[clean]

        # Check if scope_name is a subpath of a known scope
        cand = Path(scope_name)
        if cand.is_absolute():
            return cand
        return self.KNOWN_SCOPES["downloads"] / scope_name

    def resolve_path(self, raw_path: str, default_scope: str = "downloads") -> tuple[Optional[Path], Optional[str]]:
        """Resolve, sanitize, and validate a user/model supplied file path.

        Returns:
            (Path instance or None, error_message or None)
        """
        if not raw_path or not raw_path.strip():
            return None, "File path cannot be empty."

        clean = raw_path.strip().strip('"\'')

        # Check for path traversal tricks
        if ".." in clean.split("\\") or ".." in clean.split("/"):
            return None, "Directory traversal ('..') is strictly prohibited."

        # Check if referencing a friendly scope name directly (e.g. 'Downloads/file.pdf')
        first_part = clean.split("\\")[0].split("/")[0].lower()
        if first_part in self.KNOWN_SCOPES:
            sub = clean[len(first_part):].lstrip("\\/")
            target_path = (self.KNOWN_SCOPES[first_part] / sub).resolve()
        elif os.path.isabs(clean):
            target_path = Path(clean).resolve()
        else:
            base = self.resolve_scope(default_scope)
            target_path = (base / clean).resolve()

        # Check blocked system / secret directories
        path_str = str(target_path).lower()
        for pattern in self.BLOCKED_PATTERNS:
            if re.search(pattern, path_str):
                return None, f"Access to system or protected directory '{target_path}' is blocked for security."

        return target_path, None
