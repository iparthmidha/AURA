"""Diagnostic: Does importing Stage 6 tools (pywinauto/pycaw COM) kill microphone capture?

Test plan:
  A) Capture mic BEFORE any Stage 6 imports (baseline)
  B) Import all Stage 6 tools (triggers pywinauto COM + pycaw COM)
  C) Capture mic AFTER Stage 6 imports
  D) Compare peak levels

If B causes silence in C but A worked, pywinauto/pycaw COM is the root cause.
"""
import time
import numpy as np
import sounddevice as sd


def capture_mic_3s(label: str) -> tuple[int, float, float]:
    """Capture 3 seconds of mic audio, return (chunk_count, max_peak, avg_peak)."""
    peaks = []
    count = 0

    def cb(indata, frames, time_info, status):
        nonlocal count
        count += 1
        peaks.append(float(np.max(np.abs(indata))))

    stream = sd.InputStream(
        samplerate=16000, channels=1, dtype="float32", blocksize=512, callback=cb
    )
    stream.start()
    time.sleep(3)
    stream.stop()
    stream.close()

    max_peak = max(peaks) if peaks else 0.0
    avg_peak = (sum(peaks) / len(peaks)) if peaks else 0.0
    has_signal = max_peak > 0.001

    print(f"  [{label}] chunks={count}, max_peak={max_peak:.6f}, avg_peak={avg_peak:.6f}, "
          f"signal={'YES' if has_signal else 'SILENT'}")
    return count, max_peak, avg_peak


def main():
    print("=" * 70)
    print("STAGE 6 COM REGRESSION DIAGNOSTIC")
    print("=" * 70)

    # --- Phase A: Baseline mic capture (no Stage 6 imports yet) ---
    print("\n[Phase A] Mic capture BEFORE Stage 6 imports...")
    a_count, a_max, a_avg = capture_mic_3s("BEFORE")

    # --- Phase B: Import Stage 6 tools (triggers pywinauto COM + pycaw) ---
    print("\n[Phase B] Importing Stage 6 tools (pywinauto, pycaw, win32api)...")
    import warnings
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        # This is the exact import chain from controller.py -> tools/__init__.py
        from aura.tools import create_default_tool_registry
        registry = create_default_tool_registry()
        for w in caught:
            print(f"  WARNING during import: {w.message}")

    tool_names = [t.name for t in registry.list_tools()]
    print(f"  Registered {len(tool_names)} tools: {', '.join(tool_names[:5])}...")

    # --- Phase C: Mic capture AFTER Stage 6 imports ---
    print("\n[Phase C] Mic capture AFTER Stage 6 imports...")
    c_count, c_max, c_avg = capture_mic_3s("AFTER")

    # --- Phase D: Verdict ---
    print("\n" + "=" * 70)
    print("VERDICT:")
    a_signal = a_max > 0.001
    c_signal = c_max > 0.001

    if a_signal and not c_signal:
        print("  CONFIRMED: Stage 6 imports KILLED microphone capture!")
        print("  Root cause: pywinauto/pycaw COM initialization corrupts WASAPI.")
    elif not a_signal and not c_signal:
        print("  BOTH phases are SILENT.")
        print("  Root cause is NOT Stage 6 imports — it's an OS/hardware issue.")
        print("  Check: Windows mic permissions, mic mute switch, bluetooth routing.")
    elif a_signal and c_signal:
        print("  BOTH phases captured audio. No regression detected.")
    else:
        print(f"  Unexpected: BEFORE signal={a_signal}, AFTER signal={c_signal}")
    print("=" * 70)


if __name__ == "__main__":
    main()
