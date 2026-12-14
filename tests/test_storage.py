"""Unit tests for ActivityStorage: atomic writes, Next-Boot Recovery, and archiving."""

import json
import os
from pathlib import Path
import tempfile
import unittest
import unittest.mock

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
        from core.history import HistoryStore
        HistoryStore.close_all()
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

    def test_periodic_auto_flush_throttles_sqlite_mirror_and_uses_compact_json(self):
        import math
        self.assertTrue(math.isinf(self.storage._last_flush_time) and self.storage._last_flush_time < 0)
        self.assertTrue(math.isinf(self.storage._last_mirror_time) and self.storage._last_mirror_time < 0)

        with unittest.mock.patch.object(
            self.storage.history,
            "save_serialized_day",
            wraps=self.storage.history.save_serialized_day,
        ) as spy_mirror:
            # First routine auto-flush writes compact JSON and mirrors to SQLite
            self.storage.record_activity("Code.exe", "main.py", 1, force_flush=False)
            self.assertEqual(spy_mirror.call_count, 1)
            raw_json = self.config.temp_file_path.read_text(encoding="utf-8")
            self.assertNotIn("\n", raw_json)

            # 5 seconds later (< 15s JSON flush interval): stays dirty in memory, no disk write yet
            self.storage._last_flush_time -= 5
            self.storage.record_activity("Code.exe", "main.py", 1, force_flush=False)
            self.assertTrue(self.storage._dirty)
            self.assertEqual(self.storage.get_current_data()["total_tracked_seconds"], 2)

            # 16 seconds since last JSON flush (> 15s JSON interval, < 60s SQLite mirror interval):
            # flushes JSON to disk, but does NOT mirror to SQLite yet
            self.storage._last_flush_time -= 11
            self.storage.record_activity("Code.exe", "main.py", 1, force_flush=False)
            self.assertFalse(self.storage._dirty)
            self.assertEqual(spy_mirror.call_count, 1)
            disk_data = json.loads(self.config.temp_file_path.read_text(encoding="utf-8"))
            self.assertEqual(disk_data["total_tracked_seconds"], 3)

            # Explicit flush() mirrors to SQLite immediately
            self.storage._dirty = True
            self.storage.flush()
            self.assertEqual(spy_mirror.call_count, 2)

    def test_flush_failure_keeps_dirty_true_until_successful_retry(self):
        self.storage.record_activity("Code.exe", "main.py", 10, force_flush=True)
        self.assertFalse(self.storage._dirty)

        # Record a new tick without auto-flushing yet
        self.storage.record_activity("Code.exe", "main.py", 5, force_flush=False)
        self.assertTrue(self.storage._dirty)

        # Simulate disk write/replace failure during flush()
        with unittest.mock.patch("os.replace", side_effect=OSError("disk full")):
            self.storage.flush()

        # _dirty MUST remain True because the write did not complete
        self.assertTrue(self.storage._dirty)

        # Retry when disk recovers: flush succeeds and clears _dirty
        self.storage.flush()
        self.assertFalse(self.storage._dirty)
        disk_data = json.loads(self.config.temp_file_path.read_text(encoding="utf-8"))
        self.assertEqual(disk_data["total_tracked_seconds"], 15)

    def test_concurrent_record_activity_and_flush_thread_safety(self):
        import threading

        errors = []
        stop_event = threading.Event()

        def writer():
            try:
                for i in range(150):
                    self.storage.record_activity(f"App{i % 5}.exe", f"Window {i}", 1, force_flush=False)
            except Exception as e:
                errors.append(e)
            finally:
                stop_event.set()

        def flusher():
            try:
                while not stop_event.is_set():
                    self.storage.flush(mirror=True)
            except Exception as e:
                errors.append(e)

        def reader():
            try:
                while not stop_event.is_set():
                    snap = self.storage.get_current_data()
                    _ = len(snap.get("timeline_blocks", []))
            except Exception as e:
                errors.append(e)

        threads = [
            threading.Thread(target=writer),
            threading.Thread(target=flusher),
            threading.Thread(target=reader),
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        self.assertEqual(errors, [])
        self.storage.flush(mirror=True)
        self.assertEqual(self.storage.get_current_data()["total_tracked_seconds"], 150)

    def test_unflushed_ticks_have_zero_staleness_in_memory_and_timeline_service(self):
        from core.config import AppConfig
        from web.services.timeline_service import TimelineService

        app_cfg = AppConfig(storage=self.config)
        service = TimelineService(config=app_cfg, storage=self.storage)

        # Initial flushed tick (10s)
        from datetime import datetime, timedelta, timezone
        self.storage.record_activity("Code.exe", "main.py", 10, force_flush=False)
        self.storage.current_data["timeline_blocks"][0]["start_utc"] = (
            datetime.now(timezone.utc) - timedelta(seconds=35)
        ).isoformat()
        self.storage._dirty = True
        self.storage.flush(mirror=True)
        self.assertFalse(self.storage._dirty)

        # Second tick (+25s -> 35s total) within 15s window -> NOT flushed to temp_today.json or SQLite yet
        self.storage.record_activity("Code.exe", "main.py", 25, force_flush=False)
        self.assertTrue(self.storage._dirty)

        # Disk file still has 10s, SQLite still has 10s:
        disk_total = json.loads(self.config.temp_file_path.read_text(encoding="utf-8"))["total_tracked_seconds"]
        sql_total = self.storage.history.read_day(self.storage._get_today_str())["total_tracked_seconds"]
        self.assertEqual(disk_total, 10)
        self.assertEqual(sql_total, 10)

        # All in-process memory & web service paths must return 35s (0s lag):
        self.assertEqual(self.storage.get_current_data()["total_tracked_seconds"], 35)
        self.assertEqual(service.read_temp_today_resilient()["total_tracked_seconds"], 35)
        self.assertEqual(service.get_status_payload().total_seconds, 35)
        self.assertEqual(
            service.get_timeline_payload().phases[0].items[0].duration_seconds,
            35,
        )
        sessions = service.get_computer_sessions("today")
        self.assertEqual(sessions["current_session"]["active_seconds"], 35)

        # Repeated reads without a new mutation do not re-copy storage.current_data
        with unittest.mock.patch("copy.deepcopy", wraps=__import__("copy").deepcopy) as spy_deepcopy:
            _ = service._read_temp_today_resilient()
            self.assertEqual(spy_deepcopy.call_count, 0)

    def test_shutdown_power_event_mirrors_and_checkpoints_wal(self):
        self.storage.record_activity("Code.exe", "main.py", 45, force_flush=False)
        # Simulate another un-mirrored tick
        self.storage.record_activity("Code.exe", "main.py", 15, force_flush=False)
        self.assertTrue(self.storage._dirty)

        # Windows WM_ENDSESSION -> record_power_event('shutdown')
        self.storage.record_power_event("shutdown")
        self.assertFalse(self.storage._dirty)
        self.assertEqual(
            self.storage.history.read_day(self.storage._get_today_str())["total_tracked_seconds"],
            60,
        )
        wal_path = self.storage.history.path.with_name(self.storage.history.path.name + "-wal")
        if wal_path.exists():
            self.assertEqual(wal_path.stat().st_size, 0)

    def test_suspend_closes_db_and_resume_reopens_and_persists_new_ticks(self):
        self.storage.record_activity("Code.exe", "before_sleep.py", 15, force_flush=True)
        self.assertIsNotNone(self.storage.history._conn)

        # Suspend flushes, checkpoints WAL, closes DB connection, and clears cached day state
        self.storage.record_power_event("suspend")
        self.assertIsNone(self.storage.history._conn)
        self.assertEqual(self.storage.history._cached_day_state, {})

        # Resume and subsequent ticks cleanly reopen connection and persist new intervals
        self.storage.record_power_event("resume")
        self.storage.record_activity("Code.exe", "after_resume.py", 20, force_flush=True)
        self.assertIsNotNone(self.storage.history._conn)

        today_str = self.storage._get_today_str()
        saved_day = self.storage.history.read_day(today_str)
        self.assertEqual(saved_day["total_tracked_seconds"], 35)
        with self.storage.history.connect() as db:
            rows = db.execute(
                "SELECT process, duration_seconds FROM intervals WHERE date=? ORDER BY duration_seconds",
                (today_str,),
            ).fetchall()
        self.assertEqual(rows, [("Code.exe", 15), ("Code.exe", 20)])


if __name__ == "__main__":
    unittest.main()

