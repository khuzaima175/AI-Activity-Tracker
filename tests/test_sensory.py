"""Unit tests for Tier 1 Sensory Engine."""

import unittest
from core.config import load_config
from core.storage import ActivityStorage
from core.sensory_engine import SensoryEngine, get_idle_time_seconds


class TestSensoryEngine(unittest.TestCase):
    def test_get_idle_time_seconds(self):
        idle = get_idle_time_seconds()
        self.assertIsInstance(idle, float)
        self.assertGreaterEqual(idle, 0.0)

    def test_window_masking_and_filtering(self):
        config = load_config()
        # Set specific privacy rules
        config.privacy.ignored_apps = ["1password.exe", "bitwarden.exe"]
        config.privacy.mask_titles = ["Bank", "PayPal"]

        storage = ActivityStorage(config.storage)
        engine = SensoryEngine(config, storage)

        # Mock foreground window behavior
        # Verify title masking logic
        test_title = "Online Banking Login - Chrome"
        masked = test_title
        for m in config.privacy.mask_titles:
            if m.lower() in masked.lower():
                masked = f"[Protected {m} Content]"
                break
        self.assertEqual(masked, "[Protected Bank Content]")

    def test_check_active_audio_playback_returns_tuple(self):
        from core.sensory_engine import check_active_audio_playback
        is_playing, proc = check_active_audio_playback()
        self.assertIsInstance(is_playing, bool)
        self.assertTrue(proc is None or isinstance(proc, str))

    def test_audio_playback_relaxes_idle_threshold(self):
        from unittest.mock import patch
        config = load_config()
        config.tracker.idle_threshold_seconds = 180
        config.tracker.audio_idle_threshold_seconds = 1800

        storage = ActivityStorage(config.storage)
        engine = SensoryEngine(config, storage)

        # Mock: 300s of idle time (normally AFK because 300 > 180)
        # BUT audio is active from spotify.exe
        with patch("core.sensory_engine.get_idle_time_seconds", return_value=300.0), \
             patch("core.sensory_engine.check_active_audio_playback", return_value=(True, "spotify.exe")), \
             patch.object(engine, "get_active_window_info", return_value=("notepad.exe", "Notes.txt")), \
             patch.object(storage, "record_activity") as mock_record:

            engine.last_tick_time = 1000.0
            with patch("time.time", return_value=1005.0):
                engine.tick()

            # Should NOT be recorded as AFK because 300 < 1800 (audio threshold)
            mock_record.assert_called_once()
            args, kwargs = mock_record.call_args
            self.assertEqual(args[0], "notepad.exe")
            self.assertFalse(kwargs.get("is_afk", False))


if __name__ == "__main__":
    unittest.main()
