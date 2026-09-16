import json
import unittest
from core.config import TrackerConfig
from core.distillation import (
    distill_activity_data,
    build_audit_prompt,
    is_game_activity,
    parse_time_to_minutes,
    format_time_12h,
    compute_time_gap_minutes,
)


class TestDistillationGamesAndGaps(unittest.TestCase):
    def test_game_activity_detection(self):
        self.assertTrue(is_game_activity("factorio.exe", "Factorio: Space Age 2.0.7"))
        self.assertTrue(is_game_activity("chrome.exe", "2339- Mortal Kombat 1: Definitive Edition DODI Repacks"))
        self.assertTrue(is_game_activity("uTorrent.exe", "Mortal Kombat 1 [DODI Repack] - Add New Torrent"))
        self.assertTrue(is_game_activity("chrome.exe", "FitGirl Repacks - Game Repack Setup"))
        self.assertFalse(is_game_activity("Antigravity IDE.exe", "AI activity Tracker - delivery.py"))
        self.assertFalse(is_game_activity("chrome.exe", "Artificial Analysis Intelligence Index v4.3"))
        # Standard software tools using 'repack' (git repack, rpm repack) must NOT be classified as video games
        self.assertFalse(is_game_activity("git.exe", "git repack -a -d"))
        self.assertFalse(is_game_activity("Code.exe", "repack_data_pipeline.py"))

    def test_time_parsing(self):
        self.assertEqual(parse_time_to_minutes("00:00"), 0)
        self.assertEqual(parse_time_to_minutes("01:30"), 90)
        self.assertEqual(parse_time_to_minutes("11:29"), 689)
        self.assertEqual(parse_time_to_minutes("12:31"), 751)

    def test_format_time_12h(self):
        self.assertEqual(format_time_12h("00:00"), "12:00 AM")
        self.assertEqual(format_time_12h("06:30"), "06:30 AM")
        self.assertEqual(format_time_12h("12:00"), "12:00 PM")
        self.assertEqual(format_time_12h("14:35"), "02:35 PM")
        self.assertEqual(format_time_12h("21:00"), "09:00 PM")
        self.assertEqual(format_time_12h("23:59"), "11:59 PM")
        self.assertEqual(format_time_12h("14:35", leading_zero=False), "2:35 PM")
        self.assertEqual(format_time_12h("06:30 AM"), "06:30 AM")
        self.assertEqual(format_time_12h(""), "")
        self.assertEqual(format_time_12h(None), "")

    def test_compute_time_gap_minutes(self):
        # Normal positive gap
        self.assertEqual(compute_time_gap_minutes(600, 660), 60)
        # True midnight wrap-around (23:00 / 1380m to 01:00 / 60m)
        self.assertEqual(compute_time_gap_minutes(1380, 60), 120)
        # Overnight sleep gap (e.g. evening 19:30 [1170] to morning 07:00 [420]) -> 690m (11.5 hours)
        self.assertEqual(compute_time_gap_minutes(1170, 420), 690)
        # Late night to late morning (e.g. 23:00 [1380] to 08:30 [510]) -> 570m (9.5 hours)
        self.assertEqual(compute_time_gap_minutes(1380, 510), 570)
        # Clock skew / jitter in daytime (e.g. 14:05 [845] to 14:04 [844]) -> 0 gap (NOT 1439 mins!)
        self.assertEqual(compute_time_gap_minutes(845, 844), 0)
        self.assertEqual(compute_time_gap_minutes(845, 845), 0)

    def test_clock_skew_no_false_24h_gap(self):
        cfg = TrackerConfig(min_duration_seconds=30)
        mock_data = {
            "date": "2026-09-12",
            "total_tracked_seconds": 600,
            "afk_seconds": 0,
            "activities": {
                "Code.exe": {"file1.py": 300},
                "chrome.exe": {"docs": 300},
            },
            "timeline_blocks": [
                {"start": "14:00", "end": "14:05", "process": "Code.exe", "title": "file1.py", "duration_seconds": 300},
                {"start": "14:04", "end": "14:09", "process": "chrome.exe", "title": "docs", "duration_seconds": 300},
            ],
        }
        distilled = distill_activity_data(mock_data, cfg)
        timeline = distilled["timeline"]
        # There should NOT be any 24h gap inserted between Code.exe and chrome.exe
        gap_blocks = [b for b in timeline if b.get("is_gap")]
        self.assertEqual(len(gap_blocks), 0)

    def test_gap_insertion(self):
        cfg = TrackerConfig(min_duration_seconds=30)
        mock_data = {
            "date": "2026-09-12",
            "total_tracked_seconds": 600,
            "afk_seconds": 0,
            "activities": {
                "factorio.exe": {"Factorio: Space Age": 300},
                "chrome.exe": {"Wikipedia": 300},
            },
            "timeline_blocks": [
                {
                    "start": "11:00",
                    "end": "11:15",
                    "process": "factorio.exe",
                    "title": "Factorio: Space Age",
                    "duration_seconds": 300,
                },
                {
                    "start": "12:30",
                    "end": "12:45",
                    "process": "chrome.exe",
                    "title": "Wikipedia",
                    "duration_seconds": 300,
                },
            ],
        }

        distilled = distill_activity_data(mock_data, cfg)
        timeline = distilled["timeline"]
        # Should have block 1, gap, block 2
        self.assertEqual(len(timeline), 3)
        self.assertEqual(timeline[0]["process"], "factorio.exe")
        self.assertTrue(timeline[0]["is_game"])

        # Gap block
        self.assertEqual(timeline[1]["process"], "System")
        self.assertTrue(timeline[1]["is_gap"])
        self.assertEqual(timeline[1]["start"], "11:15")
        self.assertEqual(timeline[1]["end"], "12:30")

        self.assertEqual(timeline[2]["process"], "chrome.exe")

    def test_prompt_contains_all_nine_sections_and_gaming(self):
        cfg = TrackerConfig(min_duration_seconds=30)
        mock_data = {
            "date": "2026-09-12",
            "total_tracked_seconds": 1200,
            "afk_seconds": 100,
            "activities": {
                "factorio.exe": {"Factorio: Space Age": 600},
                "Antigravity IDE.exe": {"delivery.py": 500},
            },
            "timeline_blocks": [
                {
                    "start": "00:07",
                    "end": "00:30",
                    "process": "factorio.exe",
                    "title": "Factorio: Space Age",
                    "duration_seconds": 600,
                },
                {
                    "start": "12:50",
                    "end": "13:00",
                    "process": "Antigravity IDE.exe",
                    "title": "delivery.py",
                    "duration_seconds": 500,
                },
            ],
        }

        distilled = distill_activity_data(mock_data, cfg)
        prompt = build_audit_prompt(distilled)

        self.assertIn("## 1. 🌅 Day Story & Narrative Overview", prompt)
        self.assertIn("## 2. 📊 Focus & Energy Score", prompt)
        self.assertIn("## 3. ⏱️ Holistic Routine & Time Breakdown", prompt)
        self.assertIn("## 4. 🕒 Chronological Daily Routine & Flow", prompt)
        self.assertIn("## 5. 🎬 Media & Video Journal", prompt)
        self.assertIn("## 6. 🎮 Gaming, Interactive Play & Virtual Worlds", prompt)
        self.assertIn("## 7. 💻 Software Engineering, Code & Professional Projects", prompt)
        self.assertIn("## 8. 📚 Research, Ideas & Knowledge Exploration", prompt)
        self.assertIn("## 9. 🧭 The Coach & Biographer's Daily Reflections", prompt)
        self.assertIn("GAMES ARE NEVER DEEP WORK", prompt)
        self.assertIn("factorio.exe", prompt)


if __name__ == "__main__":
    unittest.main()
