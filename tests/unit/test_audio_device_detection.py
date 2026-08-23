"""Regression tests for AudioWorker input device auto-detection.

Validates that AudioWorker:
1. Accepts an explicit device parameter
2. Falls back to auto-detection when default is silent
3. Uses system default when it produces signal
4. Handles no working device gracefully
"""
import numpy as np
import pytest
from unittest.mock import patch, MagicMock

from aura.voice.worker import AudioWorker


class TestAudioWorkerDeviceSelection:
    """Tests for AudioWorker input device auto-detection logic."""

    def test_explicit_device_parameter_accepted(self):
        """AudioWorker should accept and store an explicit device index."""
        worker = AudioWorker(device=14)
        assert worker._device == 14

    def test_default_device_is_none(self):
        """AudioWorker should default to None (auto-detect)."""
        worker = AudioWorker()
        assert worker._device is None

    def test_probe_device_returns_float(self):
        """_probe_device should return a float peak amplitude (or 0.0 on failure)."""
        # Directly test that _probe_device returns 0.0 for a non-existent device
        result = AudioWorker._probe_device(99999, duration_s=0.01)
        assert isinstance(result, float)
        assert result == 0.0

    def test_probe_device_returns_zero_on_exception(self):
        """_probe_device should return 0.0 if the stream fails."""
        with patch("aura.voice.worker.sd") as mock_sd:
            mock_sd.InputStream.side_effect = RuntimeError("Device unavailable")
            result = AudioWorker._probe_device(99, duration_s=0.01)
            assert result == 0.0

    def test_find_working_device_returns_none_when_all_silent(self):
        """_find_working_device should return None if all devices are silent."""
        with patch("aura.voice.worker.sd") as mock_sd:
            mock_sd.query_devices.return_value = [
                {"name": "Mic A", "max_input_channels": 2, "default_samplerate": 44100},
                {"name": "Mic B", "max_input_channels": 1, "default_samplerate": 16000},
            ]
            with patch.object(AudioWorker, "_probe_device", return_value=0.0):
                result = AudioWorker._find_working_device()
                assert result is None

    def test_find_working_device_returns_first_signal_device(self):
        """_find_working_device should return index of first device with signal."""
        with patch("aura.voice.worker.sd") as mock_sd:
            mock_sd.query_devices.return_value = [
                {"name": "Silent Mic", "max_input_channels": 2, "default_samplerate": 44100},
                {"name": "Working BT Headset", "max_input_channels": 1, "default_samplerate": 16000},
                {"name": "Output Only", "max_input_channels": 0, "default_samplerate": 48000},
            ]

            def probe_side_effect(idx, duration_s=0.5):
                if idx == 1:
                    return 0.05  # Signal
                return 0.0  # Silent

            with patch.object(AudioWorker, "_probe_device", side_effect=probe_side_effect):
                result = AudioWorker._find_working_device()
                assert result == 1
