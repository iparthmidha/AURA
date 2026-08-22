"""UI Controller bridging Core StateEngine and AudioWorker with QML views."""

from PySide6.QtCore import QObject, Signal, Slot, Property
from aura.core.state import AuraState, StateEngine
from aura.voice.worker import AudioWorker


class AuraUIController(QObject):
    """QObject controller exposed to QML providing state and audio interaction."""

    stateChanged = Signal()
    speechDetectedChanged = Signal()
    statusMessageChanged = Signal()

    def __init__(self, state_engine: StateEngine, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._state_engine = state_engine
        self._speech_detected: bool = False
        self._status_message: str = "Microphone and system actions isolated"

        # Initialize AudioWorker with callbacks
        self._audio_worker = AudioWorker(
            on_speech_started=self._on_worker_speech_started,
            on_speech_ended=self._on_worker_speech_ended,
            on_error=self._on_worker_audio_error,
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
        """Explicitly activate AURA into LISTENING state."""
        try:
            self._state_engine.activate()
        except Exception as e:
            print(f"[AuraUIController] Activation failed: {e}")
            self._state_engine.set_error(reason=str(e))

    @Slot()
    def deactivate(self) -> None:
        """Explicitly deactivate AURA into INACTIVE state."""
        self._state_engine.deactivate(reason="User clicked deactivate")

    def shutdown(self) -> None:
        """Clean shutdown of all worker pipelines and state engine."""
        self._audio_worker.stop()
        self._state_engine.deactivate(reason="Application shutdown")

    # --- Internal Listeners & Callbacks ---

    def _on_state_engine_changed(
        self, old_state: AuraState, new_state: AuraState, reason: str
    ) -> None:
        """Respond to authoritative state machine transitions."""
        print(f"[AURA State] {old_state.value} -> {new_state.value} ({reason})")

        if new_state == AuraState.LISTENING:
            self._status_message = "Listening for voice input..."
            try:
                self._audio_worker.start()
            except Exception as e:
                self._status_message = f"Audio capture error: {e}"
                self._state_engine.set_error(reason=str(e))
        elif new_state == AuraState.INACTIVE:
            self._speech_detected = False
            self._status_message = "Microphone and system actions isolated"
            self._audio_worker.stop()
        elif new_state == AuraState.ERROR:
            self._speech_detected = False
            self._status_message = f"Error: {reason}"
            self._audio_worker.stop()

        self.stateChanged.emit()
        self.statusMessageChanged.emit()
        self.speechDetectedChanged.emit()

    def _on_worker_speech_started(self) -> None:
        """Handle speech start from audio worker."""
        self._speech_detected = True
        self.speechDetectedChanged.emit()

    def _on_worker_speech_ended(self, duration_s: float, total_samples: int) -> None:
        """Handle speech end from audio worker."""
        self._speech_detected = False
        self._status_message = f"Speech completed ({duration_s:.1f}s). Ready."
        self.speechDetectedChanged.emit()
        self.statusMessageChanged.emit()

    def _on_worker_audio_error(self, error: Exception) -> None:
        """Handle audio driver or capture errors."""
        self._state_engine.set_error(reason=f"Audio error: {error}")
