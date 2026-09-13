"""Unit tests for the Attention Fragmentation Index & Cognitive Flow calculations."""

import unittest
from core.distillation import compute_fragmentation_metrics, build_audit_prompt, distill_activity_data
from core.config import TrackerConfig


class TestAttentionFragmentation(unittest.TestCase):
    """Tests for compute_fragmentation_metrics and prompt integration."""

    def test_empty_or_zero_screen_time(self):
        """Zero active screen time or empty timeline returns safe defaults."""
        res = compute_fragmentation_metrics([], 0)
        self.assertEqual(res["total_switches"], 0)
        self.assertEqual(res["switches_per_10m"], 0.0)
        self.assertEqual(res["level"], "Deep Flow State 🌊")
        self.assertEqual(res["flow_state_pct"], 100.0)
        self.assertEqual(res["longest_flow_session"]["duration_seconds"], 0)

    def test_pure_flow_session(self):
        """Single application uninterrupted for 1 hour yields Deep Flow State."""
        blocks = [
            {
                "start": "09:00",
                "end": "10:00",
                "process": "Code.exe",
                "title": "main.py - Project",
                "duration_seconds": 3600,
            }
        ]
        res = compute_fragmentation_metrics(blocks, 3600)
        self.assertEqual(res["total_switches"], 0)
        self.assertEqual(res["switches_per_10m"], 0.0)
        self.assertIn("Deep Flow", res["level"])
        self.assertGreaterEqual(res["flow_state_pct"], 90.0)
        self.assertEqual(res["longest_flow_session"]["process"], "Code")
        self.assertEqual(res["longest_flow_session"]["duration_seconds"], 3600)

    def test_rapid_thrashing_session(self):
        """45 rapid switches within 10 minutes yields High Context-Thrashing."""
        blocks = []
        # 45 switches between Chrome (random tab) and Slack in 600 seconds
        for i in range(45):
            proc = "chrome.exe" if i % 2 == 0 else "Slack.exe"
            blocks.append({
                "start": f"10:{i//5:02d}",
                "end": f"10:{(i+1)//5:02d}",
                "process": proc,
                "title": f"Random Tab {i}",
                "duration_seconds": 13,
            })
        res = compute_fragmentation_metrics(blocks, 600)
        self.assertEqual(res["total_switches"], 44)
        self.assertGreater(res["switches_per_10m"], 38.0)
        self.assertIn("Context-Thrashing", res["level"])
        self.assertGreaterEqual(res["thrashing_pct"], 75.0)

    def test_vibe_coding_switches(self):
        """Rapid transitions inside the dev/AI ecosystem are recognized as Vibe Coding Flow."""
        blocks = []
        # 16 rapid switches between Antigravity IDE, ChatGPT, and WindowsTerminal
        dev_tools = [
            ("Antigravity IDE", "main.py - project"),
            ("chrome.exe", "ChatGPT: Chat, Work, Create with AI"),
            ("WindowsTerminal.exe", "PowerShell - pytest"),
            ("chrome.exe", "http://localhost:3000 - preview"),
        ]
        for i in range(16):
            proc, title = dev_tools[i % len(dev_tools)]
            blocks.append({
                "start": f"11:{i//2:02d}",
                "end": f"11:{(i+1)//2:02d}",
                "process": proc,
                "title": title,
                "duration_seconds": 35,
            })
        res = compute_fragmentation_metrics(blocks, 560)
        self.assertEqual(res["total_switches"], 15)
        self.assertGreater(res["vibe_switches"], 10)
        # Should be recognized as Active Vibe Coding Flow, NOT Thrashing!
        self.assertIn("Vibe Coding", res["level"])
        self.assertEqual(res["thrashing_pct"], 0.0)

    def test_high_speed_vibe_coding_switches(self):
        """High-speed switching (>30 switches/10m) inside AI/dev toolchain is recognized as Vibe Coding Flow."""
        blocks = []
        # 36 rapid switches between Cursor, Claude, Terminal, and Localhost in 600s
        tools = [
            ("cursor.exe", "main.py - project"),
            ("chrome.exe", "Claude 3.7 Sonnet - Code Generation"),
            ("warp.exe", "zsh - npm run dev"),
            ("chrome.exe", "http://localhost:5173 - Vite App Preview"),
        ]
        for i in range(36):
            proc, title = tools[i % len(tools)]
            blocks.append({
                "start": f"14:{i//4:02d}",
                "end": f"14:{(i+1)//4:02d}",
                "process": proc,
                "title": title,
                "duration_seconds": 16,
            })
        res = compute_fragmentation_metrics(blocks, 576)
        self.assertEqual(res["total_switches"], 35)
        self.assertGreater(res["switches_per_10m"], 30.0)
        # Even at 35 switches / 10m, vibe coding is credited as Active Vibe Coding Flow
        self.assertIn("Vibe Coding", res["level"])
        self.assertEqual(res["thrashing_pct"], 0.0)

    def test_afk_and_sleep_filtering(self):
        """AFK blocks and System sleep gaps are excluded from active switches."""
        blocks = [
            {"start": "09:00", "end": "09:30", "process": "Code.exe", "title": "app.py", "duration_seconds": 1800},
            {"start": "09:30", "end": "10:30", "process": "System", "title": "⏸️ System Sleep / Offline Gap", "duration_seconds": 3600, "is_gap": True},
            {"start": "10:30", "end": "11:00", "process": "AFK", "title": "Away From Keyboard / Idle", "duration_seconds": 1800},
            {"start": "11:00", "end": "11:30", "process": "Code.exe", "title": "app.py", "duration_seconds": 1800},
        ]
        # Total active screen time: 1800 + 1800 = 3600s (6 x 10m units)
        res = compute_fragmentation_metrics(blocks, 3600)
        # Resuming Code.exe with identical title should have 0 active switch
        self.assertEqual(res["total_switches"], 0)
        self.assertIn("Deep Flow", res["level"])

    def test_longest_flow_block_calculation(self):
        """Correctly identifies the longest uninterrupted block across diverse tasks."""
        blocks = [
            {"start": "09:00", "end": "09:10", "process": "chrome.exe", "title": "News", "duration_seconds": 600},
            {"start": "09:10", "end": "10:00", "process": "factorio.exe", "title": "Factorio: Space Age", "duration_seconds": 3000},
            {"start": "10:00", "end": "10:05", "process": "chrome.exe", "title": "Guide", "duration_seconds": 300},
        ]
        res = compute_fragmentation_metrics(blocks, 3900)
        self.assertEqual(res["longest_flow_session"]["process"], "factorio")
        self.assertEqual(res["longest_flow_session"]["duration_seconds"], 3000)
        self.assertEqual(res["longest_flow_session"]["formatted"], "50m")

    def test_prompt_and_distillation_integration(self):
        """Prompt construction includes the fragmentation header, metrics, and rule 5."""
        raw_data = {
            "date": "2026-09-13",
            "total_tracked_seconds": 3600,
            "afk_seconds": 0,
            "activities": {
                "Code.exe": {"main.py": 3600},
            },
            "timeline_blocks": [
                {"start": "09:00", "end": "10:00", "process": "Code.exe", "title": "main.py", "duration_seconds": 3600}
            ],
        }
        cfg = TrackerConfig(min_duration_seconds=30)
        distilled = distill_activity_data(raw_data, cfg)
        self.assertIn("fragmentation", distilled)
        self.assertEqual(distilled["fragmentation"]["total_switches"], 0)

        prompt = build_audit_prompt(distilled)
        self.assertIn("=== ⚡ COGNITIVE FLOW & ATTENTION FRAGMENTATION ===", prompt)
        self.assertIn("Attention State:", prompt)
        self.assertIn("EVALUATE ATTENTION FRAGMENTATION & FLOW:", prompt)


if __name__ == "__main__":
    unittest.main()
