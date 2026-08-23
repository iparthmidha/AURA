"""Developer smoke test CLI for Gemini Live real-time bidirectional voice conversation."""

import asyncio
import signal
import sys
import threading
import time
from typing import Optional

from aura.ai.live.client import GeminiLiveClient
from aura.ai.live.config import GeminiLiveConfig, DEFAULT_LIVE_MODEL, DEFAULT_VOICE_NAME
from aura.stt.credentials import get_gemini_api_key, has_gemini_api_key
from aura.voice.player import SpeakerPlayer
from aura.voice.worker import AudioWorker


def main() -> None:
    """Run interactive Gemini Live real-time bidirectional voice smoke test."""
    print("====================================================================")
    print("             AURA GEMINI LIVE REAL-TIME VOICE TEST")
    print(f" Model: {DEFAULT_LIVE_MODEL} | Voice: {DEFAULT_VOICE_NAME}")
    print("====================================================================")

    if not has_gemini_api_key():
        print("\n[Error] Gemini API key not found.")
        print("Please configure your API key first using:")
        print('  & "C:\\Users\\LENOVO\\.local\\bin\\uv.exe" run aura-configure-gemini\n')
        sys.exit(1)

    print("\nSuggested test phrases:")
    print("  1. 'Hello AURA, how are you?'")
    print("  2. 'What is the difference between RAM and storage?'")
    print("  3. 'Data structures kya hote hain simple language mein samjhao.'")
    print("  4. (Try interrupting while AURA is speaking)\n")
    print("Press Ctrl+C or Enter to end test session.\n")

    input("Press [Enter] to start real-time Live session...")
    print("\n[Connecting] Initializing Gemini Live connection...")

    stop_event = threading.Event()
    first_chunk_received = threading.Event()
    speech_end_time = 0.0

    # 1. Initialize speaker player
    speaker = SpeakerPlayer(
        sample_rate=24000,
        on_playback_started=lambda: print("\n[AURA Speaker] >>> Speaking response... <<<"),
        on_playback_ended=lambda: print("\n[AURA Speaker] Finished speaking. Listening for next turn..."),
    )

    # 2. Forward render frame to AudioWorker AEC
    audio_worker = None

    def on_render_frame(frame):
        if audio_worker is not None:
            audio_worker.feed_render_frame(frame)

    speaker.on_render_frame = on_render_frame

    # 3. Initialize Live Client
    def on_session_ready():
        print("\n[Gemini Live] Session established! Microphone is now streaming.")
        print("[Microphone] >>> Listening active. Start speaking naturally! <<<\n")

    def on_input_transcript(text: str):
        print(f'\n[User Speech Recognized] "{text}"')

    def on_output_transcript(text: str):
        print(f'\n[AURA Response Text] "{text}"')

    def on_audio_chunk(data: bytes):
        nonlocal speech_end_time
        if not first_chunk_received.is_set():
            first_chunk_received.set()
            if speech_end_time > 0:
                latency = time.perf_counter() - speech_end_time
                print(f"[Latency] Time to first audio chunk: {latency:.2f}s")
        speaker.play_chunk(data)

    def on_turn_complete():
        print("[Gemini Live] Model turn generation complete.")

    def on_interrupted():
        print("[Gemini Live] Server detected user interruption / barge-in. Flushing audio.")
        speaker.flush()

    def on_error(err_msg: str):
        print(f"\n[Gemini Live Error] {err_msg}")

    live_client = GeminiLiveClient(
        on_session_ready=on_session_ready,
        on_input_transcript=on_input_transcript,
        on_output_transcript=on_output_transcript,
        on_audio_chunk=on_audio_chunk,
        on_turn_complete=on_turn_complete,
        on_interrupted=on_interrupted,
        on_error=on_error,
    )

    # 4. Initialize Audio Worker
    def on_speech_started():
        print("[Microphone] Speech started...")
        if speaker.is_playing:
            print("[AURA] Barge-in detected locally! Flushing speaker playback.")
            speaker.flush()

    def on_speech_ended(duration_s: float, total_samples: int):
        nonlocal speech_end_time
        speech_end_time = time.perf_counter()
        first_chunk_received.clear()
        print(f"[Microphone] Speech ended ({duration_s:.2f}s). Waiting for AURA response...")

    def on_audio_chunk_captured(pcm_bytes: bytes):
        live_client.send_audio(pcm_bytes)

    audio_worker = AudioWorker(
        on_speech_started=on_speech_started,
        on_speech_ended=on_speech_ended,
        on_audio_chunk=on_audio_chunk_captured,
        stream_continuous=True,
    )

    # Start systems
    speaker.start()
    live_client.connect()
    audio_worker.start()

    try:
        input("\n>>> Real-time conversation is ACTIVE across multiple turns. <<<\n>>> Speak naturally. Press [Enter] or Ctrl+C to stop session... <<<\n\n")
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        print("\n\n[Shutting down] Closing Live session and audio streams...")
        audio_worker.stop()
        speaker.flush()
        speaker.stop()
        live_client.disconnect()
        print("[Done] Session closed cleanly. Goodbye!")


if __name__ == "__main__":
    main()
