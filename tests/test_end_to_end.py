"""End-to-end integration test for The Silent AI Daily Auditor.

Simulates a complete 10-hour work day, executes Tier 2 distillation,
invokes Tier 3 Gemini cognitive synthesis (mocked for fast, deterministic,
zero-cost execution), verifies report generation, and tests delivery channels.
"""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock

from core.config import load_config, StorageConfig, DeliveryConfig
from core.storage import ActivityStorage
from core.auditor import DailyAuditor
from core.delivery import DeliveryDispatcher


class TestEndToEndAudit(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.temp_dir.name)

        self.config = load_config()
        # Redirect all paths to temporary directory so production data/logs are untouched
        self.config.storage = StorageConfig(
            temp_file_path=self.base_dir / "data" / "temp_today.json",
            reports_folder=self.base_dir / "daily_logs",
            archive_folder=self.base_dir / "data" / "archive",
        )
        self.config.delivery.output_mode = "all"

        self.storage = ActivityStorage(self.config.storage)
        self.auditor = DailyAuditor(self.config, self.storage)
        self.dispatcher = DeliveryDispatcher(self.config.delivery)
        # Integration fixtures must never send to configured real destinations.
        for method in ("send_discord", "send_telegram"):
            mock_channel = patch.object(DeliveryDispatcher, method, return_value=True)
            mock_channel.start()
            self.addCleanup(mock_channel.stop)

    def tearDown(self):
        from core.history import HistoryStore
        HistoryStore.close_all()
        self.temp_dir.cleanup()

    @patch.object(DailyAuditor, "_call_gemini_with_fallback")
    @patch.object(DeliveryDispatcher, "send_windows_toast", return_value=True)
    @patch.object(DeliveryDispatcher, "send_email", return_value=True)
    def test_full_10_hour_day_audit(self, mock_email, mock_toast, mock_gemini):
        # Deterministic mock report from Gemini
        mock_gemini.return_value = """# 📔 Daily Chronicle & Executive Audit: 2026-09-11

## 1. 🌅 Day Story & Narrative Overview
A productive 10-hour day focused on building core engineering components and technical documentation.

## 2. 📊 Focus & Energy Score: 8.5/10
High momentum across architecture design and coding sprints.

## 3. ⏱️ Holistic Routine & Time Breakdown
| Routine Category | Duration | Percentage | Summary / Highlights |
| :--- | :--- | :--- | :--- |
| **Deep Work & Engineering** | 5h 40m | 56.7% | Code.exe & Terminal |
| **Skill Acquisition & Docs** | 2h 0m | 20.0% | FastAPI & Docker docs |
| **Leisure, Media & Entertainment** | 1h 0m | 10.0% | YouTube videos |
| **Offline Life / AFK Breaks** | 2h 0m | 20.0% | Rest & meals |

## 4. 🕒 Chronological Daily Routine & Flow (Exact Times)
- **🌅 Morning Session ([09:00 - 12:30])**: Coding in main.py
- **☀️ Midday & Afternoon Focus ([13:30 - 17:00])**: Tutorials & docs
- **🌇 Evening & Wind-Down ([17:00 - 19:00])**: Dog videos, terminal, wrap-up

## 5. 🎬 Media & Video Journal
| Time Range | Video / Media Title | Duration | Type | Key Subject / Summary & Takeaway |
| :--- | :--- | :--- | :--- | :--- |
| [15:00 - 16:10] | FastAPI Async Tutorial | 70m | 🎓 Educational | Async architecture patterns |

## 6. 💻 Projects, Code & Tasks Deep Dive
- **AI Activity Tracker** ([09:00 - 12:30]): Core sensory loop and storage engine.

## 7. 📚 Research, Ideas & Knowledge Exploration
- **Docker Compose** ([16:10 - 17:00]): Multi-container setup.

## 8. 🧭 The Coach & Biographer's Daily Reflections
- **🌟 Daily Wins**: 5+ hours of deep work completed.
- **⚠️ Attention Leaks**: 1 hour dog video marathon.
- **💡 Actionable Idea**: Start tomorrow with an immediate 30m coding sprint.
"""

        test_date = "2026-09-11"
        mock_day_data = {
            "date": test_date,
            "created_at": f"{test_date}T09:00:00",
            "last_updated": f"{test_date}T19:00:00",
            "total_tracked_seconds": 36000,
            "afk_seconds": 7200,
            "activities": {
                "Code.exe": {
                    "main.py — AI Activity Tracker — Visual Studio Code": 12600,
                    "sensory_engine.py — Visual Studio Code": 5400,
                },
                "chrome.exe": {
                    "FastAPI Async Tutorial — YouTube — Google Chrome": 4200,
                    "How to configure Docker Compose — Stack Overflow — Google Chrome": 3000,
                    "Funny Dog Video Marathon — YouTube — Google Chrome": 3600,
                },
                "WindowsTerminal.exe": {
                    "pwsh — git commit & pytest": 2400,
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

        result = self.auditor.audit_day_data(mock_day_data)

        # 2. Verify audit result
        self.assertIsNotNone(result)
        self.assertEqual(result.date, test_date)
        self.assertTrue(result.report_path.exists())

        # Verify focus score was parsed
        self.assertEqual(result.focus_score, "8.5")

        # Verify deliverables in report markdown
        report_content = result.report_markdown
        self.assertIn("Focus & Energy Score: 8.5/10", report_content)
        self.assertIn("Holistic Routine", report_content)
        self.assertIn("Media & Video Journal", report_content)
        self.assertIn("Projects, Code & Tasks Deep Dive", report_content)

        # Test dispatcher with mocked delivery channels
        statuses = self.dispatcher.dispatch(result)
        self.assertTrue(statuses.get("toast", False))
        mock_toast.assert_called_once()
        mock_gemini.assert_called_once()


if __name__ == "__main__":
    unittest.main()
