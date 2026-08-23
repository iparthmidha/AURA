"""Secure credentials management using Windows Credential Manager via keyring."""

import os
from typing import Optional
import keyring


SERVICE_NAME = "AURA"
CREDENTIAL_GEMINI_KEY = "gemini_api_key"


def get_gemini_api_key() -> Optional[str]:
    """Retrieve Gemini API key from Windows Credential Manager or local process environment."""
    # 1. Prefer Windows Credential Manager
    try:
        key = keyring.get_password(SERVICE_NAME, CREDENTIAL_GEMINI_KEY)
        if key and key.strip():
            return key.strip()
    except Exception as e:
        print(f"[AURA Credentials] Warning accessing Windows Credential Manager: {e}")

    # 2. Fall back to process-local GEMINI_API_KEY environment variable if present
    env_key = os.environ.get("GEMINI_API_KEY")
    if env_key and env_key.strip():
        return env_key.strip()

    return None


def set_gemini_api_key(key: str) -> None:
    """Save Gemini API key securely in Windows Credential Manager."""
    clean_key = key.strip()
    if not clean_key:
        raise ValueError("Cannot save empty API key")

    keyring.set_password(SERVICE_NAME, CREDENTIAL_GEMINI_KEY, clean_key)


def delete_gemini_api_key() -> None:
    """Delete Gemini API key from Windows Credential Manager."""
    try:
        keyring.delete_password(SERVICE_NAME, CREDENTIAL_GEMINI_KEY)
    except Exception:
        pass


def has_gemini_api_key() -> bool:
    """Return True if Gemini API key exists and is non-empty."""
    return get_gemini_api_key() is not None
