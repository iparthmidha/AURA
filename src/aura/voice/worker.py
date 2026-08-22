"""Audio capture worker managing sounddevice stream, WebRTC, and Silero VAD."""

import threading
from typing import Callable, Optional
import numpy as np
import sounddevice as sd

from aura.voice.webrtc import WebRTCAudioProcessor
from aura.voice.vad import SileroVAD


class AudioWorker:
    """Manages background microphone stream and real-time audio pipeline."""

    SAMPLE_RATE: int = 16000
    BLOCK_SIZE: int = 512  # 32ms at 16kHz

    def __init__(
        self,
        on_speech_started: Optional[Callable[[], None]] = None,
        on_speech_ended: Optional[Callable[[float, int], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
    ) -> None:
        self.on_speech_started = on_speech_started
        self.on_speech_ended = on_speech_ended
        self.on_error = on_error

        self._processor = WebRTCAudioProcessor()
        self._vad = SileroVAD(
            on_speech_started=self._handle_speech_started,
            on_speech_ended=self._handle_speech_ended,
        )

        self._stream: Optional[sd.InputStream] = None
        self._running: bool = False
        self._lock = threading.RLock()

    @property
    def is_running(self) -> bool:
        """Return True if microphone stream is actively running."""
        with self._lock:
            return self._running

    def start(self) -> None:
        """Start microphone audio stream and initialize real-time pipeline."""
        with self._lock:
            if self._running:
                return

            try:
                self._processor.reset()
                self._vad.reset()

                self._stream = sd.InputStream(
                    samplerate=self.SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                    blocksize=self.BLOCK_SIZE,
                    callback=self._audio_callback,
                )
                self._stream.start()
                self._running = True
                print("[AudioWorker] Microphone stream opened (16kHz mono WASAPI). Listening active.")
            except Exception as e:
                self._running = False
                if self._stream is not None:
                    try:
                        self._stream.close()
                    except Exception:
                        pass
                    self._stream = None
                print(f"[AudioWorker] Failed to open microphone stream: {e}")
                if self.on_error:
                    self.on_error(e)
                raise

    def stop(self) -> None:
        """Stop microphone capture and release all audio hardware handles."""
        with self._lock:
            if not self._running and self._stream is None:
                return

            self._running = False
            if self._stream is not None:
                try:
                    self._stream.stop()
                    self._stream.close()
                except Exception as e:
                    print(f"[AudioWorker] Error closing audio stream: {e}")
                finally:
                    self._stream = None

            self._processor.reset()
            self._vad.reset()
            print("[AudioWorker] Microphone stream closed. Audio isolated.")

    def _audio_callback(
        self, indata: np.ndarray, frames: int, time_info: dict, status: sd.CallbackFlags
    ) -> None:
        """sounddevice audio stream callback executed on dedicated audio thread."""
        if not self._running:
            return

        if status:
            print(f"[AudioWorker] Stream status warning: {status}")

        try:
            # Flatten mono channel to 1D float32
            raw_audio = indata[:, 0].copy()

            # 1. Preprocess through WebRTC (Echo Cancellation, Noise Suppression, AGC)
            clean_audio = self._processor.process(raw_audio)

            # 2. Feed 512-sample chunk to Silero VAD
            if len(clean_audio) == self.BLOCK_SIZE:
                self._vad.process_chunk(clean_audio)
        except Exception as e:
            print(f"[AudioWorker] Error in audio callback pipeline: {e}")

    def _handle_speech_started(self) -> None:
        """Callback from VAD when speech begins."""
        print("[AURA] Speech started")
        if self.on_speech_started:
            self.on_speech_started()

    def _handle_speech_ended(self, duration_s: float, total_samples: int) -> None:
        """Callback from VAD when speech ends."""
        print(f"[AURA] Speech ended: {duration_s:.2f}s ({total_samples} samples)")
        if self.on_speech_ended:
            self.on_speech_ended(duration_s, total_samples)
