"""Developer CLI smoke test for Gemini Cloud STT transcription."""

import sys
import threading
import numpy as np

from aura.stt.credentials import has_gemini_api_key
from aura.stt.gemini import GeminiSTTClient
from aura.stt.provider import STTResult
from aura.voice.worker import AudioWorker


TEST_SUGGESTIONS = [
    "1. 'Open Chrome and search for the latest artificial intelligence news.'",
    "2. 'Chrome kholo aur YouTube pe data structures ki playlist search karo.'",
    "3. 'Mere Downloads folder mein latest PDF dhundo.'",
    "4. 'Hello'",
]


def main() -> int:
    """Run interactive Gemini Cloud STT smoke test."""
    print("=" * 68)
    print("             AURA GEMINI CLOUD STT SMOKE TEST")
    print("=" * 68)

    if not has_gemini_api_key():
        print("\n[Error] Gemini API key not found in Windows Credential Manager.")
        print("Please run the configuration tool first:")
        print("  & uv run aura-configure-gemini")
        return 1

    print("\nSuggested test phrases:")
    for s in TEST_SUGGESTIONS:
        print(f"  {s}")

    print("\nAudio buffer is volatile in RAM and will not be saved to disk.")
    print("=" * 68)

    try:
        input("\nPress [Enter] when ready to speak your test phrase... ")
    except (EOFError, KeyboardInterrupt):
        return 0

    speech_started = threading.Event()
    speech_completed = threading.Event()
    captured_data: list[tuple[np.ndarray, np.ndarray, float]] = []

    def on_started() -> None:
        print("\n[Microphone Active] >>> Speech detected! Speaking... <<<")
        speech_started.set()

    def on_diag_complete(raw_audio: np.ndarray, clean_audio: np.ndarray, dur: float) -> None:
        captured_data.append((raw_audio, clean_audio, dur))
        speech_completed.set()

    worker = AudioWorker(
        on_speech_started=on_started,
        on_diagnostic_utterance_complete=on_diag_complete,
    )

    print("\n[Microphone] Listening for speech... (Start speaking now)")
    worker.start()

    if not speech_started.wait(timeout=20.0):
        worker.stop()
        print("\n[Error] No speech detected within 20s timeout. Exiting.")
        return 1

    if not speech_completed.wait(timeout=30.0) or not captured_data:
        worker.stop()
        print("\n[Error] Utterance capture timed out. Exiting.")
        return 1

    worker.stop()
    raw_audio, _, total_dur = captured_data[0]
    print(f"\nUtterance captured: {total_dur:.2f}s ({len(raw_audio)} raw samples at 16kHz)")
    print("Transmitting audio payload to Gemini (gemini-3.7-flash)...")

    client = GeminiSTTClient()
    result_event = threading.Event()
    results: list[STTResult] = []
    errors: list[str] = []

    def on_result(res: STTResult) -> None:
        results.append(res)
        result_event.set()

    def on_error(err: str) -> None:
        errors.append(err)
        result_event.set()

    try:
        client.transcribe_async(
            audio=raw_audio,
            on_result=on_result,
            on_error=on_error,
        )

        if not result_event.wait(timeout=20.0):
            print("\n[Error] Cloud transcription request timed out.")
            return 1

        if errors or not results:
            err_text = errors[0] if errors else "Unknown transcription error"
            print(f"\n[Error] Gemini Cloud STT failed: {err_text}")
            return 1

        res = results[0]
        print("\n" + "=" * 68)
        print("                  GEMINI TRANSCRIPTION RESULT")
        print("=" * 68)
        print(f"Transcript:        \"{res.transcript}\"")
        print(f"Provider:          {res.provider}")
        print(f"Model:             {res.model}")
        print(f"Audio Duration:    {res.audio_duration_s:.2f}s")
        print(f"Inference Latency: {res.inference_time_s:.2f}s")
        print("=" * 68)
        print("\nSmoke test complete. Audio buffers discarded from memory.\n")
        return 0

    finally:
        client.shutdown()


if __name__ == "__main__":
    sys.exit(main())
