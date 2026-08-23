"""Unit tests for safe filesystem operations and tools."""

from pathlib import Path
import tempfile
import pytest

from aura.fs.ops import FileSystemManager
from aura.fs.resolver import PathResolver
from aura.tools.base import RiskPolicy, ToolCategory
from aura.tools.builtins.filesystem import (
    CreateFolderArgs,
    CreateFolderTool,
    FindFilesArgs,
    FindFilesTool,
    GetFileInfoArgs,
    GetFileInfoTool,
    MoveFileOrFolderArgs,
    MoveFileOrFolderTool,
    RenameFileOrFolderArgs,
    RenameFileOrFolderTool,
)


@pytest.fixture
def temp_fs():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        # Create test folder structure
        downloads = tmp_path / "Downloads"
        downloads.mkdir()
        (downloads / "document.pdf").write_text("dummy content")
        (downloads / "notes.txt").write_text("hello notes")
        (downloads / "photo.png").write_bytes(b"\x89PNG\r\n\x1a\n")

        resolver = PathResolver()
        resolver.KNOWN_SCOPES["downloads"] = downloads
        resolver.KNOWN_SCOPES["documents"] = tmp_path / "Documents"
        (tmp_path / "Documents").mkdir()

        mgr = FileSystemManager(resolver=resolver)
        yield mgr, downloads, tmp_path


def test_find_files_query(temp_fs):
    mgr, downloads, _ = temp_fs
    tool = FindFilesTool(manager=mgr)

    res = tool.execute(FindFilesArgs(query="doc", location_scope="downloads"), action_id="act-1")
    assert res.success is True
    assert res.payload["count"] == 1
    assert res.payload["matches"][0]["name"] == "document.pdf"


def test_find_files_extension(temp_fs):
    mgr, downloads, _ = temp_fs
    tool = FindFilesTool(manager=mgr)

    res = tool.execute(FindFilesArgs(extension="txt", location_scope="downloads"), action_id="act-2")
    assert res.success is True
    assert res.payload["count"] == 1
    assert res.payload["matches"][0]["name"] == "notes.txt"


def test_get_file_info(temp_fs):
    mgr, downloads, _ = temp_fs
    tool = GetFileInfoTool(manager=mgr)

    res = tool.execute(GetFileInfoArgs(path=str(downloads / "document.pdf")), action_id="act-3")
    assert res.success is True
    assert res.payload["name"] == "document.pdf"
    assert res.payload["is_file"] is True
    assert res.payload["extension"] == "pdf"


def test_create_folder(temp_fs):
    mgr, downloads, _ = temp_fs
    tool = CreateFolderTool(manager=mgr)

    res = tool.execute(CreateFolderArgs(parent_dir=str(downloads), folder_name="NewProject"), action_id="act-4")
    assert res.success is True
    assert res.verified is True
    assert (downloads / "NewProject").exists()
    assert (downloads / "NewProject").is_dir()


def test_rename_file(temp_fs):
    mgr, downloads, _ = temp_fs
    tool = RenameFileOrFolderTool(manager=mgr)
    assert tool.risk_policy == RiskPolicy.CONFIRMATION_REQUIRED

    res = tool.execute(RenameFileOrFolderArgs(source_path=str(downloads / "notes.txt"), new_name="renamed_notes.txt"), action_id="act-5")
    assert res.success is True
    assert (downloads / "renamed_notes.txt").exists()
    assert not (downloads / "notes.txt").exists()


def test_move_file(temp_fs):
    mgr, downloads, tmp_path = temp_fs
    docs = tmp_path / "Documents"
    tool = MoveFileOrFolderTool(manager=mgr)
    assert tool.risk_policy == RiskPolicy.CONFIRMATION_REQUIRED

    res = tool.execute(MoveFileOrFolderArgs(source_path=str(downloads / "photo.png"), destination_dir=str(docs)), action_id="act-6")
    assert res.success is True
    assert (docs / "photo.png").exists()
    assert not (downloads / "photo.png").exists()
