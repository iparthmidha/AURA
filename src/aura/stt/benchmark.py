"""Developer CLI benchmark comparing STT profiles on a single volatile microphone utterance."""

import sys
import threading
import time
from pathlib import Path
import numpy as np

from aura.stt.client import STTClient, STTResult
from aura.stt.config import PROFILE_ACCURACY, PROFILE_TURBO, STTConfig
from aura.voice.worker import AudioWorker


TEST_PHRASES = [
    "1. 'Open Chrome and search for the latest artificial intelligence news.'",
    "2. 'Create a folder called College Projects inside Documents.'",
    "3. 'What's the difference between RAM and storage?'",
    "4. 'Chrome kholo aur YouTube pe data structures ki playlist search karo.'",
    "5. 'Mere Downloads folder mein latest PDF dhundo.'",
    "6. 'Volume thoda kam kar do aur brightness fifty percent kar do.'",
    "7. 'Kal mujhe assignment submit karna hai, remind kar dena.'",
    "8. 'Bhai ye error samajh nahi aa raha, screen dekh ke bata kya problem hai.'",
]


def run_benchmark_profile(
    profile_name: str,
    compute_type: str,
    audio_buffer: np.ndarray,
) -> tuple[dict, STTResult]:
    """Execute single STT profile in isolated worker process and record metrics."""
    config = STTConfig(
        model_profile=profile_name,
        compute_type=compute_type,
        device="cuda",
    )

    ready_event = threading.Event()
    ready_data = {}
    result_event = threading.Event()
    stt_result: list[STTResult] = []
    error_list: list[str] = []

    def on_ready(payload: dict) -> None:
        ready_data.update(payload)
        ready_event.set()

    def on_result(res: STTResult) -> None:
        stt_result.append(res)
        result_event.set()

    def on_error(err: str) -> None:
        error_list.append(err)
        ready_event.set()
        result_event.set()

    client = STTClient(
        config=config,
        on_ready=on_ready,
        on_error=on_error,
    )

    try:
        client.start()

        if not ready_event.wait(timeout=30.0) or error_list:
            err_msg = error_list[0] if error_list else "Timeout waiting for worker ready"
            raise RuntimeError(f"Failed to initialize {profile_name}: {err_msg}")

        client.transcribe_async(
            audio=audio_buffer,
            on_result=on_result,
            on_error=on_error,
        )

        if not result_event.wait(timeout=30.0) or not stt_result:
            err_msg = error_list[0] if error_list else "Timeout waiting for transcription"
            raise RuntimeError(f"Transcription failed for {profile_name}: {err_msg}")

        return ready_data, stt_result[0]
    finally:
        client.shutdown()


def main() -> int:
    """Run developer microphone benchmark comparison."""
    print("=" * 65)
    print("           AURA STT MULTILINGUAL DEVELOPER BENCHMARK")
    print("=" * 65)
    print("\nSuggested test phrases (English & Hinglish):")
    for phrase in TEST_PHRASES:
        print(f"  {phrase}")
    print("\nNote: Audio buffer is strictly volatile in RAM and will not be saved.")
    print("=" * 65)

    input("\nPress [Enter] when ready to speak your test phrase... ")

    speech_started_event = threading.Event()
    speech_finished_event = threading.Event()
    captured_audio: list[np.ndarray] = []
    audio_duration: list[float] = []

    def on_started() -> None:
        print("\n[Microphone Active] >>> Speech detected! Speaking... <<<")
        speech_started_event.set()

    def on_ended(duration_s: float, samples: int) -> None:
        print(f"[Microphone Active] Speech completed ({duration_s:.2f}s). Processing utterance in RAM...")

    def on_complete(audio: np.ndarray, duration_s: float) -> None:
        captured_audio.append(audio)
        audio_duration.append(duration_s)
        speech_finished_event.set()

    worker = AudioWorker(
        on_speech_started=on_started,
        on_speech_ended=on_ended,
        on_utterance_complete=on_complete,
    )

    print("\n[Microphone] Listening for speech... (Start speaking now)")
    worker.start()

    # 1. Wait for speech to start (prompt wait timeout)
    if not speech_started_event.wait(timeout=20.0):
        worker.stop()
        print("\n[Error] No speech detected within 20s timeout. Exiting benchmark.")
        return 1

    # 2. Once speech has started, wait for VAD endpoint to complete utterance (active speech timeout)
    if not speech_finished_event.wait(timeout=30.0) or not captured_audio:
        worker.stop()
        print("\n[Error] Utterance exceeded 30s maximum duration limit. Exiting benchmark.")
        return 1

    worker.stop()
    audio_data = captured_audio[0]
    total_dur_s = audio_duration[0]
    print(f"\nCaptured Volatile Audio: {total_dur_s:.2f}s ({len(audio_data)} samples at 16kHz)")

    # 1. Benchmark Profile A: whisper-large-v3-turbo (float16)
    print("\n" + "-" * 65)
    print(f"Running Candidate A: {PROFILE_TURBO} (CUDA float16)...")
    print("-" * 65)
    try:
        ready_a, res_a = run_benchmark_profile(PROFILE_TURBO, "float16", audio_data)
    except Exception as e:
        print(f"[Candidate A Failed]: {e}")
        return 1

    # 2. Benchmark Profile B: whisper-large-v3 (float16)
    print("\n" + "-" * 65)
    print(f"Running Candidate B: {PROFILE_ACCURACY} (CUDA float16)...")
    print("-" * 65)
    try:
        ready_b, res_b = run_benchmark_profile(PROFILE_ACCURACY, "float16", audio_data)
    except Exception as e:
        print(f"[Candidate B Failed]: {e}")
        return 1

    # Print Final Comparison Report
    rtf_a = (res_a.inference_time_s / total_dur_s) if total_dur_s > 0 else 0.0
    rtf_b = (res_b.inference_time_s / total_dur_s) if total_dur_s > 0 else 0.0

    print("\n" + "=" * 65)
    print("                  STT BENCHMARK COMPARISON REPORT")
    print("=" * 65)
    print(f"INPUT DURATION: {total_dur_s:.2f} sec\n")

    print(f"PROFILE A: {PROFILE_TURBO.upper()}")
    print(f"Transcript:         \"{res_a.transcript}\"")
    print(f"Detected Language:  {res_a.detected_language} (prob: {res_a.language_probability:.2f})")
    print(f"Model Load Time:    {ready_a.get('load_time_s', 0):.2f}s")
    print(f"Inference Latency:  {res_a.inference_time_s:.2f}s")
    print(f"Real-Time Factor:   {rtf_a:.2f}x (Lower is faster)")
    print(f"Compute Type:       float16 (CUDA)")

    print(f"\nPROFILE B: {PROFILE_ACCURACY.upper()}")
    print(f"Transcript:         \"{res_b.transcript}\"")
    print(f"Detected Language:  {res_b.detected_language} (prob: {res_b.language_probability:.2f})")
    print(f"Model Load Time:    {ready_b.get('load_time_s', 0):.2f}s")
    print(f"Inference Latency:  {res_b.inference_time_s:.2f}s")
    print(f"Real-Time Factor:   {rtf_b:.2f}x (Lower is faster)")
    print(f"Compute Type:       float16 (CUDA)")
    print("=" * 65)
    print("\nBenchmark completed. Audio buffer discarded from RAM.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
