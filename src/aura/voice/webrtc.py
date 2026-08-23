"""WebRTC Acoustic Echo Cancellation, Noise Suppression, and AGC processor."""

from typing import Optional
import numpy as np
import pywebrtc_audio


class WebRTCAudioProcessor:
    """Wrapper around pywebrtc_audio for 16kHz mono audio preprocessing.

    Processes audio strictly in exact 160-sample (10ms at 16kHz) frames using
    an internal streaming accumulator to preserve phase and time-domain continuity.
    """

    FRAME_SIZE: int = 160  # 10ms at 16kHz
    SAMPLE_RATE: int = 16000

    def __init__(
        self,
        echo_cancellation: bool = False,
        noise_suppression: bool = True,
        auto_gain_control: bool = True,
        high_pass_filter: bool = True,
        ns_level: int = 2,
    ) -> None:
        self._echo_cancellation = echo_cancellation
        self._processor = pywebrtc_audio.AudioProcessor(
            sample_rate=self.SAMPLE_RATE,
            num_channels=1,
            echo_cancellation=echo_cancellation,
            noise_suppression=noise_suppression,
            auto_gain_control=auto_gain_control,
            high_pass_filter=high_pass_filter,
            ns_level=ns_level,
        )
        self._near_accumulator = np.zeros(0, dtype=np.int16)
        self._far_accumulator = np.zeros(0, dtype=np.int16)

    def process(
        self, near: np.ndarray, far: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """Process near-end audio buffer (and optional far-end render reference).

        Expects 1D float32 [-1.0, 1.0] numpy array.
        Returns preprocessed float32 numpy array for all complete 160-sample frames.
        """
        if near.size == 0:
            return np.zeros(0, dtype=np.float32)

        # 1. Convert near float32 [-1.0, 1.0] to int16 [-32768, 32767]
        if near.dtype == np.float32:
            near_int16 = np.clip(near * 32767.0, -32768, 32767).astype(np.int16)
        else:
            near_int16 = near.astype(np.int16)

        self._near_accumulator = np.concatenate([self._near_accumulator, near_int16])

        if far is not None and far.size > 0:
            if far.dtype == np.float32:
                far_int16 = np.clip(far * 32767.0, -32768, 32767).astype(np.int16)
            else:
                far_int16 = far.astype(np.int16)
            self._far_accumulator = np.concatenate([self._far_accumulator, far_int16])

        # 2. Process all complete 160-sample (10ms) frames
        out_chunks = []
        while len(self._near_accumulator) >= self.FRAME_SIZE:
            near_frame = self._near_accumulator[: self.FRAME_SIZE]
            self._near_accumulator = self._near_accumulator[self.FRAME_SIZE :]

            far_frame = None
            if len(self._far_accumulator) >= self.FRAME_SIZE:
                far_frame = self._far_accumulator[: self.FRAME_SIZE]
                self._far_accumulator = self._far_accumulator[self.FRAME_SIZE :]

            out_chunk = self._processor.process(near_frame, far_frame)
            out_chunks.append(out_chunk)

        if not out_chunks:
            return np.zeros(0, dtype=np.float32)

        combined_int16 = np.concatenate(out_chunks)
        # Convert back to normalized float32 [-1.0, 1.0]
        return (combined_int16 / 32768.0).astype(np.float32)

    def flush(self) -> np.ndarray:
        """Process any remaining buffered sub-frame samples at the end of a stream."""
        if len(self._near_accumulator) == 0:
            return np.zeros(0, dtype=np.float32)

        rem_len = len(self._near_accumulator)
        padded_near = np.pad(self._near_accumulator, (0, self.FRAME_SIZE - rem_len))
        self._near_accumulator = np.zeros(0, dtype=np.int16)

        far_frame = None
        if len(self._far_accumulator) > 0:
            padded_far = np.pad(self._far_accumulator, (0, self.FRAME_SIZE - len(self._far_accumulator)))
            self._far_accumulator = np.zeros(0, dtype=np.int16)
            far_frame = padded_far

        out_chunk = self._processor.process(padded_near, far_frame)
        trimmed = out_chunk[:rem_len]
        return (trimmed / 32768.0).astype(np.float32)

    def reset(self) -> None:
        """Reset internal WebRTC filter states and accumulators."""
        if hasattr(self, "_processor") and self._processor is not None:
            try:
                self._processor.reset()
            except Exception:
                pass
        self._near_accumulator = np.zeros(0, dtype=np.int16)
        self._far_accumulator = np.zeros(0, dtype=np.int16)
