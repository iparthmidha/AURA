"""Unit tests for safe Chrome profile discovery and canonical profile mapping."""

import json
from pathlib import Path
import pytest

from aura.browser.profiles import ChromeProfileManager, ChromeProfileInfo


@pytest.fixture
def mock_local_state_file(tmp_path: Path) -> Path:
    """Create a temporary mock Chrome Local State JSON file."""
    data = {
        "profile": {
            "info_cache": {
                "Default": {
                    "name": "infinity",
                    "user_name": "infinity@sggscc.ac.in",
                    "gaia_name": "Infinity SGGSCC",
                    "shortcut_name": "Infinity",
                },
                "Profile 1": {
                    "name": "sggscc.ac.in",
                    "user_name": "parth.254012@sggscc.ac.in",
                    "gaia_name": "Parth Midha 254012",
                    "shortcut_name": "Parth Midha (sggscc.ac.in)",
                },
                "Profile 2": {
                    "name": "Parth Midha",
                    "user_name": "parthmidha2007@gmail.com",
                    "gaia_name": "Parth Midha",
                    "shortcut_name": "Parth Midha",
                },
            }
        }
    }
    file_path = tmp_path / "Local State"
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return file_path


def test_discover_profiles_from_mock_local_state(mock_local_state_file: Path) -> None:
    """Test discovering all three profiles from Local State."""
    manager = ChromeProfileManager(local_state_path=str(mock_local_state_file))
    profiles = manager.discover_profiles()

    assert len(profiles) == 3
    assert "Default" in profiles
    assert "Profile 1" in profiles
    assert "Profile 2" in profiles

    assert profiles["Default"].user_name == "infinity@sggscc.ac.in"
    assert profiles["Profile 1"].display_name == "sggscc.ac.in"
    assert profiles["Profile 2"].user_name == "parthmidha2007@gmail.com"


def test_canonical_mappings_inference(mock_local_state_file: Path) -> None:
    """Test that canonical keys ('personal', 'infinity', 'college') are correctly inferred."""
    manager = ChromeProfileManager(local_state_path=str(mock_local_state_file))
    mappings = manager.get_canonical_mappings()

    assert mappings["personal"] == "Profile 2"
    assert mappings["infinity"] == "Default"
    assert mappings["college"] == "Profile 1"


def test_resolve_profile_dir_queries(mock_local_state_file: Path) -> None:
    """Test resolving human-friendly queries to exact directory names."""
    manager = ChromeProfileManager(local_state_path=str(mock_local_state_file))

    # None or empty -> default Personal (Profile 2)
    dir_name, canon = manager.resolve_profile_dir(None)
    assert dir_name == "Profile 2"
    assert canon == "personal"

    dir_name, canon = manager.resolve_profile_dir("")
    assert dir_name == "Profile 2"

    # Explicit Personal
    dir_name, canon = manager.resolve_profile_dir("personal")
    assert dir_name == "Profile 2"
    assert canon == "personal"

    dir_name, canon = manager.resolve_profile_dir("parth")
    assert dir_name == "Profile 2"

    # Explicit Infinity
    dir_name, canon = manager.resolve_profile_dir("infinity")
    assert dir_name == "Default"
    assert canon == "infinity"

    # Explicit College / SGGSCC / Work
    dir_name, canon = manager.resolve_profile_dir("college")
    assert dir_name == "Profile 1"
    assert canon == "college"

    dir_name, canon = manager.resolve_profile_dir("sggscc")
    assert dir_name == "Profile 1"

    dir_name, canon = manager.resolve_profile_dir("work")
    assert dir_name == "Profile 1"


def test_anti_injection_protection(mock_local_state_file: Path) -> None:
    """Test that path traversal and malicious characters are rejected."""
    manager = ChromeProfileManager(local_state_path=str(mock_local_state_file))

    # Path traversal attempt
    dir_name, canon = manager.resolve_profile_dir("../../Windows/System32")
    assert dir_name == "Profile 2"  # Safe default fallback

    # Flag injection attempt
    dir_name, canon = manager.resolve_profile_dir('--disable-web-security')
    assert dir_name == "Profile 2"


def test_live_system_profile_discovery() -> None:
    """Verify live Chrome profile discovery on the user's real Windows environment."""
    manager = ChromeProfileManager()
    profiles = manager.discover_profiles()

    if profiles:
        assert "Profile 2" in profiles or "Default" in profiles
        mappings = manager.get_canonical_mappings()
        assert "personal" in mappings
        assert "infinity" in mappings
        assert "college" in mappings
