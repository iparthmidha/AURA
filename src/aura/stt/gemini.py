"""Primary Cloud Speech-to-Text client using Google GenAI SDK (gemini-3.7-flash)."""

from concurrent.futures import ThreadPoolExecutor
import io
import time
import uuid
import wave
from typing import Callable, Optional
import numpy as np

from google import genai
from google.genai import types

from aura.stt.credentials import get_gemini_api_key
from aura.stt.provider import STTResult


DEFAULT_GEMINI_MODEL = "gemini-3.7-flash"

TRANSCRIPTION_INSTRUCTION = (
    "Transcribe the spoken audio accurately.\n"
    "Preserve the speaker's wording.\n"
    "The speaker may use English, Hindi, or Hinglish/code-switching.\n"
    "Do not answer the speaker.\n"
    "Do not execute commands.\n"
    "Do not explain.\n"
    "Do not translate.\n"
    "Return only the transcript."
)


def audio_to_wav_bytes(audio: np.ndarray, sample_rate: int = 16000) -> bytes:
    """Convert 1D float32 audio array to in-memory 16kHz mono 16-bit PCM WAV bytes.

    Strictly in-memory buffer without creating temporary files or writing to disk.
    """
    clipped = np.clip(audio, -1.0, 1.0)
    int16_data = (clipped * 32767.0).astype(np.int16)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)  # Mono
        wf.setsampwidth(2)  # 16-bit PCM (2 bytes)
        wf.setframerate(sample_rate)
        wf.writeframes(int16_data.tobytes())

    return buf.getvalue()


class GeminiSTTClient:
    """Primary asynchronous speech-to-text client powered by Gemini cloud transcription."""

    def __init__(
        self,
        model: str = DEFAULT_GEMINI_MODEL,
        api_key: Optional[str] = None,
        timeout_s: float = 15.0,
    ) -> None:
        self.model = model
        self._explicit_key = api_key
        self.timeout_s = timeout_s

        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="AuraGeminiSTT")
        self._generation: int = 0
        self._lock = io.open  # dummy placeholder, use threading.RLock below
        import threading
        self._lock = threading.RLock()

    @property
    def is_ready(self) -> bool:
        """Cloud STT is ready immediately without heavy local model loading."""
        return True

    @property
    def current_generation(self) -> int:
        """Return current cancellation generation identifier."""
        with self._lock:
            return self._generation

    def cancel_active(self) -> None:
        """Increment generation and cancel in-flight transcriptions."""
        with self._lock:
            self._generation += 1

    def shutdown(self) -> None:
        """Shut down background thread executor."""
        with self._lock:
            self._generation += 1
        self._executor.shutdown(wait=False, cancel_futures=True)

    def transcribe_async(
        self,
        audio: np.ndarray,
        on_result: Callable[[STTResult], None],
        on_error: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Asynchronously encode audio in RAM and request Gemini transcription.

        Returns unique request_id.
        """
        req_id = str(uuid.uuid4())
        with self._lock:
            gen = self._generation

        self._executor.submit(
            self._transcribe_worker,
            req_id,
            gen,
            audio,
            on_result,
            on_error,
        )
        return req_id

    def _transcribe_worker(
        self,
        req_id: str,
        gen: int,
        audio: np.ndarray,
        on_result: Callable[[STTResult], None],
        on_error: Optional[Callable[[str], None]],
    ) -> None:
        """Worker executing in background thread off the UI thread."""
        t0 = time.perf_counter()
        audio_dur_s = len(audio) / 16000.0

        # 1. Resolve API key
        key = self._explicit_key or get_gemini_api_key()
        if not key:
            err_msg = "Gemini API key not configured. Run 'aura-configure-gemini'."
            print(f"[Gemini STT] Error: {err_msg}")
            self._dispatch_error(gen, req_id, err_msg, on_error)
            return

        # 2. Convert in-memory audio to 16kHz mono WAV bytes
        try:
            wav_bytes = audio_to_wav_bytes(audio, sample_rate=16000)
        except Exception as e:
            err_msg = f"Failed to encode audio buffer: {e}"
            print(f"[Gemini STT] Error: {err_msg}")
            self._dispatch_error(gen, req_id, err_msg, on_error)
            return

        # 3. Call Google GenAI SDK
        try:
            client = genai.Client(api_key=key)
            audio_part = types.Part.from_bytes(
                data=wav_bytes,
                mime_type="audio/wav",
            )

            response = client.models.generate_content(
                model=self.model,
                contents=[
                    TRANSCRIPTION_INSTRUCTION,
                    audio_part,
                ],
            )

            raw_text = response.text or ""
            transcript = raw_text.strip()
            t1 = time.perf_counter()
            inference_time_s = t1 - t0

            # Technical logging without exposing transcript or API key
            print(f"[Gemini STT] Transcription completed in {inference_time_s:.2f}s (audio: {audio_dur_s:.2f}s)")

            result = STTResult(
                request_id=req_id,
                generation=gen,
                transcript=transcript,
                provider="gemini",
                model=self.model,
                audio_duration_s=audio_dur_s,
                inference_time_s=inference_time_s,
                success=True,
            )

            with self._lock:
                if self._generation == gen:
                    try:
                        on_result(result)
                    except Exception as e:
                        print(f"[Gemini STT] Error in result callback: {e}")
                else:
                    print(f"[Gemini STT] Discarded stale result for gen {gen} (current gen {self._generation})")

        except Exception as e:
            t1 = time.perf_counter()
            err_str = str(e)
            print(f"[Gemini STT] Request error ({t1 - t0:.2f}s): {err_str}")

            user_error = "Gemini speech service unavailable."
            if "API_KEY" in err_str.upper() or "AUTHENTICATION" in err_str.upper() or "401" in err_str or "403" in err_str:
                user_error = "Invalid Gemini API key. Run 'aura-configure-gemini'."

            self._dispatch_error(gen, req_id, user_error, on_error)

    def _dispatch_error(
        self,
        gen: int,
        req_id: str,
        err_msg: str,
        on_error: Optional[Callable[[str], None]],
    ) -> None:
        """Safely dispatch error to callback if generation is current."""
        with self._lock:
            if self._generation == gen and on_error:
                try:
                    on_error(err_msg)
                except Exception as e:
                    print(f"[Gemini STT] Error in error callback: {e}")
