"""Safe filesystem operations with strict validation, metadata extraction, and outcome verification."""

from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
from typing import Optional

from aura.fs.resolver import PathResolver


class FileSystemManager:
    """Provides safe, sandboxed filesystem metadata queries and operations."""

    def __init__(self, resolver: Optional[PathResolver] = None) -> None:
        self.resolver = resolver or PathResolver()

    def find_files(
        self,
        query: str = "",
        location_scope: str = "downloads",
        extension: Optional[str] = None,
        max_results: int = 10,
    ) -> tuple[bool, str, dict]:
        """Search for files within a user scope by name/pattern without sending file contents to AI."""
        base_dir = self.resolver.resolve_scope(location_scope)
        if not base_dir.exists() or not base_dir.is_dir():
            return False, f"Directory for scope '{location_scope}' does not exist ({base_dir}).", {}

        clean_query = query.strip().lower() if query else ""
        clean_ext = extension.strip().lower().lstrip(".") if extension else None

        matches: list[dict] = []
        try:
            # Walk top 3 directory levels of the scope to prevent runaway searches
            for root, dirs, files in os.walk(base_dir):
                # Depth limit check
                depth = len(Path(root).relative_to(base_dir).parts)
                if depth > 2:
                    dirs.clear()
                    continue

                for f in files:
                    # Match query
                    if clean_query and clean_query not in f.lower():
                        continue
                    # Match extension
                    if clean_ext:
                        if not f.lower().endswith(f".{clean_ext}"):
                            continue

                    fp = Path(root) / f
                    try:
                        stat = fp.stat()
                        mod_iso = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                        matches.append({
                            "name": f,
                            "path": str(fp),
                            "size_bytes": stat.st_size,
                            "modified": mod_iso,
                            "extension": fp.suffix.lstrip("."),
                        })
                    except Exception:
                        continue

                    if len(matches) >= max_results:
                        break
                if len(matches) >= max_results:
                    break

        except Exception as e:
            return False, f"Error searching files in {location_scope}: {e}", {}

        # Sort by modification time descending (latest first)
        matches.sort(key=lambda x: x.get("modified", ""), reverse=True)

        if not matches:
            return True, f"No matching files found in {location_scope} for '{query}'.", {
                "count": 0,
                "matches": [],
                "scope": str(base_dir),
            }

        return True, f"Found {len(matches)} matching file(s) in {location_scope}.", {
            "count": len(matches),
            "matches": matches[:max_results],
            "scope": str(base_dir),
        }

    def get_file_info(self, raw_path: str) -> tuple[bool, str, dict]:
        """Get safe metadata for a specific local file or folder."""
        path, err = self.resolver.resolve_path(raw_path)
        if path is None or not path.exists():
            return False, err or f"File not found: '{raw_path}'", {}

        try:
            stat = path.stat()
            mod_iso = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
            info = {
                "name": path.name,
                "path": str(path),
                "is_file": path.is_file(),
                "is_dir": path.is_dir(),
                "size_bytes": stat.st_size if path.is_file() else None,
                "modified": mod_iso,
                "extension": path.suffix.lstrip("."),
            }
            return True, f"Retrieved info for '{path.name}'.", info
        except Exception as e:
            return False, f"Failed to retrieve file info for '{raw_path}': {e}", {}

    def open_file(self, raw_path: str) -> tuple[bool, str, dict]:
        """Open a local file using its associated default Windows application without cloud transmission."""
        path, err = self.resolver.resolve_path(raw_path)
        if path is None or not path.exists():
            return False, err or f"File not found: '{raw_path}'", {}

        if not path.is_file():
            return False, f"Path '{path}' is a directory, not a file. Use reveal_in_file_explorer instead.", {}

        try:
            os.startfile(str(path))
            return True, f"Opened file '{path.name}' in default Windows application.", {
                "path": str(path),
                "name": path.name,
            }
        except Exception as e:
            return False, f"Failed to open file '{path.name}': {e}", {"error": str(e)}

    def reveal_in_file_explorer(self, raw_path: str) -> tuple[bool, str, dict]:
        """Reveal and select a file or folder in Windows File Explorer."""
        path, err = self.resolver.resolve_path(raw_path)
        if path is None or not path.exists():
            return False, err or f"Path not found: '{raw_path}'", {}

        try:
            if path.is_file():
                subprocess.Popen(["explorer.exe", f"/select,{str(path)}"])
            else:
                subprocess.Popen(["explorer.exe", str(path)])
            return True, f"Revealed '{path.name}' in File Explorer.", {"path": str(path)}
        except Exception as e:
            return False, f"Failed to reveal in Explorer: {e}", {"error": str(e)}

    def create_folder(self, parent_dir: str, folder_name: str) -> tuple[bool, str, dict]:
        """Create a new folder inside an allowlisted parent directory and verify creation."""
        clean_name = folder_name.strip()
        if not clean_name or any(c in clean_name for c in '<>:"/\\|?*'):
            return False, f"Invalid folder name '{folder_name}'.", {}

        parent_path, err = self.resolver.resolve_path(parent_dir)
        if parent_path is None or not parent_path.exists():
            return False, err or f"Parent directory '{parent_dir}' does not exist.", {}

        new_folder = parent_path / clean_name
        if new_folder.exists():
            return False, f"Folder '{clean_name}' already exists in '{parent_path}'.", {"path": str(new_folder)}

        try:
            new_folder.mkdir(parents=False, exist_ok=False)
            is_verified = new_folder.exists() and new_folder.is_dir()
            return True, f"Created folder '{clean_name}' in '{parent_path.name}'.", {
                "path": str(new_folder),
                "verified": is_verified,
            }
        except Exception as e:
            return False, f"Failed to create folder: {e}", {"error": str(e)}

    def rename_file_or_folder(self, source_path: str, new_name: str) -> tuple[bool, str, dict]:
        """Rename a file or folder safely without silent overwrite and verify."""
        clean_name = new_name.strip()
        if not clean_name or any(c in clean_name for c in '<>:"/\\|?*'):
            return False, f"Invalid new name '{new_name}'.", {}

        src, err = self.resolver.resolve_path(source_path)
        if src is None or not src.exists():
            return False, err or f"Source path '{source_path}' does not exist.", {}

        dst = src.parent / clean_name
        if dst.exists():
            return False, f"Destination '{dst.name}' already exists. Silent overwrite is prohibited.", {}

        try:
            src.rename(dst)
            is_verified = dst.exists() and not src.exists()
            return True, f"Renamed '{src.name}' to '{dst.name}'.", {
                "old_path": str(src),
                "new_path": str(dst),
                "verified": is_verified,
            }
        except Exception as e:
            return False, f"Failed to rename: {e}", {"error": str(e)}

    def move_file_or_folder(self, source_path: str, destination_dir: str) -> tuple[bool, str, dict]:
        """Move a file or folder to a target directory safely without silent overwrite and verify."""
        src, err_src = self.resolver.resolve_path(source_path)
        if src is None or not src.exists():
            return False, err_src or f"Source path '{source_path}' does not exist.", {}

        dst_dir, err_dst = self.resolver.resolve_path(destination_dir)
        if dst_dir is None or not dst_dir.exists() or not dst_dir.is_dir():
            return False, err_dst or f"Destination directory '{destination_dir}' does not exist.", {}

        target_dst = dst_dir / src.name
        if target_dst.exists():
            return False, f"Target '{target_dst.name}' already exists in destination. Silent overwrite is prohibited.", {}

        try:
            shutil.move(str(src), str(target_dst))
            is_verified = target_dst.exists() and not src.exists()
            return True, f"Moved '{src.name}' to '{dst_dir.name}'.", {
                "old_path": str(src),
                "new_path": str(target_dst),
                "verified": is_verified,
            }
        except Exception as e:
            return False, f"Failed to move: {e}", {"error": str(e)}
