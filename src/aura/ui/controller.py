"""UI Controller bridging Core StateEngine, AudioWorker, GeminiLiveClient, SpeakerPlayer, ToolCoordinator, and Stage 7 Services with QML."""

import json
import logging
from typing import Any, Optional
import numpy as np
from PySide6.QtCore import QObject, Signal, Slot, Property, QTimer
from google.genai import types

from aura.core.state import AuraState, StateEngine
from aura.voice.worker import AudioWorker
from aura.voice.player import SpeakerPlayer
from aura.ai.live.client import GeminiLiveClient
from aura.ai.live.config import GeminiLiveConfig
from aura.stt.credentials import has_gemini_api_key
from aura.stt.provider import STTProvider, STTResult
from aura.tools import create_default_tool_registry, ToolRegistry
from aura.security.permission import PermissionEngine
from aura.security.confirmation import ConfirmationEngine, PendingConfirmation
from aura.tools.coordinator import ToolCoordinator
from aura.tools.audit import AuditSink, InMemoryAuditSink
from aura.persistence.db import DatabaseManager
from aura.persistence.audit import PersistentAuditSink
from aura.settings.service import SettingsService
from aura.memory.service import MemoryService
from aura.reminders.service import ReminderService
from aura.workflow.orchestrator import WorkflowOrchestrator

logger = logging.getLogger(__name__)


class AuraUIController(QObject):
    """QObject controller exposed to QML providing authoritative state, Live voice, tools, and Stage 7 persistence."""

    stateChanged = Signal()
    speechDetectedChanged = Signal()
    statusMessageChanged = Signal()
    latestTranscriptChanged = Signal()
    latestResponseChanged = Signal()
    confirmationPendingChanged = Signal()
    pendingConfirmationInfoChanged = Signal()

    # Stage 7 Signals
    settingsChanged = Signal()
    reminderFired = Signal(str, str, str)
    reminderStateChanged = Signal()

    # Internal Thread-Safe Timer Signals
    _startProcessingTimerSignal = Signal()
    _stopProcessingTimerSignal = Signal()

    def __init__(
        self,
        state_engine: StateEngine,
        live_client: Optional[GeminiLiveClient] = None,
        speaker_player: Optional[SpeakerPlayer] = None,
        audio_worker: Optional[AudioWorker] = None,
        tool_registry: Optional[ToolRegistry] = None,
        permission_engine: Optional[PermissionEngine] = None,
        confirmation_engine: Optional[ConfirmationEngine] = None,
        tool_coordinator: Optional[ToolCoordinator] = None,
        workflow_orchestrator: Optional[WorkflowOrchestrator] = None,
        audit_sink: Optional[AuditSink] = None,
        db_manager: Optional[DatabaseManager] = None,
        settings_service: Optional[SettingsService] = None,
        memory_service: Optional[MemoryService] = None,
        reminder_service: Optional[ReminderService] = None,
        stt_client: Optional[STTProvider] = None,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._state_engine = state_engine
        self._speech_detected: bool = False
        self._status_message: str = "Microphone and system actions isolated"
        self._latest_transcript: str = ""
        self._latest_response: str = ""
        self._stt_client = stt_client

        # Conversational Turn State
        self._model_turn_active: bool = False
        self._server_turn_complete: bool = False

        # Stage 7 Database & Services
        self._db = db_manager or DatabaseManager()
        self._settings = settings_service or SettingsService(db_manager=self._db)
        self._memory = memory_service or MemoryService(db_manager=self._db, settings_service=self._settings)
        self._reminder = reminder_service or ReminderService(
            db_manager=self._db,
            settings_service=self._settings,
            on_reminder_fired=self._on_reminder_fired,
        )
        self._reminder.start()

        # Confirmation Engine
        self._confirmation_engine = confirmation_engine or ConfirmationEngine(
            on_pending_changed=self._on_confirmation_pending_changed
        )

        # Stage 5/7 Audit Sink
        self._audit_sink = audit_sink or PersistentAuditSink(db_manager=self._db)

        # Stage 5/6/7/V2 Tool Framework & Security Components
        self._tool_registry = tool_registry or create_default_tool_registry(
            db_manager=self._db,
            memory_service=self._memory,
            reminder_service=self._reminder,
            confirmation_engine=self._confirmation_engine,
        )
        self._permission_engine = permission_engine or PermissionEngine()

        # V2 Daily-Work Workflow Orchestrator
        self._orchestrator = workflow_orchestrator or WorkflowOrchestrator(
            confirmation_engine=self._confirmation_engine,
            memory_service=self._memory,
        )

        # Confirmation State for UI
        self._confirmation_pending: bool = False
        self._pending_action_id: str = ""
        self._pending_tool_name: str = ""
        self._pending_action_summary: str = ""
        self._pending_action_details: str = ""

        # Stage 7 Reminder UI State
        self._active_reminder_title: str = ""
        self._active_reminder_type: str = ""
        self._has_active_reminder: bool = False

        # Tool Coordinator
        self._tool_coordinator = tool_coordinator or ToolCoordinator(
            registry=self._tool_registry,
            permission_engine=self._permission_engine,
            confirmation_engine=self._confirmation_engine,
            audit_sink=self._audit_sink,
            state_engine=self._state_engine,
            on_execution_started=self._on_tool_started,
            on_execution_finished=self._on_tool_finished,
        )

        # Speaker Player for real-time model audio output
        self._speaker_player = speaker_player or SpeakerPlayer(
            on_playback_started=self._on_speaker_started,
            on_playback_ended=self._on_speaker_ended,
            on_render_frame=self._on_speaker_render_frame,
            on_error=self._on_speaker_error,
        )

        # Audio Worker with real-time streaming and render frame feed
        self._audio_worker = audio_worker or AudioWorker(
            on_speech_started=self._on_worker_speech_started,
            on_speech_ended=self._on_worker_speech_ended,
            on_utterance_complete=self._on_worker_utterance_complete,
            on_audio_chunk=self._on_worker_audio_chunk,
            on_error=self._on_worker_audio_error,
            stream_continuous=True,
        )

        # Gemini Live tools configuration
        function_declarations = self._tool_registry.get_function_declarations()
        live_tools = [types.Tool(function_declarations=function_declarations)] if function_declarations else None

        # Primary Conversational Engine (Gemini Live) with Tool Calling
        self._live_client = live_client or GeminiLiveClient(
            tools=live_tools,
            on_session_ready=self._on_live_session_ready,
            on_input_transcript=self._on_live_input_transcript,
            on_output_transcript=self._on_live_output_transcript,
            on_audio_chunk=self._on_live_audio_chunk,
            on_turn_complete=self._on_live_turn_complete,
            on_interrupted=self._on_live_interrupted,
            on_tool_call=self._on_live_tool_call,
            on_error=self._on_live_error,
            on_close=self._on_live_close,
        )

        # Register state engine listener
        self._state_engine.add_listener(self._on_state_engine_changed)

        # Processing watchdog timer (recovers to LISTENING if server drops turn)
        self._processing_timeout_timer = QTimer(self)
        self._processing_timeout_timer.setSingleShot(True)
        self._processing_timeout_timer.setInterval(15000)  # 15 seconds
        self._processing_timeout_timer.timeout.connect(self._on_processing_timeout)
        self._startProcessingTimerSignal.connect(self._processing_timeout_timer.start)
        self._stopProcessingTimerSignal.connect(self._processing_timeout_timer.stop)

    def _start_processing_timer(self) -> None:
        """Thread-safely start processing watchdog timer via Qt queued signal."""
        self._startProcessingTimerSignal.emit()

    def _stop_processing_timer(self) -> None:
        """Thread-safely stop processing watchdog timer via Qt queued signal."""
        self._stopProcessingTimerSignal.emit()

    # --- QML Properties ---

    @Property(str, notify=stateChanged)
    def currentState(self) -> str:
        """Return the authoritative state name as a string."""
        return self._state_engine.current_state.value

    @Property(bool, notify=stateChanged)
    def isActive(self) -> bool:
        """Return True if AURA is in any active operational state."""
        return self._state_engine.is_active

    @Property(bool, notify=speechDetectedChanged)
    def speechDetected(self) -> bool:
        """Return True if speech activity is currently ongoing."""
        return self._speech_detected

    @Property(str, notify=statusMessageChanged)
    def statusMessage(self) -> str:
        """Return human-readable status message for UI."""
        return self._status_message

    @Property(str, notify=latestTranscriptChanged)
    def latestTranscript(self) -> str:
        """Return the latest recognized speech transcript (ephemeral)."""
        return self._latest_transcript

    @Property(str, notify=latestResponseChanged)
    def latestResponse(self) -> str:
        """Return the latest model response transcript (ephemeral)."""
        return self._latest_response

    @Property(bool, notify=confirmationPendingChanged)
    def confirmationPending(self) -> bool:
        """Return True if an action is currently waiting for physical on-screen user confirmation."""
        return self._confirmation_pending

    @Property(str, notify=pendingConfirmationInfoChanged)
    def pendingActionId(self) -> str:
        """Return unique ID of current pending confirmation action."""
        return self._pending_action_id

    @Property(str, notify=pendingConfirmationInfoChanged)
    def pendingToolName(self) -> str:
        """Return tool name of current pending confirmation action."""
        return self._pending_tool_name

    @Property(str, notify=pendingConfirmationInfoChanged)
    def pendingActionSummary(self) -> str:
        """Return summary of current pending confirmation action."""
        return self._pending_action_summary

    @Property(str, notify=pendingConfirmationInfoChanged)
    def pendingActionDetails(self) -> str:
        """Return details/parameters of current pending confirmation action."""
        return self._pending_action_details

    # --- Stage 7 Properties ---

    @Property(bool, notify=settingsChanged)
    def memoryEnabled(self) -> bool:
        return self._settings.is_memory_enabled()

    @Property(bool, notify=settingsChanged)
    def reminderSoundEnabled(self) -> bool:
        return self._settings.is_reminder_sound_enabled()

    @Property(bool, notify=settingsChanged)
    def notificationPreviewEnabled(self) -> bool:
        return self._settings.is_notification_preview_enabled()

    @Property(bool, notify=reminderStateChanged)
    def hasActiveReminder(self) -> bool:
        return self._has_active_reminder

    @Property(str, notify=reminderStateChanged)
    def activeReminderTitle(self) -> str:
        return self._active_reminder_title

    @Property(str, notify=reminderStateChanged)
    def activeReminderType(self) -> str:
        return self._active_reminder_type

    # --- Real Engine & Model Metadata ---

    @Property(str, constant=True)
    def activeModelName(self) -> str:
        if hasattr(self, "_live_client") and hasattr(self._live_client, "config") and hasattr(self._live_client.config, "model"):
            return str(self._live_client.config.model)
        return "gemini-3.1-flash-live-preview"

    @Property(str, constant=True)
    def activeVoiceName(self) -> str:
        if hasattr(self, "_live_client") and hasattr(self._live_client, "config") and hasattr(self._live_client.config, "voice_name"):
            return str(self._live_client.config.voice_name)
        return "Aoede"

    @Property(str, constant=True)
    def audioEngineInfo(self) -> str:
        return "Silero VAD + WASAPI (16kHz)"

    # --- QML Slots ---

    @Slot()
    def toggleActive(self) -> None:
        """Toggle between ACTIVE (LISTENING) and INACTIVE."""
        if self._state_engine.is_active:
            self.deactivate()
        else:
            self.activate()

    @Slot()
    def activate(self) -> None:
        """Explicitly activate AURA into LISTENING state via Gemini Live."""
        self._model_turn_active = False
        self._server_turn_complete = False

        if self._stt_client is not None:
            # Fallback direct activation for tests using STT provider
            try:
                self._state_engine.activate()
            except Exception as e:
                self._state_engine.set_error(reason=str(e))
            return

        if not has_gemini_api_key():
            self._status_message = "API key missing. Run 'aura-configure-gemini'"
            self._state_engine.set_error(reason="Missing Gemini API Key")
            return

        self._status_message = "Connecting to Gemini Live..."
        self.statusMessageChanged.emit()

        try:
            self._live_client.connect()
        except Exception as e:
            print(f"[AuraUIController] Live connection failed: {e}")
            self._state_engine.set_error(reason=str(e))

    @Slot()
    def deactivate(self) -> None:
        """Explicitly deactivate AURA into INACTIVE state."""
        self._stop_processing_timer()
        self._model_turn_active = False
        self._server_turn_complete = False
        self._speaker_player.flush()
        if self._stt_client:
            self._stt_client.cancel_active()
        self._live_client.disconnect()
        if self._state_engine.current_state != AuraState.INACTIVE:
            self._state_engine.deactivate(reason="User toggle")

    @Slot()
    def emergencyStop(self) -> None:
        """Global Emergency Stop: aborts tools, flushes audio, resets to LISTENING."""
        print("[AuraUIController] Global Emergency Stop triggered!")
        self._stop_processing_timer()
        self._model_turn_active = False
        self._server_turn_complete = False
        self._orchestrator.cancel_all("Global Emergency Stop")
        self._confirmation_engine.cancel_pending("Global Emergency Stop")
        self._speaker_player.flush()
        if self._stt_client:
            self._stt_client.cancel_active()
        self._live_client.disconnect()
        if self._state_engine.current_state != AuraState.INACTIVE:
            try:
                self._state_engine.transition_to(AuraState.LISTENING, reason="Global Emergency Stop")
            except Exception:
                pass

    @Slot()
    def approveConfirmation(self) -> None:
        """User clicked visible physical on-screen Confirm button."""
        print(f"[AuraUIController] Physical confirmation approved for action {self._pending_action_id}")
        self._confirmation_engine.resolve(action_id=self._pending_action_id, approved=True)

    @Slot()
    def rejectConfirmation(self) -> None:
        """User clicked visible physical on-screen Cancel button."""
        print(f"[AuraUIController] Physical confirmation rejected for action {self._pending_action_id}")
        self._confirmation_engine.resolve(action_id=self._pending_action_id, approved=False)

    # --- Stage 7 Settings & Memory Slots ---

    @Slot(bool)
    def setMemoryEnabled(self, enabled: bool) -> None:
        self._settings.set("memory_enabled", enabled)
        self.settingsChanged.emit()

    @Slot(bool)
    def setReminderSoundEnabled(self, enabled: bool) -> None:
        self._settings.set("reminder_sound_enabled", enabled)
        self.settingsChanged.emit()

    @Slot(bool)
    def setNotificationPreviewEnabled(self, enabled: bool) -> None:
        self._settings.set("notification_preview_enabled", enabled)
        self.settingsChanged.emit()

    @Slot(result=str)
    def getSavedMemoriesJson(self) -> str:
        """Return all active memories serialized as JSON for QML."""
        memories = self._memory.list_memories()
        return json.dumps(memories)

    @Slot(str, result=bool)
    def deleteMemory(self, memory_id: str) -> bool:
        """Delete specific memory from QML interface."""
        return self._memory.forget(memory_id)

    @Slot()
    def dismissActiveReminder(self) -> None:
        """Dismiss current reminder toast/notification in UI."""
        self._has_active_reminder = False
        self._active_reminder_title = ""
        self._active_reminder_type = ""
        self.reminderStateChanged.emit()

    def _on_reminder_fired(self, reminder_dict: dict) -> None:
        """Handle fired reminder event from ReminderService."""
        title = reminder_dict.get("title", "Reminder")
        due_at = reminder_dict.get("due_at", "")
        rem_type = reminder_dict.get("reminder_type", "REMINDER")
        logger.info("[AuraUIController] Reminder due: %s", title)

        self._has_active_reminder = True
        self._active_reminder_title = title
        self._active_reminder_type = rem_type
        self.reminderStateChanged.emit()
        self.reminderFired.emit(title, due_at, rem_type)

    # --- Tool Execution & Lifecycle Callbacks ---

    def _on_tool_started(self, action_id: str, tool_name: str) -> None:
        """Handle tool execution start."""
        self._status_message = f"Executing: {tool_name}"
        self.statusMessageChanged.emit()

    def _on_tool_finished(self, result: Any, *args, **kwargs) -> None:
        """Handle tool execution complete."""
        tool_name = getattr(result, "tool_name", str(result))
        verified = getattr(result, "verified", False)
        success = getattr(result, "success", False)

        status = "Verified" if verified else ("Succeeded" if success else "Failed")
        self._status_message = f"{tool_name}: {status}"
        self.statusMessageChanged.emit()

    def _on_confirmation_pending_changed(self, pending: Optional[PendingConfirmation]) -> None:
        """Handle confirmation engine state change."""
        if pending is not None:
            self._confirmation_pending = True
            self._pending_action_id = pending.action_id
            self._pending_tool_name = pending.tool_name
            self._pending_action_summary = pending.summary
            self._pending_action_details = str(getattr(pending, "args_dict", ""))
        else:
            self._confirmation_pending = False
            self._pending_action_id = ""
            self._pending_tool_name = ""
            self._pending_action_summary = ""
            self._pending_action_details = ""

        self.confirmationPendingChanged.emit()
        self.pendingConfirmationInfoChanged.emit()

    # --- State Machine Listener ---

    def _on_state_engine_changed(self, old_state: AuraState, new_state: AuraState, reason: str) -> None:
        """Respond to StateEngine state changes."""
        logger.info("[AuraUIController] State change: %s -> %s (reason: %s)", old_state.value, new_state.value, reason)

        if new_state == AuraState.LISTENING:
            self._audio_worker.start()
            self._status_message = "Listening..."
        elif new_state == AuraState.PROCESSING:
            self._status_message = "Thinking..."
        elif new_state == AuraState.EXECUTING:
            pass  # Status updated by _on_tool_started
        elif new_state == AuraState.SPEAKING:
            self._status_message = "Speaking..."
        elif new_state == AuraState.INACTIVE:
            self._stop_processing_timer()
            self._orchestrator.cancel_all("State became INACTIVE")
            self._audio_worker.stop()
            self._speaker_player.flush()
            if hasattr(self._speaker_player, "stop"):
                self._speaker_player.stop()
            self._status_message = "Microphone and system actions isolated"
        elif new_state == AuraState.ERROR:
            self._stop_processing_timer()
            self._audio_worker.stop()
            self._speaker_player.flush()
            self._status_message = f"Error: {reason}"

        self.stateChanged.emit()
        self.statusMessageChanged.emit()

    # --- Gemini Live Client Callbacks ---

    def _on_live_session_ready(self) -> None:
        """Handle Gemini Live WebSocket session ready."""
        print("[AuraUIController] Gemini Live session established. Transitioning to LISTENING.")
        if self._state_engine.current_state != AuraState.LISTENING:
            try:
                self._state_engine.activate()
            except Exception as e:
                logger.error("[AuraUIController] Activation transition failed: %s", e)

    def _on_live_input_transcript(self, text: str) -> None:
        """Handle real-time recognized user input transcript."""
        self._latest_transcript = text
        self.latestTranscriptChanged.emit()

    def _on_live_output_transcript(self, text: str) -> None:
        """Handle real-time model response text."""
        self._stop_processing_timer()
        self._latest_response = text
        self.latestResponseChanged.emit()

    def _on_live_audio_chunk(self, pcm_bytes: bytes) -> None:
        """Queue native 24kHz PCM16 audio chunk from Gemini Live."""
        self._stop_processing_timer()
        print(f"[AURA Audio] Speaker chunk queued: {len(pcm_bytes)} bytes")
        if hasattr(self._speaker_player, "play_chunk"):
            self._speaker_player.play_chunk(pcm_bytes)
        elif hasattr(self._speaker_player, "write"):
            self._speaker_player.write(pcm_bytes)

        if self._state_engine.current_state in (AuraState.LISTENING, AuraState.PROCESSING, AuraState.EXECUTING):
            try:
                self._state_engine.transition_to(
                    AuraState.SPEAKING, reason="First response audio chunk received"
                )
            except Exception as e:
                logger.debug("Transition to SPEAKING failed: %s", e)

    def _on_live_turn_complete(self) -> None:
        """Gemini finished streaming turn output."""
        self._stop_processing_timer()
        print("[AURA Live] Turn generation complete.")
        self._server_turn_complete = True
        if not self._speaker_player.has_buffered_audio:
            if self._state_engine.current_state in (AuraState.SPEAKING, AuraState.PROCESSING, AuraState.EXECUTING):
                self._model_turn_active = False
                self._server_turn_complete = False
                try:
                    self._state_engine.transition_to(AuraState.LISTENING, reason="Turn complete & audio drained")
                except Exception as e:
                    logger.debug("Transition from SPEAKING to LISTENING failed: %s", e)

    def _on_live_interrupted(self) -> None:
        """Handle server-side barge-in interruption from Gemini Live."""
        self._stop_processing_timer()
        print("[AuraUIController] Gemini Live interrupted by user. Flushing speaker.")
        self._model_turn_active = False
        self._server_turn_complete = False
        self._speaker_player.flush()
        if self._state_engine.current_state != AuraState.LISTENING:
            try:
                self._state_engine.transition_to(AuraState.LISTENING, reason="User interrupted model")
            except Exception as e:
                logger.debug("Transition to LISTENING failed: %s", e)

    async def _on_live_tool_call(self, tool_call: Any) -> list[types.FunctionResponse]:
        """Handle tool invocation request from Gemini Live."""
        self._stop_processing_timer()
        if hasattr(tool_call, "function_calls"):
            calls = tool_call.function_calls
        elif isinstance(tool_call, list):
            calls = tool_call
        else:
            calls = [tool_call]

        print(f"[AuraUIController] Tool call received: {len(calls)} calls")

        responses = []
        for call in calls:
            name = getattr(call, "name", "")
            call_id = getattr(call, "id", None) or "call_0"
            args = getattr(call, "args", {}) or {}
            print(f"[AURA Tool Call] {name} {args}")

            tool_result = await self._tool_coordinator.execute_call_async(
                call_id=call_id,
                tool_name=name,
                raw_args=args,
            )
            print(f"[AURA Tool Result] {name} success={tool_result.success} verified={tool_result.verified}")

            response_payload = {
                "success": tool_result.success,
                "verified": tool_result.verified,
                "message": tool_result.user_message,
                "payload": tool_result.payload or {},
            }
            if not tool_result.success:
                response_payload["error_code"] = tool_result.error_code
                response_payload["error_message"] = tool_result.error_message

            responses.append(
                types.FunctionResponse(
                    name=name,
                    id=call_id,
                    response=response_payload,
                )
            )

        if self._state_engine.current_state == AuraState.EXECUTING:
            try:
                self._state_engine.transition_to(
                    AuraState.PROCESSING, reason="Tool execution complete, awaiting model response"
                )
                self._start_processing_timer()
            except Exception as e:
                logger.debug("Transition from EXECUTING to PROCESSING failed: %s", e)

        return responses

    def _on_live_error(self, error: Exception) -> None:
        """Handle Gemini Live error."""
        self._stop_processing_timer()
        print(f"[AuraUIController] Gemini Live error: {error}")
        self._model_turn_active = False
        self._server_turn_complete = False
        self._state_engine.set_error(reason=f"Gemini Live error: {error}")

    def _on_live_close(self) -> None:
        """Handle Gemini Live connection close."""
        self._stop_processing_timer()
        print("[AuraUIController] Gemini Live connection closed.")
        self._model_turn_active = False
        self._server_turn_complete = False
        if self._state_engine.is_active and self._state_engine.current_state != AuraState.ERROR:
            self._state_engine.deactivate(reason="Live connection closed")

    def _on_processing_timeout(self) -> None:
        """Safety watchdog: recover to LISTENING if model doesn't respond within 15 seconds."""
        if self._state_engine.current_state in (AuraState.PROCESSING, AuraState.EXECUTING):
            print("[AuraUIController] Processing timeout: no model response received within 15s. Resetting to LISTENING.")
            self._model_turn_active = False
            self._server_turn_complete = False
            try:
                self._state_engine.transition_to(AuraState.LISTENING, reason="Processing timeout")
            except Exception:
                pass
            self._status_message = "Listening..."
            self.statusMessageChanged.emit()

    # --- Audio Worker Callbacks ---

    def _on_worker_audio_chunk(self, pcm_bytes: bytes) -> None:
        """Stream mic PCM16 chunk to Gemini Live with turn-state awareness."""
        if not self._state_engine.is_active:
            return
        state = self._state_engine.current_state
        # Stream audio during LISTENING, during SPEAKING (for barge-in), or when active speech is detected
        if state in (AuraState.LISTENING, AuraState.SPEAKING) or self._speech_detected:
            self._live_client.send_audio(pcm_bytes)

    def _on_worker_speech_started(self) -> None:
        """Handle speech start from local Silero VAD."""
        self._speech_detected = True
        self.speechDetectedChanged.emit()

    def _on_worker_speech_ended(self, duration_s: float, total_samples: int) -> None:
        """Handle speech end event from local Silero VAD."""
        self._speech_detected = False
        self.speechDetectedChanged.emit()

        if self._state_engine.current_state == AuraState.LISTENING:
            if not self._live_client.is_connected:
                print("[AuraUIController] Speech ended but Live client not connected. Reconnecting...")
                self._status_message = "Connecting to Gemini Live..."
                self.statusMessageChanged.emit()
                self._live_client.connect()
                return

            self._model_turn_active = True
            self._server_turn_complete = False
            try:
                self._state_engine.transition_to(
                    AuraState.PROCESSING, reason="Speech ended, awaiting model response"
                )
                self._start_processing_timer()
                self._live_client.end_audio_stream()
            except Exception as e:
                logger.debug("Transition to PROCESSING failed: %s", e)

    def _on_worker_utterance_complete(self, audio_array: np.ndarray, duration_s: float) -> None:
        """Handle completed utterance buffer for fallback STT provider if configured."""
        if self._stt_client is not None and self._state_engine.is_active:
            self._audio_worker.pause()
            try:
                self._state_engine.transition_to(AuraState.PROCESSING, reason="Utterance captured")
            except Exception as e:
                logger.debug("State transition to PROCESSING failed: %s", e)
                return

            try:
                self._stt_client.transcribe_async(
                    audio=audio_array,
                    on_result=self._on_stt_result,
                    on_error=self._on_stt_error,
                )
            except Exception as e:
                self._on_stt_error(str(e))

    def _on_stt_result(self, result: STTResult) -> None:
        """Handle fallback STT result."""
        self._latest_transcript = result.transcript
        self.latestTranscriptChanged.emit()
        if self._state_engine.current_state == AuraState.PROCESSING:
            self._state_engine.transition_to(AuraState.LISTENING, reason="Transcription completed")

    def _on_stt_error(self, error_text: str) -> None:
        """Handle fallback STT error."""
        if self._state_engine.current_state == AuraState.PROCESSING:
            self._state_engine.set_error(reason=f"STT failed: {error_text}")

    def _on_worker_audio_error(self, error: Exception) -> None:
        """Handle audio driver or capture errors."""
        self._state_engine.set_error(reason=f"Audio error: {error}")

    # --- Speaker Player Callbacks ---

    def _on_speaker_started(self) -> None:
        """Speaker output started."""
        pass

    def _on_speaker_ended(self) -> None:
        """Speaker output finished playing queued audio."""
        if self._server_turn_complete and not self._speaker_player.has_buffered_audio:
            if self._state_engine.current_state in (AuraState.SPEAKING, AuraState.PROCESSING, AuraState.EXECUTING):
                self._model_turn_active = False
                self._server_turn_complete = False
                try:
                    self._state_engine.transition_to(AuraState.LISTENING, reason="Speech output finished")
                except Exception as e:
                    logger.debug("Transition from SPEAKING to LISTENING failed: %s", e)

    def _on_speaker_render_frame(self, render_frame: np.ndarray) -> None:
        """Feed speaker render frame to WebRTC AEC in AudioWorker."""
        self._audio_worker.feed_render_frame(render_frame)

    def _on_speaker_error(self, error: Exception) -> None:
        """Handle speaker device error."""
        print(f"[AuraUIController] Speaker error: {error}")

    def shutdown(self) -> None:
        """Teardown controller resources."""
        self.deactivate()
        if hasattr(self, "_reminder") and self._reminder:
            self._reminder.stop()
        if hasattr(self, "_speaker_player") and self._speaker_player:
            if hasattr(self._speaker_player, "shutdown"):
                self._speaker_player.shutdown()
            elif hasattr(self._speaker_player, "stop"):
                self._speaker_player.stop()
        if hasattr(self, "_audio_worker") and self._audio_worker:
            if hasattr(self._audio_worker, "shutdown"):
                self._audio_worker.shutdown()
            elif hasattr(self._audio_worker, "stop"):
                self._audio_worker.stop()
