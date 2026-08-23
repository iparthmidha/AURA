"""Developer diagnostic tool comparing raw microphone vs WebRTC-processed audio on the same utterance."""

import sys
import threading
import time
import numpy as np

from aura.stt.client import STTClient, STTResult
from aura.stt.config import PROFILE_TURBO, STTConfig
from aura.voice.worker import AudioWorker


def compute_audio_metrics(audio: np.ndarray) -> tuple[float, float, float, float]:
    """Compute (duration_s, rms, peak_amp, clipping_pct) on 1D float32 audio."""
    if len(audio) == 0:
        return 0.0, 0.0, 0.0, 0.0

    duration_s = len(audio) / 16000.0
    rms = float(np.sqrt(np.mean(audio**2)))
    peak = float(np.max(np.abs(audio)))
    clipping_pct = float(np.mean(np.abs(audio) >= 0.99) * 100.0)
    return duration_s, rms, peak, clipping_pct


def transcribe_single_buffer(client: STTClient, audio: np.ndarray) -> STTResult:
    """Transcribe a single audio buffer via STTClient synchronously."""
    result_event = threading.Event()
    results: list[STTResult] = []
    errors: list[str] = []

    def on_res(res: STTResult) -> None:
        results.append(res)
        result_event.set()

    def on_err(err: str) -> None:
        errors.append(err)
        result_event.set()

    client.transcribe_async(audio, on_result=on_res, on_error=on_err)

    if not result_event.wait(timeout=30.0) or not results:
        err_text = errors[0] if errors else "Transcription timed out"
        raise RuntimeError(err_text)

    return results[0]


def main() -> int:
    """Run interactive raw vs processed audio diagnostic."""
    print("=" * 70)
    print("         AURA AUDIO & PREPROCESSING STT DIAGNOSTIC TOOL")
    print("=" * 70)
    print("\nThis tool captures ONE spoken phrase and transcribes BOTH:")
    print("  A. Raw microphone audio (before WebRTC preprocessing)")
    print("  B. WebRTC processed audio (Echo Cancellation / NS / AGC)")
    print("\nUsing profile: large-v3-turbo (CUDA float16)")
    print("Audio buffers remain volatile in RAM and are discarded immediately.")
    print("=" * 70)

    try:
        input("\nPress [Enter] when ready to speak your diagnostic phrase... ")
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
        print("\n[Error] No speech detected within 20s timeout. Exiting diagnostic.")
        return 1

    if not speech_completed.wait(timeout=30.0) or not captured_data:
        worker.stop()
        print("\n[Error] Utterance capture timed out. Exiting diagnostic.")
        return 1

    worker.stop()
    raw_audio, clean_audio, total_dur = captured_data[0]
    print(f"\nUtterance captured: {total_dur:.2f}s ({len(clean_audio)} samples at 16kHz)")

    # 1. Compute acoustic metrics
    raw_dur, raw_rms, raw_peak, raw_clip = compute_audio_metrics(raw_audio)
    clean_dur, clean_rms, clean_peak, clean_clip = compute_audio_metrics(clean_audio)

    # 2. Initialize STT Client
    ready_event = threading.Event()
    init_errors: list[str] = []

    client = STTClient(
        config=STTConfig(model_profile=PROFILE_TURBO, compute_type="float16", device="cuda"),
        on_ready=lambda payload: ready_event.set(),
        on_error=lambda err: (init_errors.append(err), ready_event.set()),
    )

    print("\nInitializing STT worker (large-v3-turbo CUDA)...")
    try:
        client.start()

        if not ready_event.wait(timeout=30.0) or init_errors:
            err_msg = init_errors[0] if init_errors else "STT worker initialization timed out"
            print(f"[Error] Failed to initialize STT worker: {err_msg}")
            return 1

        print("Transcribing RAW audio buffer...")
        res_raw = transcribe_single_buffer(client, raw_audio)

        print("Transcribing WEBRTC PROCESSED audio buffer...")
        res_clean = transcribe_single_buffer(client, clean_audio)

    finally:
        client.shutdown()

    # 3. Print side-by-side diagnostic comparison report
    print("\n" + "=" * 70)
    print("                     AUDIO DIAGNOSTIC REPORT")
    print("=" * 70)
    print(f"{'METRIC':<25} | {'RAW AUDIO (Pre-WebRTC)':<20} | {'WEBRTC PROCESSED':<20}")
    print("-" * 70)
    print(f"{'Duration':<25} | {raw_dur:<20.2f}s | {clean_dur:<20.2f}s")
    print(f"{'RMS Amplitude':<25} | {raw_rms:<20.4f} | {clean_rms:<20.4f}")
    print(f"{'Peak Amplitude':<25} | {raw_peak:<20.4f} | {clean_peak:<20.4f}")
    print(f"{'Clipping Percentage':<25} | {raw_clip:<20.2f}% | {clean_clip:<20.2f}%")
    print("-" * 70)
    print(f"{'Transcript (Raw)':<25} | \"{res_raw.transcript}\"")
    print(f"{'Transcript (Clean)':<25} | \"{res_clean.transcript}\"")
    print("-" * 70)
    print(f"{'Detected Language':<25} | {res_raw.detected_language} (prob: {res_raw.language_probability:.2f}) | {res_clean.detected_language} (prob: {res_clean.language_probability:.2f})")
    print(f"{'Inference Latency':<25} | {res_raw.inference_time_s:<20.2f}s | {res_clean.inference_time_s:<20.2f}s")
    print("=" * 70)
    print("\nDiagnostic complete. All volatile memory buffers destroyed.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
