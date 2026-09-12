"""Unit tests for Focus Guardian & Gentle Rabbit Hole Nudges."""

from datetime import time as dtime
import unittest
from unittest.mock import MagicMock, patch

from core.config import FocusGuardianConfig
from core.guardian import FocusGuardian, is_time_in_range


class TestFocusGuardian(unittest.TestCase):

    def setUp(self):
        self.config = FocusGuardianConfig(
            enabled=True,
            user_name="Khuzaima",
            focus_hours_start="09:00",
            focus_hours_end="18:00",
            nudge_threshold_minutes=45,
            cooldown_minutes=30,
            distraction_keywords=["youtube", "netflix", "instagram", "reddit", "twitter", "x.com"],
        )
        self.guardian = FocusGuardian(self.config)

    def test_is_time_in_range(self):
        """Test daytime and midnight-spanning time checks."""
        # Inside daytime range
        self.assertTrue(is_time_in_range("09:00", "18:00", current_time=dtime(12, 0)))
        self.assertTrue(is_time_in_range("09:00", "18:00", current_time=dtime(9, 0)))
        self.assertTrue(is_time_in_range("09:00", "18:00", current_time=dtime(18, 0)))

        # Outside daytime range
        self.assertFalse(is_time_in_range("09:00", "18:00", current_time=dtime(8, 59)))
        self.assertFalse(is_time_in_range("09:00", "18:00", current_time=dtime(18, 1)))
        self.assertFalse(is_time_in_range("09:00", "18:00", current_time=dtime(22, 0)))

        # Overnight range
        self.assertTrue(is_time_in_range("22:00", "04:00", current_time=dtime(23, 30)))
        self.assertTrue(is_time_in_range("22:00", "04:00", current_time=dtime(2, 0)))
        self.assertFalse(is_time_in_range("22:00", "04:00", current_time=dtime(14, 0)))

    def test_identify_distraction_platform(self):
        """Test keyword recognition and platform naming."""
        self.assertEqual(
            self.guardian.identify_distraction_platform("chrome.exe", "YouTube - Funny Cat Videos"),
            "YouTube",
        )
        self.assertEqual(
            self.guardian.identify_distraction_platform("chrome.exe", "Netflix Pakistan - Movies"),
            "Netflix",
        )
        self.assertEqual(
            self.guardian.identify_distraction_platform("chrome.exe", "Reddit: The front page of the internet"),
            "Reddit",
        )
        self.assertIsNone(
            self.guardian.identify_distraction_platform("Code.exe", "AI activity Tracker - main.py"),
        )
        self.assertIsNone(
            self.guardian.identify_distraction_platform("WindowsTerminal.exe", "pwsh.exe"),
        )
        # Educational tutorials on YouTube or Reddit should NOT be identified as distraction
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "FastAPI Full Course Tutorial - YouTube"),
        )
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "How to fix Python async bug - Reddit"),
        )
        # Whitelisted technical creators on YouTube should NOT be identified as distraction
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "Fireship: 100+ Computer Science Concepts Explained - YouTube"),
        )
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "ThePrimeagen Reacts to New JavaScript Framework - YouTube"),
        )
        # Tech talk should be educational, but general talk show should be flagged as distraction
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "PyCon 2026 Tech Talk on Concurrency - YouTube"),
        )
        self.assertEqual(
            self.guardian.identify_distraction_platform("chrome.exe", "Late Night Talk Show Full Episode - YouTube"),
            "YouTube",
        )
        # Verify x.com domain boundary check: dropbox.com, box.com, tax.com must NOT match X / Twitter
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "Dropbox - My Files - dropbox.com"),
        )
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "Box Cloud Content Management - box.com"),
        )
        self.assertIsNone(
            self.guardian.identify_distraction_platform("chrome.exe", "File Taxes Online - tax.com"),
        )
        self.assertIsNone(
            self.guardian.identify_distraction_platform("Code.exe", "index.common.js"),
        )
        # True X / Twitter domains should match
        self.assertEqual(
            self.guardian.identify_distraction_platform("chrome.exe", "Home / X - https://x.com/home"),
            "X / Twitter",
        )
        self.assertEqual(
            self.guardian.identify_distraction_platform("chrome.exe", "x.com/explore"),
            "X / Twitter",
        )

    @patch.object(FocusGuardian, "send_toast_nudge", return_value=True)
    def test_nudge_threshold_and_cooldown(self, mock_toast):
        """Test accumulation of distraction time and nudge triggering."""
        midday = dtime(14, 0)
        base_ts = 1000000.0

        # 1. Below threshold (44 mins = 2640s)
        msg = self.guardian.check_and_nudge(
            "chrome.exe",
            "YouTube - Karachi Vynz",
            elapsed_sec=2640,
            is_afk=False,
            current_time=midday,
            current_timestamp=base_ts,
        )
        self.assertIsNone(msg)
        self.assertEqual(self.guardian.consecutive_distraction_seconds, 2640)
        mock_toast.assert_not_called()

        # 2. Cross 45 mins threshold (+60s = 2700s)
        msg = self.guardian.check_and_nudge(
            "chrome.exe",
            "YouTube - Karachi Vynz",
            elapsed_sec=60,
            is_afk=False,
            current_time=midday,
            current_timestamp=base_ts + 60,
        )
        self.assertIsNotNone(msg)
        self.assertIn("Hey Khuzaima, you've been on YouTube for 45m", msg)
        self.assertIn("Ready for a quick stretch or back to coding?", msg)
        mock_toast.assert_called_once()

        # 3. Next tick (cooldown prevents repeated alerts)
        mock_toast.reset_mock()
        msg_cooldown = self.guardian.check_and_nudge(
            "chrome.exe",
            "YouTube - Karachi Vynz",
            elapsed_sec=300,  # 5 more minutes
            is_afk=False,
            current_time=midday,
            current_timestamp=base_ts + 360,
        )
        self.assertIsNone(msg_cooldown)
        mock_toast.assert_not_called()

        # 4. After 30 minutes cooldown expires (1800s later), second nudge should fire
        msg_after_cooldown = self.guardian.check_and_nudge(
            "chrome.exe",
            "YouTube - Karachi Vynz",
            elapsed_sec=300,
            is_afk=False,
            current_time=midday,
            current_timestamp=base_ts + 60 + 1801,
        )
        self.assertIsNotNone(msg_after_cooldown)
        mock_toast.assert_called_once()

    @patch.object(FocusGuardian, "send_toast_nudge", return_value=True)
    def test_streak_reset_on_work_and_afk(self, mock_toast):
        """Test that switching to coding or taking a screen break resets distraction streak."""
        midday = dtime(14, 0)
        base_ts = 1000000.0

        # Accumulate 30 mins of YouTube
        self.guardian.check_and_nudge(
            "chrome.exe",
            "YouTube - Video",
            elapsed_sec=1800,
            is_afk=False,
            current_time=midday,
            current_timestamp=base_ts,
        )
        self.assertEqual(self.guardian.consecutive_distraction_seconds, 1800)

        # Switch to VS Code for 2 minutes (120s) -> resets streak
        self.guardian.check_and_nudge(
            "Code.exe",
            "sensory_engine.py",
            elapsed_sec=125,
            is_afk=False,
            current_time=midday,
            current_timestamp=base_ts + 125,
        )
        self.assertEqual(self.guardian.consecutive_distraction_seconds, 0)

        # Accumulate 20 mins of Netflix
        self.guardian.check_and_nudge(
            "chrome.exe",
            "Netflix - Movie",
            elapsed_sec=1200,
            is_afk=False,
            current_time=midday,
            current_timestamp=base_ts + 1325,
        )
        self.assertEqual(self.guardian.consecutive_distraction_seconds, 1200)

        # Take AFK break for 3 minutes (180s) -> resets streak
        self.guardian.check_and_nudge(
            "AFK",
            "Away From Keyboard",
            elapsed_sec=185,
            is_afk=True,
            current_time=midday,
            current_timestamp=base_ts + 1510,
        )
        self.assertEqual(self.guardian.consecutive_distraction_seconds, 0)

    def test_disabled_guardian(self):
        """Test disabled guardian does nothing."""
        self.guardian.config.enabled = False
        msg = self.guardian.check_and_nudge(
            "chrome.exe",
            "YouTube",
            elapsed_sec=5000,
            is_afk=False,
            current_time=dtime(14, 0),
        )
        self.assertIsNone(msg)
        self.assertEqual(self.guardian.consecutive_distraction_seconds, 0)


if __name__ == "__main__":
    unittest.main()
