"""Audio speaker playback manager with immediate flush and AEC render reference support."""

import queue
import threading
from typing import Callable, Optional
import numpy as np
import sounddevice as sd


class SpeakerPlayer:
    """Manages real-time audio playback through sounddevice output stream."""

    DEFAULT_SAMPLE_RATE: int = 24000
    CHANNELS: int = 1
    BLOCK_SIZE: int = 480  # 20ms at 24kHz

    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        on_playback_started: Optional[Callable[[], None]] = None,
        on_playback_ended: Optional[Callable[[], None]] = None,
        on_render_frame: Optional[Callable[[np.ndarray], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.on_playback_started = on_playback_started
        self.on_playback_ended = on_playback_ended
        self.on_render_frame = on_render_frame
        self.on_error = on_error

        self._stream: Optional[sd.OutputStream] = None
        self._lock = threading.RLock()
        self._audio_queue: queue.Queue[bytes] = queue.Queue()
        self._current_buffer: bytes = b""
        self._is_playing: bool = False
        self._running: bool = False
        self._generation: int = 0

    @property
    def is_playing(self) -> bool:
        """Return True if speaker is actively outputting speech or has buffered audio."""
        with self._lock:
            return self._is_playing

    @property
    def has_buffered_audio(self) -> bool:
        """Return True if there is pending audio in the queue or current chunk buffer."""
        with self._lock:
            return not self._audio_queue.empty() or len(self._current_buffer) > 0

    @property
    def is_running(self) -> bool:
        """Return True if speaker stream is initialized."""
        with self._lock:
            return self._running

    def start(self) -> None:
        """Initialize and open the sounddevice output stream."""
        with self._lock:
            if self._running:
                return

            try:
                self._stream = sd.RawOutputStream(
                    samplerate=self.sample_rate,
                    channels=self.CHANNELS,
                    dtype="int16",
                    blocksize=self.BLOCK_SIZE,
                    callback=self._audio_callback,
                )
                self._stream.start()
                self._running = True
                print(f"[SpeakerPlayer] Output stream opened ({self.sample_rate}Hz mono int16).")
                print("[AURA Audio] Output stream opened")
            except Exception as e:
                self._running = False
                if self._stream is not None:
                    try:
                        self._stream.close()
                    except Exception:
                        pass
                    self._stream = None
                print(f"[SpeakerPlayer] Failed to open speaker output stream: {e}")
                if self.on_error:
                    self.on_error(e)
                raise

    def stop(self) -> None:
        """Stop and close the sounddevice output stream."""
        with self._lock:
            if not self._running:
                return
            self._running = False
            self._is_playing = False

        self.flush()

        with self._lock:
            if self._stream:
                try:
                    self._stream.stop()
                    self._stream.close()
                except Exception:
                    pass
                self._stream = None

    def shutdown(self) -> None:
        """Alias to stop() for clean teardown."""
        self.stop()

    def play_chunk(self, pcm_bytes: bytes) -> None:
        """Enqueue PCM16 audio bytes for playback."""
        if not pcm_bytes:
            return

        should_notify_start = False
        with self._lock:
            if not self._running:
                self.start()

            was_playing = self._is_playing
            self._audio_queue.put(pcm_bytes)
            self._is_playing = True

            if not was_playing:
                should_notify_start = True

        if should_notify_start and self.on_playback_started:
            self.on_playback_started()

    def write(self, pcm_bytes: bytes) -> None:
        """Alias to play_chunk for stream writer interfaces."""
        self.play_chunk(pcm_bytes)

    def flush(self) -> None:
        """Immediately clear all queued audio to cancel playback (barge-in / interrupt)."""
        should_notify_end = False
        with self._lock:
            self._generation += 1
            self._current_buffer = b""
            # Drain queue
            while not self._audio_queue.empty():
                try:
                    self._audio_queue.get_nowait()
                except queue.Empty:
                    break

            if self._is_playing:
                self._is_playing = False
                should_notify_end = True

        if should_notify_end and self.on_playback_ended:
            self.on_playback_ended()

    def _audio_callback(
        self, outdata: memoryview, frames: int, time_info: dict, status: sd.CallbackFlags
    ) -> None:
        """Output callback executed on sounddevice audio thread."""
        if status:
            pass

        needed_bytes = frames * self.CHANNELS * 2  # 2 bytes per int16 sample
        out_buf = bytearray()

        while len(out_buf) < needed_bytes:
            if not self._current_buffer:
                try:
                    self._current_buffer = self._audio_queue.get_nowait()
                except queue.Empty:
                    break

            take = min(len(self._current_buffer), needed_bytes - len(out_buf))
            out_buf.extend(self._current_buffer[:take])
            self._current_buffer = self._current_buffer[take:]

        # If we couldn't fill the buffer, pad with silence (zeros)
        should_notify_end = False
        if len(out_buf) < needed_bytes:
            padding = needed_bytes - len(out_buf)
            out_buf.extend(b"\x00" * padding)

            with self._lock:
                if self._is_playing and self._audio_queue.empty() and not self._current_buffer:
                    self._is_playing = False
                    should_notify_end = True

        outdata[:] = bytes(out_buf)

        if should_notify_end:
            print("[AURA Audio] Playback drained")
            if self.on_playback_ended:
                self.on_playback_ended()

        # Feed far-end render reference to AEC if enabled
        if self.on_render_frame and self.on_render_frame is not None:
            try:
                # Convert int16 bytes to float32 numpy array
                frame_int16 = np.frombuffer(outdata, dtype=np.int16)
                self.on_render_frame(frame_int16)
            except Exception:
                pass
