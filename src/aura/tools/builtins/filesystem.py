"""Tool definitions for sandboxed safe filesystem queries and operations."""

from typing import Optional
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.fs.ops import FileSystemManager


class FindFilesArgs(BaseModel):
    query: str = Field(default="", description="Search query string or filename substring")
    location_scope: str = Field(
        default="downloads",
        description="User folder scope to search: 'Downloads', 'Desktop', 'Documents', 'Pictures', 'Videos', 'Music'",
    )
    extension: Optional[str] = Field(default=None, description="Optional file extension filter (e.g. 'pdf', 'docx', 'png')")
    max_results: int = Field(default=10, ge=1, le=50, description="Maximum number of search results to return")


class FindFilesTool(BaseTool):
    """Search for files in user folders by name or extension."""

    def __init__(self, manager: Optional[FileSystemManager] = None) -> None:
        super().__init__(
            name="find_files",
            description="Search for files in user folders (Downloads, Desktop, Documents, etc.) by name or extension.",
            args_model=FindFilesArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or FileSystemManager()

    def execute(self, args: FindFilesArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.find_files(
            query=args.query,
            location_scope=args.location_scope,
            extension=args.extension,
            max_results=args.max_results,
        )
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "FIND_FILES_FAILED",
            error_message=None if success else msg,
        )


class GetFileInfoArgs(BaseModel):
    path: str = Field(description="Relative or absolute path to the file/folder to inspect")


class GetFileInfoTool(BaseTool):
    """Inspect safe metadata (size, modification date, type) for a local file."""

    def __init__(self, manager: Optional[FileSystemManager] = None) -> None:
        super().__init__(
            name="get_file_info",
            description="Get metadata (size, dates, type) for a local file without reading its contents.",
            args_model=GetFileInfoArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or FileSystemManager()

    def execute(self, args: GetFileInfoArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.get_file_info(args.path)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "GET_FILE_INFO_FAILED",
            error_message=None if success else msg,
        )


class OpenFileArgs(BaseModel):
    path: str = Field(description="Relative or absolute path to the file to open with default application")


class OpenFileTool(BaseTool):
    """Open a local file in its associated Windows application."""

    def __init__(self, manager: Optional[FileSystemManager] = None) -> None:
        super().__init__(
            name="open_file",
            description="Open a local file using its default Windows application (e.g. PDF in viewer, image in Photos).",
            args_model=OpenFileArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or FileSystemManager()

    def execute(self, args: OpenFileArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.open_file(args.path)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "OPEN_FILE_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: OpenFileArgs) -> str:
        return f"Open file '{args.path}'"


class RevealInExplorerArgs(BaseModel):
    path: str = Field(description="Relative or absolute path to reveal in Windows File Explorer")


class RevealInExplorerTool(BaseTool):
    """Reveal and highlight a file or folder in Windows File Explorer."""

    def __init__(self, manager: Optional[FileSystemManager] = None) -> None:
        super().__init__(
            name="reveal_in_file_explorer",
            description="Open Windows File Explorer and highlight/select the target file or folder.",
            args_model=RevealInExplorerArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or FileSystemManager()

    def execute(self, args: RevealInExplorerArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.reveal_in_file_explorer(args.path)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=payload,
            error_code=None if success else "REVEAL_EXPLORER_FAILED",
            error_message=None if success else msg,
        )


class CreateFolderArgs(BaseModel):
    parent_dir: str = Field(description="Parent folder path (e.g. 'Documents', 'Desktop', 'Downloads')")
    folder_name: str = Field(description="Name of the new folder to create")


class CreateFolderTool(BaseTool):
    """Create a new directory inside an allowlisted parent folder."""

    def __init__(self, manager: Optional[FileSystemManager] = None) -> None:
        super().__init__(
            name="create_folder",
            description="Create a new folder inside an allowlisted user directory.",
            args_model=CreateFolderArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=True,
        )
        self.manager = manager or FileSystemManager()

    def execute(self, args: CreateFolderArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.create_folder(args.parent_dir, args.folder_name)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "CREATE_FOLDER_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: CreateFolderArgs) -> str:
        return f"Create folder '{args.folder_name}' in '{args.parent_dir}'"


class RenameFileOrFolderArgs(BaseModel):
    source_path: str = Field(description="Path to the file or folder to rename")
    new_name: str = Field(description="New name for the file or folder")


class RenameFileOrFolderTool(BaseTool):
    """Rename a file or folder safely without silent overwrite (mandates confirmation)."""

    def __init__(self, manager: Optional[FileSystemManager] = None) -> None:
        super().__init__(
            name="rename_file_or_folder",
            description="Rename an existing file or folder in user directories.",
            args_model=RenameFileOrFolderArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
            requires_unlocked=True,
        )
        self.manager = manager or FileSystemManager()

    def execute(self, args: RenameFileOrFolderArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.rename_file_or_folder(args.source_path, args.new_name)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "RENAME_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: RenameFileOrFolderArgs) -> str:
        return f"Rename '{args.source_path}' to '{args.new_name}'"


class MoveFileOrFolderArgs(BaseModel):
    source_path: str = Field(description="Path to the file or folder to move")
    destination_dir: str = Field(description="Destination directory path (e.g. 'Documents', 'Desktop')")


class MoveFileOrFolderTool(BaseTool):
    """Move a file or folder safely to another directory (mandates confirmation)."""

    def __init__(self, manager: Optional[FileSystemManager] = None) -> None:
        super().__init__(
            name="move_file_or_folder",
            description="Move an existing file or folder to another directory.",
            args_model=MoveFileOrFolderArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.CONFIRMATION_REQUIRED,
            requires_unlocked=True,
        )
        self.manager = manager or FileSystemManager()

    def execute(self, args: MoveFileOrFolderArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.move_file_or_folder(args.source_path, args.destination_dir)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "MOVE_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: MoveFileOrFolderArgs) -> str:
        return f"Move '{args.source_path}' to '{args.destination_dir}'"
