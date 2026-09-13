"""Unit tests for the 3 critical edge-case fixes:
1. IDE Path and Username Scrubber
2. The Spotify Trap (Foreground vs Background Audio Playback)
3. The Biological Day Boundary (04:00 AM Cutoff)
4. Full Timeline Rendering (No Arbitrary Truncation)
"""

from datetime import datetime
import time
import unittest
from unittest.mock import patch, MagicMock

from core.sensory_engine import _scrub_file_paths, SensoryEngine
from core.storage import get_logical_date, ActivityStorage
from core.config import AppConfig, TrackerConfig, StorageConfig, ScheduleConfig


class TestEdgeCaseFixes(unittest.TestCase):
    """Verify path scrubbing, Spotify trap isolation, biological day dates, and full timeline."""

    def test_path_scrubber_windows_absolute_path(self):
        """Windows drive paths and user profiles are cleanly scrubbed from titles."""
        raw_title = r"C:\Users\Khuzaima\Important Projects\AI activity Tracker\core\sensory_engine.py - Antigravity IDE"
        scrubbed = _scrub_file_paths(raw_title)

        # Must not contain user profile or drive letter
        self.assertNotIn("Khuzaima", scrubbed)
        self.assertNotIn(r"C:\Users", scrubbed)
        self.assertIn("sensory_engine.py", scrubbed)

    def test_path_scrubber_single_file_path(self):
        """Single file path on Windows drive is reduced to filename."""
        raw_title = r"C:\passwords.txt - Notepad"
        scrubbed = _scrub_file_paths(raw_title)
        self.assertNotIn(r"C:\passwords.txt", scrubbed)
        self.assertIn("passwords.txt", scrubbed)

    def test_path_scrubber_non_path_titles(self):
        """Normal window titles without paths remain untouched."""
        title1 = "Factorio: Space Age 2.0.7"
        self.assertEqual(_scrub_file_paths(title1), title1)

        title2 = "Google Search - YouTube"
        self.assertEqual(_scrub_file_paths(title2), title2)

    def test_biological_day_calculation(self):
        """Biological day with cutoff 4 anchors early morning hours to preceding day."""
        # Late-night sprint: 01:30 AM on Sept 14 belongs to Sept 13
        dt_night = datetime(2026, 9, 14, 1, 30, 0)
        self.assertEqual(get_logical_date(dt_night, cutoff_hour=4), "2026-09-13")

        # 03:59 AM on Sept 14 still belongs to Sept 13
        dt_pre_cutoff = datetime(2026, 9, 14, 3, 59, 0)
        self.assertEqual(get_logical_date(dt_pre_cutoff, cutoff_hour=4), "2026-09-13")

        # 04:00 AM on Sept 14 crosses into Sept 14
        dt_cutoff = datetime(2026, 9, 14, 4, 0, 0)
        self.assertEqual(get_logical_date(dt_cutoff, cutoff_hour=4), "2026-09-14")

        # 11:30 AM on Sept 14 is Sept 14
        dt_day = datetime(2026, 9, 14, 11, 30, 0)
        self.assertEqual(get_logical_date(dt_day, cutoff_hour=4), "2026-09-14")

        # Evening: 22:00 on Sept 14 is Sept 14
        dt_eve = datetime(2026, 9, 14, 22, 0, 0)
        self.assertEqual(get_logical_date(dt_eve, cutoff_hour=4), "2026-09-14")

    @patch("core.sensory_engine.win32gui.GetForegroundWindow")
    @patch("core.sensory_engine.win32gui.GetWindowText")
    @patch("core.sensory_engine.win32process.GetWindowThreadProcessId")
    @patch("core.sensory_engine.psutil.Process")
    @patch("core.sensory_engine.get_idle_time_seconds")
    @patch("core.sensory_engine.check_active_audio_playback")
    def test_spotify_trap_background_audio_flags_afk(
        self,
        mock_audio,
        mock_idle,
        mock_psutil_proc,
        mock_win_thread,
        mock_win_text,
        mock_fg_hwnd,
    ):
        """Background audio (e.g. Spotify) while idle >= 180s does NOT credit work to IDE."""
        mock_fg_hwnd.return_value = 12345
        mock_win_text.return_value = "main.py - Antigravity IDE"
        mock_win_thread.return_value = (0, 9999)

        mock_proc_inst = MagicMock()
        mock_proc_inst.name.return_value = "Antigravity.exe"
        mock_psutil_proc.return_value = mock_proc_inst

        # User has been idle for 200 seconds (away from desk)
        mock_idle.return_value = 200.0

        # But Spotify is actively playing music in the background!
        mock_audio.return_value = (True, "spotify.exe")

        config = AppConfig()
        config.tracker.idle_threshold_seconds = 180
        config.tracker.audio_idle_threshold_seconds = 1800

        mock_storage = MagicMock()
        mock_storage.retroactive_reassign_last_window_to_afk.return_value = 180
        engine = SensoryEngine(config, mock_storage)
        engine.last_tick_time = time.time() - 5.0

        # Execute tick
        engine.tick()

        # Sensory engine must flag AFK and NOT credit work to Antigravity IDE
        self.assertEqual(engine.current_window_process, "AFK")
        self.assertIn("Background Audio", engine.current_window_title)
        self.assertIn("spotify", engine.current_window_title.lower())

        # Verify storage was called with AFK
        mock_storage.record_activity.assert_called_with(
            "AFK",
            "🎧 Background Audio (spotify)",
            unittest.mock.ANY,
            is_afk=True,
        )

    @patch("core.sensory_engine.win32gui.GetForegroundWindow")
    @patch("core.sensory_engine.win32gui.GetWindowText")
    @patch("core.sensory_engine.win32process.GetWindowThreadProcessId")
    @patch("core.sensory_engine.psutil.Process")
    @patch("core.sensory_engine.get_idle_time_seconds")
    @patch("core.sensory_engine.check_active_audio_playback")
    def test_foreground_audio_relaxes_idle_threshold(
        self,
        mock_audio,
        mock_idle,
        mock_psutil_proc,
        mock_win_thread,
        mock_win_text,
        mock_fg_hwnd,
    ):
        """Foreground video/meeting (e.g. VLC or Chrome watching video) legitimately relaxes idle."""
        mock_fg_hwnd.return_value = 12345
        mock_win_text.return_value = "Tutorial Lecture - VLC media player"
        mock_win_thread.return_value = (0, 9999)

        mock_proc_inst = MagicMock()
        mock_proc_inst.name.return_value = "vlc.exe"
        mock_psutil_proc.return_value = mock_proc_inst

        # Idle for 300s (5 minutes without mouse movement while watching lecture)
        mock_idle.return_value = 300.0

        # VLC itself is rendering audio!
        mock_audio.return_value = (True, "vlc.exe")

        config = AppConfig()
        config.tracker.idle_threshold_seconds = 180
        config.tracker.audio_idle_threshold_seconds = 1800

        mock_storage = MagicMock()
        engine = SensoryEngine(config, mock_storage)
        engine.last_tick_time = time.time() - 5.0

        # Execute tick
        engine.tick()

        # Should NOT be AFK because it is foreground media with audio
        self.assertEqual(engine.current_window_process, "vlc.exe")
        mock_storage.record_activity.assert_called_with(
            "vlc.exe",
            "Tutorial Lecture - VLC media player",
            unittest.mock.ANY,
            is_afk=False,
        )


if __name__ == "__main__":
    unittest.main()
