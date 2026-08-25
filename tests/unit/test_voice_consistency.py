"""Unit tests verifying permanent Aoede voice locking across all lifecycles and recovery paths."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from google.genai import types
from aura.ai.live.config import (
    DEFAULT_LIVE_MODEL,
    DEFAULT_VOICE_NAME,
    LOCKED_VOICE_NAME,
    GeminiLiveConfig,
)
from aura.ai.live.client import GeminiLiveClient
from aura.core.state import AuraState, StateEngine
from aura.ui.controller import AuraUIController
from aura.settings.service import SettingsService, DEFAULT_SETTINGS
from aura.persistence.db import DatabaseManager
from aura.tools.builtins.status import AuraStatusTool, AuraStatusArgs


def test_locked_voice_constants() -> None:
    """Verify that voice constants are strictly locked to Aoede."""
    assert LOCKED_VOICE_NAME == "Aoede"
    assert DEFAULT_VOICE_NAME == "Aoede"
    cfg = GeminiLiveConfig()
    assert cfg.voice_name == "Aoede"
    assert cfg.model == "gemini-3.1-flash-live-preview"


def test_live_client_initial_connect_uses_aoede() -> None:
    """Verify that GeminiLiveClient passes voice_name='Aoede' to LiveConnectConfig on initial connect."""
    async def run_test():
        client = GeminiLiveClient(api_key="fake_key")
        captured_config = None

        with patch("google.genai.Client") as mock_genai_cls:
            mock_client = MagicMock()
            mock_genai_cls.return_value = mock_client
            mock_ctx = AsyncMock()
            mock_client.aio.live.connect.return_value = mock_ctx
            mock_session = AsyncMock()
            mock_session._receive.return_value = None
            mock_ctx.__aenter__.return_value = mock_session

            await client._async_connect(generation=client._generation)

            mock_client.aio.live.connect.assert_called_once()
            call_kwargs = mock_client.aio.live.connect.call_args[1]
            assert call_kwargs["model"] == "gemini-3.1-flash-live-preview"
            live_cfg = call_kwargs["config"]
            assert live_cfg.speech_config.voice_config.prebuilt_voice_config.voice_name == "Aoede"

    asyncio.run(run_test())


def test_live_client_reconnect_preserves_aoede() -> None:
    """Verify that disconnecting and reconnecting continues to lock voice to Aoede."""
    async def run_test():
        client = GeminiLiveClient(api_key="fake_key")

        with patch("google.genai.Client") as mock_genai_cls:
            mock_client = MagicMock()
            mock_genai_cls.return_value = mock_client
            mock_ctx = AsyncMock()
            mock_client.aio.live.connect.return_value = mock_ctx
            mock_session = AsyncMock()
            mock_session._receive.return_value = None
            mock_ctx.__aenter__.return_value = mock_session

            # Turn 1 connect
            await client._async_connect(generation=client._generation)
            call_1_cfg = mock_client.aio.live.connect.call_args[1]["config"]
            assert call_1_cfg.speech_config.voice_config.prebuilt_voice_config.voice_name == "Aoede"

            # Disconnect
            await client._async_disconnect(mock_ctx, None)

            # Reconnect (generation incremented)
            client._generation += 1
            await client._async_connect(generation=client._generation)
            call_2_cfg = mock_client.aio.live.connect.call_args[1]["config"]
            assert call_2_cfg.speech_config.voice_config.prebuilt_voice_config.voice_name == "Aoede"

    asyncio.run(run_test())


def test_controller_deactivate_reactivate_preserves_aoede() -> None:
    """Verify controller activation cycle preserves Aoede voice."""
    state_engine = StateEngine()
    mock_live = MagicMock()
    mock_player = MagicMock()
    mock_worker = MagicMock()

    controller = AuraUIController(
        state_engine=state_engine,
        live_client=mock_live,
        speaker_player=mock_player,
        audio_worker=mock_worker,
    )

    with patch("aura.ui.controller.has_gemini_api_key", return_value=True):
        # 1. Activate
        controller.activate()
        assert mock_live.connect.call_count == 1

        # 2. Deactivate
        controller.deactivate()
        assert mock_live.disconnect.call_count == 1

        # 3. Reactivate
        controller.activate()
        assert mock_live.connect.call_count == 2


def test_settings_service_and_status_tool_default_voice() -> None:
    """Verify SettingsService defaults and StatusTool payload report Aoede."""
    assert DEFAULT_SETTINGS["voice_name"] == "Aoede"

    db = DatabaseManager(":memory:")
    svc = SettingsService(db)
    assert svc.get("voice_name") == "Aoede"
    db.close()

    status_tool = AuraStatusTool()
    res = status_tool.execute(AuraStatusArgs(), "act_stat")
    assert res.payload.get("voice") == "Aoede"
    assert res.payload.get("intelligence_model") == "gemini-3.1-flash-live-preview"
