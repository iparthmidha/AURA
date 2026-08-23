"""Minimal standalone microphone capture diagnostic - tests if audio input works at all."""
import time
import threading
import numpy as np
import sounddevice as sd


def main():
    print("=" * 60)
    print("AURA MICROPHONE DIAGNOSTIC")
    print("=" * 60)

    # 1. List available devices
    print("\n[1] Available audio devices:")
    devices = sd.query_devices()
    default_input = sd.default.device[0] if isinstance(sd.default.device, (list, tuple)) else sd.default.device
    for i, dev in enumerate(devices):
        marker = " <-- DEFAULT INPUT" if i == default_input else ""
        if dev['max_input_channels'] > 0:
            print(f"  [{i}] {dev['name']} (inputs={dev['max_input_channels']}, rate={dev['default_samplerate']:.0f}){marker}")

    print(f"\n[2] Default input device index: {default_input}")
    default_dev_info = sd.query_devices(default_input, 'input')
    print(f"    Name: {default_dev_info['name']}")
    print(f"    Channels: {default_dev_info['max_input_channels']}")
    print(f"    Default SR: {default_dev_info['default_samplerate']}")

    # 2. Try opening stream at 16kHz mono
    print(f"\n[3] Opening 16kHz mono stream on device {default_input}...")
    chunk_count = 0
    peak_levels = []
    has_nonzero = False
    error_msg = None

    def callback(indata, frames, time_info, status):
        nonlocal chunk_count, has_nonzero
        if status:
            print(f"  Stream status: {status}")
        chunk_count += 1
        peak = float(np.max(np.abs(indata)))
        peak_levels.append(peak)
        if peak > 0.001:
            has_nonzero = True

    try:
        stream = sd.InputStream(
            samplerate=16000,
            channels=1,
            dtype="float32",
            blocksize=512,
            callback=callback,
        )
        stream.start()
        print("    Stream opened successfully. Recording 3 seconds...")
        time.sleep(3)
        stream.stop()
        stream.close()
        print(f"    Stream closed. Received {chunk_count} chunks in 3s.")
    except Exception as e:
        error_msg = str(e)
        print(f"    FAILED to open stream: {e}")

    # 3. Report
    print("\n[4] RESULTS:")
    if error_msg:
        print(f"    FAIL: Could not open microphone: {error_msg}")
        return

    if chunk_count == 0:
        print("    FAIL: No audio chunks received at all!")
        return

    expected_chunks = int(3 * 16000 / 512)
    print(f"    Chunks received: {chunk_count} (expected ~{expected_chunks})")

    if peak_levels:
        max_peak = max(peak_levels)
        avg_peak = sum(peak_levels) / len(peak_levels)
        print(f"    Peak level (max): {max_peak:.6f}")
        print(f"    Peak level (avg): {avg_peak:.6f}")

    if has_nonzero:
        print("    STATUS: PASS - Microphone is capturing audio with signal.")
    else:
        print("    STATUS: FAIL - All audio chunks are SILENT (peak < 0.001)")
        print("    This means Windows may be blocking mic access, or the mic is muted/broken.")
        print("    Check: Settings > Privacy > Microphone access")

    # 4. Quick VAD test
    print(f"\n[5] Quick Silero VAD test on captured audio...")
    try:
        from aura.voice.vad import SileroVAD
        vad = SileroVAD()
        # Feed silence to confirm VAD loads and runs
        silence = np.zeros(512, dtype=np.float32)
        prob, speaking = vad.process_chunk(silence)
        print(f"    VAD loaded successfully. Silence prob={prob:.4f}, speaking={speaking}")
    except Exception as e:
        print(f"    VAD test failed: {e}")

    # 5. Quick WebRTC test
    print(f"\n[6] Quick WebRTC processor test...")
    try:
        from aura.voice.webrtc import WebRTCAudioProcessor
        proc = WebRTCAudioProcessor()
        test_audio = np.random.randn(512).astype(np.float32) * 0.01
        processed = proc.process(test_audio)
        print(f"    WebRTC processor OK. Input={len(test_audio)}, Output={len(processed)}")
    except Exception as e:
        print(f"    WebRTC processor failed: {e}")

    print("\n" + "=" * 60)
    print("DIAGNOSTIC COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()
