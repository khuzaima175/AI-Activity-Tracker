"""End-to-end integration test for The Silent AI Daily Auditor.

Simulates a complete 10-hour work day, executes Tier 2 distillation,
invokes Tier 3 Gemini cognitive synthesis, verifies report generation,
and tests desktop notification delivery.
"""

import json
from pathlib import Path
import unittest

from core.config import load_config
from core.storage import ActivityStorage
from core.auditor import DailyAuditor
from core.delivery import DeliveryDispatcher


class TestEndToEndAudit(unittest.TestCase):
    def test_full_10_hour_day_audit(self):
        config = load_config()
        storage = ActivityStorage(config.storage)
        auditor = DailyAuditor(config, storage)
        dispatcher = DeliveryDispatcher(config.delivery)

        # 1. Simulate a realistic 10-hour day dataset
        test_date = "2026-09-11"
        mock_day_data = {
            "date": test_date,
            "created_at": f"{test_date}T09:00:00",
            "last_updated": f"{test_date}T19:00:00",
            "total_tracked_seconds": 36000,  # 10 hours
            "afk_seconds": 7200,             # 2 hours AFK
            "activities": {
                "Code.exe": {
                    "main.py — AI Activity Tracker — Visual Studio Code": 12600,   # 3.5h
                    "sensory_engine.py — Visual Studio Code": 5400,                # 1.5h
                },
                "chrome.exe": {
                    "FastAPI Async Tutorial — YouTube — Google Chrome": 4200,      # 1h 10m
                    "How to configure Docker Compose — Stack Overflow — Google Chrome": 3000, # 50m
                    "Funny Dog Video Marathon — YouTube — Google Chrome": 3600,    # 1h
                },
                "WindowsTerminal.exe": {
                    "pwsh — git commit & pytest": 2400,                            # 40m
                },
            },
            "timeline_blocks": [
                {"start": "09:00", "end": "12:30", "process": "Code.exe", "title": "main.py — AI Activity Tracker — Visual Studio Code", "duration_seconds": 12600},
                {"start": "12:30", "end": "13:30", "process": "AFK", "title": "Away From Keyboard", "duration_seconds": 3600},
                {"start": "13:30", "end": "15:00", "process": "Code.exe", "title": "sensory_engine.py — Visual Studio Code", "duration_seconds": 5400},
                {"start": "15:00", "end": "16:10", "process": "chrome.exe", "title": "FastAPI Async Tutorial — YouTube — Google Chrome", "duration_seconds": 4200},
                {"start": "16:10", "end": "17:00", "process": "chrome.exe", "title": "How to configure Docker Compose — Stack Overflow — Google Chrome", "duration_seconds": 3000},
                {"start": "17:00", "end": "18:00", "process": "chrome.exe", "title": "Funny Dog Video Marathon — YouTube — Google Chrome", "duration_seconds": 3600},
                {"start": "18:00", "end": "18:40", "process": "WindowsTerminal.exe", "title": "pwsh — git commit & pytest", "duration_seconds": 2400},
                {"start": "18:40", "end": "19:00", "process": "AFK", "title": "Away From Keyboard", "duration_seconds": 1200},
            ],
            "audited": False,
        }

        print("\n[E2E Test] Auditing simulated 10-hour day with Gemini...")
        result = auditor.audit_day_data(mock_day_data)

        # 2. Verify audit result
        self.assertIsNotNone(result)
        self.assertEqual(result.date, test_date)
        self.assertTrue(result.report_path.exists())

        # Verify focus score was parsed
        self.assertNotEqual(result.focus_score, "N/A")
        score_val = float(result.focus_score)
        self.assertGreaterEqual(score_val, 1.0)
        self.assertLessEqual(score_val, 10.0)
        print(f"[E2E Test] Evaluated Focus Score: {result.focus_score}/10")

        # Verify deliverables in report markdown
        report_content = result.report_markdown
        self.assertTrue("Focus" in report_content or "Score" in report_content)
        self.assertTrue("Routine" in report_content or "Breakdown" in report_content)
        self.assertTrue("Media" in report_content or "Video" in report_content)
        self.assertTrue("Projects" in report_content or "Deep Work" in report_content)
        self.assertTrue("Reflections" in report_content or "Coach" in report_content or "Verdict" in report_content)

        print("[E2E Test] Dispatching report via delivery dispatcher...")
        statuses = dispatcher.dispatch(result)
        self.assertTrue(statuses.get("toast", False))

        print(f"[E2E Test] Report generated successfully at: {result.report_path}")


if __name__ == "__main__":
    unittest.main()
