"""Regression scenarios for missing overnight sessions and blocked startup."""
import copy
import json
import os
from pathlib import Path
import tempfile
import threading
import subprocess
import sys
from datetime import datetime
import unittest
from unittest.mock import Mock, patch

from core.config import AppConfig, StorageConfig
from core.storage import ActivityStorage
from core.sensory_engine import SensoryEngine
from core.auditor import DailyAuditor
from core.power_events import power_event_for_message
from main import _is_this_tracker_process, acquire_pid_lock, release_pid_lock, start_previous_day_recovery, next_report_time
from web.services.timeline_service import TimelineService
from core.runtime import LoggedStream


class CaptureReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        from core.history import HistoryStore
        self.addCleanup(HistoryStore.close_all)
        root = Path(self.directory.name)
        self.config = AppConfig(storage=StorageConfig(temp_file_path=root/'today.json',
            archive_folder=root/'archive', reports_folder=root/'reports'))
        self.storage = ActivityStorage(self.config.storage)

    def old_day(self):
        day = self.storage._default_schema('2026-01-01')
        day.update(audited=True, total_tracked_seconds=7200,
                   activities={'Code.exe': {'Project': 7200}},
                   last_updated_utc='2026-01-01T21:00:00+00:00',
                   timeline_blocks=[{'id':'late-session', 'start':'23:00', 'end':'01:00',
                                     'process':'Code.exe', 'title':'Project', 'duration_seconds':7200}])
        return day

    def test_restart_preserves_post_audit_overnight_capture(self):
        day = self.old_day()
        early = copy.deepcopy(day)
        early.update(total_tracked_seconds=30, last_updated_utc='2026-01-01T09:00:00+00:00', timeline_blocks=[])
        self.storage.archive_day(early, checkpoint_only=True)
        self.config.storage.temp_file_path.write_text(json.dumps(day), encoding='utf-8')
        restarted = ActivityStorage(self.config.storage)
        restarted.record_activity('Code.exe', 'New day', 5, force_flush=True)
        archived = json.loads((self.config.storage.archive_folder/'activity_2026-01-01.json').read_text())
        self.assertEqual(archived['total_tracked_seconds'], 7200)
        self.assertEqual(archived['timeline_blocks'][0]['id'], 'late-session')
        self.assertEqual(restarted.current_data['total_tracked_seconds'], 5)

    def test_excluded_first_tick_rolls_over_and_preserves_yesterday(self):
        self.storage.current_data = self.old_day()
        self.storage.record_excluded(5)
        self.assertEqual(self.storage.current_data['date'], self.storage._get_today_str())
        self.assertEqual(self.storage.current_data['timeline_blocks'][0]['state'], 'excluded')
        self.assertEqual(self.storage.history.read_day('2026-01-01')['total_tracked_seconds'], 7200)

    def test_failed_archive_does_not_reset_or_overwrite_recovery(self):
        day = self.old_day()
        self.storage.current_data = copy.deepcopy(day)
        with patch.object(self.storage, '_write_archive', side_effect=OSError('disk unavailable')):
            with self.assertRaises(OSError):
                self.storage.record_activity('Code.exe', 'New', 5)
        self.assertEqual(self.storage.current_data, day)

    def test_old_audit_cannot_replace_newer_history_or_archive(self):
        day = self.old_day()
        self.storage.history.save_day(day)
        old = copy.deepcopy(day)
        old.update(total_tracked_seconds=30, last_updated_utc='2026-01-01T09:00:00+00:00')
        self.storage.archive_day(old, checkpoint_only=True)
        self.assertEqual(self.storage.history.read_day(day['date'])['total_tracked_seconds'], 7200)
        archive = json.loads((self.config.storage.archive_folder/'activity_2026-01-01.json').read_text())
        self.assertEqual(archive['total_tracked_seconds'], 7200)
        # Reimporting an earlier report checkpoint must not regress the mirror.
        (self.config.storage.archive_folder/'activity_2026-01-01.json').write_text(json.dumps(old))
        service = TimelineService(self.config, self.storage)
        self.assertEqual(service.get_data_for_date(day['date'])['total_tracked_seconds'], 7200)

    def test_separate_cli_audit_never_rewrites_live_capture(self):
        self.storage.record_activity('Code.exe', 'Project', 60, force_flush=True)
        reader = ActivityStorage(self.config.storage)
        auditor = DailyAuditor(self.config, reader)
        def provider(prompt):
            self.storage.record_activity('Code.exe', 'More work', 120, force_flush=True)
            return '# Report\nFocus Score: 7/10'
        with patch.object(auditor, '_call_gemini_with_fallback', side_effect=provider):
            auditor.audit_current_day()
        disk = json.loads(self.config.storage.temp_file_path.read_text(encoding='utf-8'))
        self.assertEqual(disk['total_tracked_seconds'], 180)

    def test_recovery_network_does_not_block_startup(self):
        started, finish = threading.Event(), threading.Event()
        auditor, dispatcher = Mock(), Mock()
        def slow_audit(*args, **kwargs):
            started.set()
            finish.wait(3)
            return Mock()
        auditor.audit_day_data.side_effect = slow_audit
        with patch.object(self.storage, 'check_for_unaudited_previous_day', return_value=self.old_day()):
            worker = start_previous_day_recovery(self.config, self.storage, auditor, dispatcher)
            try:
                self.assertTrue(started.wait(1))
                self.assertTrue(worker.is_alive())
                self.storage.record_activity('Code.exe', 'Tracking during audit', 5, force_flush=True)
                self.assertEqual(self.storage.current_data['total_tracked_seconds'], 5)
            finally:
                finish.set()
                worker.join(2)

    def test_unrelated_main_py_does_not_block_tracker_startup(self):
        process = Mock()
        process.cmdline.return_value = ['python.exe', str(Path(self.directory.name)/'main.py')]
        self.assertFalse(_is_this_tracker_process(process))
        process.cmdline.return_value = ['python.exe', str(Path(__file__).resolve().parents[1]/'main.py')]
        self.assertTrue(_is_this_tracker_process(process))
        process.cmdline.return_value.append('--status')
        self.assertFalse(_is_this_tracker_process(process))

    def test_pid_lock_write_failure_is_not_reported_as_success(self):
        with patch('builtins.open', side_effect=PermissionError('read only')):
            self.assertFalse(acquire_pid_lock(Path(self.directory.name)/'tracker.pid', check_process_table=False))

    def test_pid_lock_rejects_simultaneous_process_and_leaves_pid_readable(self):
        path = Path(self.directory.name)/'tracker.pid'
        self.assertTrue(acquire_pid_lock(path, check_process_table=False))
        try:
            self.assertEqual(int(path.read_text()), os.getpid())
            code = ('from main import acquire_pid_lock; from pathlib import Path; import sys; '
                    'sys.exit(1 if acquire_pid_lock(Path(sys.argv[1]), check_process_table=False) else 0)')
            result = subprocess.run([sys.executable, '-c', code, str(path)],
                                    capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        finally:
            release_pid_lock(path)

    def test_boot_after_report_time_waits_for_next_occurrence(self):
        self.assertEqual(next_report_time(datetime(2026, 1, 2, 6), '04:00'), datetime(2026, 1, 3, 4))
        self.assertEqual(next_report_time(datetime(2026, 1, 2, 3, 59), '04:00'), datetime(2026, 1, 2, 4))
        self.assertEqual(next_report_time(datetime(2026, 1, 2, 20), '21:00'), datetime(2026, 1, 2, 21))

    def test_busy_web_port_keeps_new_capture_alive_until_shutdown(self):
        import main
        engine = Mock()
        events = []
        engine.start.side_effect = lambda **kwargs: events.append('capture')
        def wait_for_shutdown(seconds):
            events.append('wait')
            raise KeyboardInterrupt
        with patch.object(sys, 'argv', ['main.py', '--web']), \
             patch.object(main, 'load_config', return_value=self.config), \
             patch.object(main, 'ActivityStorage', return_value=self.storage), \
             patch.object(main, 'DailyAuditor'), patch.object(main, 'DeliveryDispatcher'), \
             patch.object(main, 'SensoryEngine', return_value=engine), \
             patch.object(main, 'acquire_pid_lock', return_value=True), \
             patch.object(main, 'release_pid_lock'), patch.object(main, 'setup_fast_shutdown_handler'), \
             patch.object(main, 'start_previous_day_recovery', side_effect=lambda *args: events.append('recovery')), \
             patch.object(main.socket, 'socket') as socket_mock, \
             patch.object(main.webbrowser, 'open'), patch.object(main.time, 'sleep', side_effect=wait_for_shutdown):
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 0
            main.main()
        self.assertEqual(events, ['capture', 'recovery', 'wait'])
        engine.stop.assert_called_once()

    def test_windowless_stream_preserves_diagnostics_without_a_console(self):
        logger = Mock()
        stream = LoggedStream(logger)
        stream.write('[Startup] ready')
        stream.write('\n[Tracker health] running\n')
        self.assertEqual([call.args[0] for call in logger.info.call_args_list],
                         ['[Startup] ready', '[Tracker health] running'])
        self.assertFalse(stream.isatty())

    def test_resume_failure_does_not_leave_capture_suspended(self):
        engine = SensoryEngine(self.config, self.storage)
        engine._suspended = True
        with patch.object(self.storage, 'record_power_event', side_effect=OSError('busy')):
            with self.assertRaises(OSError):
                engine._on_power_event('resume')
        self.assertFalse(engine._suspended)
        self.assertEqual(power_event_for_message(0x218, 7, 0), 'resume')

    def test_startup_imports_do_not_eagerly_load_genai_or_requests(self):
        code = (
            "import sys; "
            "import core.auditor, core.delivery, web.app; "
            "loaded = [m for m in ('google.genai', 'requests') if m in sys.modules]; "
            "sys.exit(1 if loaded else 0)"
        )
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def test_subprocess_gemini_audit_keeps_genai_out_of_daemon_memory(self):
        import sys
        auditor = DailyAuditor(self.config, self.storage)
        fake_res = Mock(returncode=0, stdout=json.dumps({"ok": True, "text": "# Audit\nFocus Score: 9/10"}).encode("utf-8"), stderr=b"")
        with patch("core.auditor.subprocess.run", return_value=fake_res) as run_mock:
            text = auditor._call_gemini_with_fallback("test prompt")
        self.assertIn("Focus Score: 9/10", text)
        self.assertEqual(run_mock.call_count, 1)
        self.assertNotIn("google.genai", sys.modules)

    def test_subprocess_worker_temp_file_timeout_and_delivery_isolation(self):
        import sys
        from core.delivery import DeliveryDispatcher
        from core.auditor import AuditResult
        auditor = DailyAuditor(self.config, self.storage)

        # 1. Timeout raises clear RuntimeError
        with patch("core.auditor.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="auditor", timeout=120)):
            with self.assertRaisesRegex(RuntimeError, "timed out"):
                auditor._call_gemini_with_fallback("prompt")

        # 2. Temp file output is preferred over polluted stdout
        def fake_worker(cmd, **kwargs):
            out_file = Path(cmd[3])
            out_file.write_text(json.dumps({"ok": True, "text": "# Clean\nFocus Score: 10/10"}), encoding="utf-8")
            return Mock(returncode=0, stdout=b"C-level fd1 noise not json\n", stderr=b"")

        with patch("core.auditor.subprocess.run", side_effect=fake_worker):
            self.assertIn("Focus Score: 10/10", auditor._call_gemini_with_fallback("prompt"))

        # 3. DeliveryDispatcher uses subprocess when unmocked and keeps requests out of sys.modules
        dispatcher = DeliveryDispatcher(self.config.delivery)
        res = AuditResult(
            date="2026-10-06",
            focus_score="9",
            report_markdown="# Audit",
            report_path=self.config.storage.reports_folder / "report_2026-10-06.md",
            summary_text="Summary",
            distilled_data={"formatted_work_time": "1h", "formatted_afk_time": "0m"},
        )

        def fake_delivery_worker(cmd, **kwargs):
            out_file = Path(cmd[3])
            out_file.write_text(json.dumps({"ok": True, "statuses": {"discord": True}}), encoding="utf-8")
            return Mock(returncode=0, stdout=b"", stderr=b"")

        with patch("core.delivery.subprocess.run", side_effect=fake_delivery_worker) as deliv_mock:
            statuses = dispatcher.dispatch(res)
        self.assertEqual(statuses, {"discord": True})
        self.assertEqual(deliv_mock.call_count, 1)
        self.assertNotIn("requests", sys.modules)
