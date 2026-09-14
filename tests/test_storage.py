"""Unit tests for ActivityStorage: atomic writes, Next-Boot Recovery, and archiving."""

import json
import os
from pathlib import Path
import tempfile
import unittest

from core.config import StorageConfig
from core.storage import ActivityStorage


class TestActivityStorage(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        base = Path(self.test_dir.name)
        self.config = StorageConfig(
            temp_file_path=base / "data" / "temp_today.json",
            reports_folder=base / "daily_logs",
            archive_folder=base / "data" / "archive",
        )
        self.storage = ActivityStorage(self.config)

    def tearDown(self):
        self.test_dir.cleanup()

    def test_record_and_atomic_flush(self):
        self.storage.record_activity("Code.exe", "main.py - Project", 120, is_afk=False, force_flush=True)
        self.assertTrue(self.config.temp_file_path.exists())

        with open(self.config.temp_file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(data["total_tracked_seconds"], 120)
        self.assertEqual(data["afk_seconds"], 0)
        self.assertIn("Code.exe", data["activities"])
        self.assertEqual(data["activities"]["Code.exe"]["main.py - Project"], 120)
        self.assertEqual(len(data["timeline_blocks"]), 1)

    def test_afk_recording(self):
        self.storage.record_activity("AFK", "Idle", 300, is_afk=True, force_flush=True)
        data = self.storage.get_current_data()
        self.assertEqual(data["total_tracked_seconds"], 300)
        self.assertEqual(data["afk_seconds"], 300)

    def test_next_boot_recovery_detection(self):
        # Simulate an un-audited file from yesterday
        old_data = {
            "date": "2026-09-10",
            "total_tracked_seconds": 28800,
            "afk_seconds": 3600,
            "activities": {"Code.exe": {"test.py": 25200}},
            "timeline_blocks": [],
            "audited": False,
        }
        with open(self.config.temp_file_path, "w", encoding="utf-8") as f:
            json.dump(old_data, f)

        recovery = self.storage.check_for_unaudited_previous_day()
        self.assertIsNotNone(recovery)
        self.assertEqual(recovery["date"], "2026-09-10")

    def test_archive_in_progress_day_preserves_metrics(self):
        # Archiving today (e.g. 21:00 scheduled report) should mark audited=True but preserve metrics for evening tracking
        self.storage.record_activity("Code.exe", "test.py", 600, force_flush=True)
        archive_path = self.storage.archive_day()
        self.assertTrue(archive_path.exists())
        current = self.storage.get_current_data()
        self.assertTrue(current["audited"])
        self.assertEqual(current["total_tracked_seconds"], 600)

    def test_archive_past_day_resets_metrics(self):
        # Archiving yesterday's data should reset current_data to a clean day schema for today
        past_data = {
            "date": "2026-09-10",
            "total_tracked_seconds": 3600,
            "afk_seconds": 600,
            "activities": {"Code.exe": {"old.py": 3000}},
            "timeline_blocks": [],
            "audited": False,
        }
        archive_path = self.storage.archive_day(past_data)
        self.assertTrue(archive_path.exists())
        fresh_data = self.storage.get_current_data()
        self.assertEqual(fresh_data["total_tracked_seconds"], 0)

    def test_retroactive_afk_reassignment(self):
        # Record 300s of Code.exe
        self.storage.record_activity("Code.exe", "editor.py", 300, is_afk=False, force_flush=True)
        # Reassign 180s (idle detection threshold) to AFK
        reassigned = self.storage.retroactive_reassign_last_window_to_afk(180)
        self.assertEqual(reassigned, 180)

        data = self.storage.get_current_data()
        self.assertEqual(data["total_tracked_seconds"], 300)
        self.assertEqual(data["afk_seconds"], 180)
        self.assertEqual(data["activities"]["Code.exe"]["editor.py"], 120)
        self.assertEqual(data["activities"]["AFK"]["Away From Keyboard / Idle"], 180)

    def test_midnight_rollover_auto_archiving(self):
        # Simulate current_data belonging to yesterday
        self.storage.current_data["date"] = "2026-09-10"
        self.storage.current_data["total_tracked_seconds"] = 3600
        self.storage.current_data["activities"] = {"Code.exe": {"main.py": 3600}}

        # Now simulate record_activity happening today (2026-09-13 or current date)
        self.storage.record_activity("Code.exe", "new_day.py", 100, force_flush=True)

        # Yesterday's data must be safely archived in archive_folder
        old_archive = self.config.archive_folder / "activity_2026-09-10.json"
        self.assertTrue(old_archive.exists())

        # Today's data should now be recording new_day.py without getting dropped
        today_data = self.storage.get_current_data()
        self.assertNotEqual(today_data["date"], "2026-09-10")
        self.assertEqual(today_data["total_tracked_seconds"], 100)
        self.assertIn("Code.exe", today_data["activities"])
        self.assertEqual(today_data["activities"]["Code.exe"]["new_day.py"], 100)

    def test_safety_pre_archive_backup_on_unaudited_detection(self):
        old_data = {
            "date": "2026-09-10",
            "total_tracked_seconds": 18000,
            "afk_seconds": 2000,
            "activities": {"factorio.exe": {"Factorio": 18000}},
            "timeline_blocks": [],
            "audited": False,
        }
        with open(self.config.temp_file_path, "w", encoding="utf-8") as f:
            json.dump(old_data, f)

        res = self.storage.check_for_unaudited_previous_day()
        self.assertIsNotNone(res)
        # Raw backup must exist in archive folder
        raw_backup = self.config.archive_folder / "activity_2026-09-10_raw.json"
        self.assertTrue(raw_backup.exists())

    def test_get_yesterday_data(self):
        from datetime import date, timedelta
        yesterday_str = (date.today() - timedelta(days=1)).isoformat()
        y_data = {
            "date": yesterday_str,
            "total_tracked_seconds": 7200,
            "afk_seconds": 1200,
            "activities": {"Code.exe": {"app.py": 6000}},
            "timeline_blocks": [{"start": "22:00", "end": "23:40", "process": "Code.exe", "title": "app.py", "duration_seconds": 6000}],
            "audited": True,
        }
        y_path = self.config.archive_folder / f"activity_{yesterday_str}.json"
        with open(y_path, "w", encoding="utf-8") as f:
            json.dump(y_data, f)

        fetched = self.storage.get_yesterday_data()
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["date"], yesterday_str)
        self.assertEqual(fetched["total_tracked_seconds"], 7200)

    def test_archive_past_day_preserves_today_active_metrics(self):
        # 1. Record 1800s of work today
        self.storage.record_activity("Code.exe", "today_work.py", 1800, force_flush=True)
        today_data = self.storage.get_current_data()
        self.assertEqual(today_data["total_tracked_seconds"], 1800)

        # 2. Archive an un-audited file from yesterday
        past_data = {
            "date": "2026-09-10",
            "total_tracked_seconds": 7200,
            "afk_seconds": 600,
            "activities": {"Code.exe": {"yesterday.py": 6600}},
            "timeline_blocks": [],
            "audited": False,
        }
        self.storage.archive_day(past_data)

        # 3. Today's live tracking metrics MUST NOT be wiped!
        current = self.storage.get_current_data()
        self.assertEqual(current["date"], self.storage._get_today_str())
        self.assertEqual(current["total_tracked_seconds"], 1800)
        self.assertIn("Code.exe", current["activities"])

    def test_retroactive_afk_does_not_deduct_from_system_sleep(self):
        # Timeline block consists ONLY of a system sleep gap
        self.storage.current_data["timeline_blocks"] = [
            {
                "start": "10:00",
                "end": "11:00",
                "process": "System",
                "title": "System Sleep / Offline Gap",
                "duration_seconds": 3600,
            }
        ]
        reassigned = self.storage.retroactive_reassign_last_window_to_afk(180)
        self.assertEqual(reassigned, 0)
        self.assertEqual(self.storage.current_data["timeline_blocks"][0]["duration_seconds"], 3600)

    def test_gap_logging_when_blocks_empty(self):
        from datetime import datetime, timedelta
        ten_mins_ago = (datetime.now() - timedelta(minutes=10)).isoformat()
        self.storage.current_data["last_updated"] = ten_mins_ago
        self.storage.current_data["timeline_blocks"] = []

        self.storage.record_activity("Code.exe", "file.py", 5, force_flush=True)

        blocks = self.storage.current_data["timeline_blocks"]
        self.assertGreaterEqual(len(blocks), 2)
        self.assertEqual(blocks[0]["process"], "System")
        self.assertEqual(blocks[0]["title"], "System Sleep / Offline Gap")
        self.assertEqual(blocks[1]["process"], "Code.exe")

    def test_get_data_for_date(self):
        # 1. 'today' returns active data
        today_data = self.storage.get_data_for_date("today")
        self.assertEqual(today_data["date"], self.storage._get_today_str())

        # 2. explicit today string returns active data
        today_str = self.storage._get_today_str()
        self.assertEqual(self.storage.get_data_for_date(today_str)["date"], today_str)

        # 3. non-existent historical date returns None
        self.assertIsNone(self.storage.get_data_for_date("2025-01-01"))

        # 4. existing historical date in archive
        import json
        archive_path = self.storage.archive_folder / "activity_2026-08-15.json"
        archive_payload = {"date": "2026-08-15", "total_tracked_seconds": 1200}
        with open(archive_path, "w", encoding="utf-8") as f:
            json.dump(archive_payload, f)

        hist_data = self.storage.get_data_for_date("2026-08-15")
        self.assertIsNotNone(hist_data)
        self.assertEqual(hist_data["total_tracked_seconds"], 1200)


if __name__ == "__main__":
    unittest.main()

