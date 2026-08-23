"""UI Controller bridging Core StateEngine, AudioWorker, GeminiLiveClient, and SpeakerPlayer with QML views."""

import logging
from typing import Optional
import numpy as np
from PySide6.QtCore import QObject, Signal, Slot, Property

from aura.core.state import AuraState, StateEngine
from aura.voice.worker import AudioWorker
from aura.voice.player import SpeakerPlayer
from aura.ai.live.client import GeminiLiveClient
from aura.ai.live.config import GeminiLiveConfig
from aura.stt.credentials import has_gemini_api_key
from aura.stt.provider import STTProvider, STTResult

logger = logging.getLogger(__name__)


class AuraUIController(QObject):
    """QObject controller exposed to QML providing authoritative state and Live voice intelligence."""

    stateChanged = Signal()
    speechDetectedChanged = Signal()
    statusMessageChanged = Signal()
    latestTranscriptChanged = Signal()
    latestResponseChanged = Signal()

    def __init__(
        self,
        state_engine: StateEngine,
        live_client: Optional[GeminiLiveClient] = None,
        speaker_player: Optional[SpeakerPlayer] = None,
        audio_worker: Optional[AudioWorker] = None,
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

        # Primary Conversational Engine (Gemini Live)
        self._live_client = live_client or GeminiLiveClient(
            on_session_ready=self._on_live_session_ready,
            on_input_transcript=self._on_live_input_transcript,
            on_output_transcript=self._on_live_output_transcript,
            on_audio_chunk=self._on_live_audio_chunk,
            on_turn_complete=self._on_live_turn_complete,
            on_interrupted=self._on_live_interrupted,
            on_error=self._on_live_error,
            on_close=self._on_live_close,
        )

        # Register state engine listener
        self._state_engine.add_listener(self._on_state_engine_changed)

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
        self._speaker_player.flush()
        self._speaker_player.stop()
        self._audio_worker.stop()
        self._live_client.disconnect()
        if self._stt_client is not None:
            self._stt_client.cancel_active()
        self._state_engine.deactivate(reason="User clicked deactivate")

    def shutdown(self) -> None:
        """Clean shutdown of all worker pipelines and state engine."""
        self._speaker_player.stop()
        self._audio_worker.stop()
        self._live_client.disconnect()
        if self._stt_client is not None:
            self._stt_client.shutdown()
        self._state_engine.deactivate(reason="Application shutdown")

    # --- State Engine Listeners ---

    def _on_state_engine_changed(
        self, old_state: AuraState, new_state: AuraState, reason: str
    ) -> None:
        """Respond to authoritative state machine transitions."""
        print(f"[AURA State] {old_state.value} -> {new_state.value} ({reason})")

        if new_state == AuraState.LISTENING:
            self._status_message = "Listening for voice input..."
            try:
                self._audio_worker.start()
                self._audio_worker.resume()
            except Exception as e:
                self._status_message = f"Audio capture error: {e}"
                self._state_engine.set_error(reason=str(e))

        elif new_state == AuraState.PROCESSING:
            self._speech_detected = False
            self._status_message = "Processing request..."

        elif new_state == AuraState.SPEAKING:
            self._speech_detected = False
            self._status_message = "Speaking response..."

        elif new_state == AuraState.INACTIVE:
            self._speech_detected = False
            self._status_message = "Microphone and system actions isolated"
            self._audio_worker.stop()
            self._speaker_player.flush()
            self._speaker_player.stop()
            self._live_client.disconnect()
            if self._stt_client is not None:
                self._stt_client.cancel_active()

        elif new_state == AuraState.ERROR:
            self._speech_detected = False
            self._status_message = f"Error: {reason}"
            self._audio_worker.stop()
            self._speaker_player.flush()
            self._speaker_player.stop()
            self._live_client.disconnect()
            if self._stt_client is not None:
                self._stt_client.cancel_active()

        self.stateChanged.emit()
        self.statusMessageChanged.emit()
        self.speechDetectedChanged.emit()

    # --- Gemini Live Callbacks ---

    def _on_live_session_ready(self) -> None:
        """Live session connection established and ready for audio streaming."""
        print("[AuraUIController] Gemini Live session ready.")
        if self._state_engine.current_state == AuraState.INACTIVE:
            try:
                self._state_engine.activate()
            except Exception as e:
                print(f"[AuraUIController] State activation failed: {e}")

    def _on_live_input_transcript(self, text: str) -> None:
        """Live user speech recognized by Gemini."""
        if not text:
            return
        print(f'[AURA Live User Transcript] "{text}"')
        self._latest_transcript = text
        self.latestTranscriptChanged.emit()

    def _on_live_output_transcript(self, text: str) -> None:
        """Live model response transcript received."""
        if not text:
            return
        print(f'[AURA Live Response Transcript] "{text}"')
        self._latest_response = text
        self.latestResponseChanged.emit()

    def _on_live_audio_chunk(self, pcm_bytes: bytes) -> None:
        """Receive model audio chunk and play through speaker."""
        if not self._state_engine.is_active:
            return

        # Transition to SPEAKING state if currently in LISTENING or PROCESSING
        if self._state_engine.current_state in (AuraState.LISTENING, AuraState.PROCESSING):
            try:
                if self._state_engine.current_state == AuraState.LISTENING:
                    self._state_engine.transition_to(AuraState.PROCESSING, reason="Response arriving")
                self._state_engine.transition_to(AuraState.SPEAKING, reason="Model speaking response")
            except Exception as e:
                logger.debug("State transition to SPEAKING failed: %s", e)

        self._speaker_player.play_chunk(pcm_bytes)

    def _on_live_turn_complete(self) -> None:
        """Model turn complete."""
        print("[AURA Live] Turn generation complete.")
        # If speaker is not actively playing, transition back to LISTENING
        if not self._speaker_player.is_playing:
            if self._state_engine.current_state in (AuraState.SPEAKING, AuraState.PROCESSING):
                try:
                    self._state_engine.transition_to(AuraState.LISTENING, reason="Turn complete")
                except Exception as e:
                    logger.debug("State transition back to LISTENING failed: %s", e)

    def _on_live_interrupted(self) -> None:
        """Server detected user barge-in."""
        print("[AURA Live] Interruption detected by server. Flushing speaker.")
        self._speaker_player.flush()
        if self._state_engine.current_state == AuraState.SPEAKING:
            try:
                self._state_engine.transition_to(AuraState.LISTENING, reason="Server barge-in")
            except Exception as e:
                logger.debug("Transition to LISTENING failed: %s", e)

    def _on_live_error(self, error_message: str) -> None:
        """Handle Live connection or streaming error."""
        print(f"[AURA Live] Error: {error_message}")
        if self._state_engine.is_active:
            self._state_engine.set_error(reason=error_message)

    def _on_live_close(self) -> None:
        """Live connection closed."""
        print("[AURA Live] Connection closed.")
        if self._state_engine.is_active and self._state_engine.current_state != AuraState.ERROR:
            self._state_engine.deactivate(reason="Live connection closed")

    # --- Audio Worker Callbacks ---

    def _on_worker_audio_chunk(self, pcm_bytes: bytes) -> None:
        """Stream mic PCM16 chunk to Gemini Live."""
        if self._state_engine.is_active:
            self._live_client.send_audio(pcm_bytes)

    def _on_worker_speech_started(self) -> None:
        """Handle speech start from local Silero VAD."""
        self._speech_detected = True
        self.speechDetectedChanged.emit()

        # Local barge-in detection: if speaking while AURA is speaking, immediately flush speaker
        if self._state_engine.current_state == AuraState.SPEAKING:
            print("[AURA] Local barge-in detected via Silero VAD. Flushing speaker.")
            self._speaker_player.flush()
            try:
                self._state_engine.transition_to(AuraState.LISTENING, reason="Local barge-in")
            except Exception as e:
                logger.debug("Transition to LISTENING failed: %s", e)

    def _on_worker_speech_ended(self, duration_s: float, total_samples: int) -> None:
        """Handle speech end event from local Silero VAD."""
        self._speech_detected = False
        self.speechDetectedChanged.emit()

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
        if self._state_engine.current_state == AuraState.SPEAKING:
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
