"""CLI tool to configure and save Gemini API key in Windows Credential Manager."""

import getpass
import sys

from aura.stt.credentials import get_gemini_api_key, has_gemini_api_key, set_gemini_api_key


def main() -> int:
    """Prompt user and store Gemini API key securely."""
    print("=" * 65)
    print("         AURA — CONFIGURE GEMINI CLOUD SPEECH-TO-TEXT")
    print("=" * 65)

    if has_gemini_api_key():
        print("[Status] A Gemini API key is currently configured in Windows Credential Manager.")
        overwrite = input("Do you want to update it? (y/N): ").strip().lower()
        if overwrite not in ("y", "yes"):
            print("Configuration unchanged.")
            return 0

    print("\nEnter your Gemini API key below. Input will NOT be displayed on screen.")
    try:
        key = getpass.getpass("Gemini API key: ")
    except (EOFError, KeyboardInterrupt):
        print("\nConfiguration cancelled.")
        return 1

    clean_key = key.strip()
    if not clean_key:
        print("[Error] API key cannot be empty.")
        return 1

    try:
        set_gemini_api_key(clean_key)
        print("\n[Success] Gemini API key saved securely in Windows Credential Manager.")
        print("Service: AURA | Credential: gemini_api_key")
        return 0
    except Exception as e:
        print(f"\n[Error] Failed to store API key in Windows Credential Manager: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
