"""Unit tests for system master volume and audio tools."""

from unittest.mock import MagicMock
import pytest
from pydantic import ValidationError

from aura.tools.base import RiskPolicy, ToolCategory
from aura.tools.builtins.system import (
    GetVolumeArgs,
    GetVolumeTool,
    MuteVolumeArgs,
    MuteVolumeTool,
    SetVolumeArgs,
    SetVolumeTool,
)


def test_get_volume_tool():
    mock_mgr = MagicMock()
    mock_mgr.get_volume.return_value = {"success": True, "volume_percent": 65, "muted": False}
    tool = GetVolumeTool(manager=mock_mgr)

    res = tool.execute(GetVolumeArgs(), action_id="act-1")
    assert res.success is True
    assert "65%" in res.user_message


def test_set_volume_tool_valid():
    mock_mgr = MagicMock()
    mock_mgr.set_volume.return_value = (
        True,
        "Set system volume to 40%.",
        {"requested_percent": 40, "actual_percent": 40, "verified": True},
    )
    tool = SetVolumeTool(manager=mock_mgr)

    res = tool.execute(SetVolumeArgs(percent=40), action_id="act-2")
    assert res.success is True
    assert res.verified is True
    mock_mgr.set_volume.assert_called_once_with(40)


def test_set_volume_bounds_validation():
    # Pydantic validation should reject < 0 or > 100
    with pytest.raises(ValidationError):
        SetVolumeArgs(percent=-5)

    with pytest.raises(ValidationError):
        SetVolumeArgs(percent=105)


def test_mute_volume_tool():
    mock_mgr = MagicMock()
    mock_mgr.mute_volume.return_value = (
        True,
        "Muted system audio.",
        {"requested_mute": True, "actual_mute": True, "verified": True},
    )
    tool = MuteVolumeTool(manager=mock_mgr)

    res = tool.execute(MuteVolumeArgs(muted=True), action_id="act-3")
    assert res.success is True
    assert res.verified is True
    mock_mgr.mute_volume.assert_called_once_with(True)
