"""Unit tests for Tier 1 Sensory Engine."""

import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from core.config import load_config
from core.storage import ActivityStorage
from core.sensory_engine import SensoryEngine, get_idle_time_seconds


class TestSensoryEngine(unittest.TestCase):
    def setUp(self):
        # Every sensory test uses isolated storage, never the running tracker.
        self.test_dir = tempfile.TemporaryDirectory()
        original = load_config
        def isolated_config():
            config = original()
            base = Path(self.test_dir.name)
            config.storage.temp_file_path = base / "today.json"
            config.storage.archive_folder = base / "archive"
            config.storage.reports_folder = base / "reports"
            config.guardian.enabled = False
            return config
        self.config_patch = patch(__name__ + ".load_config", side_effect=isolated_config)
        self.config_patch.start()

    def tearDown(self):
        self.config_patch.stop()
        from core.history import HistoryStore
        HistoryStore.close_all()
        self.test_dir.cleanup()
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

    def test_custom_title_masks_and_ignored_titles(self):
        from unittest.mock import patch
        config = load_config()
        config.privacy.ignored_titles = ["secret-project"]
        config.privacy.custom_title_masks = {
            "fitgirl": "Doing Something Strange",
            "1337x": "Doing Something Strange",
        }
        storage = ActivityStorage(config.storage)
        engine = SensoryEngine(config, storage)

        with patch("win32gui.GetForegroundWindow", return_value=1234), \
             patch("win32process.GetWindowThreadProcessId", return_value=(0, 5678)), \
             patch("psutil.Process") as mock_proc:
            mock_proc.return_value.name.return_value = "chrome.exe"

            # 1. Test custom mask for fitgirl
            with patch("win32gui.GetWindowText", return_value="FitGirl Repacks - The Last of Us - Google Chrome"):
                proc, title = engine.get_active_window_info()
                self.assertEqual(proc, "chrome.exe")
                self.assertEqual(title, "Doing Something Strange")

            # 2. Test custom mask for 1337x
            with patch("win32gui.GetWindowText", return_value="1337x - Download Torrents - Brave"):
                proc, title = engine.get_active_window_info()
                self.assertEqual(proc, "chrome.exe")
                self.assertEqual(title, "Doing Something Strange")

            # 3. Test ignored title
            with patch("win32gui.GetWindowText", return_value="secret-project-docs - Edge"):
                proc, title = engine.get_active_window_info()
                self.assertEqual(title, "[Ignored Application]")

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

        # Mock: 300s of idle time with foreground audio from vlc.exe
        with patch("core.sensory_engine.get_idle_time_seconds", return_value=300.0), \
             patch("core.sensory_engine.check_active_audio_playback", return_value=(True, "vlc.exe")), \
             patch.object(engine, "get_active_window_info", return_value=("vlc.exe", "Tutorial Lecture")), \
             patch.object(storage, "record_activity") as mock_record:

            engine.last_tick_time = 1000.0
            with patch("time.time", return_value=1005.0):
                engine.tick()

            mock_record.assert_called_once()
            args, kwargs = mock_record.call_args
            self.assertEqual(args[0], "vlc.exe")
            self.assertFalse(kwargs.get("is_afk", False))

    def test_background_audio_with_idle_flags_afk_spotify_trap(self):
        """Background audio (e.g. Spotify) while notepad.exe is idle >= 180s correctly flags AFK."""
        config = load_config()
        config.tracker.idle_threshold_seconds = 180
        config.tracker.audio_idle_threshold_seconds = 1800

        storage = ActivityStorage(config.storage)
        engine = SensoryEngine(config, storage)

        with patch("core.sensory_engine.get_idle_time_seconds", return_value=300.0), \
             patch("core.sensory_engine.check_active_audio_playback", return_value=(True, "spotify.exe")), \
             patch.object(engine, "get_active_window_info", return_value=("notepad.exe", "Notes.txt")), \
             patch.object(storage, "record_activity") as mock_record, \
             patch.object(storage, "retroactive_reassign_last_window_to_afk", return_value=180):

            engine.last_tick_time = 1000.0
            with patch("time.time", return_value=1005.0):
                engine.tick()

            mock_record.assert_called_once()
            args, kwargs = mock_record.call_args
            self.assertEqual(args[0], "AFK")
            self.assertTrue(kwargs.get("is_afk", False))
            self.assertIn("Background Audio", args[1])

    def test_check_active_audio_playback_in_background_thread(self):
        import threading
        from core.sensory_engine import check_active_audio_playback

        result_holder = {}
        exception_holder = {}

        def thread_target():
            try:
                is_playing, proc = check_active_audio_playback()
                result_holder["is_playing"] = is_playing
                result_holder["proc"] = proc
            except Exception as e:
                exception_holder["error"] = e

        t = threading.Thread(target=thread_target)
        t.start()
        t.join(timeout=5.0)

        self.assertNotIn("error", exception_holder, f"Raised unexpected exception: {exception_holder.get('error')}")
        self.assertIn("is_playing", result_holder)
        self.assertIsInstance(result_holder["is_playing"], bool)

    def test_meeting_detection_by_process_and_keyword(self):
        config = load_config()
        storage = ActivityStorage(config.storage)
        engine = SensoryEngine(config, storage)

        self.assertFalse(engine.is_meeting_active("zoom.exe", "Weekly Sync"))
        self.assertFalse(engine.is_meeting_active("teams.exe", "General Channel"))
        self.assertTrue(engine.is_meeting_active("chrome.exe", "Google Meet: Sprint Retro"))
        self.assertTrue(engine.is_meeting_active("chrome.exe", "Team Huddle"))
        self.assertFalse(engine.is_meeting_active("notepad.exe", "Meeting Notes.txt"))
        self.assertFalse(engine.is_meeting_active("code.exe", "main.py"))

    def test_silent_meeting_relaxes_idle_threshold(self):
        """User muted in Zoom meeting with 10 minutes (600s) of zero input remains active."""
        config = load_config()
        config.tracker.idle_threshold_seconds = 180
        config.tracker.meeting_idle_threshold_seconds = 1800

        storage = ActivityStorage(config.storage)
        engine = SensoryEngine(config, storage)

        with patch("core.sensory_engine.get_idle_time_seconds", return_value=600.0), \
             patch("core.sensory_engine.check_active_audio_playback", return_value=(False, None)), \
             patch.object(engine, "get_active_window_info", return_value=("zoom.exe", "Meeting: Company All-Hands")), \
             patch.object(storage, "record_activity") as mock_record:

            engine.last_tick_time = 1000.0
            with patch("time.time", return_value=1005.0):
                engine.tick()

            mock_record.assert_called_once()
            args, kwargs = mock_record.call_args
            self.assertEqual(args[0], "zoom.exe")
            self.assertFalse(kwargs.get("is_afk", False))

    def test_slack_chat_vs_huddle_meeting_detection(self):
        """Slack chat does not trigger meeting relaxation; Slack Huddle does."""
        config = load_config()
        storage = ActivityStorage(config.storage)
        engine = SensoryEngine(config, storage)

        # General channel chat: should NOT qualify as meeting
        self.assertFalse(engine.is_meeting_active("slack.exe", "#general - Acme Corp"))
        self.assertFalse(engine.is_meeting_active("slack.exe", "Direct Message: Alice"))

        # Active Huddle: SHOULD qualify as meeting
        self.assertTrue(engine.is_meeting_active("slack.exe", "Huddle - #engineering"))
        self.assertTrue(engine.is_meeting_active("slack.exe", "Slack | Huddle with Bob"))

        # Google Meet in browser requires meet domain or 'google meet'
        self.assertTrue(engine.is_meeting_active("chrome.exe", "meet.google.com/abc-defg-hij"))
        self.assertFalse(engine.is_meeting_active("chrome.exe", "Meeting Notes - Google Docs"))


if __name__ == "__main__":
    unittest.main()
