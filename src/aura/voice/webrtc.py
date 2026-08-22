"""WebRTC Acoustic Echo Cancellation, Noise Suppression, and AGC processor."""

from typing import Optional
import numpy as np
import pywebrtc_audio


class WebRTCAudioProcessor:
    """Wrapper around pywebrtc_audio for 16kHz mono audio preprocessing."""

    FRAME_SIZE: int = 160  # 10ms at 16kHz
    SAMPLE_RATE: int = 16000

    def __init__(
        self,
        echo_cancellation: bool = True,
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

    def process(
        self, near: np.ndarray, far: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """Process a near-end audio buffer (and optional far-end render reference).

        Expects 1D numpy array. Returns preprocessed float32 numpy array with matching shape.
        """
        if near.size == 0:
            return near.astype(np.float32)

        # Convert near float32 [-1.0, 1.0] to int16 [-32768, 32767]
        if near.dtype == np.float32:
            near_int16 = np.clip(near * 32767.0, -32768, 32767).astype(np.int16)
        else:
            near_int16 = near.astype(np.int16)

        far_int16 = None
        if far is not None and far.size > 0:
            if far.dtype == np.float32:
                far_int16 = np.clip(far * 32767.0, -32768, 32767).astype(np.int16)
            else:
                far_int16 = far.astype(np.int16)

        # Process in 160-sample (10ms) chunks
        processed_chunks = []
        total_samples = len(near_int16)

        for i in range(0, total_samples, self.FRAME_SIZE):
            chunk = near_int16[i : i + self.FRAME_SIZE]
            if len(chunk) < self.FRAME_SIZE:
                # Pad last chunk if needed
                padded = np.pad(chunk, (0, self.FRAME_SIZE - len(chunk)))
                if far_int16 is not None and len(far_int16) >= i + self.FRAME_SIZE:
                    far_chunk = far_int16[i : i + self.FRAME_SIZE]
                elif self._echo_cancellation:
                    far_chunk = np.zeros(self.FRAME_SIZE, dtype=np.int16)
                else:
                    far_chunk = None

                out_chunk = self._processor.process(padded, far_chunk)
                processed_chunks.append(out_chunk[: len(chunk)])
            else:
                if far_int16 is not None and len(far_int16) >= i + self.FRAME_SIZE:
                    far_chunk = far_int16[i : i + self.FRAME_SIZE]
                elif self._echo_cancellation:
                    far_chunk = np.zeros(self.FRAME_SIZE, dtype=np.int16)
                else:
                    far_chunk = None

                out_chunk = self._processor.process(chunk, far_chunk)
                processed_chunks.append(out_chunk)

        if not processed_chunks:
            return np.array([], dtype=np.float32)

        combined_int16 = np.concatenate(processed_chunks)
        # Convert back to normalized float32
        return (combined_int16 / 32768.0).astype(np.float32)

    def reset(self) -> None:
        """Reset internal WebRTC filter states."""
        self._processor.reset()
