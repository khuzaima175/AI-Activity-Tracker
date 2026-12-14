"""Unit and integration tests for FastAPI Web API, SSEBroadcastHub, and TimelineService."""

import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient

from core.config import AppConfig, StorageConfig, WebConfig
from core.storage import ActivityStorage
from web.app import create_app
from web.services.broadcast_hub import SSEBroadcastHub
from web.services.timeline_service import TimelineService


class TestWebApi(unittest.TestCase):
    """Tests for FastAPI endpoints and services."""

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        base = Path(self.test_dir.name)
        self.config = AppConfig(
            storage=StorageConfig(
                temp_file_path=base / "data" / "temp_today.json",
                reports_folder=base / "daily_logs",
                archive_folder=base / "data" / "archive",
            ),
            web=WebConfig(enabled=True, port=8420),
        )
        self.storage = ActivityStorage(self.config.storage)
        self.service = TimelineService(config=self.config, storage=self.storage)

        # Pre-seed some sample activity
        self.storage.record_activity("Code.exe", "sensory_engine.py - Editor", 120, force_flush=True)
        self.storage.record_activity("chrome.exe", "FastAPI Documentation - Google Search", 60, force_flush=True)

        self.app = create_app(self.config)
        self.client = TestClient(self.app,base_url='http://127.0.0.1')

    def tearDown(self):
        from core.history import HistoryStore
        HistoryStore.close_all()
        self.test_dir.cleanup()

    @patch("web.routers.status.get_timeline_service")
    def test_get_status_endpoint(self, mock_get_service):
        mock_get_service.return_value = self.service
        resp = self.client.get("/api/v1/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("total_seconds", data)
        self.assertIn("active_work_seconds", data)
        self.assertIn("cognitive_flow", data)
        self.assertIn("categories", data)
        self.assertIn("top_apps", data)
        self.assertEqual(data["total_seconds"], 180)
        self.assertGreaterEqual(len(data["categories"]), 1)

    @patch("web.routers.status.get_timeline_service")
    def test_get_status_historical_date_endpoint(self, mock_get_service):
        mock_get_service.return_value = self.service
        # Write an archived day
        import json
        archive_file = self.service.archive_folder / "activity_2026-09-10.json"
        archive_payload = {
            "date": "2026-09-10",
            "total_tracked_seconds": 3600,
            "afk_seconds": 600,
            "activities": {"Code.exe": {"main.py": 3000}},
            "timeline_blocks": [
                {"start": "10:00", "end": "10:50", "process": "Code.exe", "title": "main.py", "duration_seconds": 3000},
                {"start": "10:50", "end": "11:00", "process": "AFK", "title": "Away", "duration_seconds": 600}
            ]
        }
        with open(archive_file, "w", encoding="utf-8") as f:
            json.dump(archive_payload, f)

        resp = self.client.get("/api/v1/status?date=2026-09-10")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["date"], "2026-09-10")
        self.assertEqual(data["total_seconds"], 3600)
        self.assertEqual(data["active_work_seconds"], 3000)
        self.assertEqual(data["afk_seconds"], 600)
        self.assertIsNone(data.get("active_window"))

    @patch("web.routers.status.get_timeline_service")
    def test_get_status_dates_endpoint(self, mock_get_service):
        mock_get_service.return_value = self.service
        resp = self.client.get("/api/v1/status/dates")
        self.assertEqual(resp.status_code, 200)
        dates = resp.json()
        self.assertIsInstance(dates, list)
        self.assertGreaterEqual(len(dates), 1)

    @patch("web.routers.timeline.get_timeline_service")
    def test_get_timeline_today_endpoint(self, mock_get_service):
        mock_get_service.return_value = self.service
        resp = self.client.get("/api/v1/timeline/today")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("phases", data)
        self.assertIn("total_items", data)

    def test_broadcast_hub_registration_and_dispatch(self):
        loop = asyncio.new_event_loop()
        hub = SSEBroadcastHub(loop=loop)

        # Register 2 clients
        q1 = hub.register(maxsize=10)
        q2 = hub.register(maxsize=10)
        self.assertEqual(hub.client_count(), 2)

        # Broadcast from worker thread
        payload = {"type": "tick", "process": "Code.exe", "title": "test.py"}

        async def _test_dispatch():
            hub.broadcast_from_thread(payload)
            # Drain loop tasks
            await asyncio.sleep(0.05)
            self.assertFalse(q1.empty())
            self.assertFalse(q2.empty())
            item1 = q1.get_nowait()
            item2 = q2.get_nowait()
            self.assertEqual(item1["process"], "Code.exe")
            self.assertEqual(item2["process"], "Code.exe")

        loop.run_until_complete(_test_dispatch())

        # Unregister
        hub.unregister(q1)
        self.assertEqual(hub.client_count(), 1)
        hub.unregister(q2)
        self.assertEqual(hub.client_count(), 0)
        loop.close()

    def test_timeline_service_resilient_reading_on_lock_contention(self):
        # 1. Normal read populates in-memory cache
        first_read = self.service.read_temp_today_resilient()
        self.assertIsNotNone(first_read)
        self.assertEqual(first_read["total_tracked_seconds"], 180)

        # 2. Simulate Windows file lock PermissionError during atomic os.replace
        with patch("builtins.open", side_effect=PermissionError("File in use by another process")):
            fallback_data = self.service.read_temp_today_resilient()
            # Must safely return cached in-memory snapshot without raising exception!
            self.assertIsNotNone(fallback_data)
            self.assertEqual(fallback_data["total_tracked_seconds"], 180)

        # 3. Simulate transient JSONDecodeError (read half-written block)
        with patch("builtins.open", side_effect=json.JSONDecodeError("Expecting value", "doc", 0)):
            fallback_data2 = self.service.read_temp_today_resilient()
            self.assertIsNotNone(fallback_data2)
            self.assertEqual(fallback_data2["total_tracked_seconds"], 180)

    def test_cloud_sync_disabled_noop(self):
        from core.cloud_sync import SupabaseCloudSync
        from core.config import SupabaseConfig
        sync = SupabaseCloudSync(SupabaseConfig(enabled=False))
        self.assertFalse(sync.is_configured())
        ok, msg = sync.sync_macro_sessions({"timeline": []})
        self.assertIn("No timeline", msg)

    def test_cloud_sync_offline_queuing(self):
        from core.cloud_sync import SupabaseCloudSync
        from core.config import SupabaseConfig
        queue_file = Path(self.test_dir.name) / "pending_sync.json"
        sync = SupabaseCloudSync(SupabaseConfig(enabled=True, url="https://mock.supabase.co", key="mock_key"), queue_path=queue_file)

        distilled_sample = {
            "date": "2026-09-13",
            "timeline": [
                {"start": "10:00", "end": "11:00", "process": "Code.exe", "title": "app.py", "duration": 3600, "category": "Code"}
            ]
        }
        # Simulate offline or client failure
        with patch.object(sync, "_get_client", return_value=None):
            ok, msg = sync.sync_macro_sessions(distilled_sample)
            self.assertTrue(ok)
            self.assertIn("Queued", msg)
            self.assertTrue(queue_file.exists())
            with open(queue_file, "r", encoding="utf-8") as f:
                queued = json.load(f)
            self.assertEqual(len(queued), 1)
            self.assertEqual(queued[0]["type"], "macro_sessions")
            self.assertEqual(len(queued[0]["payload"]["records"]), 1)

    def test_timeline_merges_identified_blocks_and_compacts_transient_browser_noise(self):
        self.storage.current_data["timeline_blocks"] = [
            {
                "id": "b1",
                "start": "17:24",
                "end": "17:24",
                "start_utc": "2026-10-29T12:24:12+00:00",
                "end_utc": "2026-10-29T12:24:15+00:00",
                "process": "Excluded",
                "title": "Excluded activity",
                "duration_seconds": 3,
                "state": "excluded",
            },
            {
                "id": "b2",
                "start": "17:24",
                "end": "17:24",
                "start_utc": "2026-10-29T12:24:15+00:00",
                "end_utc": "2026-10-29T12:24:18+00:00",
                "process": "chrome.exe",
                "title": "Untitled - Google Chrome",
                "duration_seconds": 3,
                "state": "active",
            },
            {
                "id": "b3",
                "start": "17:24",
                "end": "17:24",
                "start_utc": "2026-10-29T12:24:18+00:00",
                "end_utc": "2026-10-29T12:24:42+00:00",
                "process": "chrome.exe",
                "title": "The Silent AI Daily Auditor — Executive Chronicle - Google Chrome",
                "duration_seconds": 24,
                "state": "active",
            },
            {
                "id": "b4",
                "start": "17:24",
                "end": "17:24",
                "start_utc": "2026-10-29T12:24:42+00:00",
                "end_utc": "2026-10-29T12:24:45+00:00",
                "process": "chrome.exe",
                "title": "New Tab - Google Chrome",
                "duration_seconds": 3,
                "state": "active",
            },
            {
                "id": "b5",
                "start": "17:24",
                "end": "17:24",
                "start_utc": "2026-10-29T12:24:45+00:00",
                "end_utc": "2026-10-29T12:24:48+00:00",
                "process": "chrome.exe",
                "title": "YouTube - Google Chrome",
                "duration_seconds": 3,
                "state": "active",
            },
            {
                "id": "b6",
                "start": "17:24",
                "end": "17:24",
                "start_utc": "2026-10-29T12:24:48+00:00",
                "end_utc": "2026-10-29T12:24:51+00:00",
                "process": "chrome.exe",
                "title": "(108) YouTube - Google Chrome",
                "duration_seconds": 3,
                "state": "active",
            },
            {
                "id": "b7",
                "start": "17:24",
                "end": "17:24",
                "start_utc": "2026-10-29T12:24:51+00:00",
                "end_utc": "2026-10-29T12:24:54+00:00",
                "process": "chrome.exe",
                "title": "Phantom Blade Zero - YouTube - Google Chrome",
                "duration_seconds": 3,
                "state": "active",
            },
            {
                "id": "b8",
                "start": "17:24",
                "end": "17:25",
                "start_utc": "2026-10-29T12:24:54+00:00",
                "end_utc": "2026-10-29T12:25:15+00:00",
                "process": "chrome.exe",
                "title": "(108) Phantom Blade Zero - YouTube - Google Chrome",
                "duration_seconds": 21,
                "state": "active",
            },
        ]
        self.storage._dirty = True
        self.storage.flush()

        tl = self.service.get_timeline_payload("today")
        items = [item for phase in tl.phases for item in phase.items]
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0].title, "The Silent AI Daily Auditor — Executive Chronicle")
        self.assertEqual(items[0].duration_seconds, 30)  # 3s Untitled + 24s Auditor + 3s New Tab
        self.assertEqual(items[1].title, "YouTube")
        self.assertEqual(items[1].duration_seconds, 6)   # 3s + 3s merged
        self.assertEqual(items[2].title, "Phantom Blade Zero | YouTube")
        self.assertEqual(items[2].duration_seconds, 24)  # 3s + 21s merged across minute boundary


if __name__ == "__main__":
    unittest.main()
