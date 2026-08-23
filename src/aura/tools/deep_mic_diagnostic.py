"""Deep mic diagnostic: test ALL available input devices to find one that actually captures audio."""
import time
import numpy as np
import sounddevice as sd


def test_device(device_idx: int, device_name: str, sample_rate: int = 16000) -> tuple[bool, float]:
    """Try capturing 2 seconds from a specific device. Return (success, max_peak)."""
    peaks = []

    def cb(indata, frames, time_info, status):
        peaks.append(float(np.max(np.abs(indata))))

    try:
        stream = sd.InputStream(
            device=device_idx,
            samplerate=sample_rate,
            channels=1,
            dtype="float32",
            blocksize=512,
            callback=cb,
        )
        stream.start()
        time.sleep(2)
        stream.stop()
        stream.close()
        max_peak = max(peaks) if peaks else 0.0
        return True, max_peak
    except Exception as e:
        return False, 0.0


def main():
    print("=" * 70)
    print("DEEP MICROPHONE DEVICE SCAN")
    print("Speak continuously during this test (~30 seconds)")
    print("=" * 70)

    # 1. Check for Python processes that might hold mic
    print("\n[1] Checking for other Python processes...")
    import psutil
    current_pid = psutil.Process().pid
    python_procs = []
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            name = proc.info["name"] or ""
            if "python" in name.lower() and proc.info["pid"] != current_pid:
                cmdline = " ".join(proc.info["cmdline"] or [])[:100]
                python_procs.append((proc.info["pid"], name, cmdline))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if python_procs:
        print(f"  Found {len(python_procs)} other Python process(es):")
        for pid, name, cmd in python_procs:
            print(f"    PID {pid}: {name} -> {cmd}")
    else:
        print("  No other Python processes found.")

    # 2. List all input devices
    print("\n[2] Scanning all input devices...")
    devices = sd.query_devices()
    input_devices = []
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            input_devices.append((i, dev["name"], int(dev["default_samplerate"])))

    print(f"  Found {len(input_devices)} input device(s)")

    # 3. Test each device
    print("\n[3] Testing each input device (speak now!)...")
    results = []
    for idx, name, native_rate in input_devices:
        # Try at 16kHz first, then native rate
        for rate in [16000, native_rate]:
            ok, peak = test_device(idx, name, rate)
            signal = peak > 0.001
            status = "SIGNAL" if signal else ("SILENT" if ok else "FAILED")
            print(f"  [{idx}] {name[:50]:50s} @{rate:5d}Hz -> {status} (peak={peak:.6f})")
            results.append((idx, name, rate, ok, peak, signal))
            if signal:
                break  # Found working config, no need to test other rate

    # 4. Summary
    print("\n" + "=" * 70)
    working = [(idx, name, rate, peak) for idx, name, rate, ok, peak, sig in results if sig]
    if working:
        print(f"WORKING INPUT DEVICE(S) FOUND ({len(working)}):")
        for idx, name, rate, peak in working:
            print(f"  Device {idx}: {name} @{rate}Hz (peak={peak:.6f})")
        best = working[0]
        print(f"\n  RECOMMENDED: Use device={best[0]} ('{best[1]}') at {best[2]}Hz")
    else:
        print("NO INPUT DEVICE CAPTURED AUDIO.")
        print("This is a Windows OS / hardware issue, not an AURA code issue.")
        print("\nTroubleshooting:")
        print("  1. Right-click speaker icon -> Sound settings -> Input")
        print("  2. Check mic volume is not 0%")
        print("  3. Settings > Privacy > Microphone -> Allow desktop apps")
        print("  4. If using Bluetooth earbuds, try disconnecting them")
        print("  5. Try: Windows key -> type 'microphone privacy' -> ensure Python/apps allowed")
    print("=" * 70)


if __name__ == "__main__":
    main()
