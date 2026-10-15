"""Unit tests for daemon lifecycle, PID locks, and single-instance enforcement."""

import os
from pathlib import Path
import tempfile
import unittest

from main import acquire_pid_lock, release_pid_lock


class TestLifecycle(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.pid_file = Path(self.temp_dir.name) / "tracker.pid"

    def tearDown(self):
        release_pid_lock(self.pid_file)
        self.temp_dir.cleanup()

    def test_acquire_and_release_pid_lock(self):
        # 1. Acquire lock on test PID file (with isolated process check)
        acquired = acquire_pid_lock(self.pid_file, check_process_table=False)
        self.assertTrue(acquired)
        self.assertTrue(self.pid_file.exists())

        with open(self.pid_file, "r") as f:
            pid_content = int(f.read().strip())
        self.assertEqual(pid_content, os.getpid())

        # 2. Acquiring with same current PID should succeed (re-entrant for same process)
        re_acquired = acquire_pid_lock(self.pid_file, check_process_table=False)
        self.assertTrue(re_acquired)

        # 3. Release lock
        release_pid_lock(self.pid_file)
        self.assertFalse(self.pid_file.exists())


if __name__ == "__main__":
    unittest.main()
