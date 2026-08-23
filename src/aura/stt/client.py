"""Asynchronous client managing the isolated STT worker subprocess."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from typing import Callable, Optional
import uuid
import numpy as np

from aura.stt.config import STTConfig
from aura.stt.provider import STTResult
from aura.stt.protocol import (
    MSG_CANCEL,
    MSG_ERROR,
    MSG_INIT,
    MSG_READY,
    MSG_RESULT,
    MSG_SHUTDOWN,
    MSG_TRANSCRIBE,
    audio_to_b64,
    decode_message,
    encode_message,
)


class STTClient:
    """Client for isolated STT worker process execution."""

    def __init__(
        self,
        config: Optional[STTConfig] = None,
        worker_venv_python: Optional[Path] = None,
        on_ready: Optional[Callable[[dict], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.config = config or STTConfig()
        self.on_ready = on_ready
        self.on_error = on_error

        if worker_venv_python is None:
            # Default to services/stt_worker/.venv/Scripts/python.exe
            worker_venv_python = (
                Path(__file__).parent.parent.parent.parent
                / "services"
                / "stt_worker"
                / ".venv"
                / "Scripts"
                / "python.exe"
            )

        self._worker_python = worker_venv_python
        self._worker_script = (
            Path(__file__).parent.parent.parent.parent
            / "services"
            / "stt_worker"
            / "worker.py"
        )

        self._process: Optional[subprocess.Popen] = None
        self._listener_thread: Optional[threading.Thread] = None
        self._stderr_thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

        self._is_ready: bool = False
        self._generation: int = 0
        self._active_callbacks: dict[str, tuple[int, Callable[[STTResult], None], Callable[[str], None]]] = {}

    @property
    def is_ready(self) -> bool:
        """Return True if worker is initialized and model is resident in memory."""
        with self._lock:
            return self._is_ready

    @property
    def current_generation(self) -> int:
        """Return current cancellation generation identifier."""
        with self._lock:
            return self._generation

    def start(self) -> None:
        """Spawn the STT worker subprocess and send initialization message."""
        with self._lock:
            if self._process is not None and self._process.poll() is None:
                return

            if not self._worker_python.is_file():
                err = f"STT worker python executable not found at: {self._worker_python}"
                if self.on_error:
                    self.on_error(err)
                raise FileNotFoundError(err)

            if not self._worker_script.is_file():
                err = f"STT worker script not found at: {self._worker_script}"
                if self.on_error:
                    self.on_error(err)
                raise FileNotFoundError(err)

            self.config.validate()

            worker_env = os.environ.copy()
            worker_env["PYTHONUTF8"] = "1"
            worker_env["PYTHONIOENCODING"] = "utf-8"

            self._process = subprocess.Popen(
                [str(self._worker_python.resolve()), str(self._worker_script.resolve())],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                env=worker_env,
            )

            # Start background stdout listener thread
            self._listener_thread = threading.Thread(
                target=self._read_worker_stdout,
                daemon=True,
                name="AuraSTTWorkerListener",
            )
            self._listener_thread.start()

            # Start background stderr listener thread
            self._stderr_thread = threading.Thread(
                target=self._read_worker_stderr,
                daemon=True,
                name="AuraSTTWorkerStderrListener",
            )
            self._stderr_thread.start()

            # Send initialization message
            init_msg = encode_message(MSG_INIT, self.config.to_dict())
            self._send_raw(init_msg)

    def transcribe_async(
        self,
        audio: np.ndarray,
        on_result: Callable[[STTResult], None],
        on_error: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Asynchronously send audio buffer to STT worker for transcription.

        Returns unique request_id.
        """
        with self._lock:
            if not self._is_ready:
                err_msg = "STT worker is not ready"
                if on_error:
                    on_error(err_msg)
                raise RuntimeError(err_msg)

            req_id = str(uuid.uuid4())
            gen = self._generation

            self._active_callbacks[req_id] = (
                gen,
                on_result,
                on_error or (lambda err: None),
            )

            b64_audio = audio_to_b64(audio)
            payload = {
                "request_id": req_id,
                "generation": gen,
                "audio_base64": b64_audio,
                "audio_samples_count": len(audio),
                "duration_s": len(audio) / 16000.0,
            }
            msg = encode_message(MSG_TRANSCRIBE, payload)
            self._send_raw(msg)
            return req_id

    def cancel_active(self) -> None:
        """Increment generation and cancel in-flight transcriptions."""
        with self._lock:
            self._generation += 1
            self._active_callbacks.clear()
            msg = encode_message(MSG_CANCEL, {"generation": self._generation})
            self._send_raw(msg)

    def shutdown(self) -> None:
        """Gracefully shut down STT worker process and release all GPU resources."""
        with self._lock:
            self._is_ready = False
            self._generation += 1
            self._active_callbacks.clear()

            if self._process is not None:
                try:
                    shutdown_msg = encode_message(MSG_SHUTDOWN, {})
                    self._send_raw(shutdown_msg)
                    self._process.wait(timeout=2.0)
                except Exception:
                    try:
                        self._process.terminate()
                        self._process.wait(timeout=1.0)
                    except Exception:
                        self._process.kill()
                finally:
                    self._process = None

    def _send_raw(self, line: str) -> None:
        """Send raw line to worker stdin."""
        if self._process is not None and self._process.stdin is not None:
            try:
                self._process.stdin.write(line + "\n")
                self._process.stdin.flush()
            except Exception as e:
                print(f"[STTClient] Error writing to worker stdin: {e}")

    def _read_worker_stderr(self) -> None:
        """Background thread loop reading worker diagnostic messages from stderr."""
        if self._process is None or self._process.stderr is None:
            return
        for line in self._process.stderr:
            clean = line.strip()
            if clean:
                print(f"[STTWorker stderr] {clean}")

    def _read_worker_stdout(self) -> None:
        """Background thread loop reading responses from worker stdout."""
        if self._process is None or self._process.stdout is None:
            return

        for raw_line in self._process.stdout:
            line = raw_line.strip()
            if not line:
                continue

            try:
                msg_type, payload = decode_message(line)
            except Exception as e:
                print(f"[STTClient] Malformed response from worker: {e}")
                continue

            if msg_type == MSG_READY:
                with self._lock:
                    self._is_ready = True
                print(
                    f"[STTClient] Worker ready (profile: {payload.get('model_profile')}, "
                    f"device: {payload.get('device')}, compute: {payload.get('compute_type')}, "
                    f"loaded in {payload.get('load_time_s', 0):.2f}s)"
                )
                if self.on_ready:
                    try:
                        self.on_ready(payload)
                    except Exception as e:
                        print(f"[STTClient] Error in on_ready callback: {e}")

            elif msg_type == MSG_RESULT:
                req_id = payload.get("request_id", "")
                gen = payload.get("generation", 0)

                with self._lock:
                    callback_info = self._active_callbacks.pop(req_id, None)
                    current_gen = self._generation

                if callback_info:
                    req_gen, result_cb, error_cb = callback_info
                    # Reject stale result if generation changed
                    if req_gen == current_gen:
                        stt_res = STTResult(
                            request_id=req_id,
                            generation=gen,
                            transcript=payload.get("transcript", ""),
                            detected_language=payload.get("detected_language", "unknown"),
                            language_probability=payload.get("language_probability", 0.0),
                            audio_duration_s=payload.get("audio_duration_s", 0.0),
                            inference_time_s=payload.get("inference_time_s", 0.0),
                            model_profile=payload.get("model_profile", "unknown"),
                        )
                        try:
                            result_cb(stt_res)
                        except Exception as e:
                            print(f"[STTClient] Error in result callback: {e}")
                    else:
                        print(f"[STTClient] Discarded stale STT result for gen {req_gen} (current gen {current_gen})")

            elif msg_type == MSG_ERROR:
                req_id = payload.get("request_id")
                err_text = payload.get("error", "Unknown STT error")
                is_fatal = payload.get("fatal", False)

                print(f"[STTClient] Worker reported error: {err_text} (fatal: {is_fatal})")

                if req_id:
                    with self._lock:
                        callback_info = self._active_callbacks.pop(req_id, None)
                    if callback_info:
                        _, _, error_cb = callback_info
                        try:
                            error_cb(err_text)
                        except Exception as e:
                            print(f"[STTClient] Error in error callback: {e}")

                if is_fatal:
                    with self._lock:
                        self._is_ready = False
                    if self.on_error:
                        try:
                            self.on_error(err_text)
                        except Exception as e:
                            print(f"[STTClient] Error in on_error callback: {e}")
