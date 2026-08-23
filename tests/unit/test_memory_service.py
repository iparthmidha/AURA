"""Unit tests for MemoryService: structured storage, retrieval, deduplication, and safety."""

import pytest
from aura.persistence.db import DatabaseManager
from aura.settings.service import SettingsService
from aura.memory.service import MemoryService, check_is_sensitive


def test_memory_remember_and_recall():
    """Verify structured memory creation and keyword recall."""
    db = DatabaseManager(":memory:")
    svc = MemoryService(db)

    svc.remember(
        topic="explanation_style",
        value="Prefers concise bullet points and direct summaries",
        category="PREFERENCE",
    )
    svc.remember(
        topic="favorite_browser",
        value="Google Chrome",
        category="PREFERENCE",
    )
    svc.remember(
        topic="project_stack",
        value="AURA is built on Windows 11 with PySide6 and Gemini Live",
        category="PROJECT",
    )

    # Search for explanation preference
    results = svc.recall(query="style of explanation")
    assert len(results) >= 1
    assert results[0]["topic"] == "explanation_style"
    assert "concise" in results[0]["value"]

    # Search for project details
    proj_results = svc.recall(query="AURA project tech stack", category="PROJECT")
    assert len(proj_results) == 1
    assert proj_results[0]["topic"] == "project_stack"

    db.close()


def test_memory_deduplication():
    """Verify saving the same category and topic updates the existing record rather than creating a duplicate."""
    db = DatabaseManager(":memory:")
    svc = MemoryService(db)

    rec1 = svc.remember(
        topic="preferred_ide",
        value="VS Code",
        category="PREFERENCE",
    )
    rec2 = svc.remember(
        topic="preferred_ide",
        value="Antigravity IDE",
        category="PREFERENCE",
    )

    assert rec1["id"] == rec2["id"]
    assert rec2["value"] == "Antigravity IDE"

    all_mems = svc.list_memories(category="PREFERENCE")
    assert len(all_mems) == 1
    assert all_mems[0]["value"] == "Antigravity IDE"

    db.close()


def test_memory_forget_and_clear_all():
    """Verify soft-deletion and bulk clear of memories."""
    db = DatabaseManager(":memory:")
    svc = MemoryService(db)

    m1 = svc.remember(topic="fact_1", value="value 1", category="FACT")
    m2 = svc.remember(topic="fact_2", value="value 2", category="FACT")

    assert len(svc.list_memories()) == 2

    # Forget individual
    success = svc.forget(m1["id"])
    assert success is True
    assert len(svc.list_memories()) == 1
    assert svc.get_memory(m1["id"]) is None

    # Clear all
    svc.remember(topic="fact_3", value="value 3", category="FACT")
    count = svc.clear_all()
    assert count == 2
    assert len(svc.list_memories()) == 0

    db.close()


def test_memory_secret_rejection():
    """Verify passwords, API keys, tokens, and payment card details are strictly rejected."""
    db = DatabaseManager(":memory:")
    svc = MemoryService(db)

    sensitive_examples = [
        ("my_password", "My password is hunter2"),
        ("api_key", "sk-1234567890abcdef1234567890"),
        ("auth_token", "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.token"),
        ("card_info", "My credit card is 4111 2222 3333 4444"),
        ("otp_code", "Verification code is 849201"),
        ("private_key", "-----BEGIN RSA PRIVATE KEY-----"),
    ]

    for topic, val in sensitive_examples:
        assert check_is_sensitive(f"{topic} {val}") is True
        with pytest.raises(ValueError, match="refuses to store"):
            svc.remember(topic=topic, value=val)

    db.close()


def test_memory_disabled_master_toggle():
    """Verify when memory is disabled in settings, writes raise and reads return empty."""
    db = DatabaseManager(":memory:")
    settings = SettingsService(db)
    settings.set("memory_enabled", False)
    svc = MemoryService(db, settings_service=settings)

    with pytest.raises(PermissionError, match="disabled"):
        svc.remember(topic="t", value="v")

    assert svc.recall("anything") == []
    assert svc.list_memories() == []

    db.close()
