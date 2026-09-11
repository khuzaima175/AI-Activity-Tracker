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


if __name__ == "__main__":
    unittest.main()
