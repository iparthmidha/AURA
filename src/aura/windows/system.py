"""Windows system controls: master volume inspection, level adjustment, and muting."""

from typing import Optional
from pycaw.pycaw import AudioUtilities


class SystemAudioManager:
    """Controls Windows master audio endpoint volume and mute state via pycaw / Core Audio."""

    def __init__(self) -> None:
        pass

    def _get_endpoint_volume(self):
        """Helper to get default speaker endpoint volume interface."""
        speakers = AudioUtilities.GetSpeakers()
        if hasattr(speakers, "EndpointVolume"):
            return speakers.EndpointVolume
        return None

    def get_volume(self) -> dict:
        """Get current master audio volume percentage (0–100) and mute status."""
        try:
            vol_endpoint = self._get_endpoint_volume()
            if vol_endpoint is None:
                return {"success": False, "error": "No default audio endpoint found"}

            scalar = vol_endpoint.GetMasterVolumeLevelScalar()
            muted = bool(vol_endpoint.GetMute())
            percent = int(round(scalar * 100))
            return {
                "success": True,
                "volume_percent": percent,
                "muted": muted,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_volume(self, percent: int) -> tuple[bool, str, dict]:
        """Set master audio volume level (0–100%) and verify the change."""
        if not (0 <= percent <= 100):
            return False, f"Volume percentage {percent} is out of bounds (must be between 0 and 100).", {}

        try:
            vol_endpoint = self._get_endpoint_volume()
            if vol_endpoint is None:
                return False, "No default audio endpoint found.", {}

            scalar = percent / 100.0
            vol_endpoint.SetMasterVolumeLevelScalar(scalar, None)

            # Unmute if volume > 0 and currently muted
            if percent > 0 and vol_endpoint.GetMute():
                vol_endpoint.SetMute(False, None)

            # Read-back verification
            read_scalar = vol_endpoint.GetMasterVolumeLevelScalar()
            actual_percent = int(round(read_scalar * 100))
            is_verified = abs(actual_percent - percent) <= 1

            return True, f"Set system volume to {actual_percent}%.", {
                "requested_percent": percent,
                "actual_percent": actual_percent,
                "verified": is_verified,
            }
        except Exception as e:
            return False, f"Failed to set volume: {e}", {"error": str(e)}

    def mute_volume(self, muted: bool) -> tuple[bool, str, dict]:
        """Set master audio mute state and verify the change."""
        try:
            vol_endpoint = self._get_endpoint_volume()
            if vol_endpoint is None:
                return False, "No default audio endpoint found.", {}

            vol_endpoint.SetMute(muted, None)
            actual_mute = bool(vol_endpoint.GetMute())
            is_verified = (actual_mute == muted)

            status_str = "Muted" if actual_mute else "Unmuted"
            return True, f"{status_str} system audio.", {
                "requested_mute": muted,
                "actual_mute": actual_mute,
                "verified": is_verified,
            }
        except Exception as e:
            return False, f"Failed to set mute state: {e}", {"error": str(e)}
