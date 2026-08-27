"""Unit tests for PathResolver."""

from pathlib import Path
import pytest
from aura.fs.resolver import PathResolver


def test_path_resolver_known_scopes():
    resolver = PathResolver()
    assert resolver.resolve_scope("downloads").name == "Downloads"
    assert resolver.resolve_scope("desktop").name == "Desktop"
    assert resolver.resolve_scope("documents").name == "Documents"


def test_path_resolver_relative_path():
    resolver = PathResolver()
    path, err = resolver.resolve_path("report.pdf", default_scope="downloads")
    assert err is None
    assert path is not None
    assert path.name == "report.pdf"
    assert "Downloads" in str(path)


def test_path_resolver_blocks_path_traversal():
    resolver = PathResolver()
    path, err = resolver.resolve_path("../../Windows/System32/calc.exe")
    assert path is None
    assert "Directory traversal ('..') is strictly prohibited." in err


def test_path_resolver_blocks_windows_system_paths():
    resolver = PathResolver()
    path, err = resolver.resolve_path("C:\\Windows\\System32\\drivers\\etc\\hosts")
    assert path is None
    assert "blocked for security" in err


def test_path_resolver_blocks_ssh_keys():
    resolver = PathResolver()
    ssh_path = str(Path.home() / ".ssh" / "id_rsa")
    path, err = resolver.resolve_path(ssh_path)
    assert path is None
    assert "blocked for security" in err


def test_path_resolver_empty_path():
    resolver = PathResolver()
    path, err = resolver.resolve_path("   ")
    assert path is None
    assert "cannot be empty" in err


def test_path_resolver_quoted_path():
    resolver = PathResolver()
    path, err = resolver.resolve_path('"report.pdf"', default_scope="downloads")
    assert err is None
    assert path is not None
    assert path.name == "report.pdf"
