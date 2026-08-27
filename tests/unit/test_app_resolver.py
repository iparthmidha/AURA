"""Unit tests for Windows AppResolver."""

import pytest
from aura.windows.resolver import AppResolver


def test_app_resolver_exact_alias():
    resolver = AppResolver()
    app, err, candidates = resolver.resolve("notepad")
    assert err is None
    assert app is not None
    assert app.name == "Notepad"
    assert app.command == "notepad.exe"


def test_app_resolver_case_insensitive_and_whitespace():
    resolver = AppResolver()
    app, err, candidates = resolver.resolve("  GoOgLe ChRoMe  ")
    assert err is None
    assert app is not None
    assert app.name == "Google Chrome"


def test_app_resolver_calculator_alias():
    resolver = AppResolver()
    app, err, _ = resolver.resolve("calc")
    assert err is None
    assert app is not None
    assert app.name == "Calculator"


def test_app_resolver_blocks_arbitrary_paths():
    resolver = AppResolver()
    # Test path injection attempt
    app, err, _ = resolver.resolve("C:\\Windows\\System32\\cmd.exe")
    assert app is None
    assert "Direct path or shell character sequence" in err


def test_app_resolver_blocks_shell_injections():
    resolver = AppResolver()
    for dangerous in ["notepad; whoami", "calc && calc", "notepad | calc", "calc`whoami`", "calc$var"]:
        app, err, _ = resolver.resolve(dangerous)
        assert app is None
        assert "Direct path or shell character sequence" in err


def test_app_resolver_empty_name():
    resolver = AppResolver()
    app, err, _ = resolver.resolve("")
    assert app is None
    assert "cannot be empty" in err


def test_app_resolver_unknown_application():
    resolver = AppResolver()
    app, err, candidates = resolver.resolve("nonexistent_fake_app_xyz")
    assert app is None
    assert "Unknown application" in err
    assert len(candidates) > 0


def test_app_resolver_extended_apps():
    resolver = AppResolver()
    for name, expected in [("word", "Microsoft Word"), ("excel", "Microsoft Excel"), ("spotify", "Spotify"), ("discord", "Discord"), ("slack", "Slack")]:
        app, err, _ = resolver.resolve(name)
        assert err is None
        assert app is not None
        assert app.name == expected
