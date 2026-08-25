"""Audio capture worker managing sounddevice stream, WebRTC, Silero VAD, and utterance buffers."""

from collections import deque
import math
import threading
from typing import Callable, Optional
import numpy as np
import sounddevice as sd

from aura.voice.webrtc import WebRTCAudioProcessor
from aura.voice.vad import SileroVAD


class AudioWorker:
    """Manages background microphone stream and real-time audio pipeline."""

    SAMPLE_RATE: int = 16000
    BLOCK_SIZE: int = 512  # 32ms at 16kHz for Silero VAD
    PREROLL_DURATION_MS: int = 500
    # Ceil-based calculation to guarantee pre-roll duration >= 500ms (16 chunks = 8192 samples = 512ms)
    PREROLL_CHUNKS: int = math.ceil(PREROLL_DURATION_MS / (BLOCK_SIZE / SAMPLE_RATE * 1000))

    def __init__(
        self,
        on_speech_started: Optional[Callable[[], None]] = None,
        on_speech_ended: Optional[Callable[[float, int], None]] = None,
        on_utterance_complete: Optional[Callable[[np.ndarray, float], None]] = None,
        on_diagnostic_utterance_complete: Optional[Callable[[np.ndarray, np.ndarray, float], None]] = None,
        on_audio_chunk: Optional[Callable[[bytes], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
        stream_continuous: bool = False,
        device: Optional[int] = None,
    ) -> None:
        self.on_speech_started = on_speech_started
        self.on_speech_ended = on_speech_ended
        self.on_utterance_complete = on_utterance_complete
        self.on_diagnostic_utterance_complete = on_diagnostic_utterance_complete
        self.on_audio_chunk = on_audio_chunk
        self.on_error = on_error
        self.stream_continuous = stream_continuous
        self._device: Optional[int] = device

        self._processor = WebRTCAudioProcessor()
        self._vad = SileroVAD(
            on_speech_started=self._handle_speech_started,
            on_speech_ended=self._handle_speech_ended,
        )

        self._stream: Optional[sd.InputStream] = None
        self._running: bool = False
        self._paused: bool = False
        self._lock = threading.RLock()

        # Buffers for clean (WebRTC processed) and raw (pre-WebRTC) audio
        self._clean_preroll_buffer: deque[np.ndarray] = deque(maxlen=self.PREROLL_CHUNKS)
        self._raw_preroll_buffer: deque[np.ndarray] = deque(maxlen=self.PREROLL_CHUNKS)

        self._clean_speech_chunks: list[np.ndarray] = []
        self._raw_speech_chunks: list[np.ndarray] = []
        self._clean_sample_queue: np.ndarray = np.zeros(0, dtype=np.float32)
        self._raw_sample_queue: np.ndarray = np.zeros(0, dtype=np.float32)
        self._render_queue: deque[np.ndarray] = deque(maxlen=32)

        self._is_capturing_speech: bool = False
        self._preroll_samples_count: int = 0

    @property
    def is_running(self) -> bool:
        """Return True if microphone stream is actively running."""
        with self._lock:
            return self._running

    @property
    def is_paused(self) -> bool:
        """Return True if audio capture is paused (e.g. during transcription)."""
        with self._lock:
            return self._paused

    def pause(self) -> None:
        """Pause speech capture buffer processing during downstream tasks."""
        with self._lock:
            self._paused = True
            self._clean_preroll_buffer.clear()
            self._raw_preroll_buffer.clear()
            self._clean_speech_chunks.clear()
            self._raw_speech_chunks.clear()
            self._clean_sample_queue = np.zeros(0, dtype=np.float32)
            self._raw_sample_queue = np.zeros(0, dtype=np.float32)
            self._is_capturing_speech = False
            self._preroll_samples_count = 0
            self._vad.reset()

    def resume(self) -> None:
        """Resume speech capture buffer processing."""
        with self._lock:
            self._paused = False
            self._clean_preroll_buffer.clear()
            self._raw_preroll_buffer.clear()
            self._clean_speech_chunks.clear()
            self._raw_speech_chunks.clear()
            self._clean_sample_queue = np.zeros(0, dtype=np.float32)
            self._raw_sample_queue = np.zeros(0, dtype=np.float32)
            self._is_capturing_speech = False
            self._preroll_samples_count = 0
            self._vad.reset()

    @staticmethod
    def _probe_device(device_idx: Optional[int], duration_s: float = 0.5) -> float:
        """Probe a specific input device for duration_s seconds, return max peak amplitude.

        Returns 0.0 on failure. Uses a short capture to detect whether the device
        produces real audio signal (peak > 0.001) vs digital silence.
        """
        import time as _time
        peaks: list[float] = []

        def _cb(indata, frames, time_info, status):
            peaks.append(float(np.max(np.abs(indata))))

        try:
            stream = sd.InputStream(
                device=device_idx,
                samplerate=AudioWorker.SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=AudioWorker.BLOCK_SIZE,
                callback=_cb,
            )
            stream.start()
            _time.sleep(duration_s)
            stream.stop()
            stream.close()
            return max(peaks) if peaks else 0.0
        except Exception:
            return 0.0

    @staticmethod
    def _find_working_device() -> Optional[int]:
        """Scan all input devices and return the index of the best device producing real audio.

        Prioritizes connected Bluetooth/headsets, probes candidates, and selects the working input.
        """
        SIGNAL_THRESHOLD = 0.0005
        devices = sd.query_devices()
        candidates: list[tuple[int, str]] = []
        for i, dev in enumerate(devices):
            if dev["max_input_channels"] > 0:
                candidates.append((i, dev["name"]))

        # Sort priority: active headsets / buds / bluetooth first
        def _priority_score(item: tuple[int, str]) -> int:
            name_lower = item[1].lower()
            if any(k in name_lower for k in ("headset", "buds", "bluetooth", "airpods", "airdopes", "realme")):
                return 0
            if "sound mapper" in name_lower or "primary sound" in name_lower:
                return 1
            if "microphone array" in name_lower or "mic" in name_lower:
                return 2
            return 3

        candidates.sort(key=_priority_score)

        for idx, name in candidates:
            peak = AudioWorker._probe_device(idx, duration_s=0.3)
            if peak > SIGNAL_THRESHOLD:
                print(f"[AudioWorker] Auto-detected working input: [{idx}] {name} (peak={peak:.6f})")
                return idx

        # If no active speech during probe, return top priority headset if available
        if candidates and _priority_score(candidates[0]) == 0:
            print(f"[AudioWorker] Selected preferred headset input: [{candidates[0][0]}] {candidates[0][1]}")
            return candidates[0][0]

        return None

    def start(self) -> None:
        """Start microphone audio stream and initialize real-time pipeline."""
        with self._lock:
            if self._running:
                return

            try:
                self._processor.reset()
                self._vad.reset()
                self._clean_preroll_buffer.clear()
                self._raw_preroll_buffer.clear()
                self._clean_speech_chunks.clear()
                self._raw_speech_chunks.clear()
                self._clean_sample_queue = np.zeros(0, dtype=np.float32)
                self._raw_sample_queue = np.zeros(0, dtype=np.float32)
                self._is_capturing_speech = False
                self._preroll_samples_count = 0
                self._paused = False

                # Determine input device: explicit > auto-detect > system default
                selected_device = self._device
                if selected_device is None:
                    # Probe the system default first
                    default_peak = self._probe_device(None, duration_s=0.5)
                    if default_peak > 0.001:
                        default_info = sd.query_devices(kind="input")
                        print(f"[AudioWorker] Default input device OK: {default_info['name']} (peak={default_peak:.6f})")
                    else:
                        default_info = sd.query_devices(kind="input")
                        print(f"[AudioWorker] Default input '{default_info['name']}' is SILENT (peak={default_peak:.6f}). Scanning alternatives...")
                        found = self._find_working_device()
                        if found is not None:
                            selected_device = found
                        else:
                            print("[AudioWorker] WARNING: No input device produced audio signal. Using system default.")

                try:
                    self._stream = sd.InputStream(
                        device=selected_device,
                        samplerate=self.SAMPLE_RATE,
                        channels=1,
                        dtype="float32",
                        blocksize=self.BLOCK_SIZE,
                        callback=self._audio_callback,
                    )
                except Exception as dev_err:
                    if selected_device is not None:
                        print(f"[AudioWorker] Failed opening device {selected_device} ({dev_err}). Falling back to default.")
                        self._stream = sd.InputStream(
                            device=None,
                            samplerate=self.SAMPLE_RATE,
                            channels=1,
                            dtype="float32",
                            blocksize=self.BLOCK_SIZE,
                            callback=self._audio_callback,
                        )
                        selected_device = None
                    else:
                        raise

                self._stream.start()
                self._running = True

                device_name = "system default"
                if selected_device is not None:
                    try:
                        device_name = sd.query_devices(selected_device)["name"]
                    except Exception:
                        device_name = f"device {selected_device}"
                print(f"[AudioWorker] Microphone stream opened on '{device_name}' (16kHz mono WASAPI). Listening active.")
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
            self._paused = False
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
            self._clean_preroll_buffer.clear()
            self._raw_preroll_buffer.clear()
            self._clean_speech_chunks.clear()
            self._raw_speech_chunks.clear()
            self._clean_sample_queue = np.zeros(0, dtype=np.float32)
            self._raw_sample_queue = np.zeros(0, dtype=np.float32)
            self._is_capturing_speech = False
            self._preroll_samples_count = 0
            print("[AudioWorker] Microphone stream closed. Audio isolated.")

    def feed_render_frame(self, render_frame: np.ndarray) -> None:
        """Feed speaker render frame for WebRTC AEC far-end reference."""
        with self._lock:
            self._render_queue.append(render_frame)

    def _audio_callback(
        self, indata: np.ndarray, frames: int, time_info: dict, status: sd.CallbackFlags
    ) -> None:
        """sounddevice audio stream callback executed on dedicated audio thread."""
        if not self._running or self._paused:
            return

        if status:
            print(f"[AudioWorker] Stream status warning: {status}")

        try:
            # Flatten mono channel to 1D float32
            raw_audio = indata[:, 0].copy()

            # Retrieve optional far-end render frame for AEC
            far_frame = None
            if self._render_queue:
                try:
                    far_frame = self._render_queue.popleft()
                except IndexError:
                    far_frame = None

            # 1. Process through WebRTC accumulator
            processed_audio = self._processor.process(raw_audio, far_frame)

            # 2. Append to sample queues
            self._raw_sample_queue = np.concatenate([self._raw_sample_queue, raw_audio])
            self._clean_sample_queue = np.concatenate([self._clean_sample_queue, processed_audio])

            # 3. Process complete 512-sample blocks for Silero VAD & streaming
            while len(self._clean_sample_queue) >= self.BLOCK_SIZE:
                clean_chunk = self._clean_sample_queue[: self.BLOCK_SIZE]
                self._clean_sample_queue = self._clean_sample_queue[self.BLOCK_SIZE :]

                raw_chunk = self._raw_sample_queue[: self.BLOCK_SIZE]
                self._raw_sample_queue = self._raw_sample_queue[self.BLOCK_SIZE :]

                if self.stream_continuous and self.on_audio_chunk:
                    pcm_bytes = (raw_chunk * 32767.0).astype(np.int16).tobytes()
                    self.on_audio_chunk(pcm_bytes)

                prob, is_speaking = self._vad.process_chunk(clean_chunk)

                if is_speaking:
                    if not self._is_capturing_speech:
                        self._is_capturing_speech = True
                        # Attach pre-roll buffer to preserve speech onset phonemes
                        clean_preroll_frames = list(self._clean_preroll_buffer)
                        raw_preroll_frames = list(self._raw_preroll_buffer)
                        self._preroll_samples_count = sum(len(c) for c in clean_preroll_frames)

                        self._clean_speech_chunks.extend(clean_preroll_frames)
                        self._raw_speech_chunks.extend(raw_preroll_frames)

                        self._clean_preroll_buffer.clear()
                        self._raw_preroll_buffer.clear()
                        print(
                            f"[AudioWorker] Pre-roll attached: {self._preroll_samples_count} samples "
                            f"({self._preroll_samples_count / self.SAMPLE_RATE:.2f}s)"
                        )

                        if not self.stream_continuous and self.on_audio_chunk:
                            for pre_chunk in raw_preroll_frames:
                                pre_pcm = (pre_chunk * 32767.0).astype(np.int16).tobytes()
                                self.on_audio_chunk(pre_pcm)

                    self._clean_speech_chunks.append(clean_chunk)
                    self._raw_speech_chunks.append(raw_chunk)

                    if not self.stream_continuous and self.on_audio_chunk:
                        chunk_pcm = (raw_chunk * 32767.0).astype(np.int16).tobytes()
                        self.on_audio_chunk(chunk_pcm)
                else:
                    self._clean_preroll_buffer.append(clean_chunk)
                    self._raw_preroll_buffer.append(raw_chunk)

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
        self._is_capturing_speech = False

        if self._clean_speech_chunks:
            clean_utterance = np.concatenate(self._clean_speech_chunks)
            raw_utterance = np.concatenate(self._raw_speech_chunks) if self._raw_speech_chunks else clean_utterance.copy()

            total_samples = len(clean_utterance)
            preroll_samples = self._preroll_samples_count
            speech_samples = total_samples - preroll_samples
            total_duration_s = total_samples / float(self.SAMPLE_RATE)

            print(
                f"[AudioWorker] Utterance captured: pre-roll={preroll_samples} samples ({preroll_samples / self.SAMPLE_RATE:.2f}s), "
                f"speech-body={speech_samples} samples ({speech_samples / self.SAMPLE_RATE:.2f}s), "
                f"total={total_samples} samples ({total_duration_s:.2f}s)"
            )
            self._clean_speech_chunks.clear()
            self._raw_speech_chunks.clear()
            self._clean_preroll_buffer.clear()
            self._raw_preroll_buffer.clear()
            self._clean_sample_queue = np.zeros(0, dtype=np.float32)
            self._raw_sample_queue = np.zeros(0, dtype=np.float32)
            self._preroll_samples_count = 0
        else:
            clean_utterance = np.zeros(0, dtype=np.float32)
            raw_utterance = np.zeros(0, dtype=np.float32)
            total_duration_s = 0.0

        if self.on_speech_ended:
            self.on_speech_ended(duration_s, total_samples)

        if self.on_diagnostic_utterance_complete and len(clean_utterance) > 0:
            self.on_diagnostic_utterance_complete(raw_utterance, clean_utterance, total_duration_s)

        if self.on_utterance_complete and len(raw_utterance) > 0:
            self.on_utterance_complete(raw_utterance, total_duration_s)
