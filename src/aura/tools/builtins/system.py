"""Tool definitions for Windows master volume inspection, level adjustment, and muting."""

from typing import Optional
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.windows.system import SystemAudioManager


class GetVolumeArgs(BaseModel):
    pass


class GetVolumeTool(BaseTool):
    """Inspect current master audio volume and mute status."""

    def __init__(self, manager: Optional[SystemAudioManager] = None) -> None:
        super().__init__(
            name="get_volume",
            description="Get current master audio volume percentage (0–100) and mute state.",
            args_model=GetVolumeArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.manager = manager or SystemAudioManager()

    def execute(self, args: GetVolumeArgs, action_id: str) -> ToolResult:
        res = self.manager.get_volume()
        success = res.get("success", False)
        if success:
            pct = res.get("volume_percent", 0)
            muted = res.get("muted", False)
            msg = f"Current master volume is {pct}%{' (Muted)' if muted else ''}."
        else:
            msg = f"Failed to get master volume: {res.get('error')}"

        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=success,
            user_message=msg,
            payload=res,
            error_code=None if success else "VOLUME_QUERY_FAILED",
            error_message=None if success else res.get("error"),
        )


class SetVolumeArgs(BaseModel):
    percent: int = Field(ge=0, le=100, description="Volume level from 0 (silent) to 100 (maximum)")


class SetVolumeTool(BaseTool):
    """Set master audio volume level."""

    def __init__(self, manager: Optional[SystemAudioManager] = None) -> None:
        super().__init__(
            name="set_volume",
            description="Set master audio volume to a specific percentage (0 to 100).",
            args_model=SetVolumeArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.manager = manager or SystemAudioManager()

    def execute(self, args: SetVolumeArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.set_volume(args.percent)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "SET_VOLUME_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: SetVolumeArgs) -> str:
        return f"Set volume to {args.percent}%"


class MuteVolumeArgs(BaseModel):
    muted: bool = Field(description="True to mute master audio, False to unmute")


class MuteVolumeTool(BaseTool):
    """Mute or unmute master audio."""

    def __init__(self, manager: Optional[SystemAudioManager] = None) -> None:
        super().__init__(
            name="mute_volume",
            description="Mute (True) or unmute (False) master audio output.",
            args_model=MuteVolumeArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )
        self.manager = manager or SystemAudioManager()

    def execute(self, args: MuteVolumeArgs, action_id: str) -> ToolResult:
        success, msg, payload = self.manager.mute_volume(args.muted)
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=success,
            verified=payload.get("verified", False),
            user_message=msg,
            payload=payload,
            error_code=None if success else "MUTE_VOLUME_FAILED",
            error_message=None if success else msg,
        )

    def get_action_summary(self, args: MuteVolumeArgs) -> str:
        return "Mute audio" if args.muted else "Unmute audio"
