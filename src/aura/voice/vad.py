"""Silero VAD ONNX voice activity detection and speech endpoint tracker."""

from pathlib import Path
from typing import Callable, Optional
import numpy as np
import onnxruntime as ort


class SileroVAD:
    """Silero VAD v5 ONNX engine with stateful speech endpoint detection."""

    CHUNK_SIZE: int = 512  # 32ms at 16kHz
    SAMPLE_RATE: int = 16000

    def __init__(
        self,
        model_path: Optional[Path] = None,
        speech_threshold: float = 0.5,
        silence_threshold: float = 0.35,
        min_speech_duration_ms: int = 96,
        silence_duration_ms: int = 500,
        on_speech_started: Optional[Callable[[], None]] = None,
        on_speech_ended: Optional[Callable[[float, int], None]] = None,
    ) -> None:
        if model_path is None:
            from aura.core.paths import get_resource_path
            model_path = get_resource_path(Path("voice") / "assets" / "silero_vad.onnx")

        if not model_path.is_file():
            raise FileNotFoundError(f"Silero VAD ONNX model not found at {model_path}")

        # Configure ONNX Runtime session for CPU
        opts = ort.SessionOptions()
        opts.inter_op_num_threads = 1
        opts.intra_op_num_threads = 1
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

        self._session = ort.InferenceSession(
            str(model_path.resolve()),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )

        self.speech_threshold = speech_threshold
        self.silence_threshold = silence_threshold
        self.min_speech_frames = int(min_speech_duration_ms / 32)
        self.silence_frames_threshold = int(silence_duration_ms / 32)

        self.on_speech_started = on_speech_started
        self.on_speech_ended = on_speech_ended

        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._sr = np.array(self.SAMPLE_RATE, dtype=np.int64)

        # Endpoint tracking state
        self._is_speaking = False
        self._speech_frame_count = 0
        self._silence_frame_count = 0
        self._total_speech_samples = 0

    def compute_probability(self, chunk: np.ndarray) -> float:
        """Run inference on a single 512-sample float32 audio chunk.

        Returns speech probability between 0.0 and 1.0.
        """
        if len(chunk) != self.CHUNK_SIZE:
            raise ValueError(f"Expected {self.CHUNK_SIZE} samples, got {len(chunk)}")

        x = chunk.reshape(1, self.CHUNK_SIZE).astype(np.float32)
        outputs = self._session.run(
            None,
            {"input": x, "state": self._state, "sr": self._sr},
        )
        prob = float(outputs[0][0][0])
        self._state = outputs[1]
        return prob

    def process_chunk(self, chunk: np.ndarray) -> tuple[float, bool]:
        """Process chunk through VAD and update endpoint state machine.

        Returns (speech_probability, is_currently_speaking).
        """
        prob = self.compute_probability(chunk)

        if prob >= self.speech_threshold:
            self._silence_frame_count = 0
            self._speech_frame_count += 1
            self._total_speech_samples += len(chunk)

            if not self._is_speaking and self._speech_frame_count >= self.min_speech_frames:
                self._is_speaking = True
                if self.on_speech_started:
                    try:
                        self.on_speech_started()
                    except Exception as e:
                        print(f"[SileroVAD] Error in on_speech_started callback: {e}")

        elif prob < self.silence_threshold:
            if self._is_speaking:
                self._silence_frame_count += 1
                self._total_speech_samples += len(chunk)

                if self._silence_frame_count >= self.silence_frames_threshold:
                    duration_s = self._total_speech_samples / self.SAMPLE_RATE
                    total_samples = self._total_speech_samples
                    self._is_speaking = False
                    self._speech_frame_count = 0
                    self._silence_frame_count = 0
                    self._total_speech_samples = 0

                    if self.on_speech_ended:
                        try:
                            self.on_speech_ended(duration_s, total_samples)
                        except Exception as e:
                            print(f"[SileroVAD] Error in on_speech_ended callback: {e}")
            else:
                self._speech_frame_count = 0
                self._silence_frame_count = 0

        return prob, self._is_speaking

    def reset(self) -> None:
        """Reset internal recurrent states and tracking counters."""
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._is_speaking = False
        self._speech_frame_count = 0
        self._silence_frame_count = 0
        self._total_speech_samples = 0
