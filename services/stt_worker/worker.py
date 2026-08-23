"""Standalone faster-whisper STT worker process for AURA with bounded language fallback policy."""

import os
import sys
from pathlib import Path
import time
import json
import base64
import numpy as np


# 1. Force UTF-8 encoding on Windows standard streams
if sys.platform == "win32":
    if hasattr(sys.stdin, "reconfigure"):
        try:
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


# 2. Process-local DLL discovery for NVIDIA CUDA runtime wheels on Windows
def _setup_cuda_dll_paths() -> None:
    if sys.platform == "win32":
        venv_root = Path(sys.prefix)
        site_packages = venv_root / "Lib" / "site-packages"
        if site_packages.is_dir():
            dll_dirs = [str(p.resolve()) for p in site_packages.glob("nvidia/*/bin") if p.is_dir()]
            if dll_dirs:
                os.environ["PATH"] = ";".join(dll_dirs) + ";" + os.environ.get("PATH", "")
                for d in dll_dirs:
                    try:
                        os.add_dll_directory(d)
                    except Exception:
                        pass


_setup_cuda_dll_paths()

# 3. Import ML libraries after DLL paths are configured
import ctranslate2
import faster_whisper


SUPPORTED_LANGUAGES = {"en", "hi", "ur"}
PHANTOM_ARTIFACTS = {
    "thank you.",
    "thank you",
    "thanks for watching!",
    "thanks for watching.",
    "subtitles by",
    "so, please.",
    "y luego va.",
    "e aí, galho, pedo.",
}


def send_response(msg_type: str, payload: dict) -> None:
    r"""Write protocol response to stdout and flush immediately.

    Uses ensure_ascii=True to escape Unicode sequences (\uXXXX) across the wire,
    preventing any legacy Windows console code-page encoding errors.
    """
    msg = {
        "version": "1.0",
        "type": msg_type,
        "payload": payload,
    }
    sys.stdout.write(json.dumps(msg, ensure_ascii=True) + "\n")
    sys.stdout.flush()


def _decode_pass(
    model: faster_whisper.WhisperModel,
    audio_array: np.ndarray,
    beam_size: int,
    language: str | None,
    temperature: float = 0.0,
    no_speech_threshold: float = 0.6,
) -> tuple[str, str, float, float, float]:
    """Execute single decode pass. Returns (transcript, language, lang_prob, avg_logprob, avg_no_speech_prob)."""
    segments, info = model.transcribe(
        audio_array,
        beam_size=beam_size,
        language=language,
        temperature=temperature,
        no_speech_threshold=no_speech_threshold,
        condition_on_previous_text=False,
        vad_filter=False,
    )
    segment_list = list(segments)
    texts = [s.text.strip() for s in segment_list if s.text.strip()]
    transcript = " ".join(texts).strip()

    det_lang = getattr(info, "language", language or "en")
    lang_prob = getattr(info, "language_probability", 0.0)

    if segment_list:
        avg_logprob = sum(s.avg_logprob for s in segment_list) / len(segment_list)
        avg_no_speech = sum(s.no_speech_prob for s in segment_list) / len(segment_list)
    else:
        avg_logprob = -10.0
        avg_no_speech = 1.0

    return transcript, det_lang, lang_prob, avg_logprob, avg_no_speech


def main() -> int:
    """Main worker loop handling commands over stdin."""
    model: faster_whisper.WhisperModel | None = None
    active_config: dict = {}

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue

        try:
            msg = json.loads(line)
            msg_type = msg.get("type")
            payload = msg.get("payload", {})
        except Exception as e:
            sys.stderr.write(f"[Worker Error] Invalid JSON input: {e}\n")
            sys.stderr.flush()
            send_response("ERROR", {"error": f"Invalid JSON input: {e}", "fatal": False})
            continue

        if msg_type == "INIT":
            try:
                active_config = payload
                model_path = payload.get("model_path")
                device = payload.get("device", "cuda")
                compute_type = payload.get("compute_type", "float16")

                t0 = time.perf_counter()
                model = faster_whisper.WhisperModel(
                    model_path,
                    device=device,
                    compute_type=compute_type,
                )
                t1 = time.perf_counter()
                load_time_s = t1 - t0

                send_response(
                    "READY",
                    {
                        "model_profile": payload.get("model_profile"),
                        "device": device,
                        "compute_type": compute_type,
                        "load_time_s": load_time_s,
                        "cuda_device_count": ctranslate2.get_cuda_device_count() if device == "cuda" else 0,
                    },
                )
            except Exception as e:
                sys.stderr.write(f"[Worker Error] Model initialization failed: {e}\n")
                sys.stderr.flush()
                send_response(
                    "ERROR",
                    {"error": f"Failed to initialize STT model: {e}", "fatal": True},
                )

        elif msg_type == "TRANSCRIBE":
            req_id = payload.get("request_id", "")
            gen = payload.get("generation", 0)

            if model is None:
                send_response(
                    "ERROR",
                    {"request_id": req_id, "generation": gen, "error": "STT model not initialized", "fatal": False},
                )
                continue

            try:
                b64_audio = payload.get("audio_base64", "")
                raw_bytes = base64.b64decode(b64_audio.encode("ascii"))
                audio_array = np.frombuffer(raw_bytes, dtype=np.float32)

                audio_duration_s = len(audio_array) / 16000.0
                beam_size = active_config.get("beam_size", 5)
                forced_lang = active_config.get("language", None)
                temperature = active_config.get("temperature", 0.0)
                no_speech_thresh = active_config.get("no_speech_threshold", 0.6)

                t0 = time.perf_counter()

                # Pass 1: Auto-detection (or explicit language if configured)
                transcript, det_lang, lang_prob, avg_logprob, avg_no_speech = _decode_pass(
                    model, audio_array, beam_size, forced_lang, temperature, no_speech_thresh
                )

                # Check if Pass 1 gave an unsupported language or low-confidence hallucination
                needs_fallback = False
                if forced_lang is None:
                    if det_lang not in SUPPORTED_LANGUAGES:
                        needs_fallback = True
                    elif lang_prob < 0.45 and avg_logprob < -0.9:
                        needs_fallback = True
                    elif transcript.lower() in PHANTOM_ARTIFACTS and avg_no_speech > 0.5:
                        needs_fallback = True

                # Controlled Fallback Pass for English / Hindi
                if needs_fallback:
                    text_en, _, _, logprob_en, nospeech_en = _decode_pass(
                        model, audio_array, beam_size, "en", temperature, no_speech_thresh
                    )
                    text_hi, _, _, logprob_hi, nospeech_hi = _decode_pass(
                        model, audio_array, beam_size, "hi", temperature, no_speech_thresh
                    )

                    # Filter out phantom noise artifacts
                    if nospeech_en > 0.75 and nospeech_hi > 0.75:
                        transcript = ""
                        det_lang = "en"
                        lang_prob = 0.0
                    elif logprob_en >= logprob_hi:
                        transcript = text_en
                        det_lang = "en"
                        lang_prob = 1.0 - nospeech_en
                    else:
                        transcript = text_hi
                        det_lang = "hi"
                        lang_prob = 1.0 - nospeech_hi

                # Final phantom artifact suppression
                if transcript.lower() in PHANTOM_ARTIFACTS and avg_no_speech > 0.5:
                    transcript = ""

                t1 = time.perf_counter()
                inference_time_s = t1 - t0

                send_response(
                    "RESULT",
                    {
                        "request_id": req_id,
                        "generation": gen,
                        "transcript": transcript,
                        "detected_language": det_lang,
                        "language_probability": lang_prob,
                        "audio_duration_s": audio_duration_s,
                        "inference_time_s": inference_time_s,
                        "model_profile": active_config.get("model_profile", "unknown"),
                    },
                )
            except Exception as e:
                sys.stderr.write(f"[Worker Error] Transcription exception: {e}\n")
                sys.stderr.flush()
                send_response(
                    "ERROR",
                    {"request_id": req_id, "generation": gen, "error": f"Transcription error: {e}", "fatal": False},
                )

        elif msg_type == "CANCEL":
            req_id = payload.get("request_id", "")
            gen = payload.get("generation", 0)
            send_response("CANCELLED", {"request_id": req_id, "generation": gen})

        elif msg_type == "SHUTDOWN":
            model = None
            break

    return 0


if __name__ == "__main__":
    sys.exit(main())
