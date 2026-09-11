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

    def test_archive_day(self):
        self.storage.record_activity("Code.exe", "test.py", 600, force_flush=True)
        archive_path = self.storage.archive_day()
        self.assertTrue(archive_path.exists())
        # Temp file should be reset for today
        fresh_data = self.storage.get_current_data()
        self.assertEqual(fresh_data["total_tracked_seconds"], 0)


if __name__ == "__main__":
    unittest.main()
