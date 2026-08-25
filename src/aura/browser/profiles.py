"""Safe discovery, mapping, and persistence of Google Chrome user profiles from local metadata."""

from dataclasses import dataclass
import json
import logging
import os
from pathlib import Path
import re
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ChromeProfileInfo:
    """Sanitized metadata for a discovered Google Chrome profile."""

    dir_name: str  # e.g. "Default", "Profile 1", "Profile 2"
    display_name: str  # e.g. "Parth Midha", "infinity", "sggscc.ac.in"
    user_name: str  # e.g. "parthmidha2007@gmail.com", "infinity@sggscc.ac.in"
    gaia_name: str  # e.g. "Parth Midha", "Infinity SGGSCC"
    shortcut_name: str  # e.g. "Parth Midha", "Infinity"

    @property
    def canonical_tags(self) -> list[str]:
        """Generate search tags for matching user queries."""
        tags = set()
        for field in (self.display_name, self.user_name, self.gaia_name, self.shortcut_name, self.dir_name):
            if field:
                clean = field.strip().lower()
                tags.add(clean)
                # Add email prefix if applicable
                if "@" in clean:
                    prefix = clean.split("@")[0]
                    tags.add(prefix)
                    domain = clean.split("@")[1]
                    tags.add(domain)
        return list(tags)


class ChromeProfileManager:
    """Discovers and resolves local Google Chrome profiles without inspecting private history or tokens."""

    DEFAULT_CANONICAL_PROFILES = {
        "personal": "Profile 2",
        "infinity": "Default",
        "college": "Profile 1",
    }

    def __init__(self, local_state_path: Optional[str] = None) -> None:
        if local_state_path:
            self._local_state_path = Path(local_state_path)
        else:
            local_appdata = os.environ.get("LOCALAPPDATA", "")
            self._local_state_path = (
                Path(local_appdata) / "Google" / "Chrome" / "User Data" / "Local State"
                if local_appdata
                else None
            )
        self._profiles_cache: dict[str, ChromeProfileInfo] = {}
        self._canonical_mapping: dict[str, str] = dict(self.DEFAULT_CANONICAL_PROFILES)
        self.discover_profiles()

    def discover_profiles(self) -> dict[str, ChromeProfileInfo]:
        """Safely parse Chrome's Local State JSON to discover profiles.

        Privacy Boundary:
        Inspects strictly `profile.info_cache` metadata (names and emails).
        Never accesses History, Cookies, Passwords, Login Data, or Session Storage.
        """
        if not self._local_state_path or not self._local_state_path.exists():
            logger.debug("Chrome Local State file not found at %s", self._local_state_path)
            return self._profiles_cache

        try:
            with open(self._local_state_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            info_cache = data.get("profile", {}).get("info_cache", {})
            discovered: dict[str, ChromeProfileInfo] = {}

            for dir_name, meta in info_cache.items():
                if not isinstance(meta, dict):
                    continue
                # Sanitize directory name against path traversal injection
                if not re.match(r"^[A-Za-z0-9 _-]+$", dir_name):
                    continue

                profile_info = ChromeProfileInfo(
                    dir_name=dir_name,
                    display_name=str(meta.get("name", "")),
                    user_name=str(meta.get("user_name", "")),
                    gaia_name=str(meta.get("gaia_name", "")),
                    shortcut_name=str(meta.get("shortcut_name", "")),
                )
                discovered[dir_name] = profile_info

            self._profiles_cache = discovered
            self._infer_canonical_mappings()
            return self._profiles_cache

        except Exception as e:
            logger.warning("Failed to discover Chrome profiles from Local State: %s", e)
            return self._profiles_cache

    def _infer_canonical_mappings(self) -> None:
        """Infer canonical keys ('personal', 'infinity', 'college') from discovered profiles."""
        for dir_name, p in self._profiles_cache.items():
            tags = p.canonical_tags

            # Match Infinity
            if any("infinity" in t for t in tags):
                self._canonical_mapping["infinity"] = dir_name

            # Match College / SGGSCC
            elif any("sggscc" in t or "college" in t for t in tags):
                self._canonical_mapping["college"] = dir_name

            # Match Personal (parthmidha2007@gmail.com / personal / parth)
            elif any("parthmidha2007" in t or "gmail" in t or "parth midha" in t for t in tags):
                self._canonical_mapping["personal"] = dir_name

    def list_profiles(self) -> list[dict]:
        """Return list of discovered profiles for inspection or settings."""
        result = []
        for dir_name, p in self._profiles_cache.items():
            result.append({
                "dir_name": p.dir_name,
                "display_name": p.display_name,
                "user_name": p.user_name,
                "shortcut_name": p.shortcut_name,
            })
        return result

    def get_canonical_mappings(self) -> dict[str, str]:
        """Return current canonical alias to directory mappings."""
        return dict(self._canonical_mapping)

    def set_canonical_mapping(self, alias: str, dir_name: str) -> bool:
        """Set or override a canonical mapping if valid."""
        clean_alias = alias.strip().lower()
        if not clean_alias:
            return False

        # Validate that target directory exists in discovered cache or passes safe regex
        if self._profiles_cache and dir_name not in self._profiles_cache:
            if not re.match(r"^[A-Za-z0-9 _-]+$", dir_name):
                return False

        self._canonical_mapping[clean_alias] = dir_name
        return True

    def resolve_profile_dir(self, profile_query: Optional[str] = None) -> tuple[str, str]:
        """Resolve a human query (e.g. 'personal', 'Infinity', 'College', 'Profile 2') to (dir_name, canonical_name).

        Defaults to ('Profile 2', 'personal') if no query is given.
        Rejects arbitrary directory traversal or injection attempts.
        """
        if not profile_query or not profile_query.strip():
            default_dir = self._canonical_mapping.get("personal", "Profile 2")
            return default_dir, "personal"

        query = profile_query.strip().lower()

        # Direct canonical mapping match
        if query in self._canonical_mapping:
            return self._canonical_mapping[query], query

        # Synonyms / Multi-lingual terms
        if query in ("default", "main", "parth", "me", "home", "apna"):
            return self._canonical_mapping.get("personal", "Profile 2"), "personal"
        if query in ("work", "office", "sggscc", "university", "padhai"):
            return self._canonical_mapping.get("college", "Profile 1"), "college"
        if query in ("inf", "infinity chrome"):
            return self._canonical_mapping.get("infinity", "Default"), "infinity"

        # Check if direct directory name provided (e.g. "Default", "Profile 1", "Profile 2")
        for dir_name in self._profiles_cache:
            if dir_name.lower() == query:
                # Find matching canonical name if any
                canonical = next((k for k, v in self._canonical_mapping.items() if v == dir_name), dir_name)
                return dir_name, canonical

        # Substring / Tag matching in discovered profiles
        for dir_name, p in self._profiles_cache.items():
            if any(query in t for t in p.canonical_tags):
                canonical = next((k for k, v in self._canonical_mapping.items() if v == dir_name), dir_name)
                return dir_name, canonical

        # Safety Fallback: reject path injection characters like .. or /
        if not re.match(r"^[A-Za-z0-9 _-]+$", profile_query):
            logger.warning("Rejected suspicious profile name: %s", profile_query)
            return self._canonical_mapping.get("personal", "Profile 2"), "personal"

        # If safe string but unmapped, default to personal
        return self._canonical_mapping.get("personal", "Profile 2"), "personal"
