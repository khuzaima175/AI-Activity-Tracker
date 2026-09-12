"""Unit tests for Tier 2 distillation, noise filtering, and prompt generation."""

import unittest
from core.config import TrackerConfig
from core.distillation import format_duration, distill_activity_data, build_audit_prompt


class TestDistillation(unittest.TestCase):
    def test_format_duration(self):
        self.assertEqual(format_duration(25), "25s")
        self.assertEqual(format_duration(120), "2m")
        self.assertEqual(format_duration(3665), "1h 1m")

    def test_distillation_noise_filtering(self):
        config = TrackerConfig(min_duration_seconds=30)
        raw_data = {
            "date": "2026-09-11",
            "total_tracked_seconds": 7200,
            "afk_seconds": 1800,
            "activities": {
                "Code.exe": {
                    "main.py - Project": 3600,
                    "quick_glance.txt": 10,  # Below 30s: should be pruned!
                },
                "chrome.exe": {
                    "FastAPI Docs - Google Chrome": 1800,
                    "Accidental Click Tab": 5,  # Below 30s: should be pruned!
                },
            },
            "timeline_blocks": [
                {"start": "09:00", "end": "10:00", "process": "Code.exe", "title": "main.py - Project", "duration_seconds": 3600},
                {"start": "10:00", "end": "10:30", "process": "chrome.exe", "title": "FastAPI Docs - Google Chrome", "duration_seconds": 1800},
                {"start": "10:30", "end": "11:00", "process": "AFK", "title": "Away From Keyboard", "duration_seconds": 1800},
            ],
        }

        distilled = distill_activity_data(raw_data, config)

        self.assertEqual(distilled["date"], "2026-09-11")
        self.assertIn("Code.exe", distilled["filtered_apps"])
        self.assertIn("chrome.exe", distilled["filtered_apps"])

        # Check that quick glances were purged
        code_titles = [x["title"] for x in distilled["filtered_apps"]["Code.exe"]]
        self.assertIn("main.py - Project", code_titles)
        self.assertNotIn("quick_glance.txt", code_titles)

        chrome_titles = [x["title"] for x in distilled["filtered_apps"]["chrome.exe"]]
        self.assertIn("FastAPI Docs - Google Chrome", chrome_titles)
        self.assertNotIn("Accidental Click Tab", chrome_titles)

        # Check prompt generation
        prompt = build_audit_prompt(distilled)
        self.assertIn("=== OVERVIEW ===", prompt)
        self.assertIn("FastAPI Docs", prompt)
        self.assertIn("Focus & Energy Score", prompt)

        # Check Morning Launchpad
        self.assertIn("closing_work_sessions", distilled)
        self.assertIn("=== 🚀 CLOSING WORK SESSIONS (MORNING LAUNCHPAD CONTEXT) ===", prompt)
        self.assertIn("🚀 Tomorrow Morning Launchpad", prompt)

    def test_productive_work_calculation_excludes_gaming(self):
        config = TrackerConfig(min_duration_seconds=30)
        raw_data = {
            "date": "2026-09-11",
            "total_tracked_seconds": 10800,
            "afk_seconds": 0,
            "activities": {
                "Code.exe": {"main.py": 3600},
                "factorio.exe": {"Factorio: Space Age": 7200},
            },
            "timeline_blocks": [
                {"start": "09:00", "end": "10:00", "process": "Code.exe", "title": "main.py", "duration_seconds": 3600},
                {"start": "10:00", "end": "12:00", "process": "factorio.exe", "title": "Factorio: Space Age", "duration_seconds": 7200},
            ],
        }

        distilled = distill_activity_data(raw_data, config)
        self.assertEqual(distilled["total_screen_time_seconds"], 10800)
        self.assertEqual(distilled["gaming_seconds"], 7200)
        self.assertEqual(distilled["productive_work_seconds"], 3600)
        self.assertEqual(distilled["formatted_work_time"], "1h 0m")
        self.assertEqual(distilled["formatted_gaming_time"], "2h 0m")

        prompt = build_audit_prompt(distilled)
        self.assertIn("Dedicated Productive Work Span: 1h 0m", prompt)
        self.assertIn("Gaming & Interactive Recreation Time: 2h 0m", prompt)


if __name__ == "__main__":
    unittest.main()
